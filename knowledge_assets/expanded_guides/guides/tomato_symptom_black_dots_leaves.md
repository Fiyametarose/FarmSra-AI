---
title: 'Symptom triage: Black dots or tiny dark spots on tomato leaves'
topic_id: expanded_symptom_tomato_black_dots_leaves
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
  title: Tomato leaf spot diseases
  url: https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/tomato-leaf-spot-diseases
- id: SRC3
  publisher: University of Minnesota Extension
  title: Bacterial spot of tomato and pepper
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/bacterial-spot-of-tomato-and-pepper
- id: SRC4
  publisher: UC Statewide Integrated Pest Management Program
  title: Tomato bacterial speck
  url: https://ipm.ucanr.edu/agriculture/tomato/bacterial-speck/
- id: SRC5
  publisher: University of Florida IFAS Extension
  title: Target Spot of Tomato in Florida
  url: https://ask.ifas.ufl.edu/publication/PP351
symptom_aliases: black dot, black dots, tiny black spots, dark specks, black spot, brown speckles,
  yellow halo on tomato leaves
potential_model_classes:
- Bacterial spot
- Septoria leaf spot
- Early blight
- Target spot
out_of_model_differentials:
- Bacterial speck
---

# Black dots or tiny dark spots on tomato leaves

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: black dot, black dots, tiny black spots, dark specks, black spot, brown speckles, yellow halo on tomato leaves. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Bacterial spot** — small dark lesions with yellow halos; fruit may become scabby. Image-model class: Tomato_Bacterial_spot
2. **Bacterial speck** — very small dark spots, including superficial raised black specks on fruit. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Septoria leaf spot** — small spots with pale gray or tan centers and sometimes pinhead-sized black fruiting bodies. Image-model class: Tomato_Septoria_leaf_spot
4. **Early blight** — larger lesions often showing target-shaped concentric rings. Image-model class: Tomato_Early_blight
5. **Target spot** — early pinpoint spots that may expand into gray-centered ringed lesions. Image-model class: Tomato__Target_Spot

## Symptoms and signs to compare [signs]
Main observed pattern: black dots or tiny dark spots on tomato leaves. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Are the dots on leaves or fruit? How large are they? Is there a yellow halo? Do spots show concentric rings or a pale center? Are older/lower leaves affected first? Look at both leaf surfaces and developing fruit.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Photograph representative leaves and fruit; inspect several plants; avoid overhead wetting and handling wet foliage; improve spacing and airflow. Avoid assuming all black dots mean a fungal disease.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Moisture and splashing water can increase several leaf-spot problems, but warmth or coolness can shift the differential. Weather cannot distinguish pathogens without plant signs. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Escalate if spots spread quickly to many plants or fruit, and request an extension diagnostic assessment before costly disease-specific treatment. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- University of Minnesota Extension: Tomato leaf spot diseases — https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/tomato-leaf-spot-diseases
- University of Minnesota Extension: Bacterial spot of tomato and pepper — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/bacterial-spot-of-tomato-and-pepper
- UC Statewide Integrated Pest Management Program: Tomato bacterial speck — https://ipm.ucanr.edu/agriculture/tomato/bacterial-speck/
- University of Florida IFAS Extension: Target Spot of Tomato in Florida — https://ask.ifas.ufl.edu/publication/PP351
