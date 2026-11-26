---
title: 'Symptom triage: Tiny yellow or white dots, bronzing and webbing on tomato leaves'
topic_id: expanded_symptom_tomato_stippling_webbing
topic_type: symptom
crop: tomato
condition: general
language: en
rag_approval_scope: educational_prototype_only
production_approval: false
agronomist_signoff: false
approved_for_rag: true
review_status: educational draft - not a confirmed diagnosis
sources:
- id: SRC1
  publisher: University of Minnesota Extension
  title: Twospotted spider mites in home gardens
  url: https://extension.umn.edu/garden-and-home/yard-and-garden/yard-and-garden-insects/spider-mites
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Discolored leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
symptom_aliases: tiny yellow dots, pale stippling, bronze leaves, thin webs under leaves, spider
  mites tomato
potential_model_classes:
- Two-spotted spider mites
out_of_model_differentials:
- Water stress
- Leaf disease
---

# Tiny yellow or white dots, bronzing and webbing on tomato leaves

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: tiny yellow dots, pale stippling, bronze leaves, thin webs under leaves, spider mites tomato. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Two-spotted spider mites** — fine pale stippling, bronzing, mites and webbing, often hot dry conditions. Image-model class: Tomato_Spider_mites_Two_spotted_spider_mite
2. **Water stress** — leaf yellowing without visible mites or webs. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Leaf disease** — discrete lesions rather than uniform feeding stipples. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: tiny yellow or white dots, bronzing and webbing on tomato leaves. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Inspect leaf undersides with a hand lens; tap a suspect leaf onto white paper to look for tiny moving mites; photograph the webbing and stippled surface.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Avoid worsening plant water stress and check natural enemies. Seek locally appropriate IPM advice for confirmed infestations; mite infestations are pests, not plant diseases.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Hot and dry conditions can favor outbreaks, though weather by itself cannot prove the pest is present. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Escalate if many leaves bronze or drop or mites are increasing despite basic crop care. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Twospotted spider mites in home gardens — https://extension.umn.edu/garden-and-home/yard-and-garden/yard-and-garden-insects/spider-mites
- University of Minnesota Extension: Tomato: Discolored leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
