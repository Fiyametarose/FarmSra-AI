# Low-confidence agricultural advisory correction

## Cause

The worker classified uncertain predictions as a terminal safety category.
It bypassed retrieval and Gemini and selected a small fixed dictionary containing
only four uncertainty messages. Its remaining section keys were populated from
NOT_APPLICABLE, producing repeated placeholders rather than crop-specific guidance.
The renderer displayed those placeholders as ordinary advisory sections.

## Implemented behavior

- The classification threshold, confidence value and original predicted class
  are unchanged. The existing uncertainty warning remains visible.
- Eligible uncertain disease results use crop-and-symptom RAG retrieval without
  restricting the search to the winning class. The class is supplied as an
  unconfirmed hypothesis rather than as a confirmed cause.
- New uncertainty context records the existing threshold and only the saved
  winning probability, if available. It explicitly states that a full probability
  distribution is unavailable. No runner-up classes or probabilities are invented.
- The generator is instructed to produce eight distinct sections: diagnosis
  summary, symptoms to inspect, possible causes, immediate actions, prevention,
  monitoring, treatment considerations and expert consultation.
- Causes must be supported by retrieved evidence and distinguished through
  observable signs. Missing evidence requires a useful explanation of what remains
  unknown and what observations or verification steps are needed.
- Existing citation and chemical checks remain in place. Additional uncertainty
  checks reject placeholders, repeated sections, affirmative confirmation claims,
  operational treatment instructions and unsupported named scientific causes
  covered by the safety vocabulary.
- Negations and conditional verification wording are distinguished from an
  affirmative diagnosis in the supported languages.
- A rejected uncertain response can receive one bounded repair attempt. The
  existing non-chemical repair flag is carried forward so recursion is bounded.
- Missing evidence or failed generation remains a retryable failure. It is not
  saved as a successfully completed advisory filled with generic text.
- Weather is optional. New generated advisories omit the weather section when
  no compatible weather context exists, including location-mismatched records.
  Available saved observations retain their existing timing/location limitations.
- High-confidence results retain condition-specific retrieval. Confident healthy
  and out-of-scope pest results retain their separate safe handling.

The checks supplement the existing grounding pipeline; they are not a proof of
semantic entailment for arbitrary natural-language output.

## Historical integrity

The policy marker for new uncertain guidance participates in the existing
idempotency key. Requesting improved guidance can therefore create a new version
rather than returning an earlier successful placeholder version.

Historical AdvisoryVersion content, sections, citations and snapshots are not
rewritten. On the farmer diagnosis and guidance pages, older limited uncertainty
advisories are explicitly labeled historical, repeated placeholder rows are
hidden in the display copy, and a POST action requests a new advisory version.
No newly generated advice is inserted into the old version or attributed to it.
The existing current-advisory compatibility mirror continues to follow the
normal version-generation workflow.

## Files changed

- advisory/workflow.py
- advisory/services.py
- advisory/uncertainty.py (new)
- advisory/templatetags/advisory_display.py (existing local file)
- advisory/templates/advisory/_uncertain_advisory_notice.html (new)
- diagnoses/templates/diagnoses/case_detail.html
- diagnoses/templates/diagnoses/guidance.html
- advisory/test_uncertain_advisories.py (new)
- advisory/tests.py
- advisory/test_prototype.py
- locale/sw/LC_MESSAGES/django.po and django.mo
- locale/am/LC_MESSAGES/django.po and django.mo
- scripts/testing/check_uncertain_advisory_integration.py (new)
- This report.

The catalog changes add the three related historical/uncertainty interface
messages in each language and update the compiled catalogs.

## Actual verification

| Check | Final result |
| --- | --- |
| Targeted advisory, presentation, retrieval and claim-ownership tests | 95 passed |
| Full regression discovery | 600 passed |
| Django system check | No issues; one existing silenced check |
| Active interface-message audit | No missing Swahili or Amharic messages |
| Catalog compilation | Updated Swahili and Amharic compiled catalogs |
| Real Chroma/Gemini uncertain-advisory probe | Passed |

Regression runs used isolated PostgreSQL databases and temporary media. The
fast-password option applies to the test process only. Generated-answer safety
and failure matrices use controlled external responses.

Coverage includes uncertainty guidance in all three languages with and without
usable location/weather data; missing probabilities and symptoms; healthy
handling with and without location; high-confidence condition-specific behavior;
dated weather/context retrieval; mismatched weather; empty/unavailable retrieval;
unavailable Gemini; unknown citations; unsupported causes; unsafe treatment;
negated versus affirmative diagnosis claims; bounded repair; version idempotency;
owner access; and unchanged historical versions after display and new generation.
The full suite also covers the preserved chatbot, diagnosis, follow-up, expert
consultation and background claim-ownership behavior.

The live probe used a synthetic standalone tomato case with saved confidence
0.35, a disposable PostgreSQL database and a temporary copy of the actual Chroma
index. Copied public knowledge metadata retained its actual eligibility flags.
The successful run retrieved six eligible evidence records; one observed Gemini
generation call returned a validated advisory containing all eight non-weather
sections and five cited sources. The case remained uncertain and had no weather
section. The original knowledge index and production cases were not modified.

An earlier live response was safely rejected. Investigation identified that
the initial new guard also matched a negated confirmation warning. That guard
was corrected, multilingual negation/conditional tests were added, and the live
probe and final regression runs subsequently passed.

Evidence is stored under .artifacts/tests/uncertain-advisories/.

## Limits and preservation

- The application stores the winning prediction probability, not the complete
  classifier probability vector. No schema or inference changes were introduced.
- Sufficient eligible knowledge and a functioning generator are still required.
  Unsupported or incomplete output remains unavailable rather than fabricated.
- The live external-service probe exercised English. Swahili and Amharic output,
  safety and rendering were tested with controlled responses and real templates.
- Existing trained models, thresholds, chatbot implementation and authorization
  rules were preserved. Existing records were not deleted. No commits or pushes
  were made.
