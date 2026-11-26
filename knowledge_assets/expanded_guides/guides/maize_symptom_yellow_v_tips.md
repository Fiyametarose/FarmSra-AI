---
title: 'Symptom triage: Yellowing starting at tips of lower maize leaves in a V pattern'
topic_id: expanded_symptom_maize_yellow_v_tips
topic_type: symptom
crop: maize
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
  title: 'Corn: Discolored leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/corn/leavesdiscolored.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: Flooded corn and nitrogen deficiency
  url: https://extension.umn.edu/agriculture/crop-production/corn/flooded-corn
- id: SRC3
  publisher: University of Minnesota Extension
  title: 'Corn: Stunted plant'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/corn/plantstunted.html
symptom_aliases: maize yellow leaves v shape, leaf tips yellow, pale corn, yellow lower leaves, nitrogen
  deficiency corn
potential_model_classes: []
out_of_model_differentials:
- Nitrogen deficiency
- Potassium deficiency
- Water or root stress
- Viral or bacterial problem
---

# Yellowing starting at tips of lower maize leaves in a V pattern

Educational differential for maize crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: maize yellow leaves v shape, leaf tips yellow, pale corn, yellow lower leaves, nitrogen deficiency corn. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Nitrogen deficiency** — V-shaped yellowing from leaf tips inward on older leaves, often with pale growth. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Potassium deficiency** — yellowing and marginal browning of older leaves. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Water or root stress** — nutrient uptake and water supply can change leaf color. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **Viral or bacterial problem** — mottling or streaks with additional field signs. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: yellowing starting at tips of lower maize leaves in a v pattern. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Compare young vs old leaves and yellow midrib wedge vs brown edges. Check soil and fertilizer history, flood/drought stress and patch distribution.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Seek soil testing and field agronomy advice before adding fertilizer; yellowing alone does not identify a nutrient dose or a disease.

## Prevention and integrated crop-care context [manage]
Common safe field practice: scout multiple plants, record plant age and field distribution, protect crop health through appropriate water and soil management, and consider resistant varieties where locally appropriate. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Heavy rain or saturated roots can reduce nitrogen availability; drought can restrict uptake. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If widespread yellowing persists, use a local soil/plant diagnostic service to confirm nutrient status. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Corn: Discolored leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/corn/leavesdiscolored.html
- University of Minnesota Extension: Flooded corn and nitrogen deficiency — https://extension.umn.edu/agriculture/crop-production/corn/flooded-corn
- University of Minnesota Extension: Corn: Stunted plant — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/corn/plantstunted.html
