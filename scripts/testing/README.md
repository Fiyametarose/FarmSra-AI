# Automated regression tests

From the repository root:

```powershell
python scripts/testing/run_regression.py --fast-passwords --output .artifacts/tests/regression
```

Omit `--fast-passwords` to use the normal configured password hasher. The flag
changes only this test process. A separate `test_` database is required and
created/destroyed by Django; application data is not used as the test database.
Optional positional arguments select normal Django test labels.

Outputs are a Django log, test identity list and summary. The organization
baseline contained 447 tests; the current discovery count is recorded in each
run's `summary.json` rather than maintained as a fixed documentation value.
All seven Django apps use discoverable `tests/` packages with empty `__init__.py`
files and behavior-named `test_*.py` modules. No app has conflicting `tests.py`
and `tests/`. Shared in-memory upload fixtures live in `diagnoses/tests/fixtures.py`.
Existing cross-app scenarios remain with the app whose workflow they exercise;
there is no separate root integration suite to accidentally omit.

Explicit app/package discovery and targeted integration examples:

```powershell
python -B scripts/testing/run_regression.py advisory.tests crops.tests diagnoses.tests weather.tests expert_reviews.tests users.tests notifications.tests --fast-passwords
python -B scripts/testing/run_regression.py diagnoses.tests.test_crops_integration diagnoses.tests.test_dashboard_integration diagnoses.tests.test_upload_integration --fast-passwords
```

Current expert communication tests are in
`expert_reviews.tests.test_consultation_communication`. Browser/live-provider
utilities remain explicit tools under `scripts/browser/` and `scripts/testing/`;
ordinary unit/regression discovery does not silently run live provider probes.

The runner isolates uploaded fixtures in a temporary media directory. Node checks
are separate:

```powershell
node weather/tests/test_location_selectors.js
node weather/tests/test_location_picker.js
```

Explicit source-backed nationwide round trips are documented in
[maintenance tools](../maintenance/README.md) and run against a separate database.
