# Event Layers in Ocean Drilling Core Images

Can a decision model catalog volcanic ash layers, lamination, and drilling disturbance in split-core photographs
from scientific ocean drilling (DSDP, ODP, IODP)?

Tested on two holes from IODP Expedition 346 (Japan Sea, 2013), with shipboard core descriptions and the VOLCORE
tephra database as labels.

## Result

* The direct question "Is there a volcanic ash layer?" ranks ash above chance (AUC 0.80) but cannot reach the
  shipboard describers' operating point at any threshold.
* Asking 39 small observable questions per 20 cm interval and training a small classifier on the answers works
  much better.
  - Trained on hole U1424A and frozen, it scores hole U1430A at AUC 0.93 and average precision 0.62 for ash,
    against 0.80 and 0.24 for the direct question.
  - The top 20% of ranked intervals hold 88% of the ash.
  - Probabilities stay calibrated on the new hole with no refitting (ECE 0.02).
* Drilling disturbance also transfers (AUC 0.89); lamination does not yet, for lack of training examples.
* Cost: $0.30–0.50 per hole; about $1.70 of API spending for the whole study.
* Working use: a cheap, calibrated screen that shows a reviewer where to look.

## Documents

* [Pilot Results](PILOT_RESULTS.md): every run, table, and figure, with commands to reproduce
* [Next Steps](NEXT_STEPS.md): open tests and questions
* [Brief](BRIEF.md): the original study design
* [Literature Review](LIT_REVIEW.md): prior work on automated core description and tephra detection

## Layout

* `scripts/`: tile rendering, API calls, scoring, attribute fitting, and the transfer test
* `results/`: scored outputs, tables, and figures (raw API responses are not committed)
* `data/`: downloaded images and labels, not committed; see `scripts/build_tiles.py` for sources
