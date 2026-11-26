---
title: 'Symptom triage: Tomato plant wilts and yellows, especially on one side'
topic_id: expanded_symptom_tomato_wilt_yellow_one_side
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
  title: 'Tomato: Whole plant wilts'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantwilt.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Discolored leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
symptom_aliases: tomato wilting one side, lower leaves yellow then wilt, wilt without leaf spots,
  brown stem veins tomato
potential_model_classes: []
out_of_model_differentials:
- Fusarium wilt
- Verticillium wilt
- Water or root stress
- White mold
---

# Tomato plant wilts and yellows, especially on one side

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: tomato wilting one side, lower leaves yellow then wilt, wilt without leaf spots, brown stem veins tomato. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Fusarium wilt** — progressive yellowing/wilting often asymmetric; discolored vascular tissue may be present. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Verticillium wilt** — lower leaf wedge-like yellow lesions and one-sided wilting; possible internal discoloration. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Water or root stress** — plant wilts with dry roots, waterlogging or root damage. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **White mold** — stem injury and cottony growth under humid conditions. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: tomato plant wilts and yellows, especially on one side. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Check soil moisture, root condition and whether only one plant or row is affected. Look for stem lesions and professional guidance on safely examining the stem vascular tissue.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Maintain steady irrigation without waterlogging, avoid moving contaminated soil or tools, and avoid applying pathogen-specific treatment before confirmation.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Root stress and heat can mimic vascular wilt; humidity can favor some stem infections. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
A rapidly collapsing plant or field-wide spread merits timely local extension diagnosis. The project image model does not classify Fusarium or Verticillium wilt. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Whole plant wilts — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantwilt.html
- University of Minnesota Extension: Tomato: Discolored leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
