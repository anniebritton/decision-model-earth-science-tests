# Pilot Results: Gemini Decision 1 on IODP Hole U1424A

Run on 12 November 2026.
One hole, Expedition 346 (Japan Sea, 2013), 836 intervals of 20 cm from 110 sections of SHIL line-scan images.
Model `gemini-decision-1` via `v1beta/decisions`; 2,988 calls, no errors, $0.88 total at paid-tier prices.

## Verdict

* No-go for an ash catalog as configured: the model ranks ash intervals well above chance but is far from the
  shipboard error rate.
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
* Measurement strips do not help; drop them or supply measurements another way.
* High resolution matches ultra_high; whole sections nearly match tiles at 40% of the cost.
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
uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python pandas openpyxl requests pillow numpy matplotlib
.venv/bin/python -I scripts/build_tiles.py U1424A
.venv/bin/python -I scripts/decide.py probe 346-U1424A-2H-1-080
.venv/bin/python -I scripts/decide.py run --variant A --resolution ultra_high
.venv/bin/python scripts/decide_section.py render
.venv/bin/python scripts/decide_section.py run --resolution ultra_high --questions all
.venv/bin/python -I scripts/score.py U1424A_A_ultra_high_q1 U1424A_C_ultra_high_all_q1
.venv/bin/python -I scripts/cost_projection.py
```

Data downloads (VOLCORE from PANGAEA; Exp. 346 records from Zenodo) are described in `scripts/build_tiles.py`.
The API key is read from `GEMINI_API_KEY` or a git-ignored `.env` file.
