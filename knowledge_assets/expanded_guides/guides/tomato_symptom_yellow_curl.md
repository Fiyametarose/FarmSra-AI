---
title: 'Symptom triage: Tomato leaves curl upward and turn yellow; plants become stunted'
topic_id: expanded_symptom_tomato_yellow_curl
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
  title: 'Tomato: Curled or distorted leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavescurled.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: Tomato viruses
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-viruses
- id: SRC3
  publisher: University of Georgia Cooperative Extension
  title: Whitefly-Transmitted Plant Viruses in South Georgia
  url: https://extension.uga.edu/publications/detail.html?number=B1507
- id: SRC4
  publisher: University of Minnesota Extension
  title: 'Tomato: Stunted plant or unusual growth'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantstunted.html
symptom_aliases: yellow leaves curled upward, leaf curl tomato whitefly, plants short and stunted,
  young leaves cupped
potential_model_classes:
- Tomato yellow leaf curl virus
- Tomato mosaic virus
out_of_model_differentials:
- Physiological leaf roll
- Herbicide injury
- Aphids
---

# Tomato leaves curl upward and turn yellow; plants become stunted

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: yellow leaves curled upward, leaf curl tomato whitefly, plants short and stunted, young leaves cupped. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Tomato yellow leaf curl virus** — upward leaf curling with yellowing and reduced growth; associated with whitefly transmission. Image-model class: Tomato__Tomato_YellowLeaf__Curl_Virus
2. **Tomato mosaic virus** — mottled light/dark green leaves with distortion. Image-model class: Tomato__Tomato_mosaic_virus
3. **Physiological leaf roll** — upward rolling without characteristic viral mottling or major stunting. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **Herbicide injury** — twisted or cupped growth often following drift or accidental exposure. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
5. **Aphids** — visible feeding insects associated with curling. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: tomato leaves curl upward and turn yellow; plants become stunted. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Check for whiteflies or aphids under leaves; compare oldest vs newest growth; look for mosaic coloration, severe stunting and recent herbicide exposure; distinguish whole-plant infection from short-term stress.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Monitor insect presence and protect healthy seedlings. Do not treat curled leaves alone as proof of a virus; seek diagnostic advice before removing plants.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Heat or drought can cause physiological leaf roll; weather may explain stress but cannot confirm a virus. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If curling and stunting progress across many plants, contact extension services for virus/vector identification and local integrated pest management. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Curled or distorted leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavescurled.html
- University of Minnesota Extension: Tomato viruses — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-viruses
- University of Georgia Cooperative Extension: Whitefly-Transmitted Plant Viruses in South Georgia — https://extension.uga.edu/publications/detail.html?number=B1507
- University of Minnesota Extension: Tomato: Stunted plant or unusual growth — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/plantstunted.html
