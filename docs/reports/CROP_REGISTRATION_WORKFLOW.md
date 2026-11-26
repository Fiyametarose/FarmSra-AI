# Farm-to-crop registration and display

Verified locally on 12 November 2026. Settings UI was not changed. No commits, pushes or existing records discarded.

## Actual findings

The existing PostgreSQL data contains **five farms, two crops and 23 diagnoses** for the same farmer. Both crop records are active, have an owned farm relationship and are available to the My Crops queryset. There are **zero archived crops, unassigned crops, cross-owner farm links, active crops on archived farms or cross-owner diagnosis/crop links** in this inspected data.

The farm named `tomato1` and the second farm named `maize2026` have **no linked Crop row**. A third empty farm is the legacy profile farm. Those farm entries cannot appear as crops because registering a Farm does not create a Crop. The previous My Farms interface provided only edit/delete actions and did not guide the farmer into crop registration for that farm. Crop registration also redirected to crop detail without the requested success notification/My Crops confirmation.

There was no one-crop-per-farm constraint. `Crop.farm` is already a non-unique foreign key, and no pagination or species filter was truncating the original list. The original list excluded archived records, but none of the existing two crops was archived. This inspection does not reconstruct historical failed POST attempts; it establishes that the apparently missing named entries exist as farms, not as persisted crops. No crops/species were inferred from farm names, and no duplicate farms were merged.

## Resulting workflow

- My Farms displays every owned farm, including clearly marked archived registrations, its recorded location and its owned crop count. View Crops opens that farm's registrations, including preserved history; Add Crop preselects that active farm. Edit Farm and safe Delete Farm remain available.
- Crop registration saves an independent crop name, species, planting date and existing farm ID with the current farmer as owner. It displays a translated success notice, redirects to unfiltered My Crops, and immediately displays the new crop. An Add Farm round trip returns with the newly created farm selected.
- Multiple crops can share one farm; registration does not copy farm addresses into new crop records or create duplicate farms. Farm selector labels include the location to distinguish similarly named farms.
- My Crops renders all matching owned active registrations without pagination/truncation. It supports farm, species and registration-status filters, and displays crop name/species/date/farm. View, Edit, Diagnose and safe Delete actions are available as appropriate. Archived records have a visible history link and an explicit restore action rather than disappearing without explanation. Empty states distinguish no matches from no registrations.
- Validation errors remain attached to fields and preserve submitted values. The date input uses ISO values consistently when editing in different languages.
- Diagnose links preselect the actual registered crop. The upload endpoint rejects foreign, wrong-species, archived and inconsistent farm-linked selections. New diagnosis cases retain the crop FK and its farm relation.
- Crop Delete requires confirmation and archives the record, retaining diagnosis/history references. Restore also requires confirmation and an active owned farm assignment; owners can edit/reassign first if correction is necessary.
- Owned crops with inconsistent farm ownership remain visible for correction, but another farmer's farm name/location is not exposed. No existing inconsistency of that type was found in this database.

## Safe correction for the existing empty farms

Open **My Farms → Add Crop** on the intended farm, then enter the crop's name, actual species and planting date. Repeat for each crop growing there. Do not register a new farm for each crop. Rename similarly named farms through Edit Farm if clearer names are needed. No automatic conversion is safe because a farm name alone does not establish crop species, date or the intended number of crops.

The read-only audit can be repeated with:

```powershell
python manage.py audit_crop_registrations --farmer-id 2
```

It reports counts, empty farms, archived crops and inconsistent/unassigned links without modifying data. Owners can correct assignments through crop editing; archived registrations can be explicitly restored after selecting an active owned farm. No automatic data repair/migration was needed for the inspected records.

## Verification

- **352 regression tests passed in 79.428 seconds**, covering weather, crops, users, diagnoses, advisory workflows, chat, knowledge and language behavior in a separate PostgreSQL test database. Three older assertions were updated for the requested list redirect, retained archived-farm visibility and preselected Add Farm return route.
- **12 focused workflow tests passed in 3.625 seconds** after the final farm-selector label improvement. These overlap the broad suite.
- Coverage includes three species on one farm, two growing sites, immediate successful registration display, edits/reassignment, confirmation-only archival/restoration, farm/species filters, invalid-value retention, diagnoses linked to the actual crop/farm, foreign ownership rejection and privacy for deliberately inconsistent fixture relationships.
- Live desktop Chrome passed in **English, Swahili and Amharic**. Each language run registered tomato, maize and potato on one QA farm and another crop on a second farm. Twelve QA crop rows persisted in PostgreSQL across the run. The browser verified immediate My Crops display/success notices, farm-prefilled registration, retained invalid date submissions, combined filters, edit/reassignment, correct diagnosis selection, safe deletion and restoration. Only two QA farm records were used; crop addresses remained empty. QA records were cleaned up afterward.
- A final read-only application check confirmed that both existing active crops render on My Crops. Temporary authentication sessions were removed; no original account fields were changed by this check.
- The post-QA audit remained **5 farms / 2 crops / 23 diagnoses**, with the same empty farms and no new inconsistent links. No original farm, crop or diagnosis was deleted or overwritten.
- Django system checks passed (one pre-existing silenced check), migration drift check reported no changes, and `git diff --check` passed.

Local ignored evidence: `docs/implementation/crop-workflow-browser/results.json`, language screenshots and server log; `existing-crop-display.json`; broad/focused Django test logs under `docs/implementation/`.

## Files changed for this task

- `crops/views.py`, `crops/forms.py`, `crops/urls.py`.
- Crop list/form/detail and farm list templates; archive confirmation styling; new crop restore confirmation template.
- `diagnoses/views.py`, `diagnoses/forms.py` for crop preselection and ownership/archival validation.
- `static/css/app.css` for the management cards, filters and action layout.
- Swahili/Amharic PO and compiled MO catalogs for the affected workflow.
- New `crops/management/commands/audit_crop_registrations.py`, `crops/test_registration_flow.py`; affected crop/management/farm-return tests; this report.

No model/schema migration was necessary. The normal crop Delete action is archival, with history intentionally retained. Historical unsaved crop submissions cannot be recovered from the database alone. Mobile hardware was not separately exercised in this task; the new layout is responsive and the live checks used desktop Chrome.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
