# Hidase / Adi Haki / Mekelle location resolution

Implemented and verified locally on 11 November 2026 (Denver). No commits or pushes.

## Exact root causes

The existing crop is named `my farm`. Its recorded address is:

`hidase, mekelle, adi haki, mekelle, tigray, Ethiopia`

The corresponding farm profile has locality `hidase`, town/subcounty `mekelle`, ward `adi haki`, region `tigray`, and country `ET`. The duplicate town comes from combining these registered administrative fields; it does not make the location fictitious.

1. The old crop parser assumed the first component was the town and the next component was the first-level region. It sent `name=hidase`, filtered to Ethiopia, and incorrectly treated `mekelle` as the region. For the supplied address `Hidase, Adi Haki, Mekelle, Tigray, Ethiopia`, it would instead incorrectly treat `Adi Haki` as the region. The actual region is Tigray.
2. The farm fallback searched `name=mekelle`, but this spelling did not match the city in the live Open-Meteo geocoder. The indexed spelling `Mek'ele` did match. Open-Meteo's service searches indexed location names/postcodes; it cannot be assumed to resolve a complete local farm address.
3. Exceptions and empty geocoding results previously collapsed into the same empty list and generic location message. There were no saved registration coordinates to bypass the repeated address lookup.

`my farm` was the stored crop name, not the original geographic query. The new normalizer also strips such labels if they occur inside an address, and removes duplicate geographic components. Stored names and addresses are preserved verbatim.

## Actual live request results

These are real external responses, not test fixtures. An initial sandbox network denial was retried outside the sandbox before drawing conclusions about provider availability.

| Provider / query | HTTP result | Geographic result |
| --- | --- | --- |
| Open-Meteo `name=hidase&count=10&format=json` (original URL) | 200 | No results |
| Open-Meteo `name=Adi Haki&countryCode=ET` | 200 | No results |
| Open-Meteo `name=Adi Haqi&countryCode=ET` | 200 | No results |
| Open-Meteo `name=Mekelle&countryCode=ET` | 200 | No results |
| Open-Meteo `name=Mek'ele&countryCode=ET` | 200 | `Mek'ele`, ID 331180, Tigray, Ethiopia, **13.49667, 39.47528** |
| Photon full normalized Hidase address | 200 | Nearby university/hotel/stadium/school/other landmarks; none accepted as the farm |
| Photon `Adi Haki, Mekelle, Ethiopia` | 200 | University campus, not the farm |
| Photon `Adi Haqi, Mekelle, Ethiopia` | 200 | Campus and other offices/bank/landmarks; none establishes the farm |
| Open-Meteo forecast at `latitude=13.49667&longitude=39.47528` | 200 | Valid current conditions and forecast |

The weather request asked for temperature, relative humidity, precipitation, wind, weather code, and a separate daily forecast, with explicit metric units and a five-second timeout. At the time of verification it returned 17.5 °C, humidity 79%, precipitation 0.0 mm, wind 1.3 km/h, and “Mainly clear.” Provider observation time: **12 November 2026, 08:45 GMT+3** (11 November, 22:45 Denver). This is a dated verification result, not a hardcoded current-weather value.

The existing crop now has those coordinates saved with `coordinate_source=geocoded` and **`coordinate_precision=town`**. They are geographically checked city coordinates, not a claim about the exact Hidase farm. A second lookup using a freshly loaded database record made **zero additional geocoding requests**.

The live verification retained the crop name/address and all 23 existing diagnoses and the one existing case weather context. It did not replace diagnosis snapshots or generate new case history.

Safe diagnostic artifacts, local in the ignored implementation directory:

- `docs/implementation/hidase-live-probe.json`: exact original/variant URLs, HTTP statuses, selected geographic response fields, sanitized error types.
- `docs/implementation/hidase-integration.log`: normalized geographic queries, response counts, and accepted-candidate counts.
- `docs/implementation/hidase-integration-result.json`: fixed application requests, saved precision/provenance, weather response and preservation/reuse checks.

Logs omit farmer identifiers, emails, HTTP headers, credentials, raw error bodies, and arbitrary exception messages. Query values are bounded and JSON-escaped against log injection.

## Behavior and data preservation

- The resolver handles address hierarchy, duplicate components, and Mekelle / Mek'ele / Mekele / Meqele and Adi Haki / Adi Haqi variants. It does not use the crop name as the geographic query.
- Open-Meteo anchors a unique town within the requested country and region. Photon / OpenStreetMap can supply a neighborhood candidate, but it must agree with the country and town and be within 15 km of the verified anchor. Unrelated countries, distant results, inconsistent cities, ambiguous matches, and landmarks are rejected. Neighborhood and town points remain explicitly approximate.
- At most three serial address queries are attempted per address lookup; successes/failures are cached. An unavailable provider stops spelling retries. `WEATHER_ADDRESS_GEOCODER_URL` can select a compatible hosted or self-hosted Photon endpoint.
- Crop and registered-farm profiles now store latitude, longitude, provenance, precision, verification time, and the address associated with those coordinates. Constraints reject partial or out-of-range coordinate pairs. Address edits invalidate coordinate reuse; automatic resolution cannot overwrite a farmer-confirmed pin for the same address.
- Dashboard weather and new case/advisory weather captures use the same resolver and saved coordinates. Weather goes directly to Open-Meteo by coordinates, without searching the address again. Advisory context includes the recorded coordinates and precision. Existing historical observations retain their original place/time rather than being silently rewritten.
- The dashboard displays the recorded crop name/address even when geocoding or weather is unavailable. Missing registration, geocoding failure, geocoding-provider outage, and weather-provider outage have separate statuses.
- Additive migrations for users, crops, and weather metadata were generated and applied locally. No existing names, addresses, diagnoses, or historical weather values were overwritten.

## Confirming the actual farm

Use **Dashboard → Select farm coordinates on map** for the selected crop, or use the matching link on its crop detail page / farm-location settings page.

The map starts around the stored town point but does **not** automatically select it as the farm. Move/zoom, click the actual farm, and confirm the pin before saving. Dragging/changing the point clears confirmation. Manual coordinates remain available if map assets cannot load. The map never requests current device GPS. Saves are owner-restricted and CSRF-protected.

**Remaining geographic limitation:** no live provider result established the exact Hidase farm. The saved current point is explicitly town-level. Only the farmer can confirm the actual farm pin; no campus/hotel point was substituted. Historical advisories keep their dated observations; explicit new weather captures use the newly confirmed pin.

## Verification results

- Django checks: passed, no issues (one existing silenced check).
- Migration checks: passed, no pending model changes.
- Broader PostgreSQL regression run: **124 tests passed**, including weather/location, crop registration, farmer settings, crop/diagnosis integration, advisory context/generation and worker workflow.
- Final weather/dashboard PostgreSQL run after all location fixes: **72 tests passed**, 32.301 seconds. This overlaps the broader run; counts are not distinct totals.
- English, Swahili and Amharic map interface and form-label tests passed. All new translations were written through UTF-8 files and compiled.
- `node weather/test_location_picker.js`: passed approximate-center, click, drag, confirmation-reset, blank-input, saved-pin and unavailable-map checks using the real picker JavaScript.
- Headless Chrome loaded the actual Leaflet map in a fixture-only Amharic preview. It reported zero markers initially, a selected coordinate after a simulated click, and confirmation cleared. No real farm coordinates were submitted by this browser check. A subsequent check corrected form labels to resolve lazily in the selected language, covered by the final language tests.
- Scoped `git diff --check`: passed.

Tests also cover persistent-coordinate reuse, dashboard/advisory coordinate equality, no GPS override, named address variants, rejected landmarks and unrelated candidates, missing registration, geocoding/weather outages, unchanged recorded address/name, address-change invalidation, permissions, CSRF, and required pin confirmation.

## Files changed for this task

- `weather/coordinates.py` (new shared coordinate/provenance model and persistence helpers)
- `weather/geocoding.py` (new normalized and checked geographic resolution)
- `weather/services.py`, `weather/views.py`, `weather/urls.py`, `weather/models.py`
- `weather/templates/weather/widget.html`, `weather/templates/weather/case_summary.html`
- `weather/templates/weather/location_picker.html` (new)
- `weather/migrations/0004_weathercontext_coordinate_source_and_more.py` (new)
- `weather/test_location_resolution.py`, `weather/test_location_picker.js` (new)
- `crops/models.py`, `crops/templates/crops/crop_detail.html`
- `crops/migrations/0002_crop_coordinate_address_crop_coordinate_precision_and_more.py` (new)
- `users/models.py`, `users/templates/users/settings_location.html`
- `users/migrations/0003_user_coordinate_address_user_coordinate_precision_and_more.py` (new)
- `advisory/context.py` (weather coordinates/provenance only)
- `diagnoses/templates/diagnoses/case_detail.html` (weather precision notice)
- `static/js/farm-location-picker.js` (new), `static/css/app.css` (picker styles)
- `config/settings.py` (configurable address geocoder endpoint)
- English-source weather messages and Swahili/Amharic `.po` / `.mo` catalogs
- `docs/HIDASE_LOCATION_RESOLUTION.md` (this report)

Unrelated pre-existing local edits were retained. Local probe, translation, and browser-preview scripts/artifacts are in ignored `docs/implementation/`.

Provider references: [Open-Meteo geocoding documentation](https://open-meteo.com/en/docs/geocoding-api), [Photon project/API documentation](https://github.com/komoot/photon).

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
