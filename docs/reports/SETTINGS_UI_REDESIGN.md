# Farmer and agricultural expert Settings redesign

Implemented and verified locally on 12 November 2026. No commits, pushes, resets or discarded local work.

## Problems corrected

The farmer pages repeated navigation and inline layout code and used generic `button` classes with no matching primary-button styling. Labels were not consistently connected to inputs. Account saving had no success feedback. Preferences mixed the supported language setting with unsupported display controls. The location-settings navigation duplicated the My Farms workflow.

The expert page showed decorative tabs and unsupported phone/security fields, referenced a nonexistent `full_name` property, and did not render all the professional fields already accepted by its backend form. A partial account-only POST could consequently clear omitted profile values. Verification and availability labels also lacked Swahili/Amharic catalog entries.

The main sidebar Sign Out control used an unstyled button class. The farmer My Farms navigation lacked an icon. On mobile, the closed off-screen sidebar remained keyboard-focusable.

## Shared design and behavior

- A reusable Settings shell provides the heading, populated identity card, three working navigation sections and active states. Farmer pages link to My Farms rather than another location editor. Expert Settings contains no farmer navigation or farm/crop controls.
- Account fields use associated labels, consistent heights/padding/borders, readable validation errors and visible focus rings. Existing dark-green/white tokens, cards and `btn-primary`/`btn-secondary` components remain the design system.
- Account changes persist and show translated success feedback. Duplicate emails and overlong name parts produce field errors while retaining input. Name validation respects the existing database column sizes rather than allowing a save-time database failure. Account saves update only name/email fields, preserving unrelated user data and privileges.
- Expert Settings exposes only the existing supported professional description, specialization, service areas, spoken languages and availability fields. Role/verification remain read-only and administrator-managed. Account and profile updates remain atomic. Partial legacy account submissions retain omitted profile values; the complete UI intentionally saves unchecked language boxes as false. Profile saves update only the existing editable fields, leaving verification unchanged.
- Preferences uses the stored preferred language and validates English/Swahili/Amharic. Saving updates the user and language cookie, with success feedback in the selected language. Separate expert preference/notification routes use the existing expert-role guard; farmer routes retain their original farmer-role guard.
- Notification Settings truthfully describes the existing inbox and links to its working read/mark-read controls. There is no per-user delivery-preference model, so no email switches or non-persisting notification controls were added.
- Submit buttons display a translated saving state during real submissions. Returning through browser history reenables controls and clears the busy state.
- Main sidebar icons, Sign Out and active states are consistent across roles. Sign Out remains a CSRF-protected POST. The mobile menu makes closed navigation inert, manages focus, supports Escape and contains Tab navigation while open. Reduced-motion preference is respected.

The layout uses a two-column settings navigation/content arrangement on larger screens and compact navigation tabs above the form on small screens. Inputs and actions fit the available width; Amharic continues to use Noto Sans Ethiopic. Saved personal names, email addresses and professional descriptions are rendered as stored, not translated.

## Routes and preservation

Existing farmer account/preferences/notification URLs and `expert-settings` remain unchanged. New role-protected expert pages are `/expert/settings/preferences/` and `/expert/settings/notifications/`. The old farmer location GET continues to redirect to My Farms; its existing legacy POST compatibility is retained without a new Settings navigation entry.

No authentication backend, role rules, expert review/consultation business logic, diagnosis/inference, chatbot/RAG, advisory or weather API logic was changed. No farm/crop/diagnosis data was edited by the implementation or browser QA. No model/schema migration was needed.

## Actual verification

**413 automated regression tests passed in 93.378 seconds**, including users, expert reviews, consultation messaging, notifications, crops, weather, diagnoses, advisory, chat, knowledge and language behavior. The run used a separate PostgreSQL test database and a test-only fast password hasher. Existing application password configuration was unchanged. Three older UI-copy assertions were updated for the supported preferences/notification design before this passing run.

After the final translation corrections, **20 focused settings/interface tests passed in 2.381 seconds**. These overlap the broad suite. Coverage includes stored-field population, duplicate-email/name/profile validation, no partial atomic saves, account-only profile preservation, intentional checkbox changes, unchanged role/verification/staff flags, invalid preferences, role-specific routes, POST-only logout and notification ownership.

Live Chrome checks passed for **farmer and expert accounts in English, Swahili and Amharic**:

1. Existing account values populated correctly.
2. Duplicate-email submission retained the entered name and displayed a field error.
3. Account and supported expert-profile changes persisted in PostgreSQL and after refresh; verification/privileges stayed unchanged.
4. Preferred language persisted and the interface switched correctly.
5. Notification Settings opened the real inbox; Mark All as Read updated only the current QA recipient's notifications.
6. Full-name-to-email Tab navigation, mobile menu opening, Escape focus return and closed-sidebar inert state worked.
7. Desktop 1280 × 1000, mobile emulation 390 × 844 and tablet emulation 820 × 1180 had no horizontal overflow.
8. Both roles signed out through the real POST action; protected Settings subsequently redirected to login.

Desktop/mobile screenshots for both roles were visually inspected, including Swahili and Amharic. Visual review caught the missing verification/availability translations; those were corrected and the browser tests rerun successfully. An initial long-form click timing failure was corrected in the browser harness by disabling smooth scrolling for automation; no click-position workaround was added to the application.

The browser used fresh temporary farmer/expert accounts, profile records and notifications; those QA records/sessions were removed afterward. It did not edit existing accounts or agricultural records. Local ignored evidence is in `docs/implementation/settings-browser/` (`results.json`, screenshots and server log). Regression logs are `settings-regression.log` and the focused test log under `docs/implementation/`.

Django system checks passed (one pre-existing silenced check), migration drift check reported no changes, JavaScript syntax checks passed, and `git diff --check` passed.

## Files modified for this redesign

- `users/forms.py`, `users/views.py`: account validation/limited saves, success feedback and the supported language-preference form/helper.
- New `users/templates/users/settings_base.html`, `_settings_icon.html`, `_settings_field.html`; rewritten account/preferences/notification templates.
- `expert_reviews/forms.py`, `expert_reviews/views.py`, `expert_reviews/urls.py`, and its Settings account template: existing professional controls, preserved partial submissions, success states and role-protected preference/notification pages.
- `templates/base.html`, `static/css/app.css`; new `static/js/settings.js` and `static/js/workspace-navigation.js`.
- Swahili/Amharic PO and compiled MO catalogs for the affected UI and status labels.
- New `users/tests/test_settings_ui.py`; affected Settings assertions in `diagnoses/tests/test_interface_quality.py`; this report. QA helpers/logs remain under ignored `docs/implementation/`.

The workspace already contained earlier work; this list does not claim every dirty Git entry as part of this task.

## Remaining limitations

Per-user notification delivery preferences, phone editing and self-service security controls are unsupported by the existing backend and were not invented. Expert verification and permissions remain administrator-managed. Mobile/tablet tests used Chrome emulation rather than physical hardware; no exhaustive screen-reader, contrast-certification or cross-browser audit is claimed. Existing dialogs outside Settings were not redesigned.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
