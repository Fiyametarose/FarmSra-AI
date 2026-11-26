---
title: 'Symptom triage: Yellow upper-leaf patches with olive-brown fuzzy undersides on tomato'
topic_id: expanded_symptom_tomato_yellow_patches_fuzzy_undersides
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
  title: Tomato leaf mold
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-leaf-mold
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Discolored leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
symptom_aliases: yellow patches on top, olive fuzzy mold under tomato leaves, brown velvety underside,
  greenhouse tomato leaf mold
potential_model_classes:
- Leaf mold
- Early blight
out_of_model_differentials:
- Nutrient or water stress
---

# Yellow upper-leaf patches with olive-brown fuzzy undersides on tomato

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: yellow patches on top, olive fuzzy mold under tomato leaves, brown velvety underside, greenhouse tomato leaf mold. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Leaf mold** — yellow upper-surface blotches with olive or brown velvety spores underneath, especially in humid protected cultivation. Image-model class: Tomato_Leaf_Mold
2. **Early blight** — typically darker ringed lesions on exposed tissue. Image-model class: Tomato_Early_blight
3. **Nutrient or water stress** — yellow leaves without matching fuzzy growth. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: yellow upper-leaf patches with olive-brown fuzzy undersides on tomato. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Gently inspect the underside of each yellow upper-surface patch. Is olive-brown velvety growth present? Is the crop in a greenhouse or tunnel with poor ventilation?
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Reduce persistent greenhouse humidity through appropriate ventilation, avoid foliage wetting, improve spacing and remove infected residue according to local practice.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
High relative humidity, especially in protected structures, strongly favors leaf mold; a single weather reading does not establish infection. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If fuzzy growth is absent, do not label the problem leaf mold; investigate nutrition, blight and other yellowing disorders. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato leaf mold — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-leaf-mold
- University of Minnesota Extension: Tomato: Discolored leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesdiscolored.html
