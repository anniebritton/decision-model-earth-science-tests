# River Ice from USGS Gage Cameras

Can a decision model flag ice-affected streamflow from USGS stream-gage webcam images?

River ice breaks the relation between water level and flow, so winter discharge at a gage is unreliable until a
hydrographer marks it.
USGS runs more than 1,000 webcams at gages through its HIVIS network.
This pilot asks Gemini Decision 1 about each image and compares the answers with the gage record.

![Camera P(ice) against gage-estimated periods at 12 sites](results/high_i1_timing.png)

## Result (Run `high_i1`, November 2026)

* The direct question "Is ice present on the river or stream surface?" works best, with no training.
  - Day-level AUC 0.86 (95% interval 0.81–0.90), accuracy 0.80, expected calibration error 0.07.
* A classifier trained on 32 observable attributes does worse (AUC 0.81) when tested on sites it has not seen.
* The calendar alone reaches AUC 0.79, because ice-affected days cluster in midwinter.
* Timing of ice periods:
  - Of 23 starts of an ice-affected period in the gage record, 16 have a camera transition within 14 days,
    12 within 3 days, median offset 0 days.
  - Of 28 ends, 21 match within 14 days, 13 within 3 days, median offset +1 day.
  - The camera often sees border ice in early December before the gage record is affected,
    and at some sites sees lingering ice after the record returns to normal.
* Cost: $0.78 for 2,553 images, $0.0003 per image with 34 questions.

| Model (day level, leave-one-site-out) | AUC | Average precision | Accuracy at 0.5 |
|---|---|---|---|
| Direct: ice present | 0.86 (0.81–0.90) | 0.79 | 0.80 |
| Direct: ice affecting flow | 0.85 (0.80–0.90) | 0.76 | 0.80 |
| Calendar only (trained) | 0.79 (0.73–0.84) | 0.71 | 0.75 |
| Attributes (trained) | 0.81 (0.75–0.87) | 0.70 | 0.79 |

Full tables: [fit](results/high_i1_fit.md) and [timing](results/high_i1_timing.md).

## Interpretation

* Ice is a familiar visual concept, so the direct question is already strong.
  - Breaking the question into small observable attributes helped in the [core-image test](../ocean-cores/), where the target
    (volcanic ash layers in sediment photos) needs specialist knowledge.
  - Here it adds nothing, and with only 12 camera views the trained model picks up site-specific cues.
* The label is "the gage record was estimated," not "ice is visible."
  - Hydrographers can measure flow under ice without estimating.
  - Thief River (MN) shows a snow-covered channel all winter (mean P(ice) 0.91 on estimated and normal days alike),
    but its record is estimated for only part of that time. Without it, AUC is 0.89 for the direct question.
* Practical reading: the camera answer is a same-day ice flag, while the estimated flag is assigned weeks later
  during record review. Where the two disagree, the camera is often seeing real ice that did not affect the gage.

## Data

* Sites: northern HIVIS cameras installed before winter 2024–25 whose approved daily discharge has at least
  10 estimated and 10 normal days from December to March.
  - 188 sites qualify; 14 were chosen with balanced estimated shares, at most 3 per state.
  - Alsek River (AK) and Pecatonica River (WI) had no images that winter, leaving 12 in MI, MN, NY, PA, and WI.
* Images: two per day near 11:00 and 14:00 local time, 720 px, from the public USGS NIMS image bucket.
* Labels: USGS legacy daily values service, qualifier `e` (estimated) on approved daily mean discharge.
* The NIMS API rate-limits clients without a key (free signup at <https://api.waterdata.usgs.gov/signup/>);
  these scripts list the public image bucket directly instead.
* USGS images and data are public domain.

## Method

* One API call per image with 34 questions: 32 observable attributes (open water, reflections, ice cover score,
  shore ice, slush texture, snow on channel, lens obscured, view blocked, and so on) and 2 direct questions.
  See [`scripts/decide_ice.py`](scripts/decide_ice.py).
* Trained models are logistic regressions, scored leave-one-site-out, with the penalty chosen by an inner
  leave-one-site-out loop.
* Day level averages the log-odds of the day's two images.
* Intervals: 95% bootstrap over site-weeks.

## Reproduce

From this folder, with the repository's environment:

```sh
uv venv ../.venv && uv pip install --python ../.venv pandas numpy scikit-learn requests matplotlib pillow
../.venv/bin/python scripts/select_sites.py
../.venv/bin/python scripts/fetch_images.py      # about 190 MB of images into data/
../.venv/bin/python scripts/decide_ice.py run --max-usd 1.5
../.venv/bin/python scripts/fit_ice.py
../.venv/bin/python scripts/timing_ice.py
```

`GEMINI_API_KEY` is read from the environment or a `.env` file in this folder.
API responses are cached in `results/raw/`, so reruns cost nothing.

## Next Steps

* Gold set: hand-label about 200 images for visible ice, to separate model error from label error.
* More sites: 188 qualify; a larger training set may let the attribute model generalize across camera views.
* Earlier warning: score the direct question hourly around transitions to measure how quickly ice is detected.
