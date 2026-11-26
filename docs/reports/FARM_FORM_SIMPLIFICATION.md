# Dropdown-only farm registration

Implemented and verified locally on 12 November 2026. No commits or pushes.

## Changes

Farm creation/editing now contains the farm name, searchable country selector and dependent administrative selectors only. The Leaflet container/assets, locality/road search, manual coordinates, pin confirmation and map validation are absent from this form. The separate existing coordinate tools are preserved outside this form.

Country is required. Where a country has administrative options, at least one valid region/county or deeper area must be selected. Deeper levels are optional: a region, zone or woreda can be saved when finer data is unavailable. A country without imported lower-level options can be saved at country level. IDs must be active and belong to the selected country's hierarchy. Farm names are validated server-side. Posted extra pin fields cannot create exact coordinates.

The previous submit action was labeled **Save farm coordinates**, followed the large map/coordinate editor, and the inherited form validation required a confirmed pin. The replacement has visible **Save Farm** or **Save Changes**, **Cancel**, and, for an existing farm, **Delete Farm**. Actions use the project's actual `btn-primary`/`btn-secondary` styles. Success messages appear after saving; the redirect goes to My Farms or back to crop registration when requested. Valid selected IDs survive validation errors. Dataset years are inside a collapsed information section.

Crop registration accepts an owned active farm without coordinates. It no longer demands a map pin before assigning crops.

## Coordinates and weather

New dropdown-only registrations leave latitude/longitude empty. Existing verified coordinates remain usable when the administrative selection is unchanged. Changing that selection invalidates their active address signature while retaining their coordinate/provenance fields for preservation. The original recorded address is retained for guided history where needed.

When no usable exact point exists, weather resolution may use a validated interior reference point of the selected administrative polygon. This is labeled `precision=administrative`, `coordinate_source=administrative_area`; it is **not saved as an exact farm coordinate**. The reference point is cached by administrative ID and geometry fingerprint. Dashboard and crop-specific case weather use the same resolver and existing coordinate/provider/parameter/time-window weather cache.

The dashboard and diagnosis weather snapshot explicitly label this as approximate administrative-area weather. Advisory context receives that precision and an explicit accuracy note. Weather still cannot confirm disease. Country-only selections or areas without reliable geometry show unavailable weather instead of substituting a city or inventing exact coordinates. Weather/provider failure handling remains in place.

## Safe deletion

The owner-only delete route first renders a confirmation page. GET does not delete. POST permanently deletes an eligible farm with no crop references. If any crop references the farm, deletion uses safe archival instead: crop/diagnosis history remains intact, and still-assigned active crops are archived with the farm. The confirmation explains that crops should be reassigned first if they should remain active. Foreign farmers receive 404 for GET and POST. The pre-existing archive endpoint remains available.

## Actual verification

- Broad regression: **340 tests passed in 81.257 seconds**, using a separate PostgreSQL test database. Coverage includes farm/crop registration, weather, diagnosis, advisory, chat, knowledge and multilingual behavior. Five old assertions that required pins were updated to the requested dropdown-only policy before this passing run.
- Final focused check after button styling: **24 tests passed in 5.032 seconds**. This overlaps the broad suite; it is not an additional count of unique tests.
- Django system checks passed (one existing silenced check); migration drift check reported no changes; JavaScript syntax and `git diff --check` passed.
- Live Chrome checks passed in **English, Swahili and Amharic**. For each language, the test selected Ethiopia → Amhara → a sourced zone/woreda, submitted an invalid name to verify hierarchy retention, then saved without coordinates. Django ORM reads confirmed the committed PostgreSQL row and empty coordinates. The farm appeared in My Farms, was preselected/available in crop registration, was edited successfully, and was deleted only after its confirmation page and POST. The styled Save button was visible and used the brand-green background. Source years were absent from the main visible form.
- Automated tests separately verified region-only/country-only saving, invalid/cross-country IDs, preservation of existing coordinates, absence of all map fields/scripts, owner isolation and archival of a farm with a crop and diagnosis case.
- Approximate weather/advisory checks used controlled provider responses and verified the actual requested administrative reference coordinates. No live provider availability claim is made by these mocked tests.

Browser verification used only a temporary QA account/farms, removed after the check. Existing user farms, crops and diagnoses were not deleted. Local ignored screenshots/results/logs are under `docs/implementation/simple-farm-browser/`; test logs are `docs/implementation/farm-cleanup-tests.log` and `farm-cleanup-focused-tests.log`.

## Files changed

- New `weather/admin_forms.py` and `weather/templates/weather/admin_location_fields.html`: dropdown-only form behavior and fields.
- `crops/forms.py`, `crops/views.py`, `crops/urls.py`: optional-coordinate farm/crop registration, success messages, owner-only deletion.
- Farm form/list templates and new `crops/templates/crops/farm_delete_confirm.html`: actions and confirmation.
- `static/js/location-selectors.js`, `static/js/search-combobox.js`, `static/css/app.css`: map-free selector mode, required-input handling, optional provenance display, compact actions and errors.
- `weather/services.py`, `weather/views.py`, weather widget/case-summary templates, `advisory/context.py`: explicitly approximate administrative weather.
- Swahili/Amharic PO/MO catalogs: affected labels, errors, success messages and weather accuracy messages.
- New `weather/test_simple_farms.py`; affected `weather/test_farm_registration.py` and `weather/test_location_form_state.py`; this report.

No migration was required. Administrative coverage is still limited by the imported datasets; unavailable detailed levels remain optional. Mobile hardware was not separately tested in this change. Archival continues to be the safe removal path for farms referenced by crops.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
