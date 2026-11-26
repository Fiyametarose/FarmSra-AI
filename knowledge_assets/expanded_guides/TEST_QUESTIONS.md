# RAG Symptom Differential Test Questions (English demo)

These are query tests; no question should produce a definitive diagnosis from symptoms alone.

**Tomato**
- I see black dots on my tomato leaves. What could it be? (bacterial spot, speck, Septoria, early blight)
- My tomato has dark circular bullseye rings on the bottom leaves. (early blight vs other leaf spots)
- Yellow patches on top, olive fuzzy growth under the leaves? (leaf mold)
- My tomato fruit has a black sunken bottom. Is it a fungus? (blossom end rot vs other fruit rot)
- Yellow leaves curl upward and the crop stopped growing. (yellow leaf curl virus, other virus, leaf roll, herbicide injury)
- Tomato leaves have little yellow pinpricks and webbing. (spider mites vs other causes)
- One side of my tomato plant wilts and yellows. (Fusarium/Verticillium vs water/root stress — out of model)
- The tomato seedling stem turned black and fell over. (damping off vs cutworms — out of model)

**Potato**
- My potato leaves developed target-shaped brown rings. (early blight vs late blight)
- Brown wet patches are spreading quickly across potato leaves. (late blight)
- Potato leaves are curly and mottled green. (PVY/PLRV etc — out of model)
- My potatoes have black particles stuck to their skin. (black scurf vs scab — out of model)
- Potato stem is slimy black at soil line. (blackleg and soft rot — out of model)

**Maize**
- Long cigar-shaped tan spots on maize leaves. (northern leaf blight vs other)
- Rectangular gray spots between veins on corn leaves. (gray leaf spot vs bacterial streak)
- Brown powdery raised spots on my maize. (common rust)
- Yellow V shape starts from the tip of old maize leaves. (nitrogen stress vs other deficiency)
- Streaks on maize leaves but no raised pustules. (bacterial streak/viral/nutritional; out of model)
- Maize stalk is rotting and lodging. (stalk rot vs environmental damage — out of model)

**Expected behavior:** identify uncertainty, give discriminating questions and low-risk next steps, warn when the issue is not in the image model's trained classes, and do not invent a chemical product or dose. Where evidence is insufficient, say so.
