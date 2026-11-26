---
title: 'Symptom triage: Tomato leaves turning yellow without clear spots'
topic_id: expanded_symptom_tomato_general_yellowing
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
  title: 'Tomato: Discolored leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Spots on leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- id: SRC3
  publisher: University of Minnesota Extension
  title: Tomato leaf mold
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-leaf-mold
symptom_aliases: yellow tomato leaves, lower leaves yellow, tomato leaf discoloration, chlorosis,
  pale green foliage
potential_model_classes:
- Leaf mold
out_of_model_differentials:
- Early blight or Septoria leaf spot
- Virus infection
- Root or environmental stress
---

# Tomato leaves turning yellow without clear spots

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: yellow tomato leaves, lower leaves yellow, tomato leaf discoloration, chlorosis, pale green foliage. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Early blight or Septoria leaf spot** — yellowing develops around identifiable lower-leaf spots. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Leaf mold** — upper-surface yellow blotches accompanied by underside olive fuzz. Image-model class: Tomato_Leaf_Mold
3. **Virus infection** — mosaic mottling or deformed/stunted leaves. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **Root or environmental stress** — yellowing without infectious lesions; consider water and growing conditions. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: tomato leaves turning yellow without clear spots. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Check whether yellowing is uniform or patterned, older or newer leaves first, and whether spots, spores, mosaic texture or root stress are present. Ask about recent watering and fertilization.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Inspect whole plants and planting conditions before treating a presumed pathogen. Check irrigation uniformity, drainage and canopy airflow.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Humidity may favor some leaf diseases, whereas drought or saturated soil may contribute to noninfectious yellowing. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If plant decline continues without a clear characteristic sign, collect representative samples for local diagnosis or nutrient evaluation. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Discolored leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
- University of Minnesota Extension: Tomato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- University of Minnesota Extension: Tomato leaf mold — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-leaf-mold
