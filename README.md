# SafeConnect — Home Assistant integration (v0.2.0 alpha.8)

A native Home Assistant integration for FordConnect Query, intended for supported connected Ford vehicles. It reads vehicle data only, through Ford's consent-based OAuth2 data API. It NEVER sends vehicle wake, remote start/stop, lock, or unlock commands in 0.2.0 alpha.

## SafeConnect official Postman reference and field validation

The owner-supplied FordConnect 2.0 Postman collection describes OAuth token exchange with `POST` and read-only `GET /fcon-query/v1/telemetry` and `GET /fcon-query/v1/garage`. A telemetry `GET` is **not** a command to wake or refresh the vehicle.

After the next normal rate-limited telemetry request, the local Home Assistant Diagnostics download contains `telemetry_schema`: a tightly allowlisted summary of door/lock/hood status records and their actual vehicle timestamps, plus metric field names. It never records raw JSON, VIN, GPS coordinates, account tokens, correlation identifiers, or opaque response metadata.

To investigate a specific vehicle, use that vehicle's own HA installation for diagnostics. **Do not commit real vehicle captures or tokens to this public repo**.

## GPS coordinates, freshness and Home Assistant maps

**Where are the coordinates?** Home Assistant's GPS `device_tracker` represents a zone (`home`/`not_home`/zone name) as its primary state; its latitude and longitude appear in attributes, not as the state text. SafeConnect now also provides **GPS latitude**, **GPS longitude**, **GPS sample age** (minutes, locally refreshed), and its existing **GPS report time** sensor. All coordinate values are stored only within the owner's Home Assistant instance and are deliberately absent from downloaded diagnostics and source.

The map tracker remains **Last known vehicle location**; it includes `last_gps_reported_at`, `gps_stale` (over five minutes old), `gps_sample_age_minutes`, and `is_live_tracking: false`. Being in a zone is NOT evidence that this position was just updated by Ford. SafeConnect retains the most recent timestamped Ford GPS fix across older cloud responses; no false current GPS point is generated.

**Important:** FordConnect Query provides last-reported `metrics.position.value.location.lat/lon` telemetry and a per-position `updateTime`, but Ford need not send a new GPS fix every minute. If newer Ford API responses carry old position samples, the integration cannot manufacture live tracking. To inspect locally, use Home Assistant Developer Tools → States to view GPS latitude/longitude sensors, the tracker attributes, and GPS sample age. Diagnostics includes presence/freshness only, not coordinates.

## One-minute real Ford cloud polling

SafeConnect now issues a real `GET /fcon-query/v1/telemetry` roughly every **60 seconds** by default when the provider allows it. This is not a cosmetic HA state refresh: every allowed interval performs an HTTPS cloud request. Independent third-party integrations using this same official endpoint report ~one permitted request per minute, but Ford does not publicly guarantee any particular rate limit. We do not enable 10-second polling because it is likely to trigger HTTP 429 responses without improving vehicle report freshness.

Home Assistant **Options** allows 1–1440 minutes. A previously chosen slower interval is honored. An old persisted 60-minute request cooldown remains effective until its expiration; after that, successful queries use the new interval. On HTTP 429 the integration honors Retry-After or a one-hour cooldown, whichever is longer. Ford could still report hours-old door readings even after a successful new cloud GET.

## Cloud polling reliability

SafeConnect checks the LOCAL persisted API request budget every minute, which sends **no Ford API request** until the budget permits one. This prevents HA restarts and cached-state replays from pushing an eligible cloud GET another hour into the future. Ford cloud GET pacing is now one minute by default (configurable from 1 to 1440 minutes), with a longer backoff on rate limits and errors. A GET cannot force a vehicle wake or guarantee a recent vehicle report.

Diagnostics distinguishes `local_budget_check_minutes`, `poll_minutes` (the cloud API budget), and `cloud_query_permitted_now`.

## Security telemetry freshness

Door-open, hood, tailgate and door-lock entities are shown as **unavailable** whenever their individual Ford metric's report timestamp is more than 60 minutes old, is invalid, or was never supplied. Older cached data uses the vehicle-wide report timestamp as a conservative fallback. A recent cloud query is **not evidence of current vehicle state**. A local once-per-minute check can expire readings without contacting Ford when network requests are not yet permitted. Each security entity has `security_sample_time` and `security_state_fresh` attributes.

This integration uses Ford's official read-only FordConnect Query API. It cannot request a vehicle wake or claim real-time WebSocket behavior using this API. Do not use a stale lock sensor as proof that a vehicle is secured. Updated data arrives only when Ford's official query endpoint supplies it.

## Current field-test status

Official OAuth and repeated Ford telemetry GETs have been verified on a real Home Assistant instance. The integration now distinguishes vehicle metric sample timestamps from cloud retrieval times. The one-minute cloud cadence has not yet been field-tested with the owner's Ford account.

For a previous `safeconnect` installation, pull this repository and run `update-on-dockeradm.sh --restart`; do not register another Ford application or reauthorize just for an update.

**HACS note:** If HACS reports a 404 for an archive URL containing a short Git commit under `archive/refs/heads/`, that is a HACS archive-reference issue, separate from the telemetry cache. Use the reviewed Docker-host updater until HACS release behavior has been verified.

## Implemented

- Ford Developer OAuth 2.0 connection through Home Assistant Application Credentials and Ford consent.
- Native Home Assistant sensor, binary sensor, and GPS device tracker entities; cached after restart.
- Fuel %, range, odometer, oil life, 12V battery, per-wheel tire PSI, ignition, speed, RPM, gear, door state, hood, tailgate, lock state, temperatures, GPS, and timestamps, **only where returned by Ford**.
- Real Ford telemetry cloud queries once per minute by default, or less often if a user-selected interval or provider cooldown applies. No vehicle status-refresh requests or wake-ups.
- Persist request reservation **before** each HTTP call. 429 response causes >=1h cooldown, 401/403 permanently suspends automatic queries, temporary errors defer >=30m.
- Diagnostic counters with no VIN, GPS coordinates, Ford API payloads, OAuth secrets, or personal addresses.
- Location always last-known; cloud query frequency is not GPS frequency. No 10–30-second GPS guarantee from Ford.

## Not yet implemented

- Remote lock/unlock is **not available in this build**. Agreed default-on command controls require a separately verified and isolated FordPass command provider. FordConnect Query itself is officially read-only. A fake or nonworking lock entity is deliberately not created.
- Remote engine start/stop is intentionally absent. Future engine actions must never be exposed to HA scripts, services, automations, voice assistants, or webhook actions, and require a separately authenticated, manually confirmed interface with indoor/CO safety gating.
- True live location at 10–30 seconds needs independent GPS hardware or a companion app if Ford cloud reports less frequently.
- A 60-second real cloud polling cadence has not yet been field-tested on the owner's account; Ford can still return older vehicle measurements.

## Before installing: register with Ford

1. Set up your vehicle in the **official FordPass app** with its modem activated.
2. Register a Ford Developer account at https://developer.ford.com/developer-na . Create a FordConnect Query app in the North America region, with appropriate owner-approved read scopes.
3. Enter `https://my.home-assistant.io/redirect/oauth` as Ford's OAuth redirect URI. Ford's current OAuth flow restricts state length, so SafeConnect uses a Ford-specific short-state authorization adapter.
4. Keep the Ford client ID and secret private. They are entered in Home Assistant's Application Credentials dialog, not in YAML or the release package.
5. Ford app registration may take time to activate. Official API access or particular metrics are subject to Ford's authorization rules and vehicle capabilities.

Reference setup walkthrough: https://github.com/marq24/ha-fordconnect-query/blob/main/docs/REGISTER_APPLICATION.md . SafeConnect is independently implemented; that project is referenced for the Ford registration details, not installed as a dependency.

## Existing installation: integration identity migration

**The integration domain has changed to `safeconnect`.** Simply renaming the GitHub repository does not rename the existing Home Assistant integration. To keep one clean installation, remove the old integration entry through Home Assistant **Settings → Devices & services** (if configured). Then run `bash migrate-on-dockeradm.sh --restart` on the Docker host from this Git checkout. This script backs up the previous Python integration directory before installing the new one, and refuses to rewrite Home Assistant's internal configuration entries automatically. OAuth application credentials may need to be entered again for the new domain. Any previously acquired Ford consent is not transferred to the new integration automatically.

For a first-time installation with no prior integration directory, use `install-on-dockeradm.sh` instead.

## Install from GitHub

The source of truth is [gigabytegrove/ha-safeconnect](https://github.com/gigabytegrove/ha-safeconnect). **Public repository:** SafeConnect's source is publicly available on GitHub. Inclusion in the default HACS catalogue has not been submitted or verified. The included `hacs.json` supports future distribution; it does not establish HACS approval.

For a Docker host with Git access, clone the repository on the host, then run:

```bash
cd ha-safeconnect
sudo bash install-on-dockeradm.sh --restart
```

The installer will refuse to overwrite an existing SafeConnect directory. You can also use the packaged ZIP.

## Upgrade an existing SafeConnect installation

From the existing Git checkout on your Docker host, update the repository and run the **updater** (not the first-time installer):

```bash
cd ha-safeconnect
git pull --ff-only
sudo bash update-on-dockeradm.sh --restart
```

The updater requires the already-installed /config/custom_components/safeconnect directory and a persistent /config mount. It stages the replacement, saves the previous files under /config/.safeconnect-backups/, then swaps the directories. It preserves HA config entries, OAuth credentials and telemetry cache. It never issues vehicle commands. The HA container restarts only if --restart was explicitly supplied.

## Install — on dockeradm (Docker host, not HA container)

Transfer and unzip `SafeConnect-0.2.0-alpha.zip` to a directory on dockeradm, then run from that directory:

```bash
unzip SafeConnect-0.2.0-alpha.zip -d safeconnect-0.2.0-alpha
cd safeconnect-0.2.0-alpha
sudo bash install-on-dockeradm.sh --restart
```

Default Home Assistant container name is `homeassistant`. If yours differs: `sudo HA_CONTAINER=my-container bash install-on-dockeradm.sh --restart`. The installer **requires persistent /config Docker bind/volume**, refuses existing SafeConnect installs (use update-on-dockeradm.sh instead), and does not restart HA unless `--restart` is used.

Home Assistant: **Settings → Devices & services → Add integration → SafeConnect**. Register the Ford Application Credentials when prompted (client ID/secret from Ford), approve access to one vehicle in the browser, and complete the `my.home-assistant.io` callback. Ensure the HA instance URL on the intermediary page points to your actual reachable HA URL. SafeConnect does not require HTTPS for the HA LAN URL if Ford's redirect is the HTTPS intermediary URL.

Configure the query interval via the integration's **Configure** button. The default is 1 minute, and 1 to 1440 minutes are allowed. Ford does not publish a guaranteed safe polling frequency; if it limits requests, SafeConnect waits at least an hour. This is cloud cache polling, not a vehicle-wake command.

### Operational safety

- FordPass itself and any other third-party Ford integrations may make additional account requests not controlled by SafeConnect. Disable the old polling integration while evaluating SafeConnect.
- Ford lockouts are still possible; separate owner-authorized Ford accounts are recommended for unofficial methods, but cannot guarantee prevention.
- A door status or GPS location can be stale. Never use it as proof a door is currently secure or the vehicle is currently parked.
- Telemetry cache includes location inside HA's persistent `.storage`; keep host and backups secured.
- The present OAuth short-state callback adapter narrowly wraps HA's internal OAuth decoder for Ford callbacks; upstream HA refactors can break it. It never blindly disables verification of unrelated OAuth states.

## Development / verification

```bash
python3 -m compileall -q custom_components/safeconnect
python3 -m pytest -q tests
bash -n install-on-dockeradm.sh
bash -n update-on-dockeradm.sh
bash -n migrate-on-dockeradm.sh
```

Door locks are reported as `mixed` when a door reports a different state after, or at an unknown time relative to, Ford's whole-vehicle report. If Ford refuses the saved authorization, Home Assistant asks you to sign in again, including after a restart.

The offline unit tests verify representative Ford payload parsing and rate-limit behavior. Real API integration requires testing with your own Ford developer authorization and a compatible test vehicle.

## OAuth redirect consistency (alpha.7)

Ford's short, one-time OAuth state stores the exact redirect URI from the authorization request. The token exchange now reuses that original URI, even if Home Assistant's configured external URL changes before Ford calls back. Missing or malformed callback state fails closed without submitting a token request. Existing Ford credentials and connected vehicle entities are not changed; this does not initiate reauthorization or extra telemetry requests. Home Assistant Core 2026.11.1 integration compatibility is checked in CI, but live Ford consent remains subject to owner verification.
