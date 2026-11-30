# Next Steps

This tracker covers event-layer detection with Gemini Decision 1 on IODP core images, and every number cited here comes
from [Pilot Results](PILOT_RESULTS.md).

## Where Things Stand

This status reflects the work through 13 November 2026, after two holes from Expedition 346 and about $1.70 of API
spending.

Asking the API directly ("is there ash?") ranks ash above chance (AUC 0.80) but cannot reach the human operating point
at any threshold.
Asking 39 small observable questions per tile and training a small classifier on the answers works much better: trained
on U1424A and frozen, the classifier scores U1430A at an AUC of 0.93 and an average precision of 0.62 for ash, against
0.80 and 0.24 for the direct question.
The top 20% of ranked intervals hold 88% of the ash, probabilities stay calibrated on the new hole with no local fitting
(ECE 0.02), and the approach costs $0.30–0.50 per hole.

Drilling disturbance also transfers (AUC 0.89), although lamination does not yet, for lack of training examples.
The model remains short of shipboard describers, since at their 19% false discovery rate it finds about 42% of ash
against their roughly 90%.
The working use case is therefore a cheap, calibrated screen that tells a human reviewer where to look.

## Status Key

* `[ ]` not started
* `[~]` in progress
* `[x]` done

## Immediate Next Steps

### 1. Train on Two Holes, Test on a Third Exp 346 Site `[ ]`

The classifier would be trained on U1424A plus U1430A, frozen, and used to score a third site (for instance U1423B,
with 126 VOLCORE layers).
This test would show whether more training data narrows the gap to describers and whether lamination starts to
transfer.
It costs about $0.50 and a 1 GB image download, and the commands follow the U1430A pattern in
[Pilot Results](PILOT_RESULTS.md#reproduce).

### 2. Test an Older Imaging Era `[ ]`

The frozen classifier would be run on a pre-SHIL expedition (ODP line-scan or scanned film photographs).
This is the deciding test for archive-wide use, because catalogs will show false jumps wherever the imaging system
changes.
The test needs an access route for older images and labels, and Zenodo coverage of pre-IODP expeditions is unchecked.

### 3. Geologist Review of Disagreements `[ ]`

A review sheet would collect the top 30–40 false positives and the 30–40 worst misses from both holes.
The review separates model errors from describer errors (some flagged U1424A intervals look like undescribed ash) and
seeds the gold reference set (step 4).

### 4. Gold Reference Set `[ ]`

The gold reference set would contain about 400–600 intervals across three or four expeditions that span film, ODP
line-scan, and SHIL imaging.
Two people would re-examine each interval independently, with intervals sampled by model score so that hard cases are
covered.
The set is needed because VOLCORE and the VCD agree on 825 of 836 intervals and are not independent references.

### 5. Freeze the Attribute Set Before More Tuning `[ ]`

The `a1` questions were written after viewing U1424A errors, so any change should be registered as `a2` and scored only
on holes not yet seen.
Candidate additions include per-band depth questions in 2 cm steps for layer positions and thicknesses.

## Later

* Frozen image embeddings and a linear probe (DINOv2 or CLIP), as a local, API-free comparison.
* A physical-property classifier on MS, GRA, NGR, and L*, given that lightness and MS alone reach only AUC 0.68 for ash.
* Description text mining for IRD and turbidites, the only label source for them at archive scale.
* Smear-slide photomicrographs, where archived, for glass-shard confirmation of tephra.
* A row-profile model for centimeter-scale boundaries, needed for layer counts and thicknesses.

## Done

* `[x]` Re-score the pilot with bootstrap intervals and precision-recall (`scripts/rescore.py`).
  - The ash no-go for the direct question holds at any threshold.
* `[x]` Attribute questions as features on U1424A (`scripts/decide_attributes.py`, `scripts/fit_attributes.py`).
  - Ash average precision rose from 0.38 to 0.48.
* `[x]` Transfer test, U1424A to U1430A (`scripts/transfer_attributes.py`).
  - Ash AUC 0.93, average precision 0.62, calibrated.

## Open Questions

* Label noise: human describers miss about 10% of tephra layers and over-call about 19%.
* Framing: the plan has moved from training-free to supervised models on top of API answers, and this shift should be
  decided explicitly.
* Ages: event frequency through time needs an age-depth model per hole (Neptune, eODP ages).
* Normalization: counts must account for core recovery, sedimentation rate, and drilling gaps.
* Depth registration: image lengths match curated lengths within about 1 cm in most U1424A sections, but tile-boundary
  tolerance is unchecked.
* Missing data sources: XRF scanner data, X-ray images, Chikyu CT.
* Overlap with SIGNALS is unchecked.

## Deferred API Tests

* Labeled example images in the prompt (in-context examples).
* Sections folded into three 50 cm columns.
* Whole-section attribute questions, which detected disturbance better than tiles in the pilot.
