# River Ice from USGS Gage Cameras

This test examines whether a decision model can flag ice-affected streamflow from the images of USGS stream-gage webcams.
River ice alters the relation between water level and discharge, so winter discharge at an ice-affected gage is unreliable until a hydrographer reviews the record and marks those days as estimated, often weeks later.
The USGS Hydrologic Imagery Visualization and Information System (HIVIS) now operates more than 1,000 webcams at gages, which raises the question of whether the camera images could provide a same-day ice flag.

![Camera P(ice) against gage-estimated periods at 12 sites](results/high_i1_timing.png)

## Result (Run `high_i1`, November 2026)

The direct question "Is ice present on the river or stream surface?" performed best, with a day-level AUC of 0.86 (95% interval 0.81–0.90), an accuracy of 0.80, and an expected calibration error of 0.07, all without training.
A classifier trained on 27 observable attributes (32 features once the multiple-choice answer is split out) performed worse on sites it had not seen (AUC 0.81), and the calendar alone reached 0.79, because ice-affected days cluster in midwinter.
The 2,553 images cost $0.78 to process, or $0.0003 per image with 29 questions.

| Model (day level, leave-one-site-out) | AUC | Average precision | Accuracy at 0.5 |
|---|---|---|---|
| Direct: ice present | 0.86 (0.81–0.90) | 0.79 | 0.80 |
| Direct: ice affecting flow | 0.85 (0.80–0.90) | 0.76 | 0.80 |
| Calendar only (trained) | 0.79 (0.73–0.84) | 0.71 | 0.75 |
| Attributes (trained) | 0.81 (0.75–0.87) | 0.70 | 0.79 |

The camera answer also tracked the timing of ice periods.
Of the 23 starts of an estimated period in the gage records, 16 had a camera transition within 14 days and 12 within 3 days, with a median offset of 0 days; of the 28 ends, 21 matched within 14 days and 13 within 3 days, with a median offset of +1 day.
Where the two disagreed, the camera usually saw border ice in early December before the gage record was affected, or lingering ice after the record had returned to normal.
The full tables are in [results/high_i1_fit.md](results/high_i1_fit.md) and [results/high_i1_timing.md](results/high_i1_timing.md).

## Interpretation

Ice is a familiar visual concept, so the direct question was already strong, and breaking it into observable attributes added nothing.
This result is the reverse of the [core-image test](../ocean-cores/), where the target (volcanic ash layers in sediment photographs) requires specialist knowledge that a general model lacks; with only 12 camera views to learn from, the attribute classifier here also appears to have picked up site-specific cues that did not transfer.

The label measures something different from what the camera sees, which limits any comparison.
The label records that the gage record was estimated, rather than that ice was visible, and hydrographers can measure flow under ice without estimating it.
Thief River (MN) demonstrates the problem: the camera shows a snow-covered channel all winter (mean P(ice) of 0.91 on estimated and normal days alike), while the record is estimated for only part of that time, and without this site the direct question reaches an AUC of 0.89.
In practical terms, the camera answer is a same-day ice flag, and where it disagrees with the estimated flag, it is often seeing real ice that did not affect the gage.

## Data

* Sites: northern HIVIS cameras installed before winter 2024–25 whose approved daily discharge record had at least 10 estimated and 10 normal days from December to March.
  Of the 188 qualifying sites, 14 were chosen with balanced shares of estimated days and at most 3 per state.
  Alsek River (AK) and Pecatonica River (WI) had no images that winter, which left 12 sites in Michigan, Minnesota, New York, Pennsylvania, and Wisconsin.
* Images: two per day, near 11:00 and 14:00 local time, at 720 px, from the public USGS NIMS image bucket.
* Labels: the qualifier `e` (estimated) on approved daily mean discharge, from the USGS legacy daily values service.
* Access: the NIMS API limits clients without a key (free signup at <https://api.waterdata.usgs.gov/signup/>), so the scripts list the public image bucket directly instead.
* License: USGS images and data are in the public domain.

## Method

Each image received one API call with 29 questions: 27 observable attributes (such as open water, reflections, an ice cover score, shore ice, slush texture, snow on the channel, an obscured lens, and a blocked view) and 2 direct questions, all listed in [`scripts/decide_ice.py`](scripts/decide_ice.py).
Trained models are logistic regressions scored leave-one-site-out, with the penalty chosen by an inner leave-one-site-out loop.
Day-level scores average the log-odds of each day's two images, and intervals are 95% bootstrap intervals over site-weeks.

## Reproduce

From this folder, with the repository's shared environment:

```sh
../../.venv/bin/python scripts/select_sites.py
../../.venv/bin/python scripts/fetch_images.py      # about 190 MB of images into data/
../../.venv/bin/python scripts/decide_ice.py run --max-usd 1.5
../../.venv/bin/python scripts/fit_ice.py
../../.venv/bin/python scripts/timing_ice.py
```

`GEMINI_API_KEY` is read from the environment or from a `.env` file in this folder.
API responses are cached in `results/raw/`, so reruns cost nothing.

## Next Steps

* A gold set of about 200 images hand-labeled for visible ice would separate model error from label error.
* A larger training set, drawn from the 188 qualifying sites, may allow the attribute classifier to generalize across camera views.
* Scoring hourly images around each transition would measure how quickly the camera detects ice formation and breakup.
