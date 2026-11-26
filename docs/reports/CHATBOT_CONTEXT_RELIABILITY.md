# Chatbot context and response reliability

## Outcome

The existing floating assistant, diagnosis-specific assistant, conversation
models, Gemini transport, retrieval collections and agricultural validation were
retained. No database schema, inference model, advisory worker, registration
records or knowledge approvals were changed. Existing local changes were
preserved. No commits, pushes or resets were performed.

## Actual causes

1. Hello and Habari already had local handlers, but selam did not. It proceeded
   into agricultural retrieval and citation-required generation.
2. Questions about saved predictions, confidence, symptoms and expert findings
   used the agricultural answer path, requiring research citations even for
   available authorized database facts.
3. Chat reused advisory context containing prediction, confidence, symptoms,
   crop/farm information, follow-ups, actions and some advisory history. It also
   contained precise coordinates and other diagnoses belonging to the farmer,
   but omitted expert reviews and an explicit selected advisory.
4. General context supplied previous diagnoses and the profile location without
   an explicitly selected case.
5. Floating chat restored a browser-stored conversation rather than prioritizing
   the current page's diagnosis. The backend accepted but ignored a session field.
6. Language detection counted unknown Ethiopic words as Amharic and did not use
   conversation language for transliteration or elliptical input.
7. Generation failures and validation rejection converged on a generic notice
   without a correlated outcome category.

## Additional defects corrected

- Diagnoses outside the newest 30 records could not be selected automatically
  from their page. An explicitly authorized page case is now included.
- Context selectors could change during a pending request; they are now disabled
  until completion.
- Browser retries generated fresh tokens. An unchanged retry retains its token
  and case/crop context.
- Pending duplicate submissions could look complete before an answer existed.
  They now receive a retryable pending response.
- Failure while saving an assistant reply could leave an orphaned question.
  Answer insertion and session update are atomic, and failed attempts release
  their question without erasing previous exchanges.
- Browser/network errors could appear as raw English or internal parser wording.
  Safe localized fallbacks are now used.
- Markdown and internal citation identifiers could appear in answers. Display
  copies are cleaned without rewriting stored history or internal source records.
- The case form incorrectly stated that replies always follow the top-bar
  language. Its English, Swahili and Amharic instructions were corrected.
- Missing confidence could render as None%. It now displays unavailable.
- The case-chat summary could show mismatched saved weather; it now uses filtered
  chat weather context.

## Current context and authorization

The chat-specific context supplies the selected case reference, crop, preliminary
prediction, saved confidence, uncertainty, symptoms, registered crop/farm names
and recorded growing-location labels. It includes relevant follow-ups, the latest
successful advisory in the response language where available, a labeled
saved-language fallback, latest advisory status, up to three same-case advisory
versions and selected-case action statuses. The selected advisory is explicit.

Expert findings and next steps are drawn from reviewed, non-revoked referrals for
the selected case. Compatible saved weather includes observation time, provider,
precision and location/timing status and is explicitly described as saved data
rather than live current conditions.

Case, crop/farm and parent-case ownership are checked. Session ownership and
submitted session/case combinations are checked. No account emails, account
profiles, image storage references, unrelated diagnoses, precise coordinate
fields or revoked expert reviews are supplied to Gemini. General context does
not infer a diagnosis or farm location. Earlier assistant fact reports without
external sources are excluded from generative history so that stale or revoked
records cannot re-enter through old answers. Original messages remain intact.

## Routing, languages and safety

Greetings, thanks and supported navigation requests are answered locally.
Saved facts are reported from authorized records without requiring research
citations. Agricultural questions retain RAG/Gemini processing. Mixed requests
combine literal saved facts with separately validated guidance, preserving the
facts if guidance is unavailable. Without a selected case, the assistant asks
the farmer to select a diagnosis.

Clear current-message language overrides the interface locale. Selam and certain
elliptical messages can use prior conversation language; other ambiguous input
uses the supported interface fallback. Ethiopic script alone is no longer
sufficient to identify Amharic.

Generated guidance retains citation, language, confidence, dose/schedule,
chemical and sentence-grounding checks. Saved advisory/action text is not
accepted as research evidence for a newly generated recommendation. Diagnostics
identify local-fact, retrieval, generation, validation, duplicate-pending and
request/persistence outcomes using correlation IDs. New diagnostic messages omit
credentials, provider bodies, questions and case contents.

Chat does not create diagnoses, replace predictions, request reassessment, alter
expert reviews or update action statuses.

## Files changed

Application:

- advisory/chat.py
- advisory/chat_context.py (new)
- advisory/chat_facts.py (new)
- advisory/language.py (existing local, previously untracked implementation)
- advisory/views.py
- advisory/templates/advisory/_floating_chat.html
- advisory/templates/advisory/chat.html
- locale/sw/LC_MESSAGES/django.po and django.mo
- locale/am/LC_MESSAGES/django.po and django.mo

Verification and documentation:

- advisory/test_chat.py
- advisory/test_chat_reliability.py (new)
- scripts/browser/check_chat_reliability.py (new)
- scripts/testing/check_chat_integration.py (new)
- This report.

## Final verification

| Check | Actual final result |
| --- | --- |
| Targeted chat/language/follow-up run | 109 tests, 0 failures |
| Full repository discovery | 585 tests, 0 failures |
| Django system check | No issues; 1 existing silenced check |
| Active gettext audit | No missing Swahili or Amharic messages |
| Translation catalogs | Updated compiled catalogs |
| Headless Chrome | All 9 language/viewport combinations passed |
| Live Chroma/Gemini probe | Passed, including temporary-index cleanup |

Regression runs used isolated PostgreSQL databases and temporary media. The fast
password option applies only to the test process. External failure and safety
matrices use controlled transports/collections; database handling and routes are real.

Chrome used a disposable database, separate profile and synthetic cases.
English, Swahili and Amharic were checked at desktop (1366x1000), tablet
(820x1180) and mobile (390x844) sizes. Checks exercised page-case preselection,
switching diagnoses, saved predictions, language metadata, busy controls and
general-chat isolation. Browser facts used real Django/ORM behavior without Gemini.

Two small live probes were performed. Each used a synthetic standalone case,
a temporary copy of the real Chroma index and copied public knowledge metadata
retaining actual eligibility flags in a disposable database. Each retrieved
eight eligible evidence records and made one actual Gemini request: HTTP 200,
a validated answer and two cited sources. The first probe passed its assertions
but encountered Windows file locking during temporary-index cleanup. The harness
was corrected to stop the temporary Chroma system explicitly; the final probe and
cleanup both exited successfully. Neither live probe fabricated transport or
retrieval results.

Evidence is under .artifacts/tests/chat-reliability/ and
.artifacts/browser/chat-reliability/.

## Remaining limitations

- Intent/language routing uses conservative offline heuristics, not universal
  multilingual understanding. Unrecognized paraphrases can still enter RAG.
- Farmer, expert and advisory text is reported in its saved language with
  localized labels, not rewritten or automatically translated.
- The real paid probes exercised English and the configured provider/model.
  Multilingual and failure matrices used controlled transports, not a large
  live API campaign.
- Future provider availability and output remain external dependencies.
  Unsupported or unsafe generated guidance continues to be rejected.
