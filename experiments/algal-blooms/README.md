# Algal Blooms from Sentinel-2 Images

This test examines whether a decision model looking at Sentinel-2 satellite images can detect cyanobacteria blooms in western Lake Erie better than a standard chlorophyll index.
The model sees up to three views of a 6 km chip around a sampling station (natural color, red-edge false color, and the NDCI index drawn as an image), and its answers are checked against laboratory phycocyanin from NOAA's weekly boat sampling.
The baseline is NDCI (normalized difference chlorophyll index), a band ratio computed from the same pixels with no model.

![Four example chips in the three views the model saw, with the measured phycocyanin, NDCI and the model's P(bloom)](results/b1_examples.png)

## Result (Questions `b1`, December 2026)

The decision model did not beat NDCI on its own, and adding its answers to NDCI gave at most a small gain that this test cannot distinguish from none.
NDCI alone reached an AUC of 0.83 (95% interval 0.75–0.89) for phycocyanin above 10 µg/L on 202 station pairs from 37 scene dates.
Each added view helped the model: the direct question rose from 0.70 with natural color only, to 0.72 with the red-edge view, to 0.80 with the NDCI image as well.
The main runs made 840 calls for $0.27, including 51 repeated after 17 chips were redrawn; a fresh rerun is 789 calls, about $0.26.

Trained models are scored leave-one-year-out, and pooling their held-out years penalizes them relative to an untrained score such as NDCI, because their scale shifts from year to year.
The table therefore gives both the pooled AUC and the mean of the six per-year AUCs, which is the fairer comparison.

| Model | Pooled AUC (95% interval) | Within-year AUC (95% interval) | Within-year minus NDCI (95% interval) |
|---|---|---|---|
| NDCI | 0.83 (0.75–0.89) | 0.82 (0.75–0.89) | — |
| Calendar (fitted to 2012–2016) | 0.59 (0.46–0.71) | 0.67 (0.51–0.74) | −0.15 (−0.32 to −0.07) |
| Direct question, natural color | 0.70 (0.62–0.78) | 0.71 (0.62–0.82) | −0.11 (−0.22 to +0.01) |
| Direct question, plus red-edge | 0.72 (0.65–0.80) | 0.74 (0.66–0.83) | −0.08 (−0.14 to −0.01) |
| Direct question, all three views | 0.80 (0.73–0.87) | 0.81 (0.73–0.88) | −0.02 (−0.06 to +0.04) |
| Attributes, all three views (trained) | 0.79 (0.71–0.87) | 0.81 (0.72–0.90) | −0.01 (−0.08 to +0.06) |
| NDCI + attributes, natural color (trained) | 0.84 (0.77–0.91) | 0.86 (0.78–0.93) | +0.04 (−0.02 to +0.10) |
| NDCI + attributes, plus red-edge (trained) | 0.80 (0.72–0.88) | 0.82 (0.71–0.89) | −0.01 (−0.08 to +0.05) |
| NDCI + attributes, all three views (trained) | 0.82 (0.74–0.89) | 0.83 (0.74–0.91) | +0.00 (−0.06 to +0.07) |
| NDCI + direct question, all three views (trained) | 0.82 (0.75–0.89) | 0.83 (0.75–0.90) | +0.00 (−0.02 to +0.04) |

The one combination that pointed upward was NDCI plus the natural-color attributes.
It matched or beat NDCI in every year (2017: 0.95 to 0.97, 2018: 0.81 to 0.86, 2019: 0.81 to 0.81, 2020: 0.76 to 0.80, 2021: 0.71 to 0.78, 2022: 0.91 to 0.96), but its interval includes zero, it is the best of the four combinations with NDCI that were tried, and it did not hold on the buoy check.

The other label sets gave a similar picture.
On chlorophyll a above 20 µg/L, NDCI reached 0.88 within years, and the attributes with all three views reached 0.91 (difference +0.03, interval −0.02 to +0.11).
After removing pairs with hazy water (blue reflectance of 0.07 or more), NDCI reached 0.85 and NDCI plus the natural-color attributes 0.87 (+0.02, interval −0.04 to +0.08).
On the buoy readings from 2017–2018, with models trained on station pairs from the other years, NDCI reached 0.82 and NDCI plus the natural-color attributes 0.76 (−0.06, interval −0.28 to +0.09).
The full tables are in [results/b1_fit.md](results/b1_fit.md).

![Pooled and within-year AUC with 95% intervals for every model on the main label](results/b1_auc.png)

## Interpretation

With the NDCI image in view, the model mostly read the index back.
Its direct answer correlated with NDCI at 0.83 (Spearman), and the most predictive attributes were whether the index image looked teal, green, or yellow at the station (AUC 0.79) and whether the red-edge image showed pink patches (0.78) or pink water at the station (0.77).
Reading an index from a picture loses detail that the number keeps, so the answer could approach NDCI but not pass it.

With natural color alone, the model saw something partly different from NDCI (correlation 0.31) and still carried signal (AUC 0.70), mostly from a green tint, scum, streaks, and bright green water.
That independent signal is the only plausible source of a gain over NDCI, and the year-by-year results hint at one of a few hundredths of AUC, which would take several times more scene dates to confirm.

Bloom detection in Lake Erie is a problem that a band ratio already handles well.
Chlorophyll has a specific spectral signature that NDCI was designed to measure, so a general model looking at rendered images has little left to add at the scale of one station.

The examples show where the model and NDCI part ways.
On a hazy April day with no bloom, the model shown natural color said bloom (0.67), and the false-color views brought that down to 0.16.
On a dense bloom near the Maumee River mouth with land in view, the model with all three views was less sure (0.50) than with natural color alone (0.73), possibly because land is bright in the index image too.

## Related Work

[Narula (2026)](https://doi.org/10.3390/rs18132147) tested GPT-4o, GPT-5.5 and Claude Sonnet 4.6 on true-color Sentinel-2 scenes of the whole western basin of Lake Erie.
On 40 scenes labeled from NOAA bulletins and Cyanobacteria Index time series, the models at their best prompts called a bloom in 73–93% of the bloom-free scenes, and their F1 scores (0.69–0.75) fell below an always-bloom baseline (0.77).
Their written reasons showed them mistaking sediment plumes and river-mouth turbidity for algae.
A support vector machine on features from ten Sentinel-2 bands did best (accuracy 0.80, against 0.68 for the same model on RGB features), and a random forest on those features ranked NDCI among its top predictors.

This test differs from that one in five ways:

* The labels are laboratory phycocyanin at a sampling station, the kind of in situ check that paper calls for, rather than scene labels derived from a satellite index.
* The model sees a 6 km chip around one station rather than the whole basin, and it is a different model (Gemini Decision 1).
* The answers are probabilities scored by AUC, which measures how the model ranks bloom above non-bloom pairs and ignores any lean toward yes, so this test does not measure the false-positive rate that paper reports.
* False-color and index views were tested; that paper tested only true color and names false color as a limitation.
* NDCI from the same pixels is the baseline, and the model's answers are also scored in combination with it.

With natural color alone, the model here also ranked blooms weakly (AUC 0.70), and in one example it called a hazy, bloom-free April scene a bloom (0.67).
The red-edge and index views helped mostly by passing NDCI through to the model: its direct answer correlated with NDCI at 0.71 with the red-edge view and 0.83 with all three views, against 0.31 with natural color alone (Spearman).
That is consistent with the paper's argument that a three-channel image keeps less spectral information than a band ratio computed from the bands.
The two differ on how hard that limit is: given the index as an image, the model came within 0.02–0.03 AUC of NDCI, a gap this test cannot tell from zero.

## Labels and How They Could Be Wrong

* Laboratory phycocyanin measures cyanobacteria pigment in a surface water sample at one point.
  The satellite pixel covers 10–20 m, and the scene can be a day before or after the sample, while wind moves blooms within hours.
* Of the 202 station pairs within ±1 day of an overpass, 100 are same-day.
* Phycocyanin values written "bdl" (below detection) are kept as 0, so they count as no bloom.
* Buoy phycocyanin (YSI EXO2 fluorescence, relative units) is matched within ±60 minutes of the overpass, but it agrees only moderately with the laboratory values (Spearman 0.68 over 128 same-day matches), so it is scored as a separate label rather than pooled.
  Buoy positions are taken as the median coordinates of the boat station of the same name, not the surveyed mooring.
* The 10 µg/L threshold is a convenient split, not a health guideline.
  The microcystin toxin is measured too, but toxin and pigment do not always rise together.
* The scene classification band lets some haze through as clear.
  Hazy pairs are kept, since telling haze from a bloom is part of the task, and a haze-screened subset is scored as a check.
  The 0.07 blue-reflectance threshold was picked during the feasibility check, before any model answers were seen.

## Data

* Station labels: NOAA GLERL and CIGLR weekly boat sampling, western Lake Erie, NCEI accessions [0187718](https://www.ncei.noaa.gov/archive/accession/0187718) (2012–2018), [0209116](https://www.ncei.noaa.gov/archive/accession/0209116) (2019), [0254720](https://www.ncei.noaa.gov/archive/accession/0254720) (2020–2021), and [0292222](https://www.ncei.noaa.gov/archive/accession/0292222) (2022); methods in [Boegehold et al. (2023)](https://essd.copernicus.org/articles/15/3853/2023/).
* Buoy labels: moored buoys WE02, WE04, WE08 and WE13, NCEI accessions [0190201](https://www.ncei.noaa.gov/archive/accession/0190201), [0190729](https://www.ncei.noaa.gov/archive/accession/0190729), [0194301](https://www.ncei.noaa.gov/archive/accession/0194301) and [0194302](https://www.ncei.noaa.gov/archive/accession/0194302).
  Only 2017–2018 overlap the image archive; later buoy years are provisional and not in the NCEI archive.
* Images: Sentinel-2 Level-2A surface reflectance from the [Earth Search STAC catalog](https://earth-search.aws.element84.com/v1) on AWS open data.
  At this location the archive starts in 2017, so the 2012–2016 station data are used only to fit the calendar baseline.
* Licenses: NOAA data are in the public domain; the images contain modified Copernicus Sentinel data (2017–2022), free to use under the Copernicus data license.

## Method

* Pairs: each station-day from 2017 to 2022 is paired with a Sentinel-2 scene within ±1 day whose scene classification shows no cloud, cloud shadow, cirrus, or missing data in the 140 m around the station.
  This gave 202 of 855 station-days.
  Buoy pairs use the same test at the buoy, which gave 78 pairs; the 17 that share a site and overpass with a station pair are dropped, so the buoy check uses other images, which leaves 61 pairs from 23 scene dates.
* Chips: 6 km by 6 km at 10 m, with a white cross at the station, in three views drawn on fixed scales that are the same in every scene (see [`scripts/render_chips.py`](scripts/render_chips.py)).
* Arms: the model saw natural color only, natural color plus red-edge, or all three views, each view as a separate image introduced by a line of text that says what it shows.
* Questions: 9 natural-color attributes, 2 red-edge attributes, 3 index attributes, and 2 direct questions, listed in [`scripts/decide_blooms.py`](scripts/decide_blooms.py).
  They were written after looking at four example chips and one four-chip test call, and before any answers on the other chips were seen; those four chips remain in the data.
* Baselines: NDCI averaged over 130 m around the station, and a calendar curve fitted to the 2012–2016 station samples.
* Trained models: logistic regressions on the answers (and NDCI where named), scored leave-one-year-out with the penalty picked by an inner leave-one-year-out loop.
  Results are given both pooled over the held-out years and as the mean of per-year AUCs.
* Intervals: 95% bootstrap intervals over scene dates, resampled within each year, since stations sampled on one day share a scene; a resample in which any year loses all its blooms or all its non-blooms is redrawn, so every resample averages the same six years.
  CONTRIBUTING asks for clustering by the unit held out, which is the year here; with six years that gives too few clusters, so the intervals do not capture variation between years.

## Reproduce

From this folder, with the repository's shared environment:

```sh
../../.venv/bin/python scripts/fetch_labels.py       # about 28 MB from NCEI
../../.venv/bin/python scripts/match_scenes.py       # reads small windows of Sentinel-2 scenes from AWS
../../.venv/bin/python scripts/render_chips.py       # 263 chips, about 43 MB
../../.venv/bin/python scripts/decide_blooms.py run --max-usd 1.0
../../.venv/bin/python scripts/fit_blooms.py
../../.venv/bin/python scripts/figure_examples.py
```

`GEMINI_API_KEY` is read from the environment or from a `.env` file in this folder or the repository root.
API responses are cached in `results/raw/`, so reruns cost nothing.
The log also holds two probe calls on one chip, made while setting up the run.
Eight earlier test calls on four chips, made before this folder existed, cost $0.0007 and are not in `results/usage.csv`.

## Next Steps

* Score at the scale of the whole basin rather than single stations, where the spatial pattern a model can see (streaks, plumes, shoreline) may matter more than at one pixel.
* Test lakes where NDCI is weaker, such as small or turbid lakes, or where Sentinel-3 products are too coarse.
* Ask the model to sort NDCI's false positives (haze, land, sediment) rather than to detect blooms, and score whether that cleans the index.
* Add the 2019–2024 provisional buoy data from GLERL to grow the buoy label set.
