# Dashboard weather UI cleanup

Implemented locally on 11 November 2026. No commits or pushes.

## Causes and fixes

- The welcome banner referenced `static/img/dashboard_botanical.png`. Inspection showed an opaque 212 × 111 cropped image containing mostly blank background, rather than useful botanical artwork. Removed its decorative image/container from the dashboard; retained the welcome text and working buttons. The asset itself was left intact for any other references.
- The recently added Amharic weather `msgstr` values contained literal ASCII question marks. The previous PowerShell-to-Python editing pipeline had lost Unicode before writing the UTF-8 files. Compiling those entries faithfully preserved the damage in `django.mo`; a previous test also expected question marks and therefore failed to catch it. Restored all 13 damaged weather translations through a UTF-8 file edit, regenerated the Amharic catalog, repaired the test expectations, and added explicit Ethiopic-character and corrupted-text checks. Existing Amharic translations and Swahili translations were retained.
- The base document already declared UTF-8. The weather endpoint returns UTF-8 HTML, not JSON; the dashboard fetches that fragment and inserts its DOM. No JSON encoding change was needed. Weather strings embedded in JavaScript now use Django's `escapejs` filter.
- The page previously requested only Inter, which does not cover Ethiopic. Added Noto Sans Ethiopic to the font request and prioritized it for Amharic text and form controls, with Nyala/Abyssinica fallbacks.

## Weather appearance and behavior

The selector is full-width, padded, keyboard-focusable, and uses the current language's font. It selects registered crops or the registered farm; the resolved location is displayed once below it. Existing crop-first location resolution, explicit farm fallback, caching, timeouts, and refresh behavior are unchanged.

Current conditions show a prominent temperature, condition summary, aligned humidity/precipitation/wind measurements, observation time, and successful update time. Forecasts are separate in an expandable section when available. Removed the nested bordered card and duplicate provider footer. Missing values use a proper em dash, and unavailable data produces a localized status without fabricated readings.

## Verification

- Django `check`: passed, no issues (one existing silenced check).
- `weather` plus `diagnoses.tests.test_dashboard_integration`: **53 tests passed**, 51.416 seconds, on Python 3.13 / Django 5.2.18 and a separate PostgreSQL `test_farmsra_weather_ui` database. Django removed that test database afterward.
- English, Swahili, and Amharic each passed dashboard-shell, current-summary, missing-location, and provider-unavailable assertions. Tests also check UTF-8 response headers/content, actual Ethiopic characters, no repeated question marks/replacement characters, no raw template expressions, no decorative banner image, one weather-location occurrence, and existing dashboard navigation.
- Headless Chrome desktop previews in **all three languages** loaded the actual rendered dashboard/widget templates and application stylesheet. Each reported weather ready, no horizontal overflow, and no damaged weather text. The Amharic selector used the Ethiopic font stack. Amharic and Swahili screenshots were visually inspected.
- Scoped `git diff --check`: passed.

Browser previews use deterministic test fixtures rather than live weather or personal records; they do not verify live provider availability. Font loading uses Google Fonts with local fallbacks. Preview artifacts are local in the ignored `docs/implementation/weather-ui-preview/` directory (`en.png`, `sw.png`, `am.png`); they are not application assets.

## Files changed in this cleanup

- `diagnoses/templates/diagnoses/dashboard.html`
- `weather/templates/weather/widget.html`
- `static/css/app.css`
- `templates/base.html`
- `locale/am/LC_MESSAGES/django.po`
- `locale/am/LC_MESSAGES/django.mo`
- `weather/test_dashboard.py`
- `weather/test_dashboard_ui.py` (new)
- `docs/WEATHER_UI_CLEANUP.md` (this report)

The ignored local preview-generation script is `docs/implementation/preview_weather_ui.py`. No chatbot/advisory logic, weather-provider logic, database models, or unrelated dashboard features were changed in this cleanup. Pre-existing local changes were retained.

> Repository organization note: historical evidence paths below/above refer to their original runs. See the [organization review](../REPOSITORY_ORGANIZATION.md) and [relocation index](../REPOSITORY_FILE_MOVES.md) for current locations.
