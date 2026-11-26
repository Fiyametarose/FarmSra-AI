# FarmSra AI — architecture and intensive study guide

Source reviewed: current local working tree, 26 November 2026. This guide describes implementation, not a claim of production readiness or agronomic validation. Read this first, then use [the complete production reference](PRODUCTION_CODE_REFERENCE.md) for exact signatures, source ranges and call hints. [The maintainability report](../reports/MAINTAINABILITY_REVIEW.md) records cleanup decisions and actual verification.

## System map

The browser sends Django requests through `config/urls.py`. `users` supplies email identity and roles; `crops` stores farms and crop registrations; `diagnoses` validates uploaded photographs, runs the saved crop model and records cases. `advisory` retrieves governed knowledge and queues versioned Gemini guidance, while its chat path separately answers saved case facts. `weather` resolves registered geography and retrieves observations; `expert_reviews` owns consent/assignment/messages/formal reviews; `notifications` stores recipient events. PostgreSQL is the record of truth. Chroma is a retrieval index; image storage and the Keras artifacts are separate from either database.

The relationships to explain are **farmer → farms → crops → diagnoses**, with an optional crop foreign key for a standalone diagnosis. A root diagnosis has follow-ups and explicit child reassessments. It also has advisory versions/jobs, weather history and referrals; a referral has messages and an optional formal review. Archival and version history preserve evidence rather than silently replacing it.

## Thirteen execution flows

Line references below identify definitions in the reviewed working tree. Decorators may start a few lines earlier. They are navigation references, not reconstructed source-code listings.

### 1. Farmer registration and login

The registration POST supplies name, email, passwords, language and explicit consent. Django validates password policy; the form forces the farmer role and the view saves the hashed-password user, signs in through EmailBackend and redirects to farm registration. Login authenticates normalized email, checks active/demo restrictions and routes by role. PostgreSQL stores the user; the language cookie controls later interface display. Role checks are followed by per-record ownership checks in feature views.

- `class FarmerRegistrationForm(BaseUserCreationForm)` — [users/forms.py:23](../../users/forms.py#L23)
- `register(request)` — [users/views.py:69](../../users/views.py#L69)
- `class EmailAuthenticationForm(forms.Form)` — [users/forms.py:91](../../users/forms.py#L91)
- `class EmailBackend(ModelBackend)` — [users/backends.py:6](../../users/backends.py#L6)
- `class FarmSraLoginView(LoginView)` — [users/views.py:40](../../users/views.py#L40)

### 2. Farm and crop registration

A farm POST supplies its name and verified administrative selection. The mixin validates selected IDs and parent/country consistency, then saves structured names and location provenance; detailed coordinates are not mandatory. The child-options API returns matching pages and a retained selection. Crop registration restricts farm choices to the logged-in farmer's active farms, validates species/date, saves the farm foreign key and redirects to My Crops. Farm-to-many-crop records remain distinct from account residence.

- `farm_edit(request, farm_id=None)` — [crops/views.py:95](../../crops/views.py#L95)
- `class FarmForm(AdministrativeLocationMixin, forms.ModelForm)` — [crops/forms.py:52](../../crops/forms.py#L52)
- `class AdministrativeLocationMixin()` — [weather/admin_forms.py:10](../../weather/admin_forms.py#L10)
- `areas(request)` — [weather/geography_views.py:63](../../weather/geography_views.py#L63)
- `class CropForm(forms.ModelForm)` — [crops/forms.py:6](../../crops/forms.py#L6)
- `crop_add(request)` — [crops/views.py:59](../../crops/views.py#L59)

### 3. Leaf photograph upload

The selected species comes from the route; the photograph is required and a registered crop is optional. Server-side validation checks size, decodability and JPEG/PNG/WebP format, then validates owner/species/active-farm choices. The form freezes the selected crop/farm or explicit standalone administrative location. The view saves a pending case/image and returns the analyzing page. No crop/farm is automatically created for a standalone diagnosis.

- `upload(request, crop)` — [diagnoses/views.py:81](../../diagnoses/views.py#L81)
- `class DiagnosisUploadForm(forms.ModelForm)` — [diagnoses/forms.py:42](../../diagnoses/forms.py#L42)
- `validate_crop_image(upload)` — [diagnoses/forms.py:18](../../diagnoses/forms.py#L18)
- `upload_location_snapshot(farmer, crop=None, country='', area=None)` — [diagnoses/locations.py:9](../../diagnoses/locations.py#L9)

### 4. MobileNetV2 loading and inference

predict receives a supported crop and the actual saved image path/stream. The cached loader checks labels, metadata, input dimensions and class count before loading the crop-specific Keras export. Preprocessing converts RGB, resizes to 224×224 and returns a float32 batch; do not claim an additional division by 255 here because the current function does not perform one. The model is called with training=False; output shape, finite values, range and probability sum are checked. Prediction returns the winning index/class, exact probability, artifact identifier and image SHA-256, with no weather-based classification.

- `artifact_paths(crop)` — [diagnoses/inference.py:30](../../diagnoses/inference.py#L30)
- `load_artifacts(crop)` — [diagnoses/inference.py:44](../../diagnoses/inference.py#L44)
- `preprocess_image(image_source)` — [diagnoses/inference.py:90](../../diagnoses/inference.py#L90)
- `predict(crop, image_source)` — [diagnoses/inference.py:100](../../diagnoses/inference.py#L100)

### 5. Prediction storage in PostgreSQL

The POST endpoint resolves an owned case and conditionally claims only a pending row. Inference runs outside the claim update; completion/failure filters both owner and claim timestamp, protecting against stale workers. A successful update stores the exact class/index/confidence/model/hash and completion time. Only that successful completion attempts optional weather capture and enqueues the advisory. Recovering an expired claim does not allow the previous execution to overwrite the new one.

- `process_case(request, case_id)` — [diagnoses/views.py:139](../../diagnoses/views.py#L139)
- `claim_case(case_id, farmer_id)` — [diagnoses/processing.py:9](../../diagnoses/processing.py#L9)
- `complete_case(case_id, farmer_id, claimed_at, prediction)` — [diagnoses/processing.py:23](../../diagnoses/processing.py#L23)
- `fail_case(case_id, farmer_id, claimed_at, message)` — [diagnoses/processing.py:42](../../diagnoses/processing.py#L42)
- `recover_stale_case(case_id, farmer_id)` — [diagnoses/processing.py:59](../../diagnoses/processing.py#L59)

### 6. Knowledge ingestion and embeddings

Uploaded PDF/DOCX extraction records file/hash/text/status on KnowledgeDocumentVersion. Production retrieval requires approved, active, verified, expert-reviewed and successfully extracted versions. The indexer creates reproducible chunk IDs and passes text/metadata to Chroma, whose embedding function performs vector generation; it is not MobileNetV2. Educational-prototype archives have explicit validation/provenance and a separate collection/settings gate. Import/index operations are explicit admin/management actions, never triggered by reading this guide.

- `extract_uploaded_document(version)` — [advisory/knowledge.py:14](../../advisory/knowledge.py#L14)
- `eligible_versions()` — [advisory/knowledge.py:61](../../advisory/knowledge.py#L61)
- `index_document_version(version)` — [advisory/knowledge.py:79](../../advisory/knowledge.py#L79)
- `chunk_text(text, max_words=100, overlap=20)` — [advisory/management/commands/ingest_knowledge.py:21](../../advisory/management/commands/ingest_knowledge.py#L21)
- `import_archive(path, dry_run=False)` — [advisory/prototype.py:352](../../advisory/prototype.py#L352)

### 7. ChromaDB storage and retrieval

Retrieval receives crop, optional condition, bounded query fragments and result count. Chroma queries crop/condition metadata and returns candidate chunks with provenance. Production results are filtered again against currently eligible PostgreSQL versions so old indexed text cannot bypass governance. Prototype evidence is included only when explicitly enabled and is labeled with its tier. Returned evidence includes chunk/source/version identifiers and text; infrastructure failure is distinct from a confirmed diagnosis or fabricated evidence.

- `get_chroma_collection(name='agricultural_advisory')` — [advisory/services.py:13](../../advisory/services.py#L13)
- `retrieve_production_evidence(crop, condition=None, query_texts=None, n_results=3, part_chars=60)` — [advisory/services.py:36](../../advisory/services.py#L36)
- `retrieve_evidence(crop, condition=None, query_texts=None, n_results=3, part_chars=60, language=None)` — [advisory/services.py:18](../../advisory/services.py#L18)
- `retrieve_prototype_evidence(crop, condition, query, language='en', n_results=3, general_results=2)` — [advisory/prototype.py:556](../../advisory/prototype.py#L556)

### 8. Gemini agricultural advisory

Authorized case facts and retrieved evidence become generation inputs with local time labels, explicit units and percentage confidence. The structured prompt requests substantive sections and source citations in the chosen language. Low confidence changes caution and breadth of retrieval, not eligibility for generation; missing weather remains optional. Parsed output must satisfy required fields, known citations, chemical-advice safeguards, uncertainty checks and presentation checks. Bounded repair attempts may occur; if validation fails the job becomes unavailable rather than manufacturing a successful advisory. These checks are safeguards, not proof of agronomic correctness or clinical validation of the 50% threshold.

- `build_case_context(user, case)` — [advisory/context.py:127](../../advisory/context.py#L127)
- `generation_context(context, language)` — [advisory/generation_context.py:16](../../advisory/generation_context.py#L16)
- `generate_advisory_payload(crop, condition, evidence_list, case_context=None, language='en', *, _nonchemical_retry=False, _uncertain_retry=False, _consistency_retry=False)` — [advisory/services.py:180](../../advisory/services.py#L180)
- `chemical_claims_are_safe(raw_generated_text, evidence_list)` — [advisory/services.py:98](../../advisory/services.py#L98)
- `uncertain_sections_are_safe(sections, evidence)` — [advisory/uncertainty.py:81](../../advisory/uncertainty.py#L81)

### 9. Background advisory worker and history

A request creates/reuses an idempotent job with frozen context and a numbered AdvisoryVersion. The worker claims pending/expired work using a locked row with skip_locked and a claimed timestamp. It runs retrieval/generation outside the final save transaction and rechecks claim ownership before writing completion; exceptions use the same fence. Success preserves versioned text/provenance and updates the compatibility result mirror; retries preserve prior versions. The display selector chooses a completed version rather than replacing it with a pending or failed attempt.

- `enqueue_for_case(case, farmer, language=None)` — [advisory/workflow.py:102](../../advisory/workflow.py#L102)
- `claim_next_job(job_id=None)` — [advisory/workflow.py:176](../../advisory/workflow.py#L176)
- `execute_job(job, retrieve_func=None, generate_func=None)` — [advisory/workflow.py:223](../../advisory/workflow.py#L223)
- `fail_claimed_job(job_id, claim_time)` — [advisory/workflow.py:201](../../advisory/workflow.py#L201)
- `handle(self, *args, **options)` — [advisory/management/commands/run_advisory_worker.py:17](../../advisory/management/commands/run_advisory_worker.py#L17)
- `advisory_state(case, language, *, enqueue=False)` — [advisory/selection.py:7](../../advisory/selection.py#L7)

### 10. Case-aware chatbot and expert replies

The chat endpoint supplies an authorized case/crop, question, chosen language and bounded conversation history. The minimal context fetches saved facts and the latest authorized expert replies, with formal reviews kept separately. Revoked referrals are excluded; account details and precise coordinates are not exposed as fact answers. Saved-fact questions can be answered deterministically from PostgreSQL without Gemini. Knowledge questions use evidence retrieval and validated Gemini output; their provider behavior and language detection are separate from interface translation.

- `reply_to_question(user, case, question, language, history_messages, crop=None)` — [advisory/chat.py:735](../../advisory/chat.py#L735)
- `build_chat_context(user, case, language)` — [advisory/chat_context.py:20](../../advisory/chat_context.py#L20)
- `fact_intents(question, expert_names=())` — [advisory/chat_facts.py:16](../../advisory/chat_facts.py#L16)
- `saved_fact_answer(context, intents, language)` — [advisory/chat_facts.py:50](../../advisory/chat_facts.py#L50)
- `generate_chat_answer(case_context, evidence, question, history, language)` — [advisory/chat.py:545](../../advisory/chat.py#L545)

### 11. Current weather and historical snapshots

The dashboard passes an explicit owned farm/crop; diagnosis weather uses its upload-time snapshot, with explicit legacy rules for older cases. Missing/ambiguous/archived locations are not silently replaced by another city or the last dashboard selection. Open-Meteo receives the resolved coordinates and explicit units; caching keys include actual coordinates, parameters and time window. Current refresh rejects stale transport data and replaces the current pointer under a lock while preserving history. Historical completion-time capture and later current refresh are intentionally different operations. Approximate administrative reference points remain labeled approximate and the advisory context excludes wrong-location observations.

- `registered_weather_location(farmer, crop=None, case=None, farm=None, *, resolve_missing=True)` — [weather/services.py:465](../../weather/services.py#L465)
- `get_weather_by_coords(lat, lon, name, force_refresh=False, allow_stale=False)` — [weather/services.py:128](../../weather/services.py#L128)
- `weather_cache_keys(lat, lon, now=None)` — [weather/services.py:121](../../weather/services.py#L121)
- `current_case_weather(case, *, force_refresh=False)` — [weather/current.py:37](../../weather/current.py#L37)
- `save_current_observation(case, values)` — [weather/current.py:19](../../weather/current.py#L19)
- `persist_weather_snapshot(case, values, replace=False)` — [weather/services.py:360](../../weather/services.py#L360)
- `case_weather_state(case, *, refresh=False)` — [weather/case_state.py:34](../../weather/case_state.py#L34)

### 12. Expert assignment, messages, reviews and follow-ups

A farmer explicitly consents and selects an eligible expert or requests assignment. Administrator assignment and direct selection create idempotent notifications; email is dispatched on transaction commit. Expert reads and writes require the active assigned referral, and locked writes recheck consent/assignment. Invalid forms reuse complete authorized page context; formal reviews are separate from conversation messages. Follow-ups preserve the original case, use unique submission tokens and clean up newly written images on failure. A photo reassessment explicitly creates a linked child case through the established workflow; ordinary observations do not trigger inference.

- `request_review(request, case_id)` — [expert_reviews/views.py:45](../../expert_reviews/views.py#L45)
- `save_model(self, request, obj, form, change)` — [expert_reviews/admin.py:66](../../expert_reviews/admin.py#L66)
- `render_expert_case_detail(request, referral_id, *, message_form=None, review_form=None, status=200)` — [expert_reviews/views.py:165](../../expert_reviews/views.py#L165)
- `send_message(request, referral_id)` — [expert_reviews/views.py:235](../../expert_reviews/views.py#L235)
- `submit_review(request, referral_id)` — [expert_reviews/views.py:274](../../expert_reviews/views.py#L274)
- `save_follow_up_observation(case, observation)` — [diagnoses/followups.py:16](../../diagnoses/followups.py#L16)
- `request_reassessment(follow_up_id, farmer)` — [diagnoses/followups.py:63](../../diagnoses/followups.py#L63)
- `notify(recipient, event_type, event_key, metadata, subject=None, message=None, path=None)` — [expert_reviews/services.py:15](../../expert_reviews/services.py#L15)

### 13. English, Swahili and Amharic localization

Django templates/forms/views use gettext and the sw/am PO/MO catalogs, while English is the source interface. Language switching persists an authenticated preference and cookie; browser labels receive translated server text. Noto Sans Ethiopic supports Amharic rendering in the existing shared CSS. Chat question-language selection is a separate offline service and must not be described as the Django UI translator. Explicit local-demo text translations are source-hash-bound display overlays; stored user text and canonical expert messages remain unchanged. Geographic names, scientific class IDs and original source metadata are not automatically translated.

- `set_language(request)` — [users/views.py:55](../../users/views.py#L55)
- `preferences_page(request, route_name)` — [users/views.py:122](../../users/views.py#L122)
- `normalize_language(code)` — [users/models.py:10](../../users/models.py#L10)
- `conversation_language(question, fallback='en', history=())` — [advisory/language.py:86](../../advisory/language.py#L86)
- `record_display(record, field, language=None)` — [expert_reviews/content.py:58](../../expert_reviews/content.py#L58)
- `observation_label(value, zone='UTC', language='en')` — [weather/presentation.py:24](../../weather/presentation.py#L24)

## Five-hour study sequence

| Time | Read and demonstrate | What you should be able to explain |
|---|---|---|
| 0:00–0:30 | System map, `config/urls.py`, user/farm/crop/case models | Request routing, persistent relationships, standalone cases and ownership. |
| 0:30–1:15 | Flows 1–3; registration forms and upload template/JS | Validation on server versus browser, optional crop association, geography and image safety. |
| 1:15–2:00 | Flows 4–5; inference and processing | Exact preprocessing, artifact checks, winning confidence, state transitions and stale-claim fencing. |
| 2:00–3:00 | Flows 6–9; knowledge/services/workflow/worker | RAG versus image classification, governance versus indexing, citations, unavailable paths and immutable advisory history. |
| 3:00–3:40 | Flow 10; chat_context/chat_facts/chat | PostgreSQL facts versus generated knowledge, expert replies versus reviews, consent privacy and language selection. |
| 3:40–4:15 | Flow 11; services/current/locations | Farm selection, frozen evidence, cache identity, units/timezone and current versus historical observations. |
| 4:15–4:45 | Flow 12; referral checks, followups and notifications | Explicit consent, assignment/revocation, idempotency, upload rollback and no automatic reassessment. |
| 4:45–5:00 | Flow 13 and test/report results | Three languages, actual measured checks, limitations and concise answers. |

For four hours, shorten each reading block and keep the inference/RAG/security explanations. For six hours, add a guided local demonstration and inspect the named tests; do not memorize every helper.

## Likely lecturer questions

1. **Is Gemini identifying the disease?** No. Crop-specific saved MobileNetV2 exports classify the uploaded image; Gemini constructs evidence-grounded text after classification.
2. **What does 50% mean?** A configurable provisional presentation threshold. It is not empirically calibrated by this review; confidence is a winning model probability, not severity or confirmation. Guidance generation is attempted at every valid probability.
3. **Why not call Gemini directly from the result page?** Durable jobs separate request latency from generation, preserve versioned context and permit fenced retries/recovery.
4. **How do you stop a stale worker overwriting a reclaimed job?** Row locks/conditional updates plus the original claim timestamp on both completion and failure paths.
5. **Can a farmer submit without a registered crop or location?** Yes: image and supported route species are required; crop and standalone weather location are optional. Weather absence does not block inference or advice.
6. **Why have PostgreSQL and Chroma?** PostgreSQL stores authoritative users/cases/versions/governance; Chroma stores searchable document chunks/vectors. Retrieval rechecks current document eligibility in PostgreSQL.
7. **Does the system prove generated claims are correct?** No. It checks evidence IDs, required sections and chemical/uncertainty constraints, but natural-language entailment and agricultural validity still need evaluation/expert judgment.
8. **Why can two farms have similar weather?** Nearby coordinates or actual similar conditions can legitimately match. Cache keys must use actual coordinates/parameters/time; never alter real weather merely to force variation.
9. **What survives location changes?** Original growing-location evidence, weather snapshots and advisory versions. Wrong-location historical weather is not relabeled as current.
10. **Can every expert see every farmer case?** No. Farmer consent and current assignment gate access; revocation removes actionable access while retaining history.
11. **Are an expert reply and review the same?** No. Messages are a conversation; a formal review has its own structured record/status and both are presented distinctly.
12. **What stops duplicate observations and orphaned images?** Unique tokens, locked/idempotent saves and explicit compensating storage cleanup. Database transactions alone cannot roll back a filesystem write.
13. **Why retain small files and package markers?** Meaningful service/framework boundaries improve discoverability. File count is not a quality metric.
14. **Can a fresh checkout run offline immediately?** Not fully. External model weights, PostgreSQL, geographic supplements, an initialized knowledge index and provider/network configuration are documented prerequisites; API failures are expected unavailable states.
15. **What was actually verified now?** Quote the results in the maintainability report, distinguish mocked browser providers from real integrations, and state any browser/environment limitations without claiming extra live testing.

## Reading the rest of the repository

Each app retains `models.py`, `forms.py`, `views.py`, `urls.py`, `admin.py`, migrations, app templates and its own `tests/`. Tests are organized by behavior and include cross-app cases where the exercised workflow belongs; they are not all forced into one root directory. `static/js` provides interaction, while forms/views remain authoritative validators. `static/css/app.css` is the current shared design system; no redesign occurred. `locale` owns gettext catalogs; `knowledge_assets` owns sourced educational documents/manifests; `model_artifacts` contains tracked labels/metadata, with trained weights supplied externally. `scripts/browser`, `scripts/testing` and `scripts/maintenance` are explicit development tools, not imports of the web application. `.artifacts`, media, Chroma runtime files, virtual environments and secret configuration are not source dependencies to commit.
