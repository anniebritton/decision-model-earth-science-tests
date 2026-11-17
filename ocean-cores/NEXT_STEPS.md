# Next Steps

Tracker for event-layer detection with Gemini Decision 1 on IODP core images.
See [Pilot Results](PILOT_RESULTS.md) for every number cited here.

## Where Things Stand

As of 13 November 2026, after two holes from Expedition 346 and about $1.70 of API spending.

* Asking the API directly ("is there ash?") ranks ash above chance (AUC 0.80) but cannot reach the human operating
  point at any threshold.
* Asking 39 small observable questions per tile and training a small classifier on the answers works much better.
  - Trained on U1424A and frozen, it scores U1430A at AUC 0.93 and average precision 0.62 for ash, against 0.80 and
    0.24 for the direct question.
  - The top 20% of ranked intervals hold 88% of the ash.
  - Probabilities stay calibrated on the new hole with no local fitting (ECE 0.02).
  - Cost: $0.30–0.50 per hole.
* Drilling disturbance also transfers (AUC 0.89); lamination does not yet, for lack of training examples.
* Still short of shipboard describers: at their 19% false discovery rate, the model finds about 42% of ash against
  their roughly 90%.
* Working use case: a cheap, calibrated screen that tells a human reviewer where to look.

## Status Key

* `[ ]` not started
* `[~]` in progress
* `[x]` done

## Immediate Next Steps

### 1. Train on Two Holes, Test on a Third Exp 346 Site `[ ]`

* Train on U1424A plus U1430A, freeze, and score a third site (for example U1423B, 126 VOLCORE layers).
* Shows whether more training data narrows the gap to describers and whether lamination starts to transfer.
* Cost: about $0.50 and a 1 GB image download.
* Commands follow the U1430A pattern in [Pilot Results](PILOT_RESULTS.md#reproduce).

### 2. Test an Older Imaging Era `[ ]`

* Run the frozen classifier on a pre-SHIL expedition (ODP line-scan or scanned film photographs).
* The deciding test for archive-wide use: catalogs will show false jumps wherever the imaging system changes.
* Needs an access route for older images and labels; Zenodo coverage of pre-IODP expeditions is unchecked.

### 3. Geologist Review of Disagreements `[ ]`

* Build a review sheet of the top 30–40 false positives and 30–40 worst misses from both holes.
* Separates model errors from describer errors (some flagged U1424A intervals look like undescribed ash).
* Seeds the gold reference set (step 4).

### 4. Gold Reference Set `[ ]`

* About 400–600 intervals across three or four expeditions spanning film, ODP line-scan, and SHIL imaging.
* Two people re-examine each interval independently, sampled by model score so hard cases are covered.
* Needed because VOLCORE and the VCD agree on 825 of 836 intervals and are not independent references.

### 5. Freeze the Attribute Set Before More Tuning `[ ]`

* The `a1` questions were written after viewing U1424A errors; register any change as `a2` and score it only on
  holes not yet seen.
* Candidate additions: per-band depth questions in 2 cm steps for layer positions and thicknesses.

## Later

* Frozen image embeddings and a linear probe (DINOv2 or CLIP), as a local, API-free comparison.
* Physical-property classifier on MS, GRA, NGR, and L*; lightness and MS alone reach only AUC 0.68 for ash.
* Description text mining for IRD and turbidites, the only label source for them at archive scale.
* Smear-slide photomicrographs, where archived, for glass-shard confirmation of tephra.
* Row-profile model for centimeter-scale boundaries, needed for layer counts and thicknesses.

## Done

* `[x]` Re-score the pilot with bootstrap intervals and precision-recall (`scripts/rescore.py`).
  - The ash no-go for the direct question holds at any threshold.
* `[x]` Attribute questions as features on U1424A (`scripts/decide_attributes.py`, `scripts/fit_attributes.py`).
  - Ash average precision 0.38 to 0.48.
* `[x]` Transfer test, U1424A to U1430A (`scripts/transfer_attributes.py`).
  - Ash AUC 0.93, average precision 0.62, calibrated.

## Open Questions

* Label noise: human describers miss about 10% of tephra layers and over-call about 19%.
* Framing: the plan has moved from training-free to supervised models on top of API answers; decide this explicitly.
* Ages: event frequency through time needs an age-depth model per hole (Neptune, eODP ages).
* Normalization: counts must account for core recovery, sedimentation rate, and drilling gaps.
* Depth registration: image lengths match curated lengths within about 1 cm in most U1424A sections; tile-boundary
  tolerance is unchecked.
* Missing data sources: XRF scanner data, X-ray images, Chikyu CT.
* Overlap with SIGNALS is unchecked.

## Deferred API Tests

* Labeled example images in the prompt (in-context examples).
* Sections folded into three 50 cm columns.
* Whole-section attribute questions, which detected disturbance better than tiles in the pilot.
