---
title: 'Symptom triage: Potato tubers have rough corky scabs or black particles'
topic_id: expanded_symptom_potato_rough_scab
topic_type: symptom
crop: potato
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
  title: 'Potato: Spots on tuber'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/tuberspots.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Potato: No emergence'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/seedlingnoemergence.html
symptom_aliases: potato scab rough cork, black specks potato skin, dirt that will not wash off, potato
  black scurf
potential_model_classes: []
out_of_model_differentials:
- Common scab
- Black scurf / Rhizoctonia
- Early blight tuber lesion
---

# Potato tubers have rough corky scabs or black particles

Educational differential for potato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: potato scab rough cork, black specks potato skin, dirt that will not wash off, potato black scurf. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Common scab** — round rough raised or shallow sunken corky lesions. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Black scurf / Rhizoctonia** — small hard black particles stuck to tuber skin and sometimes stunted plant growth. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Early blight tuber lesion** — dark depressed areas with corky tissue below. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: potato tubers have rough corky scabs or black particles. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Try to determine whether surface spots are rough, corky lesions or small hard black attached structures. Check field emergence and underground stems.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Select healthy planting tubers and manage production conditions after confirming the cause; do not mistake dirt or physical blemishes for a pathogen.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use healthy seed tubers, keep suspect planting material separate, avoid moving potentially infected tubers or wet foliage between plots, and document symptoms. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Soil condition and moisture influence scab and Rhizoctonia risk, but weather alone does not diagnose either. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Seek local advice if blemishes threaten seed-tuber quality or saleability. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Potato: Spots on tuber — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/tuberspots.html
- University of Minnesota Extension: Potato: No emergence — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/seedlingnoemergence.html
