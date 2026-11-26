# Farm registration, geography and map cleanup

Implemented and verified locally on 12 November 2026. No commits, pushes, resets or removal of existing local work.

## Resulting workflow

Account signup collects personal details, credentials and preferred language. It redirects to farm creation; it does not create an empty profile farm or require a growing location as personal information. **My Farms** is in the main navigation. The former location-settings GET route redirects there; old POST submissions retain a compatibility path for guided correction.

Farm creation/editing owns the name, geographic hierarchy, locality search, map and explicit coordinate confirmation. Each geographic level has one keyboard-accessible searchable combobox backed by the submitted select/ID. Remote searches are restricted to the selected parent. Changing a parent clears its descendants and draft coordinates. Missing levels are hidden, with a localized map fallback. Official place names are retained. Source years appear in help metadata, not option labels. Other countries can be imported and their terminology configured with `FARM_ADMIN_HIERARCHIES`; unknown levels are not invented.

Crop creation/editing has exactly four fields: crop name, species, planting date and registered farm. A sole active farm is preselected. There is an add-farm link, which can return to crop creation. Posted extra geographic fields cannot override the selected farm. Existing notes/status remain stored even though they are outside this compact form.

Farm and crop removal requires a POST after a confirmation page and uses archival. Archiving a farm also archives crops still assigned to it; the confirmation tells the farmer to reassign them first if they should remain active. Existing diagnoses, media references, locations and relationships remain. Archived entries are excluded from new registration, dashboard selection and new diagnosis lists. Owners can still access historical records; foreign edit/archive requests return 404.

Dashboard weather follows the selected active farm. Legacy crop-selection tokens for farm-linked crops resolve to that same owned farm. Corrupt foreign farm relationships are rejected rather than falling back to another location. Diagnosis/advisory context follows the case's crop/farm, independently of dashboard selection. The existing coordinate/provider/parameter/time-window cache remains in use. Suggestion caches now include interface language so cached status messages cannot leak a previous language into another interface.

## Root causes

- Account signup, profile editing and crop registration each exposed a geographic editor. The crop also offered an explicit-location mode alongside a farm selector, giving two competing sources of truth in the normal workflow.
- Standalone search fields were bolted onto native dropdowns. They duplicated controls and displayed empty levels. They are replaced with one searchable combobox per available level.
- The reference hierarchy was historical and cross-vintage parent assignment excluded many records. Ethiopia's old catalog had 13 ADM1, 92 ADM2 and 1,081 active ADM3 entries; Kenya had only 162 accepted ADM2 and 366 ADM3 entries. The new OCHA import uses published P-code ancestry, eliminating spatial guesses for those levels.
- Leaflet used the correct OSM tile URL and attribution, but the project inherited Django's `same-origin` referrer policy. This suppresses the browser referrer on external tile requests, conflicting with the [OSM tile policy](https://operations.osmfoundation.org/policies/tiles/). The map also lacked tile-error handling. The application now sends its genuine origin using `strict-origin-when-cross-origin`, honors normal browser caching, and removes failed tile layers instead of repeatedly displaying blocked tiles. This addresses the observed configuration defect; provider/network-specific blocks can still occur.

## Geographic source review and imported coverage

| Source | Review outcome |
| --- | --- |
| [OCHA Ethiopia COD-AB](https://data.humdata.org/dataset/cod-ab-eth) | Version v04; valid from January 2025, last edit November 2025, reviewed December 2025. Published CC BY-IGO. Imported 15 source ADM1 units, 107 zones and 1,148 woredas with stable P-codes and source parent IDs. No ADM4 supplied. Source units include special/contested administrative representations; counts are source counts, not a legal determination. |
| [OCHA Kenya COD-AB](https://data.humdata.org/dataset/cod-ab-ken) | Version v01; valid October 2019, source edit July 2018, reviewed January 2025. Published CC BY-IGO. Imported all 47 counties and 290 ADM2 entries. |
| [geoBoundaries Kenya ADM3](https://www.geoboundaries.org/api/current/gbOpen/KEN/ADM3/) | Source vintage 2020. Of 1,452 ward features, 681 passed conservative geographic parent consistency checks against the imported Kenya hierarchy. The remaining 771 were excluded rather than attached to uncertain parents. |
| [Ethiopian agricultural/government datahub](https://data.moa.gov.et/dataset/ethiopian-administrative-boundary) | The reviewed resource advertises ADM2 and reports that the original author did not specify a license. It does not establish reusable current kebele coverage. Not imported as a kebele source. |
| [Ethiopia ArcGIS service](https://services8.arcgis.com/oTalEaSXAuyNT7xf/arcgis/rest/services/Ethiopia_AdminBoundaries/FeatureServer) | Actual queried counts: 11 regions, 81 zones, 684 woredas, 15,670 kebeles. Service/item dates are May 2020. `licenseInfo` and `termsOfUse` were null; credit is ethiopia.humanitarianresponse.info. Public query access is not an explicit reusable data license. Not imported without resolved licensing and currency. |
| GeoNames / existing generic importer | Existing 252 country/territory entries retained. Uganda's existing partial reference hierarchy remains available. Other country imports are configurable; comprehensive lower-level world coverage is not claimed. |

There is **no trustworthy licensed kebele dataset established by this review**, so production kebele coverage remains unavailable. The UI/form supports a real fourth level when a properly sourced record is present; a synthetic four-level fixture tests this separately. Missing kebeles use the deepest available locality plus a confirmed point. A list of town suggestions is never presented as administrative ancestry or saved automatically as an exact farm location.

Setup:

```powershell
python manage.py migrate
python manage.py import_geography --countries ET KE UG --max-level 4
python manage.py import_ocha_geography --countries ET KE --kenya-wards
python manage.py bootstrap_farms
```

`import_geography` preserves an already imported OCHA hierarchy instead of silently downgrading it. Old geographic IDs remain stored but inactive for new choices, preserving existing registrations. The new importer validates the expected license and updates a country's hierarchy transactionally. For reproducible offline imports it accepts a local directory of previously reviewed HDX metadata and downloaded archives.

## Migrations and preservation

- `crops/0005_crop_archived_at_farm_archived_at`: nullable archival timestamps; no deletions.
- `crops/0006_preserve_legacy_growing_sites`: copies each existing explicit crop site exactly into a named farm and links the crop to it. Original crop location/coordinate fields remain untouched. No geocoding, city substitution, spatial merging or invented confirmation occurs. Unconfirmed legacy sites still need owner correction before new crop assignment/weather.

Both migrations were applied locally. Two explicit crop sites became two farm records, in addition to the existing profile farm: **3 farms, 2 crops and 23 diagnosis cases**. The separate rolled-back application check left those counts unchanged. Historical reference rows remain for correction and audit.

## Map behavior and evidence

The provider URL, attribution and maximum zoom are configurable using `FARM_MAP_TILE_URL`, `FARM_MAP_ATTRIBUTION`, `FARM_MAP_MAX_ZOOM`. An authorized alternative can use a public browser token; private server keys must not be exposed. No proxying, spoofed identity, rotated headers, tile prefetch or cache bypass was added. The default is still the standard OSM browser tile endpoint, with visible attribution and corrected genuine-origin referrers.

The pin can be placed or dragged and must be explicitly confirmed. Changes reset confirmation. Search results only center the map. Device location is requested only after the farmer clicks **Use my position while at the farm**; it remains an unsaved draft requiring confirmation. It is never an automatic weather location. Optional advanced manual coordinates remain available. Tile/CDN failures show a translated status and leave the explicit position/manual fallback usable.

Live Chrome checks against the running local Django application passed in English, Swahili and Amharic: translated status, clean Unicode, one combobox per geography level and no duplicate country-search control. The normal selected Mekelle viewport loaded eight tiles per language page; all captured tile responses were HTTP 200, with no 403s. Amharic rendering was visually inspected. Country filtering returned only Kenya for “Kenya”. Browser screenshots and request metadata are local ignored artifacts in `docs/implementation/farm-cleanup-browser/`.

Live cascading selections also reached Amhara → Awi → Adiss Kidame town and Nairobi → Dagoretti → Riruta, with country changes clearing the draft pin. The ward search returned Riruta under its selected parent. A separate browser check blocked tile requests deliberately: no tile images remained, the Amharic unavailable status appeared, and the geographic controls and explicit-position/manual fallback remained available. Automated map panning was disabled in this control test.

## Automated and application verification

The final broad regression run passed **324 tests in 75.266 seconds**, with a separate temporary PostgreSQL test database. The test runner used Django's fast password hasher only in the test process; application password configuration was unchanged. Coverage includes farm ownership, crop reassignment, archive confirmations and history preservation, archived/foreign selection rejection, legacy-site migration, OCHA licensing/parentage/idempotence/rollback, crop-specific weather, dashboard switching, cache isolation, API failures, localization, inference isolation, advisory workflows, chat and knowledge retrieval. A new diagnosis test ensures stale crop text or posted device coordinates cannot override the farm-linked growing-site label.

A real-catalog application check used Django views and a transaction rolled back afterward:

- Ethiopia → Amhara → Awi → Adiss Kidame town: farm/crop creation and exact stored-coordinate resolution succeeded.
- Kenya → Nairobi → Dagoretti → Riruta: county/subcounty/ward lookup, farm/crop creation and coordinate resolution succeeded.
- Source polygons supplied interior **test points**, not verified private farm positions. No such test point was committed to a farmer registration.
- Coordinate cache keys differed; archive actions succeeded; before/after counts were identical.

Django `check` passed (one pre-existing silenced check), migration drift check reported no changes, JavaScript syntax checks passed, map event tests passed including failed-layer removal, and `git diff --check` passed. Expected mocked provider/AI rejection logs occurred during successful tests. The earlier four regression failures were old-flow assertions and a missing Save translation; they were corrected before the final passing run.

After the final confirmation-status wording adjustment, the focused farm-registration/management suite also passed **37 tests in 6.630 seconds**. These overlap the broad suite and are not additional unique tests.

## Files changed in this cleanup

- Workflow/data: `crops/models.py`, `crops/forms.py`, `crops/views.py`, `crops/urls.py`, migrations 0005/0006; `users/forms.py`, `users/views.py`; `diagnoses/forms.py`, `diagnoses/views.py` and `advisory/context.py` for active registrations and consistent farm labels.
- UI: crop form/list/detail and farm form/list templates, new `crops/templates/crops/archive_confirm.html`, account registration template, `templates/base.html`, `static/css/app.css`.
- Geography/map/weather: new `static/js/search-combobox.js`; `static/js/location-selectors.js`, `static/js/farm-location-picker.js`; `weather/location_forms.py`, `weather/geography_views.py`, new `weather/maps.py`, `weather/services.py`, `weather/views.py`, location fields/picker and widget templates; new `import_ocha_geography` command, existing import/validation commands; `config/settings.py`, `.env.example`.
- Localization: Swahili and Amharic PO/MO catalogs for the affected interface.
- Tests/docs: new `crops/test_management.py`, `weather/test_ocha_import.py`; affected crop, user, geography, map and interface tests; `README.md` and this report. Local QA scripts/logs remain under ignored `docs/implementation/`.

The workspace contains earlier changes; this list concerns this cleanup and does not claim ownership of every dirty Git entry. No unrelated chatbot/advisory logic or trained model was changed during this cleanup.

## Remaining limitations

Kebele licensing/currency remains unresolved, Kenya ward coverage is partial, and detailed data for additional countries needs importing. No historical source is claimed fully current. Map/CDN availability still depends on external services and provider policy. Farmer-confirmed points are not survey-certified positions. Archival provides safe removal; there is no new restore UI. Automated browser checks used desktop Chrome, not an exhaustive mobile/accessibility audit. The application still needs a shared cache backend for cross-process caching in a multi-worker deployment.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
