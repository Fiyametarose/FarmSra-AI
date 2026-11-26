# Location dropdown selection fix

Verified locally on 12 November 2026. No commits or pushes.

The searchable combobox previously copied the native empty option's text into the input value and rendered that empty option in the result list. A placeholder could therefore appear as an actual value and as a selectable duplicate. Remote searches rebuilt the native select without retaining its committed option, which could desynchronize visible text, native selection and the submitted `area_id`. Saved hierarchy restoration also ran during later searches, and reopening a no-match search could leave only the retained selection available.

The component now uses the input's real `placeholder` attribute only when the native selection is empty. A valid selection immediately supplies its official name and clears the placeholder. Empty native options are excluded from listbox results. Native change events synchronize the input and close the popup. Focus/click can reopen the control, Tab/Escape restore the committed value, and refreshed results retain keyboard highlighting when that option is still present.

Hierarchy searches preserve the selected native option even when it is outside the filtered results. Only actual parent changes clear descendant selections and reset their localized placeholders. Pending child searches are cancelled/invalidated on parent changes, and per-control request counters reject out-of-order responses. Search completion after blur cannot reopen the list. Saved hierarchy restoration is limited to the initial edit/validation load.

## Files

- `static/js/search-combobox.js`: placeholder/value distinction, listbox filtering, input/native synchronization and mouse/keyboard/touch behavior.
- `static/js/location-selectors.js`: retained native options, dependent resets, request ordering and initial hierarchy restoration.
- `weather/templates/weather/location_fields.html`: specific localized prompts for region, zone, woreda, kebele, county, subcounty, ward and locality.
- Swahili/Amharic PO and compiled MO catalogs: translations of those prompts.
- `static/css/app.css`: touch panning for the results list; no placeholder-hiding overlay workaround.
- `weather/test_location_form_state.py`: saved hierarchy, changed selection after validation failure, and cleared hierarchy restoration tests.

No data migration, model, weather-provider, diagnosis or advisory logic change was required.

## Verification

**129 relevant Django tests passed in 20.085 seconds**, covering weather, crops and interface quality. Django system checks passed (one existing silenced check), JavaScript syntax checks passed, and `git diff --check` passed.

Real Chrome against a local Django server passed in **English, Swahili and Amharic**:

- Edit forms restored selected country and hierarchy IDs with matching names and empty placeholder attributes.
- Placeholder options were absent from the opened listbox.
- A no-match search followed by Tab retained the selected name, native ID and submitted geographic ID.
- Reopening restored the available options.
- Mouse selection changed the parent immediately and cleared only descendant geographic selections.
- Actual invalid form submission restored the selected hierarchy without saving the invalid form.
- Arrow keys/Enter selected real options; Tab closed the popup.
- Full Ethiopian region/zone/woreda and Kenyan county/subcounty/ward selections remained synchronized with submitted `area_id`.
- An isolated kebele component fixture verified the same behavior and keyboard highlighting during refresh. This did not add invented kebeles to the production catalog.

Chrome mobile emulation at 390 × 844 with real touch events passed: tapping a result displayed its selected name, synchronized the native value, and closed the popup. This is mobile emulation, not a physical-device test. A viewport-settling wait corrected an automation timing failure; no mobile-only application workaround was needed.

The browser checks used a fresh temporary QA account/farm and removed only those new QA records afterward. Invalid submissions did not change the saved farm. Map tile requests were blocked to keep the check focused on form behavior. Local ignored evidence is under `docs/implementation/placeholder-browser/` (`results.json`, screenshot and server log); the relevant Django test log is `docs/implementation/farm-cleanup-focused-tests.log`.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
