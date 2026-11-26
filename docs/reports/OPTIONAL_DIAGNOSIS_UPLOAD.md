# One diagnosis upload form with optional registered-crop association

Implemented locally on 13 November 2026. No commits, pushes, resets or discarded changes.

## Actual causes

- `DiagnosisUploadForm` changed `registered_crop.required` to true whenever the farmer had more than one farm, including archived farms in that count. Django therefore emitted HTML `required` even though the template called crop context optional.
- The old form accepted a typed case location and browser coordinates, while JavaScript populated crop/profile defaults and server/weather services also applied farm/profile fallbacks. These competing sources made a quick diagnosis's actual growing location unclear.
- Cases had no case-owned structured administrative selection or explicit marker distinguishing a new quick diagnosis with no location from legacy cases eligible for profile/farm fallback.

## Implemented behavior

There is one existing species-specific upload route and one form, with a required photograph and optional registered-crop association. The main menu defaults to **No registered crop — Quick diagnosis**. A valid owned crop link preselects only that crop. The selector includes active crops of the selected species across the farmer's active owned farms, while retaining eligible legacy crop records without a farm; foreign and archived registrations are excluded.

The selected crop's associated farm wins over legacy crop text and any posted case/device location. Its saved location appears as a read-only summary. Free-text case location and device/GPS controls were removed from this form. A quick case can optionally expand the existing searchable dependent administrative selectors, or submit with no location. Neither path creates farms or crop registrations.

Without usable coordinates, inference still runs and weather is unavailable. Sourced administrative reference points are explicitly approximate; missing geometry and country-only selections do not invent precise farm coordinates. Existing Open-Meteo requests, caching and timeouts are reused.

## Additive schema change and historical evidence

Migration `diagnoses/0008_growing_location_snapshot.py` adds one non-editable JSON field with an empty-dictionary default. It was applied locally after inspecting the migration plan, which contained only that addition. No data migration or backfill reinterprets old locations.

New uploads save an explicit location snapshot: chosen administrative ID/provenance, recorded name and an existing verified farm point or sourced approximate administrative point when available. An explicitly absent location remains absent regardless of profile, dashboard session or later farm registration. Registered-crop cases keep their original location evidence when farms change later. Explicit photo reassessments inherit that original snapshot.

Weather retrieval and advisory context use this same snapshot. Existing cases with an empty snapshot retain their prior resolution behavior; original stored cases, weather snapshots and advisory versions are not rewritten.

Read-only before/after fingerprints confirmed every original column and row unchanged in eight primary tables: cases, follow-ups, weather contexts, weather snapshots, advisory versions, farms, crops and referrals. Existing cases all retained empty new snapshots. Evidence: `.artifacts/tests/optional-upload/primary-before.json` and `primary-after.json`.

## Files changed for this task

- `diagnoses/forms.py`
- `diagnoses/models.py`
- `diagnoses/views.py`
- `diagnoses/locations.py` (new)
- `diagnoses/followups.py` (copy original location evidence on explicit photo reassessment)
- `diagnoses/migrations/0008_growing_location_snapshot.py` (new)
- `diagnoses/templates/diagnoses/upload.html`
- `advisory/context.py` (location context only; no prompts or retrieval changes)
- `weather/services.py`
- `static/js/upload.js`
- `static/css/app.css` (scoped upload-form rules)
- `locale/sw/LC_MESSAGES/django.po` and `django.mo`
- `locale/am/LC_MESSAGES/django.po` and `django.mo`
- `diagnoses/tests/test_optional_upload.py` (new)
- `diagnoses/tests/test_upload_integration.py` (replace superseded GPS/profile/typed-location expectations)
- `crops/test_management.py` (assert the derived saved location rather than a removed input field)
- `scripts/browser/check_optional_upload_ui.py` (new)
- `scripts/browser/README.md`
- This report.

Nine upload/weather messages were added and compiled in each translated catalog. English uses source strings. Stored names, scientific names, messages and predictions remain unchanged.

## Actual verification

- **87 targeted tests passed**, 20.033 seconds.
- **551 full regression tests passed**, 188.581 seconds.
- Django checks passed (one existing silenced check); migration dry run detected no further changes. Git whitespace checks passed for the changed source.
- Chrome passed **nine language/viewport combinations**: English, Swahili and Amharic at desktop 1366px, tablet 820px and mobile 390px. Native validation confirmed that the image is required and crop association is optional, even with multiple farms. It checked owned/species-scoped options, requested-crop preselection, read-only farm summary, dependent administrative selection, responsive control widths and photo previews.
- The three mobile-language runs each saved a no-location quick diagnosis, a registered-crop diagnosis and an approximate administrative-location diagnosis: nine saved QA cases, with no additional farms or crops. Twenty-seven form screenshots were produced, plus a QA image fixture.
- Automated coverage includes wrong species/owner/archival rejection, missing images, validation-value preservation, no profile/session/GPS fallback, no farm registration requirement, unavailable weather, advisory location context, diagnosis history, follow-ups, consented referrals, photo reassessment location inheritance and preservation of historical evidence.

Tests used the established isolated PostgreSQL configuration and temporary media. Browser checks used their own disposable database/profile and explicitly mocked prediction/weather responses; they do not measure classification accuracy or live weather-provider availability. The trained models, preprocessing, RAG retrieval, Gemini prompts and expert authorization were not changed.

Logs: `.artifacts/tests/optional-upload/targeted-verified/`, `full-final/`, `browser.log`; browser results/screenshots: `.artifacts/browser/optional-upload/`.

## Limits

Weather for an administrative selection depends on available verified boundary geometry and is approximate. Missing data is reported as unavailable rather than replaced by another place. Native file-picker text follows the browser/OS language. Mobile checks use viewport emulation. No unresolved failures remain in the requested tested workflow.
