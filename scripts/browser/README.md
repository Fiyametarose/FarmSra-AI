# Browser QA utilities

Run explicitly from a configured local development installation with Chrome and
the optional `websocket-client` package. These scripts are not imported by Django
or included in automated test discovery.

- `check_settings_ui.py`: farmer/expert Settings browser checks.
- `check_crop_workflow.py`: farm-to-crop workflow browser checks.
- `check_farm_registration_ui.py`: dropdown-only farm form checks.
- `check_experts_followup_ui.py`: English/Swahili/Amharic consultation and follow-up checks across desktop/tablet/mobile; uses its own disposable PostgreSQL test database, temporary media and a separate Chrome profile. Run with `python -B scripts/browser/check_experts_followup_ui.py`. Requires permission to create/drop a test database; it asserts database isolation before seeding fixtures. Evidence goes to `.artifacts/browser/experts-followup/`.
- `check_localization_ui.py`: farmer/expert localization and actual language-switching checks in English, Swahili and Amharic, with desktop/mobile screenshots and validation submissions. Uses an isolated disposable PostgreSQL database, temporary media/profile and explicitly mocked weather fixtures. It does not call Gemini or submit questions. Run with `python -B scripts/browser/check_localization_ui.py`; evidence goes to `.artifacts/browser/localization/`.
- `check_optional_upload_ui.py`: one optional-association diagnosis form, native image/crop validation, requested-crop preselection and standalone administrative locations in all three languages at desktop/tablet/mobile sizes. It saves nine cases in a disposable test database using temporary media, mocked inference/weather and a separate Chrome profile; it never seeds the primary database.

These preserved scenario scripts create temporary QA records and clean up their
own records. Review their prerequisites and local browser/server ports before
running; they are not read-only. Evidence is written under `.artifacts/browser/`.
They were syntax-checked, not rerun as part of repository organization.

Historical browser profiles remain under their original `docs/implementation/`
paths because a profile changed during relocation. Do not move a profile while
its browser may be running. A protected pre-cleanup snapshot exists externally.
