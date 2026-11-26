# Compact crop follow-ups

Implemented locally on 2026-11-13.

The diagnosis page now presents one compact form before its observation history:
required crop condition (Improving / No change / Getting worse), editable
prepopulated observation time, symptom changes, optional attempted actions or
treatments, optional JPEG/PNG/WebP photograph, and one Save Follow-up button.
Fields use the existing form-control/button styles with a scoped responsive grid.

The large farmer Recommended Action Tracking section, repeated update controls,
and action-history display were removed. Guidance content remains. The guidance
page did not contain that section; regression tests verify that neither farmer
page displays it. Action records, models, migrations, authorization and update
routes remain; the legacy update route now returns to the follow-up anchor.
Unused per-action form/history preparation was removed from the farmer view.
Existing action-record initialization remains for compatibility with experts and
case/chat context.

Follow-ups stay separate from the original diagnosis. Existing chronological
ordering is retained. Historic notes remain readable even though the new form
has no redundant separate Notes box. New condition values are stored separately;
legacy rows default to blank rather than an invented condition. Only diagnosis
migration 0007_casefollowup_condition was applied.

The existing explicit reassessment workflow is unchanged and appears in a
collapsed history disclosure. Saving a follow-up does not classify the image,
replace the original prediction, or queue a reassessment. The farmer-reported
condition is included in the existing authorized follow-up context for chat and
explicit advisory reassessment; no RAG knowledge or inference logic changed.

Authorized experts can see condition, symptoms, historical notes, attempted
actions and follow-up photographs. The new protected photo route requires the
assigned expert and active/reviewed consent, matches the existing case-family
policy, rejects unrelated follow-ups, and sets private/no-store caching. Existing
expert assignment, review, messaging and revocation logic is unchanged.

English, Swahili and Amharic labels, choices and validation feedback are included.
Other translation messages were preserved; only follow-up entries were appended
and catalogs recompiled.

## Verification

- Full Django discovery: 473 tests passed in 129.457 seconds.
- Existing follow-up/expert regression subset: 54 passed.
- Nine additional interface tests cover optional photographs, text/actions and
  legacy notes, editable observation times, conditions, validation/value retention,
  correct case linkage, chronological history, absent tracking UI, retained action
  records/routes, protected expert photos, revocation and all three HTTP locales.
- Existing photo and symptom-only reassessment tests still pass, including original
  prediction preservation, owner permissions and idempotency.
- Django checks: no issues, one existing silenced check.
- Migration dry-run: no pending model changes.
- Pre/post content fingerprints: all 23 existing diagnoses and 14 action records
  unchanged. The local database had zero existing follow-ups; legacy-shaped
  observations are covered by automated tests.
- Tests use a separate PostgreSQL database and temporary upload storage.

Evidence: `.artifacts/followups/full-regression/`, `final-interface-tests/` and
`data-preservation.json`. Early failed test-fixture/debug runs are retained in
other logs. No new manual browser verification is claimed; interface checks use
Django HTTP rendering, and responsive behavior is implemented in scoped CSS.

## Files modified

- diagnoses/models.py
- diagnoses/forms.py
- diagnoses/views.py
- diagnoses/migrations/0007_casefollowup_condition.py
- diagnoses/templates/diagnoses/case_detail.html
- diagnoses/templates/diagnoses/_follow_up_form.html
- diagnoses/templates/diagnoses/_follow_up_observation.html
- diagnoses/tests/test_followups.py
- diagnoses/tests/test_followup_interface.py
- expert_reviews/views.py (new protected follow-up image endpoint)
- expert_reviews/urls.py
- expert_reviews/templates/expert_reviews/case_detail.html
- advisory/context.py (reported condition in authorized follow-up context)
- advisory/views.py (legacy action redirect anchor only)
- static/css/app.css (scoped follow-up styles)
- locale/am/LC_MESSAGES/django.po and django.mo
- locale/sw/LC_MESSAGES/django.po and django.mo
- This report.

Trained models, RAG sources, weather integration and existing expert-review
business logic were not changed. No commits, pushes, resets or data deletion.
