# Weather integration verification

Implemented locally on 11 November 2026. No commits or pushes were made.

## Behavior

Dashboard weather, automatic diagnosis capture, manual case refresh, and reassessment refresh use `weather.services.registered_weather_location`:

1. Resolve the selected registered crop's growing location (coordinates or an unambiguous place name).
2. If missing or unresolvable, resolve the farmer's registered farm town, constrained by registered region/country. The interface explicitly labels this as the registered-farm fallback.
3. For legacy cases without a registered crop or farm town only, a manually entered case location remains supported. Browser/GPS locations are excluded.
4. If none resolves, show an unavailable/location status. Country-only profiles do not select a weather location.

Dashboard crop selection is restricted to the signed-in farmer's registered crops, persists in the session, and is reused on refresh. Legacy arbitrary-coordinate/GPS sessions and request parameters do not override the crop. The dashboard offers a separate explicit registered-farm selection. Other dashboard features remain intact.

Open-Meteo remains the provider. Current conditions and the three-day forecast are separate, with provider observation/update times, explicit location, temperature, humidity, precipitation, wind, and conditions. Missing measurements use an em dash, including missing forecast rainfall; actual zero remains zero. Malformed, non-finite, negative precipitation/wind, and out-of-range humidity values are not presented as measurements. Undated or more than 60-minute-old current readings are rejected.

Diagnosis snapshots and observation history are preserved. Refreshing weather does not rewrite the diagnosis location. Advisory pages display the dated saved snapshot, and generation receives the existing structured weather context. The prompt explicitly prohibits inventing missing weather, treating forecasts as observations, or using weather alone to confirm disease. Historical snapshots are labeled as saved observations, rather than live readings.

Weather messages support English, Swahili, and Amharic. Only weather messages were added to the existing translation catalogs.

## Requests and caching

- Geocoding success: 24 hours; unsuccessful geocoding: 60 seconds.
- Current weather: 30 minutes, with observation-age validation on cache reads.
- Explicit refresh: successful requests throttled to at most once per minute; provider failures cached for 60 seconds.
- Network timeout: 5 seconds per request (`WEATHER_REQUEST_TIMEOUT_SECONDS` Django setting override).
- Maximum accepted observation age: `WEATHER_STALE_AFTER_MINUTES`, default 60.
- Uses Django's configured cache. The existing default is process-local; a shared cache backend would share results between web and worker processes.

Provider reference: [Open-Meteo API documentation](https://open-meteo.com/en/docs).

## Actual verification results

Tests ran with the existing Python 3.13 / Django 5.2.18 installation and PostgreSQL, using dedicated `test_farmsra_weather_isolated` and `test_farmsra_weather_final` databases. Both dedicated databases were removed by Django after their runs. The already-in-use standard test database was left in use by its existing session.

- Django `check`: passed; no issues, one existing silenced check.
- `makemigrations --check --dry-run`: passed; no model changes detected.
- Broader regression run: **191 tests passed**, 292.375 seconds. Modules: `weather`, `advisory.tests`, `advisory.test_workflow`, `advisory.test_chat`, `advisory.test_global_chat`, `advisory.test_knowledge`, `advisory.test_language_detection`, `diagnoses.tests.test_dashboard_integration`, `diagnoses.tests.test_crops_integration`, `diagnoses.tests.test_followups`, and `crops`.
- Final weather run, including the added fallback, prompt, stale-cache, and invalid-measurement cases: **44 tests passed**, 41.302 seconds. These overlap the broader run; they are not 235 distinct tests.
- Weather translation catalogs compiled successfully; required weather strings present in both languages.
- Scoped `git diff --check`: passed.

The initial targeted run had one old town-only assertion failure (82 of 83 passed); it was corrected to expect the explicit full registered-farm location, and subsequent runs passed.

Coverage includes registered coordinates and named places; device location differing from the crop; one/no/multiple crops; persisted selection and refresh; missing/unresolvable crop with farm fallback; missing/unresolvable farm; unauthorized crop selection; API errors/timeouts; partial and invalid measurements; old/undated data; cached failures; dated advisory input and missing-data rules; snapshot retention and history; worker, chat, retrieval, crop, and follow-up regressions.

## Limitations

External weather and AI responses were mocked for deterministic automated tests. Live provider availability, live AI output, and interactive browser rendering were not separately verified. Place-name geocoding can be ambiguous; use coordinates or a sufficiently specific town, region, and country, or the explicitly labeled farm fallback. Farm-town weather is approximate. Saved diagnosis observations remain historical and refresh only through the existing explicit capture/reassessment flows.

The default Python command points to Python 3.14 and lacks project dependencies. An attempted isolated environment could not use the pinned Google SDK version; it was removed once the existing compatible Python 3.13 installation was found. Project dependency requirements were not changed.

## Files changed in this task

- `weather/services.py`
- `weather/views.py`
- `weather/templates/weather/widget.html`
- `weather/templates/weather/case_summary.html` (new)
- `weather/test_dashboard.py`
- `weather/test_history.py`
- `weather/tests.py`
- `diagnoses/templates/diagnoses/dashboard.html`
- `diagnoses/templates/diagnoses/case_detail.html`
- `diagnoses/templates/diagnoses/guidance.html`
- `advisory/services.py` (weather prompt rules only; pre-existing local edits retained)
- `locale/sw/LC_MESSAGES/django.po` and `django.mo`
- `locale/am/LC_MESSAGES/django.po` and `django.mo`
- `docs/WEATHER_INTEGRATION.md` (this report)

Pre-existing unrelated local edits were retained. No application model/schema migration was needed, and no existing diagnosis records were rewritten.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
