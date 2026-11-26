---
title: 'Symptom triage: Potato leaf shows brown spots with concentric rings'
topic_id: expanded_symptom_potato_dark_ringed_spots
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
  title: 'Potato: Spots on leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/leavesspots.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: Early blight in tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- id: SRC3
  publisher: University of Minnesota Extension
  title: Late blight of tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight
symptom_aliases: potato black leaf spots, target rings, concentric rings potato, yellowing leaves
  brown lesions
potential_model_classes:
- Early blight
- Late blight
out_of_model_differentials:
- Other leaf damage
---

# Potato leaf shows brown spots with concentric rings

Educational differential for potato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: potato black leaf spots, target rings, concentric rings potato, yellowing leaves brown lesions. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Early blight** — brown circular spots with concentric target patterns; often older foliage. Image-model class: Potato___Early_blight
2. **Late blight** — rapidly spreading irregular water-soaked lesions rather than distinct rings. Image-model class: Potato___Late_blight
3. **Other leaf damage** — smaller or different lesions require evaluation. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: potato leaf shows brown spots with concentric rings. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Check lower foliage for target rings, how fast lesions expand, stem lesions and whether leaf edges show water-soaked tissue.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Reduce unnecessary leaf wetting, assess airflow and record where initial spots began. Do not infer exact pathogen from one photograph.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use healthy seed tubers, keep suspect planting material separate, avoid moving potentially infected tubers or wet foliage between plots, and document symptoms. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Warm humid weather can support early blight, while cool wet weather supports late blight. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If spotting changes rapidly to extensive wet blight, obtain urgent late-blight assessment. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Potato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/leavesspots.html
- University of Minnesota Extension: Early blight in tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- University of Minnesota Extension: Late blight of tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight
