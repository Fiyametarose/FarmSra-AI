---
title: 'Symptom triage: Many small gray-centered spots on tomato lower leaves'
topic_id: expanded_symptom_tomato_tiny_gray_spots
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
symptom_aliases: gray center brown border, tiny black dots in pale lesions, lots of little spots,
  tomato septoria, yellow and dropping lower leaves
potential_model_classes:
- Septoria leaf spot
- Bacterial spot
- Early blight
out_of_model_differentials: []
---

# Many small gray-centered spots on tomato lower leaves

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: gray center brown border, tiny black dots in pale lesions, lots of little spots, tomato septoria, yellow and dropping lower leaves. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Septoria leaf spot** — numerous small spots with tan-gray centers, dark borders and sometimes black fruiting bodies. Image-model class: Tomato_Septoria_leaf_spot
2. **Bacterial spot** — small dark lesions with possible yellow halo and occasionally shot holes. Image-model class: Tomato_Bacterial_spot
3. **Early blight** — typically larger lesions with concentric target rings. Image-model class: Tomato_Early_blight

## Symptoms and signs to compare [signs]
Main observed pattern: many small gray-centered spots on tomato lower leaves. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Examine lower and older leaves first. Look closely for dark dots within the light centers; compare spot diameter and whether rings occur. Check whether fruit is affected (Septoria usually attacks leaves more than fruit).
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Keep leaves as dry as practical, improve airflow, remove affected crop debris at appropriate times and monitor new lesions on upper leaves.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
High humidity and persistent foliage moisture can favor Septoria and other foliar diseases. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
If many leaves are dying, ask extension services to confirm the cause and advise field-specific management. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Spots on leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/leavesspots.html
- University of Minnesota Extension: Tomato leaf spot diseases — https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/tomato-leaf-spot-diseases
