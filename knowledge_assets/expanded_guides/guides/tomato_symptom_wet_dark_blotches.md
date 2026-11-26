---
title: 'Symptom triage: Rapidly enlarging wet-looking dark patches on tomato leaves'
topic_id: expanded_symptom_tomato_wet_dark_blotches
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
  title: Late blight of tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Spots on leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
symptom_aliases: water soaked black patches, wet brown blight, tomato quickly dying, white growth
  under wet leaves, rapidly spreading brown leaf lesions
potential_model_classes:
- Late blight
- Early blight
- Bacterial spot
out_of_model_differentials: []
---

# Rapidly enlarging wet-looking dark patches on tomato leaves

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: water soaked black patches, wet brown blight, tomato quickly dying, white growth under wet leaves, rapidly spreading brown leaf lesions. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Late blight** — irregular water-soaked to olive-brown lesions and sometimes white growth in humid conditions; rapid spread. Image-model class: Tomato_Late_blight
2. **Early blight** — usually more discrete ringed spots on older leaves. Image-model class: Tomato_Early_blight
3. **Bacterial spot** — typically smaller lesions rather than large rapidly spreading wet blotches. Image-model class: Tomato_Bacterial_spot

## Symptoms and signs to compare [signs]
Main observed pattern: rapidly enlarging wet-looking dark patches on tomato leaves. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Check how rapidly leaf area is collapsing, whether stems have dark lesions, whether white growth appears at lesion edges in humid conditions, and whether potato crops nearby show similar signs.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Avoid carrying potentially contaminated plant material to other fields and do not compost suspicious disease material without local guidance. Promptly seek expert identification.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Cool damp weather and wet leaves can accelerate late blight, but the diagnosis must be checked on the plants. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Treat suspected rapidly spreading late blight as high urgency: obtain a qualified plant-health assessment promptly. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Late blight of tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight
- University of Minnesota Extension: Tomato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
