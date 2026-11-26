# Phase 2: per-question chatbot language

New farmer questions now select English, Swahili, or Amharic independently of the website locale. This applies to general floating chat, floating chat attached to a case, and the standalone case chat page.

## Behavior

`advisory/language.py` uses a local vocabulary/script detector with conservative scoring. Clear language signals override the website locale. Unknown input, scientific/class identifiers, ambiguous short messages such as `OK`, and balanced mixed-language text fall back to the selected website language. Mixed questions with a clear dominant language use that language. Detection is independent of previous conversation language and does not require an API or new dependency. This is a domain-focused heuristic, not a general multilingual language model; unclear vocabulary intentionally falls back rather than guessing.

`advisory/views.py` resolves the language before saving each question and uses the same language for the assistant reply. Original text and message language remain stored individually; switching language never rewrites earlier messages, source records, or website preferences. Duplicate submission tokens keep the existing saved response.

`advisory/chat.py` applies the same selection for direct callers and routes the language through greetings, notices, retrieval, and Gemini generation. Requests include the native question alongside an English retrieval rewrite when available. Localized evidence and its English grounding twin remain available. The Gemini prompt specifies the latest question's language independently of earlier messages and the website locale. Clearly wrong-language answers are rejected. The existing citation, dose/schedule, chemical-treatment, grounding, access, rate-limit, and consent checks remain in place.

Symptom and treatment questions now go through grounded question answering instead of accidentally being handled by the broad disease-catalogue shortcut. Explicit broad disease-list requests still use the complete knowledge catalogue.

## Scope and validation

No agricultural advisory generation, language selector, database schema, stored conversation translation, automatic expert referral, or Phase 3 feature was added or changed. No Git commits, pushes, branches, resets, or history changes were made.

Tests cover language detection and fallback, mixed text, short questions and greetings, switching languages through all three entry points, preserving earlier message text/language/sources, duplicate submissions, website preference preservation, localized RAG evidence, English grounding, rejecting wrong-language/unsafe/uncited output, and source-backed agricultural answers. The specific-answer integration tests use the actual guide importer, retrieval code, Gemini request construction, and answer validators; Gemini HTTP transport and embeddings are mocked, so they do not certify live external API availability.

Older tests were aligned with the existing short-notice fallback, configured Gemini thinking level and bounded retry behavior, and the previous source-card removal. Production safety checks were not relaxed to accommodate these expectations.

Local test logs are kept in the already ignored `docs/implementation/phase2_language_tests.log`, `phase2_chat_regression.log`, and `phase2_final_tests.log`.

Final result: all 158 advisory tests passed. The final run used MD5 password hashing only for disposable test fixtures inside that test process; production settings were not edited. Django system checks passed (one existing silenced check), migration checks reported no changes, and git diff --check passed. The final green log is docs/implementation/phase2_verified_tests.log.
