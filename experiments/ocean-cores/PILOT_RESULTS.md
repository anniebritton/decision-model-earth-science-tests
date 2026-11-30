# Pilot Results: Gemini Decision 1 on IODP Hole U1424A

The pilot was run on 12 November 2026 on a single hole from Expedition 346 (Japan Sea, 2013),
divided into 836 intervals of 20 cm drawn from 110 sections of SHIL line-scan images.
It used the model `gemini-decision-1` through `v1beta/decisions` and made 2,988 calls with no errors,
at a total cost of $0.88 at paid-tier prices.

## Verdict

As configured, the model is a no-go for an ash catalog, and the re-score with confidence intervals confirms that this
verdict does not depend on the threshold: at the shipboard false discovery rate (19%), the model recovers only 3–13% of
ash intervals.
The model may still serve as a screen, since reviewing the top-ranked 20% of intervals catches about half of the ash
(0.56 for A ultra_high), against 0.31 for magnetic susceptibility alone.
Continued testing is a go, because the signal is real and cheap, while question wording, image layout, and lamination
remain untested.
Cost does not constrain the project, as a full archive pass costs roughly $40–$800 depending on setup.

## Setups

* A: 20 cm tile, image plus cm ruler, 7 questions per tile
* B: as A, plus magnetic susceptibility, GRA density, and L* strips beside the image
* C: whole 150 cm section as one image, 20 cm depth bands labeled in the margin, questions asked per band
* Protocol files: `data/interim/render_protocol_r1.json` and `results/raw/<run>/_protocol.json`

## References

* Ash: VOLCORE (103 intervals), split into discrete beds (principal lithology "tephra", 94 intervals) and ash-bearing
  mud only ("tephra rich clay", 10 intervals); scored against discrete beds
* Lamination, bioturbation, clasts, disturbance, lithology: the Exp. 346 visual core description (DESClogik)

VOLCORE and the VCD agree on ash in 825 of 836 intervals, since VOLCORE was built from the VCD, so the two are not
independent references.

## Results

| Setup | Resolution | USD per hole | Ash AUC | Within-section AUC | Lamination AUC | Disturbance AUC | Bioturbation ρ |
|---|---|---|---|---|---|---|---|
| A tiles | ultra_high | 0.26 | 0.80 | 0.75 | 0.91 | 0.77 | 0.54 |
| A tiles | high | 0.17 | 0.80 | — | 0.88 | 0.76 | — |
| B tiles + strips | ultra_high | 0.27 | 0.80 | — | 0.87 | 0.74 | — |
| C whole section | ultra_high | 0.10 | 0.78 | 0.74 | 0.89 | 0.82 | 0.63 |
| C whole section, ash only | low | 0.02 | 0.78 | 0.72 | — | — | — |
| Magnetic susceptibility peak only | — | 0 | 0.61 | — | — | — | — |

Within-section AUC ranks each interval against others in the same section, which rules out a model that only flags
ash-rich cores.
Raw probabilities sit low, with ash intervals averaging 0.25–0.38 and clean intervals 0.16–0.23.
Platt recalibration with whole cores held out brings ECE to 0.01–0.03; however, at a 0.5 threshold the model still
misses 87–90% of ash intervals, and 37–59% of the intervals it flags are false.
Shipboard describers, by comparison, miss about 10% of layers and over-report about 19% (Mahony et al. 2014).

Thin ash is not the weak point: on tiles, ash under 1 cm scores highest (mean 0.44) and ash over 5 cm lowest (0.27),
likely because thick beds in this hole are dark and mud-like.
P(ash) barely tracks magnetic susceptibility peaks (Spearman ρ ≈ 0.14), and magnetic susceptibility alone separates
ash poorly (AUC 0.61) in this hole.

Lithology fails, as the model calls nearly everything clay and never diatom ooze.
Diatom ooze and clay look alike in this hole, and shipboard teams separate them with smear slides, so this question is
not answerable from images.
Clasts, with only 4 positive intervals, were too few to score, while lamination, with only 22 positive intervals, is
promising but needs a hole with more laminated sediment.

## Re-Score With Confidence Intervals

Full tables are in [`results/rescore.md`](results/rescore.md), and the precision-recall plot is in
`results/rescore_pr.png`; both were produced by `scripts/rescore.py` from the committed per-tile CSVs, with no API calls.

The 95% intervals come from a cluster bootstrap over sections (2,000 replicates), since neighboring intervals correlate,
and paired differences use shared replicates so that setups are compared on the same resampled data.
The human benchmark is taken from Mahony et al. (2014), with a false discovery rate of 0.19 and a recall of 0.90.
The 0.19 operating point is also chosen out of fold, on whole cores held out, to avoid an optimistic threshold.

Scored against discrete beds (826 intervals, 94 positive, base rate 0.11), ash reaches an AUC of 0.80 (0.74–0.85) for
A ultra_high and 0.78 (0.73–0.83) for C low, ash only.
Average precision is 0.38 (0.29–0.48) for A ultra_high and 0.39 for C ultra_high, against a base rate of 0.11.
Recall at a false discovery rate of 0.19 ranges from 0.03 (A ultra_high) to 0.13 (C ultra_high), or 0.02–0.12 out of
fold, while the false discovery rate at a recall of 0.90 is about 0.81 for every setup, barely below the 0.89 obtained
from flagging everything.
When the top 20% of intervals are reviewed, recall is 0.48–0.56 for the model and 0.31 (0.21–0.40) for magnetic
susceptibility, and the model beats magnetic susceptibility by ΔAUC 0.20 (0.13–0.28).
No setup differs from another in AUC, since the intervals for high versus ultra_high, strips versus none, and whole
section versus tiles all include zero.
C low, ash only does, however, lose average precision against C ultra_high: −0.08 (−0.16 to −0.00).

Lamination (22 positive) reaches an AUC of 0.91 (0.82–0.99) for A ultra_high, but its average precision is
0.39 (0.08–0.71), and strips slightly hurt it, with ΔAUC −0.04 (−0.10 to −0.00).
For disturbance (30 positive), whole sections beat tiles by ΔAUC 0.05 (0.01–0.10), with an average precision of 0.52
against 0.26.

The no-go does not hinge on the 0.5 threshold, since no threshold reaches the human operating point.
In essence, the ranking is good enough to prioritize review rather than to replace it.
The comparison with the human benchmark is approximate in both directions, because that benchmark counts layers on
re-examination, while this analysis counts 20 cm intervals against labels that contain describer error.

## Attribute Features (Run `a1`)

Full tables are in [`results/U1424A_A_high_a1_fit.md`](results/U1424A_A_high_a1_fit.md); they were produced by
`scripts/decide_attributes.py` (API, $0.30 for 836 tiles) and `scripts/fit_attributes.py` (local).

The run asked 39 observable questions per 20 cm tile at high resolution, covering band color and thickness, contacts,
grading, grit, specks, pods, burrows, host color, cracks, smearing, and image quality, plus the original direct ash
question.
The answers become features for an L2 logistic regression in which every prediction is leave-one-core-out, with the
penalty picked by an inner leave-one-core-out loop.

For ash against discrete beds, the attributes raise average precision from 0.38 to 0.48, a Δ of +0.10 (0.03–0.17).
Recall at a false discovery rate of 0.19 rises from 0.05 to 0.15, and recall in the top 20% rises from 0.56 to 0.64,
while AUC barely moves, from 0.80 to 0.82 (Δ +0.02, −0.01 to 0.06).
Lightness and magnetic susceptibility alone reach an AUC of 0.68, and adding them to the attributes adds nothing.
The strongest attributes are crumbly texture, light specks, sharp base, irregular base, and lighter band, although the
attribute model remains far from the shipboard operating point.

For lamination, the attributes combined with the direct question, lightness, and magnetic susceptibility reach an AUC of
0.93 (0.86–0.97) and an average precision of 0.45, against 0.88 and 0.24; with 22 positives, however, the gain is not
yet significant.
Disturbance shows no gain over the direct question (AUC 0.76).

The direct ash question, asked inside the 39-question call, returned exactly the same probabilities as in the
7-question run, which confirms that answers are deterministic and independent of the other questions asked.
One caveat applies to these gains: the attributes were written after viewing this hole's worst errors, so the
improvement needs confirming on a different hole before it counts.

## Transfer to a Second Hole (U1430A)

Full tables are in [`results/transfer_U1424A_to_U1430A.md`](results/transfer_U1424A_to_U1430A.md); they were produced by
`scripts/transfer_attributes.py` at an API cost of $0.48 for 1,331 tiles.

U1430A is a different site in the southern Japan Sea (Ulleung Basin), with 72 discrete ash intervals in 1,317.
The classifiers were trained on every U1424A tile and then frozen, with no refitting or recalibration on U1430A, and the
reference is leave-one-core-out within U1430A, which represents the best case with local labels.

For ash, the transfer holds and the gain grows.
The frozen attribute model reaches an AUC of 0.93 (0.89–0.96) and an average precision of 0.62 (0.49–0.75), against
0.80 and 0.24 for the direct question, a Δ average precision of +0.38 (0.27–0.49).
The top 20% of intervals hold 88% of the ash (79–95%), against 61% for the direct question, and probabilities stay
calibrated with no local fitting (ECE 0.02, mean p 0.05 against a base rate of 0.05).
The frozen model also comes within 0.02 AUC of the same-hole model (0.95), so U1424A labels carry over almost fully.
Recall at a false discovery rate of 0.19 is about 0.42, but this estimate is unstable (interval 0.00–0.64).
U1430A ash is thicker (38% of beds over 5 cm, against 15%) and more often white (17 beds, against 3), which explains
part of the jump from U1424A; however, the direct question scores AUC 0.80 on both holes, so the gain over it does not
simply reflect an easier hole.

Disturbance also transfers, as the frozen model reaches an AUC of 0.89 (0.85–0.92) and stays calibrated (ECE 0.008).

Lamination does not transfer.
U1424A had only 22 laminated intervals, whereas U1430A has 244 (base rate 0.18), and the frozen model both
underpredicts (mean p 0.02) and ranks worse (AUC 0.83) than the single `laminae` answer (0.88).
Trained within U1430A, the model matches that single answer (AUC 0.87), so lamination needs more training examples.

## Cost

| Resolution | Image tokens | Tokens per 20 cm tile, 7 questions |
|---|---|---|
| low | 270 | 1,204 |
| medium | 546 | 1,480 |
| high | 1,100 | 2,034 |
| ultra_high | 2,184 | 3,118 |

Image tokens are fixed per resolution setting regardless of pixel count, so cost scales with the number of images.
Each question adds about 110 tokens, answers are independent of which other questions are asked, and measurement
strips add about 60 tokens.
Whole-section requests use about 2,150 image tokens plus 110 per question, or 9,700 tokens for 56 questions.

The archive projection assumes an upper bound of ~2.5M intervals, from ~330,000 sections:

* Tiles: ~$300 (low) to ~$780 (ultra_high)
* Whole sections, 7 questions per band: ~$260 at ultra_high
* Whole sections, ash only, low resolution: ~$40

Throughput is 0.5–2.5 s per call; the free tier allows 50,000 tokens per minute, and Tier 1 allows 1,000,000.

## Lessons for the Protocol

* VOLCORE mixes discrete beds with ash-bearing mud, so the two should be scored separately.
* Measurement strips do not help ash and slightly hurt lamination, so they should be dropped or the measurements
  supplied another way.
* Within bootstrap intervals, high resolution matches ultra_high, and whole sections match tiles at 40% of the cost.
* Whole sections detect drilling disturbance better than tiles.
* The lithology question for biosiliceous versus terrigenous mud should be dropped.
* Every probability should be expected to need recalibration against held-out cores.

## Next Tests

* Reword the ash question for the observed appearance (light gray and white vitric beds, dark scoria) and compare the
  results, registering the new wording as a separate question version.
* Fold each section into three 50 cm columns to make the image near-square, at the same per-section cost.
* Repeat the pilot on a hole with abundant laminated sediment, and on a pre-SHIL expedition to test imaging-era drift.
* Score whole-section probabilities against a second, independent reference (for instance, re-described intervals) to
  avoid scoring against the same describers VOLCORE inherits.

## Reproduce

```sh
# From this folder, with the shared environment at the repository root (see the top-level README)
../../.venv/bin/python -I scripts/fetch_data.py U1424A U1430A
../../.venv/bin/python -I scripts/build_tiles.py U1424A
../../.venv/bin/python -I scripts/decide.py probe 346-U1424A-2H-1-080
../../.venv/bin/python -I scripts/decide.py run --variant A --resolution ultra_high
../../.venv/bin/python scripts/decide_section.py render
../../.venv/bin/python scripts/decide_section.py run --resolution ultra_high --questions all
../../.venv/bin/python -I scripts/score.py U1424A_A_ultra_high_q1 U1424A_C_ultra_high_all_q1
../../.venv/bin/python -I scripts/cost_projection.py
../../.venv/bin/python -I scripts/rescore.py
../../.venv/bin/python scripts/decide_attributes.py run --resolution high
../../.venv/bin/python scripts/fit_attributes.py
../../.venv/bin/python -I scripts/build_tiles.py U1430A
../../.venv/bin/python scripts/decide_attributes.py run --hole U1430A --resolution high
../../.venv/bin/python scripts/transfer_attributes.py U1424A U1430A
```

`scripts/fetch_data.py` downloads VOLCORE from PANGAEA and the Expedition 346 images and records from Zenodo, about 1.4 GB in all.
The API key is read from `GEMINI_API_KEY` or a git-ignored `.env` file at the repository root or in this folder.
