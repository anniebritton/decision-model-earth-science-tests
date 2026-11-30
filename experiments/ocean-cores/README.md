# Event Layers in Ocean Drilling Core Images

This test examines whether a decision model can catalog volcanic ash layers, lamination, and drilling disturbance in split-core photographs from scientific ocean drilling (DSDP, ODP, and IODP).
It uses two holes from IODP Expedition 346 (Japan Sea, 2013), with the shipboard visual core descriptions and the VOLCORE tephra database as labels.

## Result

Asked directly whether a 20 cm interval contains a volcanic ash layer, the model ranked ash above chance (AUC 0.80), but it could not reach the operating point of the shipboard describers at any threshold.
Asking 39 small, observable questions per interval and training a small classifier on the answers performed much better.
Trained on hole U1424A and then frozen, the classifier scored hole U1430A at an AUC of 0.93 and an average precision of 0.62 for ash, against 0.80 and 0.24 for the direct question; the top 20% of ranked intervals held 88% of the ash, and the probabilities remained calibrated on the new hole without refitting (expected calibration error 0.02).
Drilling disturbance also transferred (AUC 0.89), while lamination did not yet, for lack of training examples.
Each hole cost $0.30–0.50 to process, and the whole study cost $1.67 in API calls.
These results suggest that the model is most useful as an inexpensive, calibrated screen that shows a human reviewer where to look, rather than as a replacement for the describers.

## Documents

* [Pilot Results](PILOT_RESULTS.md): every run, table, and figure, with commands to reproduce them
* [Next Steps](NEXT_STEPS.md): open tests and questions
* [Brief](BRIEF.md): the original study design
* [Literature Review](LIT_REVIEW.md): prior work on automated core description and tephra detection

## Layout

* `scripts/`: tile rendering, API calls, scoring, attribute fitting, and the transfer test
* `results/`: scored outputs, tables, and figures (raw API responses are not committed)
* `data/`: downloaded images and labels, which are not committed; `scripts/fetch_data.py` downloads them from Zenodo (IODP Expedition 346) and PANGAEA (VOLCORE)
