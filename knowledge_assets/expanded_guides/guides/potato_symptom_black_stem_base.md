---
title: 'Symptom triage: Potato stem base black, wet, slimy or decayed'
topic_id: expanded_symptom_potato_black_stem_base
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
  title: 'Potato: Spots on stem'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/stemspots.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Potato: Soft and watery tuber'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/tuberwatery.html
- id: SRC3
  publisher: University of Minnesota Extension
  title: 'Potato: No emergence'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/seedlingnoemergence.html
symptom_aliases: black stems potato, potato blackleg, wet slimy base potato, potato stem rot, shoots
  do not emerge
potential_model_classes: []
out_of_model_differentials:
- Blackleg / soft rot
- Black dot
- Rhizoctonia stem canker
---

# Potato stem base black, wet, slimy or decayed

Educational differential for potato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: black stems potato, potato blackleg, wet slimy base potato, potato stem rot, shoots do not emerge. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Blackleg / soft rot** — dark slimy sunken stem at soil line, yellowing or wilting and potentially mushy tubers. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Black dot** — dark stem lesions that may later pale in center with tiny black dots. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Rhizoctonia stem canker** — dry brown depressed underground lesions and possible white-gray flaky growth. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: potato stem base black, wet, slimy or decayed. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Is tissue wet and slimy versus dry? Check whether seed pieces have rotted, whether tuber flesh is soft and whether small black structures or dry stem cankers are visible.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Avoid moving diseased seed tubers to clean plots; improve handling and seek certified healthy seed and sanitation advice.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use healthy seed tubers, keep suspect planting material separate, avoid moving potentially infected tubers or wet foliage between plots, and document symptoms. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Cool wet environments can favor blackleg; soil moisture affects multiple stem problems. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Soft mushy rot can progress in storage and is a strong reason for timely expert review. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Potato: Spots on stem — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/stemspots.html
- University of Minnesota Extension: Potato: Soft and watery tuber — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/tuberwatery.html
- University of Minnesota Extension: Potato: No emergence — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/seedlingnoemergence.html
