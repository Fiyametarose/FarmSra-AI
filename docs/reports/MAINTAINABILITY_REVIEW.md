# FarmSra AI — whole-repository maintainability review

Reviewed 26 November 2026 against the current local working tree. This review covers the seven domain apps, `config`, templates/static/localization, management commands, tests, development tools, documentation and tracked knowledge/model metadata. It does not certify production security, agricultural validity or complete geographic source coverage. No staging, commit, push, reset, schema change or persistent-data correction was performed.

## Assessment and navigation

The architecture is appropriate for this university Django project. The apps have recognizable domain ownership, and the existing service boundaries protect meaningful differences: classification versus advisory generation, authoritative PostgreSQL facts versus vector search, current observations versus historical evidence, and messages versus formal expert reviews. No new app, generic utility layer or broad merge is justified before presentation. The most useful immediate cleanup was removing stale imports and two redundant private/override definitions, not reducing the number of files.

Read the [five-hour study guide and thirteen execution flows](../reference/CODEBASE_STUDY_GUIDE.md) first. The [complete production reference](../reference/PRODUCTION_CODE_REFERENCE.md) supplies per-module responsibilities, exact function signatures/ranges, return-expression and dependency hints, frontend/supporting-folder responsibilities and the full source-path overview. The ignored machine-readable catalogue is `.artifacts/maintainability-20261126/source-inventory.json`; the analysis scripts and execution logs in that directory are local QA evidence, not application modules to publish.

The inventory contains **114 production Python modules and 618 class/function/method definitions, including nested functions** after cleanup. There are **470 function/method definitions** within that total; these are AST definitions, not a count of public API endpoints. Empty package markers, framework hooks and inherited methods are not unused merely because a direct Python call is absent. Before this review Git tracked 598 source paths. The full AST/static caller catalogue also includes test modules, migrations and 20 explicit development Python tools; generated output and runtime assets are excluded.

## Directory and responsibility overview

```text
config/             environment, URL composition, ASGI/WSGI
users/              email identity, roles, registration/settings, explicit local demo setup
crops/              farms, crop registrations, ownership, archive/restore
diagnoses/          uploads, model inference, processing claims, cases, follow-ups/reassessment
advisory/           knowledge governance, Chroma, Gemini, jobs/versions, case-aware chat
weather/            sourced geography, coordinate provenance, geocoding, provider/current/history
expert_reviews/     expert profiles, consent, assignment, messages and formal reviews
notifications/      recipient event storage, inbox/read state
templates/          shared base; feature templates remain inside their owning apps
static/             shared CSS, public UI images, nine browser JavaScript files
locale/             Swahili/Amharic PO/MO; English source interface messages
knowledge_assets/   221 source documents, manifests, source and claim ledgers
model_artifacts/    six tracked labels/metadata JSON files; trained weights are external
scripts/            browser/, testing/, maintenance/ with separate READMEs
docs/               setup, reference and historical technical reports
README.md, .env.example, requirements.txt, compose.yaml, .gitignore, manage.py
```

Every domain app retains its own `tests/` package and migrations. `users` is routed from `config/urls.py`; it does not need an invented `users/urls.py`. `weather` currently owns both administrative geography and weather because growing-location resolution is shared by forms, dashboards and advisories. Splitting a new geography app would require migration/import compatibility work disproportionate to the present benefit. The remaining cross-app imports reflect real relationships; an AST scan of eager imports found **no static import cycle**, and all 114 production module imports succeeded. Function-local imports are deliberately used at several cross-app boundaries; this is not a proof that every runtime path is cycle-free.

## Cleanup implemented

Only the following production files changed. No function body that performs inference, retrieval, generation, authorization, transaction fencing, storage cleanup or provider requests was rewritten.

| File | Change and reason |
|---|---|
| `advisory/views.py` | Remove unused `json` import. |
| `advisory/workflow.py` | Remove unused `SECTION_LABELS`/`format_advisory` imports and unused private `_safe_kind(case)`. Active worker generation already uses the explicit advisory-mode/context path. |
| `crops/forms.py` | Remove `CropForm.clean()` that only returned `super().clean()`; inherited ModelForm cleaning still sets uniqueness validation and returns cleaned data. Field-specific species/date validation and `save()` remain unchanged. |
| `expert_reviews/forms.py` | Remove unused `ExpertReferral` import; recipient/consent validation and the actually used message/profile models remain. |
| `expert_reviews/views.py` | Remove unused `ExpertMessage` import; message persistence still occurs through the existing form/model path. |
| `users/views.py` | Remove unused `get_language` and `normalize_language` imports. Preference switching, registration and login behavior are unchanged. |
| `weather/geography.py` | Remove unused cache import; the geometry/source helpers do not use it. Provider/API caches remain elsewhere. |
| `weather/location_forms.py` | Remove unused `save_coordinates` import; existing saved-coordinate validation remains. |
| `weather/management/commands/import_geography.py` | Remove unused `CommandError` import; the command and its transaction contract are unchanged. |
| `weather/views.py` | Remove unused `WeatherContext` import; weather persistence remains delegated to services/current helpers. |

This removes **11 unused imported bindings**, one uncalled private helper and one no-op override: 5 added and 25 removed physical diff lines across 10 files. Before removal, source searches included hidden/nonignored application/tests/scripts and checked imports, qualified patch targets and direct references. The removed definitions are not URL callbacks, Django discovery hooks or template filters. No caller was found for `_safe_kind`; the old fallback constants were specifically retained after finding their real consumers. No application files were merged, split, renamed or relocated; no tests were changed or removed. The three new Markdown documents are this report and the two linked references.

## Ranked findings and decisions

There is no newly verified critical functional defect requiring a broad refactor in this review. Priorities below describe maintenance/operational risks, not invented failing predictions or promises of complete correctness.

### 1. Shared farmer-role decorator — MERGE candidate, DEFER implementation (medium)

- **Locations:** `users/views.py:17`, `crops/views.py:16`, `diagnoses/views.py:42`, `expert_reviews/views.py:23`, all `farmer_required(view_func)`. Their AST bodies are identical, including the nested `wrapped` function; the nested match is not an additional independent business duplication.
- **Callers:** decorators in each defining view module; `advisory/views.py` explicitly imports `users.views.farmer_required`. Named routes in `config/urls.py` and each feature `urls.py` call the decorated views. The source inventory contains the definition/use locations; there is no separate decorator service today.
- **Contract:** accepts a view callable, applies Django login protection, requires the farmer role, raises PermissionDenied otherwise and forwards the same request/arguments/result. It has no model writes or provider requests. Per-record ownership checks remain separate and must not be removed. `expert_required` is a distinct expert gate, not equivalent code to combine blindly.
- **Potential improvement:** a small future `users` authorization module could eliminate four copies while keeping compatibility imports if necessary. Avoid making every app depend on a view implementation.
- **Risk/tests/scope:** security-sensitive import/decorator changes can alter anonymous redirects, role rejection or patch targets. Require anonymous/farmer/expert/admin endpoint matrices, own/foreign-record checks and full discovery. Scope is one focused cross-app change with compatibility review, not an arbitrary helper framework. Deferred to avoid touching a working security boundary before presentation.

### 2. Large orchestration functions — SPLIT candidate, DEFER (medium)

- `advisory/services.py:180–406`, `generate_advisory_payload(...)`, is 227 lines. Its callers are `advisory/workflow.execute_job`, the compatibility `generate_advisory` wrapper and bounded recursive repair calls. It combines prompt assembly, provider call, JSON/citation/type checks, presentation checks and chemical/uncertainty retries. Extracting pure response validation could improve independent testing, but moving prompt construction or retry flags risks changing safety semantics. Require low/high/healthy/pest/no-evidence/provider-failure/citation/chemical/unit/language tests. Estimated scope: a separately reviewed multi-function service refactor; unchanged now.
- `advisory/chat.py` is 848 lines; `_generate` at 334–446 and `reply_to_question` at 735–848 are each over 100 lines. `advisory/views.py` calls the public chat routing; internal calls connect saved facts, catalogs, retrieval and generation. Transport extraction could help, but routing, privacy and output validation have different contracts. Require deterministic expert-fact, case switching, revocation, multilingual, provider retry and evidence-safety tests. No new micro-modules introduced now.
- `weather/services.py` is 623 lines; `get_weather_by_coords` at 128–247 and `registered_weather_location` at 465–566 exceed 100 lines. Callers include `weather/views`, `weather/current`, upload location snapshots and advisory context/queueing. A future provider adapter might reduce breadth, but resolver precedence and snapshot persistence must stay explicit. Require all location/archival/missing-coordinate/current-history/cache/unit cases. This is a future cohesive extraction, not permission to merge current and historical weather.
- `users/demo.py` and `advisory/prototype.py` are large explicit provisioning/import workflows. The former is called by the guarded seed command; the latter by knowledge import/index/retrieval and library paths. Their size alone is not dead-code evidence. Any split must preserve command options, transactional rollback and provenance; defer.

### 3. Notification query growth — DEFER (medium, scale-dependent)

`notifications/views.py:11` `inbox(request)` loads all own notifications, batches referral IDs, then dereferences `ref.diagnosis.farmer_id` for message events. The referral batch at line 24 lacks `select_related('diagnosis')`, so distinct referrals can add repeated diagnosis queries. Diagnosis history (`diagnoses/views.py:331`) and crop lists also render unpaginated collections. These are real potential growth costs, not demonstrated current latency incidents. The inbox route/template and referral message events are active callers; storage is PostgreSQL, with no provider request in the inbox. A future one-line eager load plus a meaningful query-count test is small; pagination affects navigation/API presentation and needs explicit design. Both are deferred to keep this review behavior-preserving; required tests include own inbox, revoked/reassigned links, administrator links and query counts across multiple referrals.

### 4. Duplicate browser transport helpers — MERGE candidate, DEFER (low)

Exact AST matches exist for `call/js/wait/key` in `scripts/browser/check_chat_reliability.py:73`, `check_experts_followup_ui.py:99`, `check_farmer_registration_ui.py:63`, `check_localization_ui.py:124`, and `check_optional_upload_ui.py:96`. A separate matching family of `call/js/wait/click` exists in `check_crop_workflow.py:40`, `check_farm_registration_ui.py:40`, and `check_settings_ui.py:40`. These local functions call the Chrome DevTools WebSocket and are used by their containing scenarios, not Django. They accept protocol method/parameters or JS predicates and return protocol/JS results or raise on errors/timeouts. Their connection/bootstrap/isolation surroundings differ.

A tested shared CDP client could reduce maintenance of response IDs and waits. It should not merge scenario fixtures or erase unique assertions. Risk is losing browser isolation, timeout behavior or coverage; require all existing scenario matrices and deliberate connection-failure tests. Scope is a development-tool refactor across eight harnesses, not an application change. The initial Chrome reset during this task reinforces the need to treat transport separately from product failures. No harness was refactored now.

### 5. Obsolete registration frontend — REMOVE candidate, DEFER (low)

`static/js/registration.js:1–27` is the old two-step registration handler. Current `users/templates/users/register.html:30` loads `farmer-registration.js`; source searches found no loader for the old script and no remaining `registration-next/back` markup. The selector `#registration-form .form-step.hidden` in `static/css/app.css:1734` is another legacy candidate. The two JavaScript files are **not** duplicate active implementations: the current script handles password visibility and submission presentation, while the old one expects absent two-step controls.

Removing the unreferenced script and its proven orphan-only CSS could be a small later cleanup. Risk is undocumented external/static consumers and accidentally deleting shared registration CSS; recheck all template/script refs and run registration browser checks before a dedicated removal. No production request loads the old file today, so deletion provides little immediate reliability benefit; retained and explicitly marked in the study reference. Shared CSS as a whole remains active and was not pruned by selector-name guesses.

### 6. Misleading names and import direction — RENAME/relocation candidates, DEFER (low)

| Existing name | Proposed future clarification | Actual contract/callers and reason not to change now |
|---|---|---|
| `advisory/prototype.py` | Optional `prototype_knowledge.py` | Active educational-prototype evidence tier, not temporary development debris. Import commands, knowledge indexing, library and retrieval all use it. Rename requires updating imports/tests without promoting evidence to production-approved status. |
| `weather/services.py` | Optional cohesive provider adapter extraction | Broad name covers resolver, provider and historical persistence. Current, view, advisory and upload paths call different pieces; a cosmetic rename cannot clarify those contracts. |
| `weather.views.refresh_case_weather` vs `weather.services.refresh_case_weather` | Possible `refresh_reassessment_weather` for the service helper | The route refreshes current page weather; the service is used by reassessment flow. Parameters, freshness/persistence contracts and callers differ. Do not merge merely because names match. Any rename needs route/patch/caller compatibility and weather/reassessment tests. |
| `advisory.library.parse_sections` vs `advisory.prototype.parse_sections` | Optional `parse_library_sections` / `parse_evidence_sections` | Library parser returns headings/paragraphs for browsing; prototype parser requires bracketed evidence section keys and flattened text for indexing. Callers and output schemas differ; equivalent behavior has not been established. |
| `advisory.knowledge` importing `chunk_text` from `management.commands.ingest_knowledge` | Later move pure chunking to an existing cohesive knowledge module | The indexer and ingestion command consume the same implementation; this is an inverted production-to-command dependency, not duplicate chunking. A relocation needs a backward-compatible command import and indexing/chunk-boundary tests. No speculative new utility file now. |

All these changes require source-wide import/patch searches and targeted/full tests; none changes the database schema. Their scope ranges from a single-symbol compatibility rename to a dedicated extraction. No public function, route, command, model field or migration was renamed in this review.

### 7. Provider configuration/transport differences — KEEP contracts; DEFER unification (medium operational)

`advisory/services.generate_advisory_payload` uses the Google SDK and a hardcoded 15,000 ms client timeout option; `advisory/chat._generate` uses the REST/requests path with bounded configured retries and timeout tuples. They share a model environment variable but have different fallback model names in source. This can be confusing when an operator omits configuration. These are not behaviorally equivalent functions: one validates advisory sections and citations with bounded safety repair; the other validates chat response completion/schema and transient transport failures. A single transport could eventually improve observability and consistent limits, but requires SDK-version-specific timeout verification, quota/capacity/auth handling and separate advisory/chat tests. The previous documented SDK timeout caveat remains; this organizational cleanup did not reproduce or resolve it and made no live provider call. Set the documented model variable explicitly; do not infer availability from mocked tests.

### 8. Local model duplicates and runtime artifacts — KEEP locally, exclude from source (low packaging)

Fingerprinting confirms five pairs of byte-identical local `.keras` files: maize final and finetuned at root/`models`, potato finetuned at root/`models`, and tomato final and finetuned at root/`models`. `diagnoses.inference.artifact_paths` deliberately accepts the final basename at the direct path or nested `models/` fallback; finetuned/stage exports are not silently substituted. These are trained assets, not duplicate Python modules. All weights are ignored and preserved; no deletion, relocation or redistribution was authorized. A later asset inventory can select a documented canonical installation without erasing the original artifacts. Required verification before such a change is artifact SHA/metadata/shape comparison and genuine inference replay.

## Important KEEP decisions

| Existing files/functions | Verified caller/dependency | Why the boundary stays |
|---|---|---|
| `weather/current.py` vs `weather.services.persist_weather_snapshot/capture_automatic_case_weather` | Current refresh view/case state versus diagnosis completion and reassessment | Live freshness/current pointer replacement is not historical completion-time capture. Locks, age policy and replacement rules differ. |
| `weather/views.py` `capture_case_weather` and `refresh_case_weather` | Separate named routes in `weather/urls.py` | Both are active; the capture function after the refresh function is not unreachable code. |
| `weather/maps.py`, location-picker template and JS | `weather.views.location_picker` via farm/crop correction routes; profile location fields | Optional recovery pinning remains active even though the main farm form is dropdown-only. No empty-map deletion by guesswork. |
| `weather/geography`, `nationwide`, `geocoding`, `coordinates` | Forms/options/import commands/resolver | Local authoritative hierarchy, reviewed additive integration, provider address search and persisted point provenance have distinct inputs/side effects. |
| `weather/admin_forms.AdministrativeLocationMixin` vs `location_forms.StructuredLocationMixin` | Farm form versus profile/crop pin correction | One allows the most specific verified administrative selection without coordinates; the other can validate an explicit pin. Merging would risk imposing the wrong validation contract. |
| `advisory/context`, `generation_context`, `chat_context`, `chat_facts` | Worker/Gemini versus authorized chat/fact routes | Shared history, copied readable generation inputs, privacy-minimized chat facts and deterministic answers differ; merging would blur privacy and historical semantics. |
| `diagnoses/followups` save and reassessment cleanup | `add_follow_up` and explicit `reassess_case` views | Observation insert/idempotency/storage compensation differs from child-case creation and reference-aware cleanup after uncertain commit outcomes. |
| `crops/farms.sync_profile_farm` | Legacy settings-location save and bootstrap/demo paths | A small compatibility wrapper contains meaningful synchronized persistence. It does not infer farm ownership from a town. |
| `advisory/workflow.SAFE_SECTIONS` and `NOT_APPLICABLE` | `uncertainty.obsolete_fallback`, `actions.ensure_actions` and historical regression fixtures | Legacy text recognition preserves history and prevents old generic results being mistaken for newly generated guidance. These constants are not the active low-confidence generation branch. |
| `advisory.services.generate_advisory`, `workflow.generate_for_case` | Compatibility/testing/admin call paths | Different two-value API and synchronous orchestration contracts; retain rather than break callers merely to remove forwarding. |
| `notifications/context_processors.py`, empty package/admin/AppConfig files | Settings/template/Django discovery | Framework hooks are legitimate even when tiny or statically callerless. |
| Explicit local demo code and `expert_reviews/content.py` | Guarded setup command and display filters/chat context | Local-only provisioning and source-hash-bound display overlays preserve canonical records; they are not normal registration/translation substitutes. |

No authorization helper or validation was removed for superficial similarity. Repeated ownership constraints in forms, views and locked writes are defense at different trust/time boundaries, not automatically redundant checks. No disease model, 0.50 setting, chemical-safety check, prompt string, farmer/expert wording or translation entry changed.

## Verification performed

All database-writing automated scenarios used separate PostgreSQL `test_...` databases and temporary media. Fast password hashing was restricted to regression-test processes. The existing primary database and uploaded media were not used as test fixtures. The storage/database fingerprint command used a read-only database transaction and reports digests/counts rather than private row contents.

| Check | Actual result |
|---|---|
| Fresh pre-edit full regression | **693 tests passed**, 347.127 seconds; zero failures. |
| Post-cleanup full regression | **693 tests passed**, 378.914 seconds; zero failures. |
| Test identity preservation | Baseline and final ordered test-ID lists are identical; no discovery coverage lost. |
| Targeted affected-app/uncertainty/claim tests | Corrected invocation: **356 tests passed**, 193.143 seconds; zero failures. |
| Django system checks | Passed, with one existing silenced check (`auth.W004`). |
| Migration drift/history | No changes detected; consistent graph with **42 project migrations**. No migrations generated or applied to the primary DB. |
| Python syntax/imports | **256 Python source files** parsed; **114 production modules** imported; **12 project management commands** loaded. No additional configured linter was claimed. |
| JavaScript | All **11 tracked JS files** passed Node syntax checks; dependent-location and optional map-picker Node scenarios passed. |
| Templates/static | **49 templates** compiled; zero template errors and zero unresolved referenced static assets. |
| Localization | **823 extracted active interface messages**, zero missing Swahili/Amharic catalog translations; **1,229 translated entries per language**, zero fuzzy entries, PO/MO content matches without rewriting catalogs. This is catalog consistency, not expert linguistic certification. |
| Browser localization | Existing isolated Chrome harness passed **84 checks**, farmer/expert, English/Swahili/Amharic, desktop/mobile. Weather was explicitly mocked, not a live provider measurement. |
| Data preservation | All **30 database-table fingerprints** and **461 persistent-file hashes** match before/after, covering media, model artifacts, knowledge assets, Chroma runtime and locale files. |
| Git whitespace | `git diff --check` passed. Git emitted existing LF/CRLF normalization notices for two edited weather files; these are not whitespace errors or a reason to rewrite all files. |

The first browser attempt failed before a page check with a Chrome WebSocket connection reset in the sandbox. The same unmodified harness passed when rerun outside the sandbox. An initial targeted invocation used the nonexistent label `advisory.tests.test_worker_claims`, yielding 348 completed scenario tests plus one import error; it was corrected to the actual `advisory.tests.test_claim_ownership` package. These execution issues are not hidden as passing application tests. No tests were altered to obtain the full-suite result.

No live Gemini/Open-Meteo/ML replay, dependency installation, geographic import or knowledge reindex was necessary for import/no-op cleanup, and none is newly claimed. Browser checks do not cover every possible layout or external-service failure; the unchanged full suite covers the existing regression cases. Static analysis cannot prove complete dynamic call coverage or eliminate every possible duplicate business intent.

## Git state, reproduction and next steps

Current branch: `release/verified-farmsra-workflows-2026-11-26`. The working tree was clean at the start. The intended end state is **10 modified tracked Python files and three new documentation files**, all unstaged. `git diff --cached` remains empty; no branch/history/index changes were made.

The new source snapshot must include these ten files and all three documents when a later commit is explicitly authorized. `.env`, uploaded media, Chroma runtime, browser evidence/profiles, caches, private case reports and all `.keras` weights remain ignored and locally preserved. The full ignored-path summary is recorded in local `boundaries.json`; ignored does not mean disposable. No newly introduced credential, farmer row dump, private photo or runtime database belongs in these documents or the source diff.

README already describes Python 3.13/dependencies, PostgreSQL, migrations, externally supplied trained weights, geographic source preparation, educational knowledge import/indexing, environment variables, Django and the advisory worker. The source includes its 42 project migrations and six model metadata/label files; trained weights and source-specific geographic supplements remain external, with redistribution conditions to check before publishing. This review does not reinstall dependencies in a fresh virtual environment or guarantee that an external provider/model stays available.

**Organization assessment:** no confirmed organization issue blocks this source cleanup from review/commit preparation. Keep the code stable for presentation, study the linked flows, and address the deferred security-helper/transport/query/legacy-asset work in separate verified changes. This is not authorization to stage, commit or push.
