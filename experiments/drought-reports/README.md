# Drought Condition Reports

This test examines whether a decision model can read public drought reports and identify which ones U.S. Drought Monitor authors should read first.
Each week, Drought Monitor authors review Condition Monitoring Observer Reports (CMOR): short notes from ranchers, farmers, extension agents, and residents about local conditions, collected by the National Drought Mitigation Center (NDMC) since 2018.
The volume of these reports has grown from about 2,000 in 2018 to more than 8,000 in 2024, and the reading is done by hand.
The test asks Gemini Decision 1 23 questions about the text of each report and checks the answers against three kinds of labels.

## Result (Run `r1`, November 2026)

Report text carried some information about whether a county's drought rating would worsen within four weeks, beyond what the current map already showed.
A baseline built from the current Drought Severity and Coverage Index (DSCI), its change over the previous four weeks, and the season reached an AUC of 0.72; adding the two direct questions raised it to 0.77, a gain of 0.05 (95% interval 0.02–0.08).
The most informative single answer was the response to "Does the report describe conditions more severe than the current rating suggests?"

| Early warning (2025–2026 test reports) | AUC | Average precision | ΔAUC versus baseline |
|---|---|---|---|
| Baseline: current Drought Monitor state | 0.72 (0.67–0.77) | 0.63 | n/a |
| Baseline + direct questions | 0.77 (0.73–0.81) | 0.71 | +0.05 (0.02–0.08) |
| Baseline + all 23 answers | 0.77 (0.73–0.81) | 0.71 | +0.05 (0.01–0.08) |
| Report answers only | 0.73 (0.69–0.77) | 0.65 | +0.01 (−0.04–0.07) |
| Direct "more severe than the map" alone, untrained | 0.71 (0.67–0.74) | 0.60 | −0.02 (−0.07–0.04) |

The direct severity question tracked each reporter's own seven-step rating (Spearman correlation 0.69; AUC 0.87 for "severely dry"), whereas a model trained on the other answers did worse (0.58 and 0.80).
For impacts, the model found what the text stated, but reporters check many impact boxes they never write about: when the text named an impact, the model answered yes 72–96% of the time (53% for dry wells), and when it did not, 1–6% of the time.
Only 6% of the reports that checked "burn ban," for instance, mentioned one in the text, which explains the low recall against the checkboxes.
The 3,000 reports cost $0.45 to process, or $0.00015 per report, and the full tables are in [results/r1_fit.md](results/r1_fit.md).

## Interpretation

Severity and impacts are familiar concepts, so the direct questions performed best, as in the [river-ice test](../river-ice/).
The early-warning gain is modest, but it is the most useful result, because a ranked list of the reports that say the map is behind would let authors read those reports first.
The relationship may also run partly in the other direction, since authors read these reports before changing the map, so some reports may contribute to the degradation they appear to predict; in either case, surfacing them sooner serves the same purpose.
The sample also has a limitation: people file reports mostly when conditions are dry (60% rate conditions as severely dry), so the reports are not a random draw of counties and weeks.

## Data

* Reports: the public ArcGIS layer behind the NDMC CMOR map (`CMOR_Unified_view`), which held 35,591 reports from 2018 to November 2026, each with free text, the reporter's dry-to-wet rating, and checkboxes for impacts.
* Sample: reports with at least 100 characters of text and a county, filed by 13 October 2026 so that four weeks of maps follow each one; 1,800 were drawn from 2018–2024 for training and 1,200 from 2025–2026 for testing.
* Drought Monitor: the weekly percent of each county's area in each category, from the NDMC data services API.
  The DSCI is D0 + 2·D1 + 3·D2 + 4·D3 + 5·D4 (percent area), on a scale of 0–500, and the label is a rise of 50 or more at any map in the four weeks after the report (42–45% of reports).
* Report text is not committed; [`scripts/fetch_data.py`](scripts/fetch_data.py) downloads it again.

## Method

Each report received one API call with 10 impact questions, 11 descriptors (such as pasture condition, recent rain, heat, worsening conditions, comparisons with past droughts, and financial stress), a seven-step severity score, and the question of whether conditions were more severe than the map, with the county's current category written into that question; [`scripts/decide_reports.py`](scripts/decide_reports.py) lists them all.
The trained models are a logistic regression for early warning and a ridge regression for severity, fit on 2018–2024 reports and scored on 2025–2026 reports.
Intervals are 95% bootstrap intervals over state-months.

## Reproduce

From this folder, with the repository's shared environment:

```sh
../../.venv/bin/python scripts/fetch_data.py
../../.venv/bin/python scripts/decide_reports.py run --max-usd 1.0
../../.venv/bin/python scripts/fit_reports.py
```

## Next Steps

* About a third of reports include photographs, so the same questions could be asked of image and text together.
* Scoring every report in a week would show whether the top-ranked reports precede degradations.
* Leads of 8 and 12 weeks would test whether reports add more where the map holds less information.
* Drought Monitor authors could confirm which questions they ask when reading reports.
