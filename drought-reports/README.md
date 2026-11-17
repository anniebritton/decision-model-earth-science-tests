# Drought Condition Reports

Can a decision model read public drought reports and tell U.S. Drought Monitor authors which ones matter?

Each week, Drought Monitor authors read Condition Monitoring Observer Reports (CMOR): short notes from ranchers,
farmers, extension agents, and residents about local drought conditions, collected by the National Drought
Mitigation Center since 2018.
Volume has grown from about 2,000 reports in 2018 to more than 8,000 in 2024.
This test asks Gemini Decision 1 23 questions about each report's text and checks the answers three ways.

## Result (Run `r1`, November 2026)

* Early warning: report text predicts that a county's drought rating will worsen within 4 weeks,
  beyond what the current map shows.
  - Baseline (current Drought Severity and Coverage Index, its 4-week change, and season): AUC 0.72.
  - Baseline plus the two direct questions: AUC 0.77, a gain of 0.05 (95% interval 0.02–0.08).
  - The strongest single answer is "Does the report describe conditions more severe than the current rating?"
* Severity: the direct question tracks the reporter's own 7-step rating (Spearman 0.69; AUC 0.87 for "severely
  dry"); a model trained on the other answers does worse (0.58; 0.80).
* Impacts: the model finds what the text says, but reporters check many impact boxes they never write about.
  - When the text names an impact, the model says yes 72–96% of the time (53% for dry wells);
    when it does not, 1–6%.
  - Only 6% of reports that check "burn ban" mention it in the text, so recall against checkboxes is low.
* Cost: $0.45 for 3,000 reports, $0.00015 per report.

| Early warning (2025–2026 test reports) | AUC | Average precision | ΔAUC versus baseline |
|---|---|---|---|
| Baseline: current Drought Monitor state | 0.72 (0.67–0.77) | 0.63 | — |
| Baseline + direct questions | 0.77 (0.73–0.81) | 0.71 | +0.05 (0.02–0.08) |
| Baseline + all 23 answers | 0.77 (0.73–0.81) | 0.71 | +0.05 (0.01–0.08) |
| Report answers only | 0.73 (0.69–0.77) | 0.65 | +0.01 (−0.04–0.07) |
| Direct "more severe than the map" alone, untrained | 0.71 (0.67–0.74) | 0.60 | −0.02 (−0.07–0.04) |

Full tables: [results/r1_fit.md](results/r1_fit.md).

## Interpretation

* Severity and impacts are familiar concepts, and the direct questions are best, as in the [river-ice test](../river-ice/).
* The early-warning gain is modest but real, and it is the useful part: a ranked list of reports that say the map is
  behind would let authors read the important ones first.
* The reports may also cause the degradation they predict, since authors read them before changing the map.
  Either way, surfacing those reports sooner is the point.
* Reports are filed mostly when it is dry (60% rate conditions "severely dry"), so the sample is not a random
  draw of counties and weeks.

## Data

* Reports: the public ArcGIS layer behind the NDMC CMOR map (`CMOR_Unified_view`), 35,591 reports from 2018 to
  November 2026, with free text, the reporter's dry-to-wet rating, and checkboxes for impacts.
* Sample: reports with at least 100 characters of text and a county, filed by 13 October 2026 so that 4 weeks of
  maps follow; 1,800 drawn from 2018–2024 (training) and 1,200 from 2025–2026 (testing).
* Drought Monitor: weekly percent of county area in each category from the NDMC data services API.
  - DSCI = D0 + 2·D1 + 3·D2 + 4·D3 + 5·D4 (percent area), 0–500.
  - Label: DSCI rises by 50 or more at any map in the 4 weeks after the report (42–45% of reports).
* Report text is not committed; `scripts/fetch_data.py` downloads it again.

## Method

* One API call per report: 10 impact questions, 11 descriptors (pasture condition, recent rain, heat, worsening,
  comparisons with past droughts, financial stress), a 7-step severity score, and "more severe than the map?"
  with the county's current category written into that question.
  See [`scripts/decide_reports.py`](scripts/decide_reports.py).
* Trained models: logistic regression (early warning) and ridge regression (severity), fit on 2018–2024 and scored
  on 2025–2026.
* Intervals: 95% bootstrap over state-months.

## Reproduce

From this folder, with the shared environment at the repository root:

```sh
../.venv/bin/python scripts/fetch_data.py
../.venv/bin/python scripts/decide_reports.py run --max-usd 1.0
../.venv/bin/python scripts/fit_reports.py
```

## Next Steps

* Photos: about a third of reports include photos; ask the same questions of image and text together.
* Weekly ranking: score every report in a week and check whether the top-ranked ones precede degradations.
* Longer leads: 8 and 12 weeks, where the map has less information and reports may add more.
* Check with Drought Monitor authors which questions they actually ask when reading reports.
