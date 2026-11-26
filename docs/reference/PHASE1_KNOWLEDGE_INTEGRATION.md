# Phase 1: expanded multilingual educational knowledge

Integrated on 2026-11-11 from `FarmSra_RAG_138_Multilingual_Guides_Corrected.zip`.
ZIP SHA-256: `49e01196d9fdba48efc647d67332b58e2622f2016fa476d43630edaa84114cd1`.

## Content and storage

- 138 original UTF-8 Markdown guides: 46 English, 46 Swahili, 46 Amharic.
- 46 topics: 13 disease guides and 33 symptom differential guides, each in three languages.
- All 138 local guide files match the supplied ZIP byte for byte. No replacement characters were found.
- Source ledgers, symptom differential index, and supplied test questions are retained under `knowledge_assets/expanded_guides/`.
- PostgreSQL: 138 new knowledge documents and versions; 207 documents/versions including the original 69.
- Chroma: all 138 new versions indexed as 1,104 section chunks in `agricultural_advisory_prototype`.
- Repeat import/index: 0 new documents, 0 new versions, 138 unchanged, 138 indexed, 0 failures. New-guide chunk count remains 1,104.
- The original 69 versions remain present and match the tracked original content hashes. Production knowledge is not imported into or replaced by this command.

These are educational drafts, including unverified localized adaptations. They remain inactive for production, unverified, pending expert review, and without agronomist sign-off. Automated checks establish format, provenance parity, and retrieval behavior; they do not certify translation quality or agronomic accuracy.

## Implementation

- `advisory/management/commands/import_demo_guides.py`: adapted the supplied importer for the existing schema; validates complete multilingual triplets, exact disease class mappings, symptom scope, sections, source parity, approval boundaries, and ledgers. Stores source, translation-review, symptom, and claim-ledger metadata. Import and section indexing are idempotent.
- `advisory/prototype.py`: supplements exact case-class evidence with crop-specific symptom evidence. Explicitly selected Swahili/Amharic locales can rank matching localized terms while retaining English twins for grounding. Failed localized lookups preserve English ranking; zero-result requests avoid invalid Chroma queries.
- `advisory/chat.py`: preserves the original question as retrieval input if the existing search rewrite is unavailable, including Amharic text.
- `advisory/test_chat.py`: updates the corresponding Amharic query regression expectation.
- `advisory/test_expanded_guides.py`: tests additive import, unchanged original records, multilingual counts, source citations, English grounding, symptom retrieval, repeat import/index, governance, invalid triplets, dry runs, and retrieval failure handling.

The shared `retrieve_evidence` path feeds both chat and the advisory worker. Existing Gemini generation, grounding, chemical validation, worker code, migrations, saved messages, and advisory records were preserved. No automatic input-language detection or conversation translation was added. No Git commits, pushes, branches, resets, or history changes were made.

## Repeatable commands

Use the project's Python 3.13 environment with its installed dependencies:

```powershell
python manage.py import_demo_guides --dry-run
python manage.py import_demo_guides --index
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test advisory.test_expanded_guides advisory.test_prototype.ArchiveTests advisory.test_prototype.PrototypeRetrievalTests advisory.test_knowledge advisory.test_workflow advisory.test_global_chat advisory.test_chat.GeminiTransportTests.test_rewrite_failure_still_answers_with_a_safe_search_query --noinput
```

Importing does not enable educational retrieval: that still requires `RAG_EDUCATIONAL_PROTOTYPE_MODE=true`. It was already enabled in this local project. The importer uses its separate `farmsra-expanded-demo:<topic>:<language>` identities and never replaces the original `farmsra-rag:*` documents.

## Validation and remaining issues

- Django system check: no issues (one existing silenced check).
- Model migration check: no changes detected; no migrations were generated or applied.
- Initial focused suite: 46 tests passed.
- Final focused suite: all 57 tests passed, including global chat, the corrected Amharic-query regression, localized lookup failure handling, and zero-result Chroma requests.
- Real PostgreSQL/Chroma checks: tomato, potato, maize disease and symptom retrieval across all three requested locales; new-guide source URLs/references and English twins retained. Native Swahili and Amharic symptom questions retrieved the maize cigar-lesion differential.
- Broader suite: 112 tests run, 94 passed, 18 failed before updating the Amharic-query expectation. The other 17 failures were all reproduced with pre-Phase-1 retrieval functions restored only in memory. They concern pre-existing chat fallback/grounding expectations, source display, Gemini thinking configuration, and transport behavior. The local chat intentionally returns a short notice instead of the excerpt fallback expected by several older tests. Those behaviors were preserved.
- Live Gemini answer generation was not used as proof of successful indexing; generation and safety behavior were exercised through automated tests/mocks. External model availability is not certified by these checks.
- Localized guides still need bilingual agronomic review. The English-focused embedding model is supplemented with localized lexical matching, not a general-purpose multilingual semantic model.

Detailed local evidence is in `docs/implementation/phase1_live_validation.json`, `phase1_tests.log`, `phase1_baseline_tests.log`, and `phase1_final_tests.log` (the implementation directory is already Git-ignored).
