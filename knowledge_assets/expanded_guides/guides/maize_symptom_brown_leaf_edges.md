---
title: 'Symptom triage: Maize leaf edges dry or turn brown'
topic_id: expanded_symptom_maize_brown_leaf_edges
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
  publisher: Crop Protection Network
  title: Gray Leaf Spot of Corn
  url: https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn
- id: SRC3
  publisher: University of Minnesota Extension
  title: Flooded corn and nitrogen deficiency
  url: https://extension.umn.edu/agriculture/crop-production/corn/flooded-corn
symptom_aliases: maize burnt edges, corn brown margins, yellow leaf tips, scorched corn leaf, leaf
  death corn
potential_model_classes: []
out_of_model_differentials:
- Potassium deficiency
- Nitrogen deficiency
- Gray leaf spot or blight
- Water stress
---

# Maize leaf edges dry or turn brown

Educational differential for maize crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: maize burnt edges, corn brown margins, yellow leaf tips, scorched corn leaf, leaf death corn. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Potassium deficiency** — yellowing of lower leaf edges progressing to brown margins. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Nitrogen deficiency** — yellow V-shaped area along central leaf toward the tip. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Gray leaf spot or blight** — distinct lesions that may join and kill leaf tissue. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **Water stress** — general leaf drying without characteristic rectangular lesions. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: maize leaf edges dry or turn brown. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Check for specific flat lesions, nutrient patterns, soil moisture and distribution by field section; compare older and newer leaves.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Monitor water and soil conditions and obtain soil or tissue testing before fertilizer corrections.

## Prevention and integrated crop-care context [manage]
Common safe field practice: scout multiple plants, record plant age and field distribution, protect crop health through appropriate water and soil management, and consider resistant varieties where locally appropriate. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Dry spells and nutrient uptake problems may cause scorched margins; humid conditions may favor leaf spots. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Refer major field damage to a crop adviser, especially if lesions are active. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Corn: Discolored leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/corn/leavesdiscolored.html
- Crop Protection Network: Gray Leaf Spot of Corn — https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn
- University of Minnesota Extension: Flooded corn and nitrogen deficiency — https://extension.umn.edu/agriculture/crop-production/corn/flooded-corn
