# Interface localization review

Implemented against the current local source on 13 November 2026 (local date). Existing uncommitted work was preserved. No commits or pushes.

## Findings and corrections

- The initial literal-message audit confirmed 23 missing entries, including Awaiting Assignment, Review Completed, Alternative Assessment, Specific expert and assistant controls/errors.
- The completed extractor uses Django template preprocessing for block translations and plurals, Python AST inspection, and translated filter defaults. All **801 extracted active messages** now have translations in both catalogs.
- Localized crop details, upload hints, page titles, workspace fallbacks, crop/species/status/role choices, referral badges, library crop badges, expert action-history statuses and a geographic-pagination validation error. Choice values and database schemas are unchanged.
- Corrected inconsistent Swahili diagnosis/follow-up vocabulary and medical terminology in agricultural review translations. English interface copy now uses crop findings/review history in the affected places.
- Added common form, password, upload and length-validation messages, including Amharic framework messages that previously fell back to English. Preserved formatting placeholders and plural forms.
- Added Gregorian month/day labels and relative-time units. This translates display labels without changing dates, time zones or calendars.
- Fixed question-mark temperature/separator characters in the saved weather summary. Weather measurements and retrieval behavior are unchanged.
- Marked provider condition names with `gettext_noop`: cached/stored conditions stay language-neutral and are localized at display time.
- Escaped translated inline JavaScript labels with `escapejs`. No chatbot detection, prompts, question processing or response-generation logic changed.
- Browser verification found language switching after failed messages/reviews returned to POST-only endpoints. Case renderers now provide an authorized GET case URL for the switcher's return link. Consultation permissions and submission behavior remain unchanged.
- Known diagnostic error messages are translated only when displayed. Stored failure text, model outputs, inference code and weights are unchanged.

## Catalog counts

Counts are gettext message entries, with each plural entry counted once.

| Catalog | Added entries | Corrected existing entries | Total added/corrected |
|---|---:|---:|---:|
| Swahili | 179 | 19 | **198** |
| Amharic | 179 | 12 | **191** |

Each catalog now contains 1,149 active entries, including retained legacy and shared framework messages. The extractor's 801 messages are the active source literals; dynamically supplied framework/diagnostic messages have additional explicit catalog coverage and regression tests. Both `.po` files use UTF-8 and explicit plural metadata; both `.mo` files were rebuilt and checked for parity.

## Files changed for this task

Application Python (localization markers or switcher presentation context only):

- `advisory/models.py`
- `crops/models.py`
- `diagnoses/models.py`
- `diagnoses/views.py`
- `expert_reviews/views.py`
- `users/models.py`
- `weather/geography_views.py`
- `weather/services.py`

Templates:

- `advisory/templates/advisory/_floating_chat.html`
- `advisory/templates/advisory/library.html`
- `crops/templates/crops/crop_detail.html`
- `diagnoses/templates/diagnoses/analyzing.html`
- `diagnoses/templates/diagnoses/case_detail.html`
- `diagnoses/templates/diagnoses/guidance.html`
- `diagnoses/templates/diagnoses/history.html`
- `diagnoses/templates/diagnoses/upload.html`
- `expert_reviews/templates/expert_reviews/case_detail.html`
- `expert_reviews/templates/expert_reviews/dashboard.html`
- `expert_reviews/templates/expert_reviews/history.html`
- `templates/base.html`
- `users/templates/users/workspace_unavailable.html`
- `weather/templates/weather/case_summary.html`

Catalogs:

- `locale/sw/LC_MESSAGES/django.po` and `django.mo`
- `locale/am/LC_MESSAGES/django.po` and `django.mo`

Verification and documentation:

- `users/tests/test_localization.py` (new)
- `diagnoses/tests/test_interface_quality.py` (updated expected reviewed wording)
- `scripts/maintenance/audit_interface_messages.py` (new)
- `scripts/browser/check_localization_ui.py` (new)
- `scripts/browser/README.md`
- This report.

The repository contains extensive earlier changes; this list covers this task only.

## Browser verification

Chrome passed **84 page/language/layout checks**: 28 each in English, Swahili and Amharic. Farmer coverage includes dashboard, settings, farms, crops, registration, diagnosis/follow-up, guidance, history, experts and notifications. Expert coverage includes dashboard, assignments, history, settings and case review. Desktop and mobile viewport emulation were used, with 84 page screenshots plus six assistant-panel screenshots (and one QA image fixture).

Checks exercised actual language-switch forms, switching after consultation validation errors, localized message/review errors, farm selectors, weather labels, referral states, action statuses, Unicode text and the existing Amharic Noto Sans Ethiopic styling. Screenshots were visually inspected. Weather was explicitly mocked inside the disposable test process; these are interface checks, not live provider observations. No questions were sent to Gemini.

## Preserved behavior and limitations

- All automated/browser fixtures use isolated PostgreSQL test databases and temporary media. The primary database, existing conversations, expert messages, advisory versions, geographic names, personal names, scientific names and model artifacts were not rewritten.
- Browser-native file picker and date/time controls follow the browser/OS locale. Application labels and errors follow the selected application language.
- Stored user/expert/advisory text and technical prediction labels remain verbatim unless an existing explicit translation feature handles them. Brand names, scientific names, geographic names and standard abbreviations such as AI remain intact.
- Browser mobile checks are emulation, not physical-device testing. Language review was performed in source and rendered pages; it is not independent certification by native-language agricultural reviewers.
- GNU gettext command-line tools were unavailable. Extraction used the included Django-aware Python audit tool and catalogs were compiled with the existing `compile_po.py`/polib workflow.

Evidence is in `.artifacts/localization/` and `.artifacts/browser/localization/`.

## Final automated results

- **39 targeted tests passed**, 16.227 seconds: localization, consultation validation and existing interface-quality checks.
- **536 full regression tests passed**, 176.721 seconds, zero failures.
- Django system checks: no issues (one existing silenced check).
- Migration dry run: no changes detected; no migrations were created or applied.
- Catalog compilation, compiled/source parity, plural formatting, placeholder preservation, Unicode checks, template compilation and extraction coverage passed.
- Read-only Git whitespace checks passed for the changed application source/templates.
- Earlier verification found two legacy expectations for superseded Swahili/Amharic wording; these were updated to the reviewed labels. The final results above include those corrections and the diagnostic-error display test.

Final logs: `.artifacts/localization/targeted-verified/`, `.artifacts/localization/full-final-verified/`, and `.artifacts/localization/browser-verified.log`. Browser results/screenshots: `.artifacts/browser/localization/`. Full tests used the established separate test database and temporary media, with faster password hashing confined to the test process.
