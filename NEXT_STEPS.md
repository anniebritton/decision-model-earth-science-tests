# Next Steps

Tracker for the methods to try after the Gemini Decision 1 pilot on Hole U1424A.
See [Pilot Results](PILOT_RESULTS.md) for the baseline numbers every method must beat.

## Why Look Beyond the API

* The images carry signal: ash AUC 0.80 (0.74–0.85), lamination AUC 0.91 (0.82–0.99).
* Ranking falls short of the human operating point at any threshold.
  - At a 19% false discovery rate the API recovers only 3–13% of ash intervals.
* The API cannot be trained on the shipboard labels, so this gap cannot be closed by fitting.
* A trained model learns from those labels directly and runs locally at near-zero cost.

## Status Key

* `[ ]` not started
* `[~]` in progress
* `[x]` done

## Done

### Re-Score the Pilot With Confidence Intervals `[x]`

* `scripts/rescore.py`: section-cluster bootstrap, precision-recall, human-rate operating points.
* Outcome: the ash no-go holds; top-20% review catches about half of the ash; setups do not differ in AUC.
* Whole sections beat tiles for drilling disturbance.

### Attribute Questions as Features `[x]`

* 39 observable questions per tile, fed to a small classifier trained on shipboard labels; $0.30 per hole.
* Outcome: ash average precision 0.38 to 0.48, recall at FDR 0.19 from 0.05 to 0.15; AUC unchanged.
* Attributes were designed on this hole, so confirm on a second hole (for example another Exp 346 site) next.

### Transfer Test on U1430A `[x]`

* Classifiers trained on U1424A, frozen, scored on U1430A ($0.48).
* Ash transfers: AUC 0.93, average precision 0.62, 88% of ash in the top 20%, calibrated (ECE 0.02).
* Disturbance transfers (AUC 0.89); lamination does not, for lack of training examples (22).
* Next: train on both holes, test on a third site, and on a pre-SHIL expedition for imaging-era drift.

## Recommended Order

### 0. Gold Reference Set `[ ]`

* About 400–600 intervals across three or four expeditions spanning film, ODP line-scan, and SHIL imaging.
* Two people re-examine each interval independently.
* Sample stratified by model score so hard cases are covered.
* Needed because VOLCORE and the VCD agree on 825 of 836 intervals and are not independent references.
* Every later comparison (API, probes, physical properties, imaging-era drift) is scored against it.

### 1. Physical Property Classifier `[ ]`

* Gradient-boosted model per 20 cm interval on MS, GRA, NGR, and L*, with no images.
* Train on VCD and VOLCORE labels, holding out whole holes.
* Sets the floor that any image method must clear; MS peaks alone gave AUC 0.60 (0.53–0.67).
* Effort: about a day; cost: free.

### 2. Frozen Image Embeddings and Linear Probe `[ ]`

* Embed tiles with a local pretrained vision model (DINOv2 or CLIP).
* Fit a logistic regression per layer type on shipboard labels.
* Train on Exp 346 holes, but test generalization by holding out whole expeditions and imaging eras.
* Most direct alternative to the API, calibrated by construction, local compute only.
* Run together with step 1 for a direct comparison against the U1424A API results.

### 3. Description Text Mining `[ ]`

* Extract IRD and turbidite mentions ("dropstone," "graded," "sharp base") from VCD and legacy comment fields.
* Standardize across DSDP, ODP, and IODP, building on eODP and LILY.
* The only realistic source of labels for IRD and turbidites at archive scale, and a deliverable in its own right.

### 4. Cheap Screen Plus Closer Look `[ ]`

* Rank every archive interval with step 2.
* Send only the top-ranked candidates to the Gemini API or a human reviewer.
* The pilot supports this use: the top 20% of API-ranked intervals hold about half of the ash.

### 5. Row-Profile Model for Layer Boundaries `[ ]`

* Average each pixel row of the line-scan into a color profile.
* Feed the profile plus MS and L* logs to a small 1D model that marks layer boundaries to the centimeter.
* Lower priority: thin ash was not the weak point (ash under 1 cm scored highest).
* Still needed later for layer counts and thicknesses, which 20 cm intervals cannot give.

## Open Questions

* Label noise: human describers miss about 10% of tephra layers and over-call about 19%.
* Framing: the plan has moved from training-free to supervised models; decide this explicitly.
* Ages: event frequency through time needs an age-depth model per hole (Neptune, eODP ages).
* Normalization: counts must account for core recovery, sedimentation rate, and drilling gaps.
* Depth registration: VCD depths versus image offsets, and tolerance at tile boundaries, are unchecked.
* Scope: lamination is the strongest signal and may be the best layer type to lead with.
* Missing data sources: XRF scanner data, X-ray images, Chikyu CT.
* Overlap with SIGNALS is unchecked.

## Deferred API Tests

* Labeled example images in the prompt (in-context examples), which the 256K-token request limit allows.
* Reworded ash question as a separately registered `q2` version.
* Sections folded into three 50 cm columns.
