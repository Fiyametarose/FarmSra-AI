---
title: 'Symptom triage: Holes, chewed edges or torn tomato leaves'
topic_id: expanded_symptom_tomato_holes_in_leaves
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
  title: 'Tomato: Spots on leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: Bacterial spot of tomato and pepper
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/bacterial-spot-of-tomato-and-pepper
- id: SRC3
  publisher: University of Minnesota Extension
  title: 'Tomato: Plant falls over from base'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantfalls.html
symptom_aliases: holes in tomato leaves, leaf tissue missing, black beetles, chewed leaves, leaf
  damage tomato
potential_model_classes:
- Bacterial spot
out_of_model_differentials:
- Flea beetles or chewing insects
- Physical damage
---

# Holes, chewed edges or torn tomato leaves

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: holes in tomato leaves, leaf tissue missing, black beetles, chewed leaves, leaf damage tomato. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Flea beetles or chewing insects** — small pits and holes with insects or feeding evidence. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Bacterial spot** — dead centers can fall out and cause shot holes. Image-model class: Tomato_Bacterial_spot
3. **Physical damage** — torn tissue without infection patterns or insects. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: holes, chewed edges or torn tomato leaves. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Are holes small and round or ragged? Look for jumping beetles, larvae and frass. Compare leaf edges with punched-out dead spot centers and recent weather damage.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Inspect the undersides of leaves and use integrated pest management and monitoring before any pesticide decision.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Rain, wind or strong sun can damage foliage but do not by themselves identify the cause. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If many leaves are defoliated, ask a local extension adviser to identify the pest or disease. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- University of Minnesota Extension: Bacterial spot of tomato and pepper — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/bacterial-spot-of-tomato-and-pepper
- University of Minnesota Extension: Tomato: Plant falls over from base — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantfalls.html
