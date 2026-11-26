---
title: 'Symptom triage: Tomato seedlings blacken at the base and fall over'
topic_id: expanded_symptom_tomato_seedling_collapse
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
  title: 'Tomato: Stem rot at soil line'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/stemsrot.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Plant falls over from base'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantfalls.html
- id: SRC3
  publisher: University of Minnesota Extension
  title: 'Tomato: Whole plant wilts'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantwilt.html
symptom_aliases: tomato seedling falls over, stem black at soil line, damping off tomato, collapsing
  seedlings
potential_model_classes: []
out_of_model_differentials:
- Damping off
- Cutworm feeding
- Waterlogging or poor growing conditions
---

# Tomato seedlings blacken at the base and fall over

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: tomato seedling falls over, stem black at soil line, damping off tomato, collapsing seedlings. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Damping off** — new seedlings develop dark narrowed or decayed stem at soil level then collapse. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Cutworm feeding** — a stem may be chewed or cut close to the soil rather than rotted. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Waterlogging or poor growing conditions** — saturation can injure seedlings and predispose to disease. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: tomato seedlings blacken at the base and fall over. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Is the stem rotted, constricted or sharply bitten? Are seedlings overcrowded in wet growing media? Inspect roots and stem bases.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Keep trays clean, manage water and drainage, remove collapsed seedlings appropriately and check for pests before selecting control measures.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Excessively wet conditions can favor seedling stem disorders, but symptoms require inspection. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Escalate promptly if a seedling nursery is losing multiple plants. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Stem rot at soil line — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/stemsrot.html
- University of Minnesota Extension: Tomato: Plant falls over from base — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantfalls.html
- University of Minnesota Extension: Tomato: Whole plant wilts — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantwilt.html
