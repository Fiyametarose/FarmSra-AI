---
title: 'Symptom triage: Black or brown spots on tomato fruit'
topic_id: expanded_symptom_tomato_black_fruit_spots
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
  title: 'Tomato: Spots on fruit'
  url: https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/fruitspots.html
- id: SRC2
  publisher: UC Statewide Integrated Pest Management Program
  title: Tomato fruit damage identification
  url: https://ipm.ucanr.edu/agriculture/tomato/general-pests-harvest-fruit-damage/
- id: SRC3
  publisher: UC Statewide Integrated Pest Management Program
  title: Tomato bacterial speck
  url: https://ipm.ucanr.edu/agriculture/tomato/bacterial-speck/
- id: SRC4
  publisher: University of Minnesota Extension
  title: Early blight in tomato and potato
  url: https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- id: SRC5
  publisher: University of Florida IFAS Extension
  title: Target Spot of Tomato in Florida
  url: https://ask.ifas.ufl.edu/publication/PP351
symptom_aliases: tomato fruit black spots, raised black specks, scabby spots tomato fruit, stem end
  dark leather, tomato black mold fruit
potential_model_classes:
- Bacterial spot
- Early blight
- Target spot
out_of_model_differentials:
- Bacterial speck
- Anthracnose
- Alternaria fruit rot
---

# Black or brown spots on tomato fruit

Educational differential for tomato crop health; not a laboratory diagnosis.

## Possible diseases and other causes [what]
Farmer question patterns and aliases: tomato fruit black spots, raised black specks, scabby spots tomato fruit, stem end dark leather, tomato black mold fruit. A reported symptom is not a confirmed disease. Multiple diseases, pests and noninfectious problems can share the same appearance. Possible explanations to consider (NOT a diagnosis or probability ranking):
1. **Bacterial speck** — tiny superficial slightly raised dark fruit spots. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
2. **Bacterial spot** — larger rough or corky fruit lesions. Image-model class: Tomato_Bacterial_spot
3. **Early blight** — dark leathery fruit lesions often toward stem attachment. Image-model class: Tomato_Early_blight
4. **Anthracnose** — sunken circular spots mainly on ripe fruit. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
5. **Alternaria fruit rot** — sunken lesions sometimes with black fuzzy mold. NOT among the current trained image-model classes; mention only as a possible alternative requiring examination.
6. **Target spot** — dark slightly sunken fruit flecks may enlarge into pitted lesions. Image-model class: Tomato__Target_Spot

## Symptoms and signs to compare [signs]
Main observed pattern: black or brown spots on tomato fruit. Look at the affected plant part, lesion size, margin, color, surface texture, whether there are rings or black dots, and whether the lower or upper leaves were first affected. The candidate descriptions above indicate what additional signs could distinguish alternatives. For visible symptoms alone, do not assign a probability, rank or certainty to a disease.

## Follow-up questions and checks [check]
Is the spot on the blossom end or stem end? Is fruit green or ripe? Is it a pin-sized raised dot, corky patch, concentric lesion or sunken rot? Check surrounding leaves and stems.
Ask the farmer for location of the symptom (leaf top/bottom, stem, fruit or tuber), approximate plant age, when it began, whether it spreads, recent weather at the field (not device GPS), and a clear close-up plus a whole-plant photo. If an answer changes the differential, explain why.

## Safe immediate practical actions [action]
Separate visibly rotting fruit from healthy harvested produce, sanitize handling surfaces and seek accurate identification before intervention.

## Prevention and integrated crop-care context [manage]
Common safe field practice: use clean hands/tools where practical, avoid prolonged leaf wetness when possible, avoid moving visibly diseased material between plots, and document symptoms before taking expensive actions. Distinguish infectious disease from pest damage and abiotic injury before choosing interventions. Healthy seed/seedlings, sanitation, scouting and appropriate crop conditions can reduce multiple common problems, but effectiveness varies by actual cause.

## Treatment and chemical decisions [treatment]
Do not prescribe a fungicide, bactericide, insecticide, active ingredient, product, dosage, application frequency or mixing rate from this symptom alone. Treatment depends on confirmed causal agent, crop stage, severity, local registration, resistance risks and qualified field advice. Viral disease, arthropod feeding and physiological disorders require different approaches; chemical disease treatments will not cure viruses or physiological problems. When treatment is appropriate, verify official local product labeling and seek a qualified agricultural extension professional.

## Field weather, location and disease risk [weather]
Wet or humid conditions may influence multiple fruit diseases, but fruit anatomy and lesion texture are more informative than weather alone. Use saved weather observations for the **registered crop location**, with observation time indicated. Weather recorded after diagnosis cannot be claimed as weather at the original infection time. Lack of weather should not prevent a cautious symptom differential.

## Monitoring, escalation and model limits [monitor]
Obtain extension or plant-pathology confirmation for widespread marketable-fruit losses. Record repeat images, affected plant count, change in lesion size, location within the plot, and any action already taken. A leaf-image model for a limited set of classes cannot exclude other causes outside those classes. If crop loss or chemical treatment is at stake, request field examination or diagnostic testing.

## References [references]
- University of Minnesota Extension: Tomato: Spots on fruit — https://apps.extension.umn.edu/garden/diagnose/plant/vegetable/tomato/fruitspots.html
- UC Statewide Integrated Pest Management Program: Tomato fruit damage identification — https://ipm.ucanr.edu/agriculture/tomato/general-pests-harvest-fruit-damage/
- UC Statewide Integrated Pest Management Program: Tomato bacterial speck — https://ipm.ucanr.edu/agriculture/tomato/bacterial-speck/
- University of Minnesota Extension: Early blight in tomato and potato — https://extension.umn.edu/agriculture/specialty-crops/vegetable-farming/disease-management/early-blight-in-tomato-and-potato
- University of Florida IFAS Extension: Target Spot of Tomato in Florida — https://ask.ifas.ufl.edu/publication/PP351
