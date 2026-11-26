# Maintenance utilities

Run these explicitly; none is imported by the Django application.

- `audit_repository.py`: read-only per-file classification, Git state and Python import inventory. Configuration values and database row contents are not reported.
- `verify_repository.py --output PATH`: read-only template/static/management-command checks plus file and database fingerprints. Database reports contain counts/digests, not row contents.
- `move_reviewed_files.py --plan PLAN --archive-root EXTERNAL_DIRECTORY --log LOG`: validates an explicit move plan and defaults to a dry run. `--apply` moves files and verifies byte fingerprints. Persistent data roots are protected; it never invokes Git cleanup or executes old patch scripts.

Generated reports belong in `.artifacts/`, never alongside application modules.

`audit_saved_predictions.py` explicitly replays each saved case image through
the existing model and writes an ignored prediction comparison report under
`.artifacts/reports/predictions/`. It does not save changed predictions. It can
load substantial ML dependencies and was not executed during this cleanup.

## Nationwide geography

See [coverage, source dates and gaps](../../docs/reports/NATIONWIDE_GEOGRAPHY_COVERAGE.md).
`prepare_nationwide_geography.py` reads downloaded official public archives/PDFs
offline, requires optional `pypdf`, and writes a provenance manifest. It never
writes the database. Source file names and URLs are documented in the script and
coverage report; source data belongs in ignored `.artifacts/geography/nationwide/`.

```powershell
python scripts/maintenance/prepare_nationwide_geography.py --directory .artifacts/geography/nationwide --output .artifacts/geography/nationwide/verified-records.json
python manage.py import_nationwide_geography --manifest .artifacts/geography/nationwide/verified-records.json
python manage.py import_nationwide_geography --manifest .artifacts/geography/nationwide/verified-records.json --apply
python scripts/maintenance/verify_nationwide_geography.py --manifest .artifacts/geography/nationwide/verified-records.json --output .artifacts/geography/nationwide/audit.json
```

The importer defaults to transactional rollback; only `--apply` persists reviewed
records. It preserves existing source names/IDs/parent links/geometry and never
deletes farms or geographic rows. The verifier audits all installed child lists
inside a read-only transaction. `--round-trips` additionally creates/destroys a
separate `test_farmsra_nationwide_roundtrips` database and tests real national farm
registration, persistence and My Farms. It needs test-database creation permission;
it does not create farms in the application database. These explicit integration
tests depend on the downloaded manifest and are separate from ordinary discovery.
