---
title: 'Symptom triage: Brown or black circular spots with target rings on tomato leaves'
topic_id: expanded_symptom_tomato_target_rings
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
  title: Early blight in tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Spots on leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- id: SRC3
  publisher: University of Minnesota Extension
  title: Bacterial spot of tomato and pepper
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/bacterial-spot-of-tomato-and-pepper
- id: SRC4
  publisher: University of Florida IFAS Extension
  title: Target Spot of Tomato in Florida
  url: https://ask.ifas.ufl.edu/publication/PP351
symptom_aliases: round dark lesions, target rings, bullseye concentric circles, brown spots on older
  tomato leaves, yellowing lower leaves
potential_model_classes:
- Early blight
- Septoria leaf spot
- Bacterial spot
- Target spot
out_of_model_differentials: []
---

# Brown or black circular spots with target rings on tomato leaves

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: round dark lesions, target rings, bullseye concentric circles, brown spots on older tomato leaves, yellowing lower leaves. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Early blight** — dark brown circular lesions with concentric target-like rings, often older lower leaves. Image-model class: Tomato_Early_blight
2. **Septoria leaf spot** — smaller many-spotted lesions with pale centers rather than strong target rings. Image-model class: Tomato_Septoria_leaf_spot
3. **Bacterial spot** — small spots often with halos, usually without concentric rings. Image-model class: Tomato_Bacterial_spot
4. **Target spot** — gray-centered ringed lesions that can resemble early blight. Image-model class: Tomato__Target_Spot

## Symptoms and signs to compare [signs]
Main observed pattern: brown or black circular spots with target rings on tomato leaves. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Do rings repeat concentrically inside individual spots? Did spotting start on older leaves near soil? Are there stem lesions or stem-end fruit damage? Check a close-up rather than assuming color alone.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Reduce leaf splash and prolongation of leaf wetness. Remove heavily damaged debris according to local best practice without stripping so many leaves that fruit becomes sun-exposed.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Warm wet periods support early blight development; severity depends on exposure and crop health. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If rapid field-wide blighting or water-soaked lesions appear, check for late blight instead and seek timely local assessment. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Early blight in tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- University of Minnesota Extension: Tomato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- University of Minnesota Extension: Bacterial spot of tomato and pepper — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/bacterial-spot-of-tomato-and-pepper
- University of Florida IFAS Extension: Target Spot of Tomato in Florida — https://ask.ifas.ufl.edu/publication/PP351
