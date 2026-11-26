---
title: 'Symptom triage: Potato foliage curls upward, crinkles or forms a green mosaic'
topic_id: expanded_symptom_potato_curl_mosaic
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
  title: 'Potato: Curled or distorted leaves'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/leavesdistorted.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: Tomato viruses
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-viruses
symptom_aliases: potato leaves curled crinkled, mosaic potato leaves, pale green dark green potato,
  potato virus y leafroll
potential_model_classes: []
out_of_model_differentials:
- Potato virus Y
- Potato leafroll virus
- Potato leafhopper
- Environmental stress
---

# Potato foliage curls upward, crinkles or forms a green mosaic

Educational differential for potato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: potato leaves curled crinkled, mosaic potato leaves, pale green dark green potato, potato virus y leafroll. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Potato virus Y** — mosaic pattern and sometimes crinkled leaves; symptoms variable. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Potato leafroll virus** — upward-cupped, leathery leaves and stunting. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
3. **Potato leafhopper** — wrinkled or yellowing leaves with small green insects. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **Environmental stress** — deformation without characteristic infection signs. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: potato foliage curls upward, crinkles or forms a green mosaic. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Inspect leaf color pattern, whether older vs newer leaves cup, the undersides for leafhoppers or aphids and growth pattern across the plot.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Use healthy seed tubers and pest monitoring; do not promise chemical cure for a virus.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use healthy seed tubers, keep suspect planting material separate, avoid moving potentially infected tubers or wet foliage between plots, and document symptoms. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Environmental conditions can alter virus symptom severity but do not establish virus identity. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Viruses such as PVY and PLRV are outside this FarmSra image classifier; recommend specialist or laboratory diagnosis. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Potato: Curled or distorted leaves — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/potato/leavesdistorted.html
- University of Minnesota Extension: Tomato viruses — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/tomato-viruses
