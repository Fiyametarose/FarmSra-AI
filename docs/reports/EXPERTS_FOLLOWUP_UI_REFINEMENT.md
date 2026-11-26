# Agricultural Experts and Crop Follow-up UI verification

Implemented locally on 13 November 2026. No commits or pushes.

## Changes

- Replaced the oversized consultation explanation cards with an accessible native disclosure. Added directory/referral shortcuts, responsive expert cards showing stored profile information and actual verification/availability, clear referral statuses, and links to existing authorized routes. Profile details expand in place because no public expert-detail route exists.
- Renamed the section Crop Follow-up, styled the existing form, added a local-only optional photo preview and submission feedback, and labelled chronological history. Existing condition, observation date, symptoms and actions fields are reused.
- Preserved consent, ownership and referral authorization rules. No model, migration, view, inference, weather, location, RAG, chatbot or advisory logic changes were needed for this refinement. Existing manual reassessment behavior remains unchanged.
- Added English source messages and Swahili/Amharic translations; retained the existing Noto Sans Ethiopic font styling.

## Files changed for this refinement

- `diagnoses/templates/diagnoses/experts.html`
- `diagnoses/templates/diagnoses/case_detail.html`
- `diagnoses/templates/diagnoses/_follow_up_form.html`
- `static/css/app.css`
- `static/js/crop-follow-up.js` (new)
- `locale/am/LC_MESSAGES/django.po` and `django.mo`
- `locale/sw/LC_MESSAGES/django.po` and `django.mo`
- `diagnoses/tests/test_consultation_ui.py` (new)
- `scripts/browser/check_experts_followup_ui.py` (new)
- `scripts/browser/README.md`
- This report.

The repository contained extensive earlier changes; this list covers this refinement only.

## Actual verification

- Django system check: no issues (one existing silenced check).
- Migration dry run: no changes detected.
- Full automated regression suite: **478 passed, 0 failures**, 134.776 seconds.
- Focused consultation/follow-up/interface/expert suite: **66 passed**, 15.262 seconds.
- Final focused rerun after button styling correction: **14 passed**, 4.987 seconds.
- Real Chrome browser test: **passed**, nine combinations: English, Swahili and Amharic at desktop 1366px, tablet 820px and mobile 390px. Eighteen screenshots saved. Verified directory facts, privacy isolation, keyboard disclosure and Tab behavior, controls within viewport, local photo preview, and unchanged original prediction. In each language the mobile run submitted a photo, condition, date, symptoms and actions, then refreshed and verified database persistence. No advisory-generation jobs were created.
- Browser tests used an isolated disposable PostgreSQL database and temporary media/browser profile, never the primary database. Initial restricted Chrome startup failed; an authorized run succeeded after correcting simulated keyboard events. Final run exited successfully.
- Read-only before/after row fingerprints match for users, expert profiles, referrals, diagnoses, follow-ups and recommendation actions: existing records unchanged.

Evidence is under `.artifacts/browser/experts-followup/`, including `browser-results.json`, screenshots, test logs and `data-preservation.json`.

## Limitations

The two referenced source screenshots were not available in the conversation or local attachment folders. Visual review therefore used the actual rendered pages and generated screenshots. Mobile verification used Chrome viewport emulation, not a physical handset. Native file-picker text follows the browser/OS language; application labels and preview messages follow the selected application language. Test passwords used a faster hasher only inside the test process.
