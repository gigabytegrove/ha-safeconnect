"""A refused Ford authorization always reaches the owner."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed

from custom_components.safeconnect.api import (
    FordAccessDenied, FordQuery, FordTransient,
)
from custom_components.safeconnect.budget import RequestBudget
from custom_components.safeconnect.coordinator import SafeConnectCoordinator

ROOT = Path(__file__).resolve().parents[1] / "custom_components/safeconnect"


def _telemetry(error: Exception):
    oauth = SimpleNamespace(async_request=AsyncMock(side_effect=error))
    return asyncio.run(FordQuery(oauth).telemetry())


@pytest.mark.parametrize("status", [400, 401, 403])
def test_refused_token_refresh_requires_the_owner(status):
    with pytest.raises(FordAccessDenied):
        _telemetry(aiohttp.ClientResponseError(MagicMock(), (), status=status))


@pytest.mark.parametrize("status", [408, 429, 500, 503])
def test_temporary_token_refresh_errors_are_retried(status):
    with pytest.raises(FordTransient):
        _telemetry(aiohttp.ClientResponseError(MagicMock(), (), status=status))


def test_network_failure_is_retried():
    with pytest.raises(FordTransient):
        _telemetry(aiohttp.ClientConnectionError("offline"))


def test_saved_suspension_asks_again_without_contacting_ford():
    api = SimpleNamespace(telemetry=AsyncMock())
    coordinator = SimpleNamespace(
        budget=RequestBudget(suspended=True), data={"fuel_percent": 50.0}, api=api,
    )
    with pytest.raises(ConfigEntryAuthFailed):
        asyncio.run(SafeConnectCoordinator._async_update_data(coordinator))
    api.telemetry.assert_not_awaited()


def test_setup_texts_are_shipped_where_home_assistant_reads_them():
    strings = json.loads((ROOT / "strings.json").read_text(encoding="utf-8"))
    english = json.loads((ROOT / "translations/en.json").read_text(encoding="utf-8"))
    assert strings == english
    assert "1–1440" in english["options"]["step"]["init"]["description"]
