---
title: 'Symptom triage: Brown or black lesions, cankers or rot on tomato stems'
topic_id: expanded_symptom_tomato_dark_stem_lesions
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
  title: 'Tomato: Dark spots on stems'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/stemsspots.html
- id: SRC2
  publisher: University of Minnesota Extension
  title: 'Tomato: Stem rot at soil line'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/stemsrot.html
- id: SRC3
  publisher: University of Minnesota Extension
  title: Early blight in tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- id: SRC4
  publisher: University of Minnesota Extension
  title: Late blight of tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight
symptom_aliases: tomato dark stem spots, black stem canker, stem rot near soil, brown patch tomato
  stalk, seedling collapse
potential_model_classes:
- Early blight
- Late blight
out_of_model_differentials:
- White mold
- Damping off
---

# Brown or black lesions, cankers or rot on tomato stems

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: tomato dark stem spots, black stem canker, stem rot near soil, brown patch tomato stalk, seedling collapse. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Early blight** — sunken stem lesions may develop concentric rings. Image-model class: Tomato_Early_blight
2. **Late blight** — dark stem lesions together with rapidly collapsing wet-looking foliage. Image-model class: Tomato_Late_blight
3. **White mold** — stem lesions and fluffy white mycelium in humid conditions. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
4. **Damping off** — seedlings collapse with dark stem at soil line. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.

## Symptoms and signs to compare [signs]
Main observed pattern: brown or black lesions, cankers or rot on tomato stems. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Is the plant a seedling or mature? Does the lesion girdle the stem? Look for rings, white mold, moisture and rapid foliage decline; photograph the soil line.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Limit splashing water and handling of visibly diseased plants; avoid relying on a leaf-only classifier for stem disorders.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Wet and humid conditions can encourage multiple stem pathogens; signs and diagnostic confirmation are needed. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
A collapsing seedling bed or rapidly spreading stem blight needs prompt specialist attention. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Dark spots on stems — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/stemsspots.html
- University of Minnesota Extension: Tomato: Stem rot at soil line — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/stemsrot.html
- University of Minnesota Extension: Early blight in tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- University of Minnesota Extension: Late blight of tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/late-blight
