# Repository organization review

Completed 2026-11-12. This cleanup preserves the existing local implementation;
Git already contained substantial application changes before this review.
Those changes were neither reverted nor included in new commits.

## Findings and changes

`docs/implementation/` mixed source-changing patch scripts, reusable QA scripts,
logs, JSON results, screenshots, downloaded geographic archives and Chrome profiles.
Eight source backups sat alongside active modules. Three root scripts applied old
patches. One expert test module had an unclear numbered name. A stray
`Microsoft/Windows/PowerShell/ModuleAnalysisCache` was an operating-system cache,
not application source. No application references to these historical files were
found. No old patch/translation script was executed.

142 file/directory entries were relocated, including 49 external archive entries.
[The exact relocation index](REPOSITORY_FILE_MOVES.md) lists every original and
new path, plus every retained browser-profile directory. Move logs and SHA256
fingerprints are in `.artifacts/repository_review/`. Promoted utilities received
only repository-root/bootstrap and generated-output path adjustments; their
scenario and prediction logic was preserved.

| Material | Disposition |
| --- | --- |
| Nine implementation reports | `docs/reports/`, original basenames retained |
| Three current browser QA utilities | `scripts/browser/`, descriptive `check_*.py` names |
| Saved-image prediction audit | `scripts/maintenance/audit_saved_predictions.py` |
| New audit/path/data/move helpers | `scripts/maintenance/` |
| Repeatable full test runner | `scripts/testing/run_regression.py` |
| Screenshots, HTML, logs and JSON evidence | ignored `.artifacts/browser/` and `.artifacts/reports/historical/` |
| Downloaded geographic source files | ignored `.artifacts/geography/`; metadata and ZIPs kept together |
| Eight app backups, three root patch scripts, historical implementation utilities | protected external `historical/` archive |
| PowerShell module cache | ignored `.artifacts/runtime/powershell/` |
| `expert_reviews/test_increment2.py` | byte-identical `test_consultation_communication.py` |
| Eighteen browser profile directories | retained at original paths; narrowly ignored |

The blanket `docs/implementation/` ignore was replaced with explicit profile
ignores and the purpose-specific `/.artifacts/` ignore. New source remains visible
to Git. `.env` stays ignored and `.env.example` stays visible. Existing media,
Chroma, bytecode and model-weight ignores remain. `.vscode/settings.json` is
unchanged. No blanket ZIP/log/source ignore was introduced.

## Before and after

```text
Before                              After
root fix_*/patch_*/update_*.py       external historical/root_patches/
apps/*.backup / *.bak               external historical/source_backups/
docs/*.md reports                  docs/reports/*.md
docs/reference/                    docs/reference/ (unchanged)
docs/implementation/
  current browser scripts          scripts/browser/
  prediction audit                 scripts/maintenance/
  historical patch utilities       external historical/implementation_scripts/
  PNG/HTML/JSON/logs                .artifacts/browser/ and reports/historical/
  geography JSON/ZIP               .artifacts/geography/
  Chrome profiles                  original paths retained, explicitly ignored
expert_reviews/test_increment2.py  test_consultation_communication.py
Microsoft/.../ModuleAnalysisCache   .artifacts/runtime/powershell/
(no standard review helpers)       scripts/maintenance/ and scripts/testing/
```

The initial recursive assessment found 16,236 files (about 1.174 GiB); browser
profiles accounted for most of the tree. Counts later in the machine-readable
inventories include newly generated audit/test evidence and are not a measure of
source size reduction. No dramatic disk-space reduction is claimed: profiles and
required data remain preserved.

## Recoverability and persistent storage

Protected external backup/archive:

`%LOCALAPPDATA%/FarmSraAI/repository-backups/structure-review-20261112-150924/`

`before-cleanup.zip` contains 15,558 files (667,116,534 bytes), excluding `.git`.
The archive CRC check passed; the copy error list was empty. Separate SHA256
inventory, original Git status/HEAD, working-tree/index patches preserve recovery
context. The directory ACL grants the current user, SYSTEM and Administrators;
external archived files had inheritance reset successfully (zero ACL failures).
Private configuration/browser material belongs only in this protected location,
not public reports. Recover individual paths from the ZIP or consult the
relocation index; do not restore the entire archive over newer user work.

PostgreSQL remains in its configured server/Compose `postgres_data` volume.
`chroma_db/`, `media/`, `model_artifacts/` and `knowledge_assets/` remain at their
original runtime paths. The filesystem backup is not a PostgreSQL logical dump
or a transactionally coordinated database backup. No schema migration or data
repair was performed.

## Verification

| Check | Result |
| --- | --- |
| Fresh full baseline | 447 tests passed, 87.121 seconds |
| Targeted post-move checks | 42 passed, 4.091 seconds |
| Final full discovery | 447 passed, 75.324 seconds |
| Test identities | identical after the single documented module rename |
| Django system checks | no issues; one existing check silenced |
| Management commands | same 41 discoverable commands |
| Templates | same 45 resolve, zero template errors |
| Literal static references | all resolve; unchanged mapping |
| Original source/config/test/assets fingerprints checked | 503 unchanged |
| PostgreSQL tables | all 30 row-count/content digests unchanged |
| Original protected files | all 381 unchanged, including translations, models, knowledge, media and Chroma |
| Utility syntax | AST parsing passed; historical patches not imported |

Both full runs used the same explicit test-process-only fast password hasher and
an isolated `test_farmsra_repository_review` PostgreSQL database, created and
destroyed by Django. Test bodies were not rewritten. Test logs include expected
mocked provider errors; the suites finish OK. Evidence and full test identities:
`.artifacts/repository_review/{baseline,targeted,final}/`; integrity comparison:
`.artifacts/repository_review/preservation_comparison.json`.

The existing tests write uploaded fixtures into configured media storage. Final
verification found 54 additional media files relative to the pre-test fingerprint;
all original files remain byte-identical and application database contents are
unchanged. These new files were retained rather than deleting ambiguous uploads.
A future test-only temporary media root would improve isolation, but that change
was outside this behavior-preserving organization task.

## Deliberately unchanged and remaining limitations

A Chrome profile changed during relocation. The fingerprint guard rejected and
restored that move. Eighteen profiles remain in their original locations to avoid
interrupting browser state; their pre-cleanup snapshot is recoverable externally.
Close associated browsers before considering a separate profile cleanup.

Users and diagnoses already have valid `tests/` packages. Other apps' flat
`tests.py`/`test_*.py` layout is discoverable and has cross-module helper imports
(e.g. weather location fixtures and advisory prototype helpers). No app has a
conflicting `tests.py` and `tests/`. Mass conversion was deferred to preserve
imports, dotted labels and coverage. Only the safe numbered module was renamed.

Production responsibilities remain in their existing app boundaries. Larger
modules include `advisory/chat.py` (775 lines), `weather/services.py` (554) and
`advisory/services.py` (330). Splitting provider handling, chat generation or
geocoding would require runtime import changes and is deferred. No speculative
helper deduplication was attempted. Models, migrations, URL modules, management
commands, core services, translations, UI and ML/RAG assets were not reorganized.

Root `compile_po.py` remains because README documents its public invocation.
Reference designs/documents and source provenance remain in `docs/reference/`.
Downloaded geographic archives are retained for reproducible offline imports:
`import_ocha_geography --local-dir .artifacts/geography`.

Browser utilities were syntax-checked but not rerun: they create QA records and
require local Chrome/websocket support. This cleanup does not claim new browser,
weather-provider, model-accuracy or live advisory verification. Historical reports
retain their original evidence and limitations; old `docs/implementation/` paths
inside them describe their original runs, with current destinations in the index.

No commits, branches, pushes, resets or destructive Git cleanup were performed.
