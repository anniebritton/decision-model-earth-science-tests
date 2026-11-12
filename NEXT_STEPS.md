# Next Steps

Tracker for the methods to try after the Gemini Decision 1 pilot on Hole U1424A.
See [Pilot Results](PILOT_RESULTS.md) for the baseline numbers every method must beat.

## Why Look Beyond the API

* The images carry signal: lamination AUC 0.89–0.91, ash AUC 0.78–0.80.
* The API cannot be trained, so calibration and thin-layer detection stay out of reach.
  - Miss rate at 0.5 is about 87–90% for ash; false discovery rate is 37–59%.
* A model trained on shipboard description labels fixes calibration and runs locally at near-zero cost.

## Status Key

* `[ ]` not started
* `[~]` in progress
* `[x]` done

## Recommended Order

### 1. Physical Property Classifier `[ ]`

* Gradient-boosted model per 20 cm interval on MS, GRA, NGR, and L*, with no images.
* Train on VCD and VOLCORE labels, holding out whole holes.
* Sets the floor that any image method must clear; MS peaks alone gave AUC 0.61.
* Effort: about a day; cost: free.

### 2. Frozen Image Embeddings and Linear Probe `[ ]`

* Embed tiles with a local pretrained vision model (DINOv2 or CLIP).
* Fit a logistic regression per layer type on shipboard labels.
* Expand training data to all Exp 346 holes on Zenodo; score by held-out hole.
* Most direct alternative to the API, calibrated by construction, local compute only.
* Run together with step 1 for a direct comparison against the U1424A API results.

### 3. Row-Profile Model for Thin Layers `[ ]`

* Average each pixel row of the line-scan into a color profile.
* Feed the profile plus MS and L* logs to a small 1D model that marks layer boundaries to the centimeter.
* Targets the thin tephra beds and turbidite bases the API missed.

### 4. Description Text Mining `[ ]`

* Extract IRD and turbidite mentions ("dropstone," "graded," "sharp base") from VCD and legacy comment fields.
* Standardize across DSDP, ODP, and IODP, building on eODP's structured data.
* Produces a catalog of what describers reported, which the image models can then audit.

### 5. Cheap Screen Plus Closer Look `[ ]`

* Rank every archive interval with step 2 or 3.
* Send only the top few percent of candidates to the Gemini API or a human reviewer.
* Keeps API cost negligible.

## Open Questions

* Label noise: human describers miss about 10% of tephra layers and over-call about 19%.
  - A hand-checked reference set of intervals will be needed to score any trained model fairly.
* Which hole to add for laminated sediment and for a pre-SHIL imaging regime.

## Deferred API Tests

* Reworded ash question as a separately registered `q2` version.
* Sections folded into three 50 cm columns.
* Whole-section probabilities scored against an independent reference.
