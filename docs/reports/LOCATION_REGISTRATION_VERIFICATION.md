# Farm location and weather verification

The later [farm registration cleanup report](FARM_REGISTRATION_CLEANUP.md) supersedes this report's normal registration workflow and geographic coverage figures. This document retains the earlier live weather and image-audit evidence.

Verified locally on 12 November 2026. No Git commit or push was made.

## Findings and corrections

Registration previously relied on manual address strings and did not model multiple named farms. Different addresses could resolve to the same city centroid, so identical weather was possible without any API malfunction. There was no evidence of a single global weather cache: the previous cache already included coordinates. It did not include the complete provider parameters and observation window. The replacement includes both, removes private location labels from shared cache entries, and supplies the selected record's label on each response.

Farm records now have owned crop relationships, structured administrative IDs and explicitly confirmed coordinates. Profile farms are synchronized with profile edits. A crop either inherits its owned farm's coordinates or has an explicit growing position. Dashboard selection is owner-validated; diagnosis and advisory resolution use the case's crop rather than dashboard session state. An invalid explicit crop address cannot silently become another farm's location. Approximate town geocodes require confirmation before farm weather is fetched.

Correcting a point can make a previously saved weather snapshot geographically obsolete. Advisory enqueue now checks that snapshot against the crop's current confirmed point, refreshes it when needed, and retains history. If the provider fails, old weather for a different point is withheld and identified as such. Weather remains context for risk discussion, never disease confirmation.

Location lookup distinguishes missing registration, confirmation required, geocoder failure/no match, and weather provider failure. Search queries omit farm labels and duplicate address components. Named suggestions are constrained by country and selected boundary geometry. Suggestions center the map; they do not silently become a farmer-confirmed private farm position. Manual coordinates remain available if the external map cannot load.

## Registration data and preservation

GeoNames supplies 252 country/territory roots. Imported lower-level coverage is available locally for Ethiopia, Kenya and Uganda. Importing additional ISO country codes uses the same management command; lower-level coverage for every country is not preinstalled.

Ethiopia uses geoBoundaries humanitarian administrative boundaries (source year 2020); Kenya uses open boundaries (2020). Uganda demonstrates generic hierarchy support, with mixed source years (2006, 2017, 2020). These are dated reference datasets, not a claim of current comprehensive administrative coverage. Ambiguous parentage is conservatively excluded. Missing levels, including unavailable kebeles, lead to the confirmed map-pin workflow rather than fabricated dropdown options. Source, year, license, IDs and geometry are stored with the reference rows.

Migrations were applied locally. Existing crop and diagnosis records were preserved. The idempotent bootstrap created one profile farm from existing registration data and did not guess associations for existing crops. Guided correction archives the original manual address in `legacy_location_text`. No public geocoding result was saved as a real farmer's confirmed private position during verification.

Setup/maintenance:

```powershell
python manage.py migrate
python manage.py import_geography --countries ET KE UG --max-level 4
python manage.py validate_geography --countries ET KE UG
python manage.py bootstrap_farms
```

Reference sources: [GeoNames country information](https://download.geonames.org/export/dump/countryInfo.txt), [geoBoundaries Ethiopia metadata](https://www.geoboundaries.org/api/current/gbHumanitarian/ETH/ADM1/), [Kenya metadata](https://www.geoboundaries.org/api/current/gbOpen/KEN/ADM1/), and [Photon](https://github.com/komoot/photon).

## Live geographic and weather requests

Photon timed out during the live run. The fallback Open-Meteo/GeoNames search returned the following candidates, validated within their selected region boundaries. Diagnostic Open-Meteo requests to those coordinates returned HTTP 200. These are public locality checks, not confirmed exact farm observations.

| Requested area | Verified candidate | Latitude, longitude | Temperature / humidity / precipitation |
| --- | --- | --- | --- |
| Amhara, Ethiopia | Bahir Dar, GeoNames 342884 | 11.59364, 37.39077 | 18.7°C / 82% / 0.4 mm |
| Hidase / Adi Haki / Mekelle | Mek'ele, Tigray, GeoNames 331180 | 13.49667, 39.47528 | 18.5°C / 67% / 0 mm |
| TRM Drive / Kasarani, Kenya | Kasarani, GeoNames 8693323 | -1.21743, 36.89759 | 19.5°C / 86% / 0.5 mm |

The provider observation timestamp was 2026-11-12 17:30 GMT+3. Exact Hidase and TRM Drive private farm positions were not established by these searches. The farmer must confirm their point. The three requests generated distinct cache keys; repeating the same point made no additional weather request. Valid equal weather values are allowed.

Local diagnostic request records, with query strings and safe error types, are in ignored `docs/implementation/location_cases_live.json`. They are historical verification evidence and are never displayed as live weather.

## Image prediction investigation

The audit read each available saved upload and independently invoked inference on its actual bytes. Twenty-three existing cases were inspected: ten could be replayed, representing four distinct file hashes; thirteen referenced unreadable/missing media. Repeated exact file hashes occurred in groups of five, two and two. Three replayable completed cases matched their stored labels; seven replayable cases had no completed stored prediction. There were zero disagreements among the replayable completed cases.

One packaging defect prevented loading an existing final model located in its crop directory's `models/` subdirectory. The loader now accepts that same final filename there, while loading labels/metadata from the crop artifact root. It never substitutes another checkpoint. New successful inference records include a SHA-256 hash of the exact image bytes. Model weights, preprocessing and classes were not changed. Model-object caching was found, but no reused prediction-output cache. Existing diagnoses were not overwritten by replay. Missing media prevents a complete historical audit.

## Verification results

The final regression run passed **304 tests in 475.714 seconds**, covering weather, crops, users, diagnosis, advisory workflows, chat, global chat, knowledge and language detection. This was a unique temporary PostgreSQL test database; existing application data was not used as the test database. Expected mocked provider and AI rejection logs appeared during successful tests.

Coverage includes multiple farmers/farms, foreign ownership rejection, inherited and explicit crop positions, country boundary validation, unavailable hierarchy levels, registration/profile correction, dashboard switching/session isolation, parameter/time/coordinate cache separation, provider failure, geocoding fallback and rejection, snapshot refresh after pin correction, and independent uploaded-image association.

Headless Chrome checks passed in English, Swahili and Amharic: Ethiopia cascading selections, unavailable kebele disabled, country switching clearing the previous pin, Kenya county selection, third-country options, and no broken translation text. Amharic output was visually inspected. These previews used real imported reference rows with deterministic mocked hierarchy responses; live provider calls were verified separately. They are not exhaustive browser/device testing.

Django system checks, migration drift check, JavaScript syntax checks, location-picker event tests and whitespace checks passed. The regression log and browser evidence are local ignored artifacts under `docs/implementation/`.

## Files changed for this extension

- Data/migrations: `crops/models.py`, `users/models.py`, `weather/models.py`, `weather/coordinates.py`, `diagnoses/models.py`; crops migrations 0003–0004, users 0004–0005, weather 0005–0006, diagnoses 0006.
- Registration/geography: `weather/geography.py`, `weather/geography_views.py`, `weather/location_forms.py`, `weather/geocoding.py`, weather import/validation commands, `crops/farms.py`, crop bootstrap command, crop/user forms and views, crop URLs, farm form/list and crop/user registration templates.
- Weather/advisory: `weather/services.py`, `weather/views.py`, `weather/urls.py`, weather widget/location templates, `advisory/context.py`, `advisory/services.py`, diagnosis forms/views/templates, `static/js/location-selectors.js`, `static/js/farm-location-picker.js`, scoped styles in `static/css/app.css`.
- Inference: `diagnoses/inference.py`, `diagnoses/processing.py`.
- Localization: Swahili/Amharic PO and compiled MO catalogs for the added interface messages.
- Verification: `weather/test_farm_registration.py`, `diagnoses/tests/test_image_isolation.py`, affected weather/diagnosis regression fixtures, `README.md`, this report.

The workspace already contained changes from earlier work; this list describes this extension, not every dirty Git entry.

## Remaining limitations

Administrative coverage is partial and dated. Public geocoders can time out and cannot establish a precise private farm position from every address. Exact points require explicit farmer confirmation; polygon validation establishes consistency with reference boundaries, not survey-grade accuracy. Leaflet map assets/tiles require network access; manual pin coordinates remain usable. Django's default cache is process-local; production deployments should configure a shared cache backend. Thirteen missing historical uploads still prevent replay. No trained model evaluation or field diagnostic certification was performed.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
