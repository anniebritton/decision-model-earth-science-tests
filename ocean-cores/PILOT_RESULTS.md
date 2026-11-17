# Pilot Results: Gemini Decision 1 on IODP Hole U1424A

Run on 12 November 2026.
One hole, Expedition 346 (Japan Sea, 2013), 836 intervals of 20 cm from 110 sections of SHIL line-scan images.
Model `gemini-decision-1` via `v1beta/decisions`; 2,988 calls, no errors, $0.88 total at paid-tier prices.

## Verdict

* No-go for an ash catalog as configured, confirmed by the re-score below with no threshold dependence: at the
  shipboard false discovery rate (19%) the model recovers only 3–13% of ash intervals.
* Possible use as a screen: reviewing the top-ranked 20% of intervals catches about half of the ash (0.56 for A
  ultra_high), against 0.31 for magnetic susceptibility alone.
* Go for continued testing: the signal is real and cheap, and question wording, image layout, and lamination remain
  untested.
* Cost does not constrain the project: a full archive pass costs roughly $40–$800 depending on setup.

## Setups

* A: 20 cm tile, image plus cm ruler, 7 questions per tile
* B: as A, plus magnetic susceptibility, GRA density, and L* strips beside the image
* C: whole 150 cm section as one image, 20 cm depth bands labeled in the margin, questions asked per band
* Protocol files: `data/interim/render_protocol_r1.json` and `results/raw/<run>/_protocol.json`

## References

* Ash: VOLCORE (103 intervals), split into discrete beds (principal lithology "tephra", 94 intervals) and ash-bearing
  mud only ("tephra rich clay", 10 intervals); scored against discrete beds
* Lamination, bioturbation, clasts, disturbance, lithology: the Exp. 346 visual core description (DESClogik)
* VOLCORE and the VCD agree on ash in 825 of 836 intervals, since VOLCORE was built from the VCD; they are not
  independent references

## Results

| Setup | Resolution | USD per hole | Ash AUC | Within-section AUC | Lamination AUC | Disturbance AUC | Bioturbation ρ |
|---|---|---|---|---|---|---|---|
| A tiles | ultra_high | 0.26 | 0.80 | 0.75 | 0.91 | 0.77 | 0.54 |
| A tiles | high | 0.17 | 0.80 | — | 0.88 | 0.76 | — |
| B tiles + strips | ultra_high | 0.27 | 0.80 | — | 0.87 | 0.74 | — |
| C whole section | ultra_high | 0.10 | 0.78 | 0.74 | 0.89 | 0.82 | 0.63 |
| C whole section, ash only | low | 0.02 | 0.78 | 0.72 | — | — | — |
| Magnetic susceptibility peak only | — | 0 | 0.61 | — | — | — | — |

* Within-section AUC ranks intervals against others in the same section, ruling out a model that only flags ash-rich
  cores.
* Raw probabilities sit low: ash intervals average 0.25–0.38 and clean intervals 0.16–0.23.
* Platt recalibration with whole cores held out brings ECE to 0.01–0.03, but at a 0.5 threshold the model still misses
  87–90% of ash intervals, and 37–59% of flagged intervals are false.
  Shipboard describers miss about 10% of layers and over-report about 19% (Mahony et al. 2014).
* Thin ash is not the weak point: on tiles, ash under 1 cm scores highest (mean 0.44) and ash over 5 cm lowest (0.27),
  likely because thick beds here are dark and mud-like.
* P(ash) barely tracks magnetic susceptibility peaks (Spearman ρ ≈ 0.14), and magnetic susceptibility alone separates
  ash poorly (AUC 0.61) in this hole.
* Lithology fails: the model calls nearly everything clay and never diatom ooze.
  Diatom ooze and clay look alike in this hole; shipboard teams separate them with smear slides, so this question is not
  answerable from images.
* Clasts: only 4 positive intervals, too few to score.
* Lamination: only 22 positive intervals; promising but needs a hole with more laminated sediment.

## Re-Score With Confidence Intervals

Full tables: [`results/rescore.md`](results/rescore.md); precision-recall plot: `results/rescore_pr.png`.
Produced by `scripts/rescore.py` from the committed per-tile CSVs, with no API calls.

* Method
  - 95% intervals from a cluster bootstrap over sections (2,000 replicates), since neighboring intervals correlate.
  - Paired differences use shared replicates, so setups are compared on the same resampled data.
  - Human benchmark from Mahony et al. (2014): false discovery rate 0.19, recall 0.90.
  - The 0.19 operating point is also chosen out of fold, on whole cores held out, to avoid an optimistic threshold.
* Ash against discrete beds (826 intervals, 94 positive, base rate 0.11)
  - AUC 0.80 (0.74–0.85) for A ultra_high; 0.78 (0.73–0.83) for C low, ash only.
  - Average precision 0.38 (0.29–0.48) for A ultra_high and 0.39 for C ultra_high, against a base rate of 0.11.
  - Recall at false discovery rate 0.19: 0.03 (A ultra_high) to 0.13 (C ultra_high); out of fold 0.02–0.12.
  - False discovery rate at recall 0.90: about 0.81 for every setup, barely below the 0.89 from flagging everything.
  - Recall when reviewing the top 20%: 0.48–0.56 for the model, 0.31 (0.21–0.40) for magnetic susceptibility.
  - The model beats magnetic susceptibility by ΔAUC 0.20 (0.13–0.28).
  - No setup differs from another in AUC: high versus ultra_high, strips versus none, and whole section versus
    tiles all have intervals spanning zero.
  - C low, ash only loses average precision against C ultra_high: −0.08 (−0.16 to −0.00).
* Lamination (22 positive): AUC 0.91 (0.82–0.99) for A ultra_high, but average precision 0.39 (0.08–0.71).
  - Strips slightly hurt: ΔAUC −0.04 (−0.10 to −0.00).
* Disturbance (30 positive): whole sections beat tiles, ΔAUC 0.05 (0.01–0.10); average precision 0.52 against 0.26.
* Reading
  - The no-go does not hinge on the 0.5 threshold: no threshold reaches the human operating point.
  - Ranking is good enough to prioritize review, not to replace it.
  - The human benchmark counts layers on re-examination, while this counts 20 cm intervals against labels that
    contain describer error, so the comparison is approximate in both directions.

## Attribute Features (Run `a1`)

Full tables: [`results/U1424A_A_high_a1_fit.md`](results/U1424A_A_high_a1_fit.md).
Produced by `scripts/decide_attributes.py` (API, $0.30 for 836 tiles) and `scripts/fit_attributes.py` (local).

* Method
  - 39 observable questions per 20 cm tile at high resolution: band color and thickness, contacts, grading, grit,
    specks, pods, burrows, host color, cracks, smearing, image quality, plus the original direct ash question.
  - Answers become features for an L2 logistic regression; every prediction is leave-one-core-out, with the penalty
    picked by an inner leave-one-core-out loop.
* Ash against discrete beds
  - Attributes raise average precision from 0.38 to 0.48: Δ +0.10 (0.03–0.17).
  - Recall at false discovery rate 0.19 rises from 0.05 to 0.15; recall in the top 20% from 0.56 to 0.64.
  - AUC barely moves: 0.80 to 0.82, Δ +0.02 (−0.01 to 0.06).
  - Lightness and magnetic susceptibility alone: AUC 0.68; adding them to the attributes adds nothing.
  - Strongest attributes: crumbly texture, light specks, sharp base, irregular base, lighter band.
  - Still far from the shipboard operating point.
* Lamination: attributes plus the direct question plus lightness and magnetic susceptibility reach AUC 0.93
  (0.86–0.97) and average precision 0.45, against 0.88 and 0.24; with 22 positives, the gain is not yet significant.
* Disturbance: no gain over the direct question (AUC 0.76).
* The direct ash question asked inside the 39-question call returned exactly the same probabilities as in the
  7-question run, confirming that answers are deterministic and independent of the other questions asked.
* Caveat: the attributes were written after viewing this hole's worst errors, so the gain needs confirming on a
  different hole before it counts.

## Transfer to a Second Hole (U1430A)

Full tables: [`results/transfer_U1424A_to_U1430A.md`](results/transfer_U1424A_to_U1430A.md).
Produced by `scripts/transfer_attributes.py`; API cost $0.48 for 1,331 tiles.

* Setup
  - U1430A is a different site in the southern Japan Sea (Ulleung Basin), with 72 discrete ash intervals in 1,317.
  - Classifiers trained on every U1424A tile, then frozen: no refitting or recalibration on U1430A.
  - Reference: leave-one-core-out within U1430A, the best case with local labels.
* Ash: the transfer holds and grows.
  - Frozen attribute model: AUC 0.93 (0.89–0.96), average precision 0.62 (0.49–0.75), against 0.80 and 0.24 for the
    direct question; Δ average precision +0.38 (0.27–0.49).
  - Top 20% of intervals hold 88% of the ash (79–95%), against 61% for the direct question.
  - Probabilities stay calibrated with no local fitting: ECE 0.02, mean p 0.05 against a base rate of 0.05.
  - Within 0.02 AUC of the same-hole model (0.95), so U1424A labels carry over almost fully.
  - Recall at false discovery rate 0.19 is about 0.42 but unstable (interval 0.00–0.64).
  - U1430A ash is thicker (38% of beds over 5 cm, against 15%) and more often white (17 beds, against 3), which
    explains part of the jump from U1424A; the direct question scores AUC 0.80 on both holes, so the gain over it is
    not just an easier hole.
* Disturbance: the frozen model reaches AUC 0.89 (0.85–0.92) and stays calibrated (ECE 0.008).
* Lamination: does not transfer.
  - U1424A had only 22 laminated intervals; U1430A has 244 (base rate 0.18).
  - The frozen model underpredicts (mean p 0.02) and ranks worse (AUC 0.83) than the single `laminae` answer (0.88).
  - Trained within U1430A it matches that single answer (AUC 0.87), so lamination needs more training examples.

## Cost

| Resolution | Image tokens | Tokens per 20 cm tile, 7 questions |
|---|---|---|
| low | 270 | 1,204 |
| medium | 546 | 1,480 |
| high | 1,100 | 2,034 |
| ultra_high | 2,184 | 3,118 |

* Image tokens are fixed per resolution setting regardless of pixel count, so cost scales with the number of images.
* Each question adds about 110 tokens; answers are independent of which other questions are asked.
* Measurement strips add about 60 tokens.
* Whole-section requests: about 2,150 image tokens plus 110 per question; 9,700 tokens for 56 questions.
* Archive projection (upper bound ~2.5M intervals, from ~330,000 sections):
  - Tiles: ~$300 (low) to ~$780 (ultra_high)
  - Whole sections, 7 questions per band: ~$260 at ultra_high
  - Whole sections, ash only, low resolution: ~$40
* Throughput: 0.5–2.5 s per call; free tier allows 50,000 tokens per minute, Tier 1 allows 1,000,000.

## Lessons for the Protocol

* VOLCORE mixes discrete beds with ash-bearing mud; score them separately.
* Measurement strips do not help ash and slightly hurt lamination; drop them or supply measurements another way.
* High resolution matches ultra_high, and whole sections match tiles at 40% of the cost, within bootstrap intervals.
* Whole sections detect drilling disturbance better than tiles.
* Drop the lithology question for biosiliceous versus terrigenous mud.
* Expect to recalibrate every probability against held-out cores.

## Next Tests

* Reword the ash question for the observed appearance (light gray and white vitric beds, dark scoria) and compare, as a
  separately registered question version.
* Fold each section into three 50 cm columns to make the image near-square, at the same per-section cost.
* Repeat on a hole with abundant laminated sediment, and on a pre-SHIL expedition to test imaging-era drift.
* Score whole-section probabilities against a second, independent reference (for example, re-described intervals) to
  avoid scoring against the same describers VOLCORE inherits.

## Reproduce

```sh
# From this folder, with the shared environment at the repository root (see the top-level README)
uv pip install --python ../.venv openpyxl
../.venv/bin/python -I scripts/build_tiles.py U1424A
../.venv/bin/python -I scripts/decide.py probe 346-U1424A-2H-1-080
../.venv/bin/python -I scripts/decide.py run --variant A --resolution ultra_high
../.venv/bin/python scripts/decide_section.py render
../.venv/bin/python scripts/decide_section.py run --resolution ultra_high --questions all
../.venv/bin/python -I scripts/score.py U1424A_A_ultra_high_q1 U1424A_C_ultra_high_all_q1
../.venv/bin/python -I scripts/cost_projection.py
../.venv/bin/python -I scripts/rescore.py
../.venv/bin/python scripts/decide_attributes.py run --resolution high
../.venv/bin/python scripts/fit_attributes.py
../.venv/bin/python -I scripts/build_tiles.py U1430A
../.venv/bin/python scripts/decide_attributes.py run --hole U1430A --resolution high
../.venv/bin/python scripts/transfer_attributes.py U1424A U1430A
```

Data downloads (VOLCORE from PANGAEA; Exp. 346 records from Zenodo) are described in `scripts/build_tiles.py`.
The API key is read from `GEMINI_API_KEY` or a git-ignored `.env` file.
