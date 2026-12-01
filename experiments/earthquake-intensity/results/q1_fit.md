# Earthquake Intensity Results (Run `q1`)

Passages answered: 4326 of 4326.
Event-towns named with their state: 486; with at least one passage describing the earthquake there: 263.
Intervals are 95% bootstrap intervals that resample whole earthquakes, except where a table has fewer than 5 earthquakes; there they resample towns within each earthquake and are too narrow.

## Towns by Earthquake

| Earthquake | Label source code | Towns | MMI range |
|---|---|---|---|
| 1886-charleston | B | 125 | 2–10 |
| 1906-san-francisco | S | 55 | 3–11 |
| 1915-pleasant-valley | W | 6 | 2–8 |
| 1916-north-carolina | W | 10 | 3–6 |
| 1916-alabama | W | 9 | 2–6 |
| 1917-missouri | W | 4 | 3–6 |
| 1918-san-jacinto | W | 11 | 2–9 |
| 1925-charlevoix | C | 11 | 2–5 |
| 1925-montana | C | 12 | 4–8 |
| 1929-grand-banks | U | 4 | 3–5 |
| 1933-long-beach | U | 8 | 3–9 |
| 1935-timiskaming | U | 5 | 4–5 |
| 1944-cornwall-massena | U | 2 | 4–4 |
| 1959-hebgen-lake | U | 1 | 7–7 |

## Q1: Does the Text Reproduce the Label?

### All earthquakes

263 towns, 14 earthquakes.

| Method | Spearman (95% interval) | MAE | Within ±1 | AUC for MMI ≥ VI |
|---|---|---|---|---|
| Direct: highest MMI among passages describing the town | 0.66 (0.52 to 0.74) | 1.15 | 0.74 | 0.82 |
| Direct: mean MMI over those passages, weighted by P(describes) | 0.65 (0.48 to 0.76) | 1.17 | 0.70 | 0.81 |
| Attributes: ridge on 16 answers, earthquake left out | 0.61 (0.39 to 0.75) | 1.19 | 0.67 | 0.81 |
| Keyword baseline on the same passages | 0.35 (0.21 to 0.48) | 1.63 | 0.56 | 0.65 |
| IPE: magnitude and distance, other earthquakes | 0.71 (0.54 to 0.85) | 1.28 | 0.65 | 0.86 |
| Distance only, same earthquake's other towns (optimistic) (260 towns) | 0.73 (0.56 to 0.85) | 1.00 | 0.78 | 0.86 |

Difference in Spearman, direct (highest) minus IPE: -0.06 (95% interval -0.28 to 0.05).

Difference in MAE, IPE minus direct (highest): 0.13 (95% interval -0.30 to 0.28).

### 1886 Charleston

125 towns, 1 earthquake. Intervals resample towns, because there are too few earthquakes to resample.

| Method | Spearman (95% interval) | MAE | Within ±1 | AUC for MMI ≥ VI |
|---|---|---|---|---|
| Direct: highest MMI among passages describing the town | 0.56 (0.41 to 0.68) | 1.08 | 0.78 | 0.75 |
| Direct: mean MMI over those passages, weighted by P(describes) | 0.47 (0.32 to 0.60) | 1.08 | 0.75 | 0.68 |
| Attributes: ridge on 16 answers, earthquake left out | 0.45 (0.28 to 0.60) | 1.10 | 0.69 | 0.67 |
| Keyword baseline on the same passages | 0.43 (0.26 to 0.60) | 1.18 | 0.67 | 0.71 |
| IPE: magnitude and distance, other earthquakes | 0.47 (0.32 to 0.59) | 1.37 | 0.62 | 0.72 |
| Distance only, same earthquake's other towns (optimistic) | 0.45 (0.30 to 0.57) | 1.02 | 0.78 | 0.72 |

### 1906 San Francisco

55 towns, 1 earthquake. Intervals resample towns, because there are too few earthquakes to resample.

| Method | Spearman (95% interval) | MAE | Within ±1 | AUC for MMI ≥ VI |
|---|---|---|---|---|
| Direct: highest MMI among passages describing the town | 0.54 (0.25 to 0.75) | 1.19 | 0.75 | 0.76 |
| Direct: mean MMI over those passages, weighted by P(describes) | 0.52 (0.23 to 0.75) | 1.34 | 0.67 | 0.77 |
| Attributes: ridge on 16 answers, earthquake left out | 0.54 (0.29 to 0.74) | 1.36 | 0.60 | 0.83 |
| Keyword baseline on the same passages | 0.16 (-0.11 to 0.40) | 2.65 | 0.33 | 0.55 |
| IPE: magnitude and distance, other earthquakes | 0.68 (0.50 to 0.81) | 1.35 | 0.60 | 0.86 |
| Distance only, same earthquake's other towns (optimistic) | 0.55 (0.32 to 0.71) | 1.15 | 0.69 | 0.78 |

### The 12 earthquakes with labels from observer and questionnaire reports

83 towns, 12 earthquakes.

| Method | Spearman (95% interval) | MAE | Within ±1 | AUC for MMI ≥ VI |
|---|---|---|---|---|
| Direct: highest MMI among passages describing the town | 0.58 (0.35 to 0.73) | 1.24 | 0.67 | 0.84 |
| Direct: mean MMI over those passages, weighted by P(describes) | 0.60 (0.33 to 0.81) | 1.20 | 0.65 | 0.86 |
| Attributes: ridge on 16 answers, earthquake left out | 0.58 (0.22 to 0.77) | 1.20 | 0.70 | 0.89 |
| Keyword baseline on the same passages | 0.37 (0.08 to 0.54) | 1.64 | 0.53 | 0.67 |
| IPE: magnitude and distance, other earthquakes | 0.80 (0.64 to 0.88) | 1.10 | 0.71 | 0.98 |
| Distance only, same earthquake's other towns (optimistic) (80 towns) | 0.80 (0.57 to 0.88) | 0.86 | 0.86 | 0.96 |

## Q2: Does the Text Add to Magnitude and Distance?

* Partial correlation: Spearman partial correlation of text (highest MMI) and label given the IPE.
* Within earthquakes: the same, also given earthquake indicators, so only differences between towns of one earthquake count.
* Prediction: MAE of linear models trained on the other earthquakes; the gain is recalibrated IPE minus IPE + text.
* The newspaper-compiled row has 2 earthquakes, so its intervals resample towns.

| Towns | n | Partial correlation (95%) | Within earthquakes (95%) | MAE, recalibrated IPE | MAE, IPE + text | Gain (95%) |
|---|---|---|---|---|---|---|
| All | 263 | 0.42 (0.18 to 0.48) | 0.40 (0.13 to 0.46) | 1.24 | 1.06 | 0.18 (0.03 to 0.35) |
| Newspaper-compiled labels (1886, 1906) | 180 | 0.46 (0.34 to 0.59) | 0.46 (0.33 to 0.58) | 1.38 | 1.15 | 0.23 (0.17 to 0.30) |
| Observer and questionnaire labels (12 earthquakes) | 83 | 0.25 (0.04 to 0.50) | 0.19 (-0.03 to 0.52) | 0.94 | 0.86 | 0.08 (-0.05 to 0.19) |

IPE bias (mean IPE minus label) for earthquakes with at least 5 towns:

* 1886-charleston: -1.17
* 1906-san-francisco: -0.77
* 1915-pleasant-valley: -0.34
* 1916-alabama: -0.22
* 1916-north-carolina: +0.14
* 1918-san-jacinto: -0.94
* 1925-charlevoix: +0.06
* 1925-montana: -1.39
* 1933-long-beach: -0.98
* 1935-timiskaming: -0.88

## Paired Differences

Difference in Spearman between two methods on the same towns, with its 95% interval from 20,000 draws.
The newspaper-compiled rows have 2 earthquakes, so their intervals resample towns and are too narrow.

| Towns | Comparison | Difference (95% interval) |
|---|---|---|
| All | Direct (highest) minus attributes | 0.05 (-0.04 to 0.16) |
| All | Direct (highest) minus keyword baseline | 0.31 (0.12 to 0.48) |
| Newspaper-compiled labels (1886, 1906) | Direct (highest) minus IPE | 0.02 (-0.08 to 0.13) |
| Newspaper-compiled labels (1886, 1906) | Direct (highest) minus attributes | 0.02 (-0.05 to 0.09) |
| Newspaper-compiled labels (1886, 1906) | Direct (highest) minus keyword baseline | 0.34 (0.21 to 0.47) |
| Observer and questionnaire labels (12 earthquakes) | Direct (highest) minus IPE | -0.22 (-0.40 to -0.01) |
| Observer and questionnaire labels (12 earthquakes) | Direct (highest) minus attributes | 0.00 (-0.08 to 0.17) |
| Observer and questionnaire labels (12 earthquakes) | Direct (highest) minus keyword baseline | 0.21 (0.08 to 0.43) |

Observer and questionnaire labels, direct (highest) minus IPE with one earthquake left out at a time: -0.25 to -0.14.

## Error by Labeled Intensity

Mean estimate minus label, all 263 towns. Grouping by the label produces some of this pattern for any noisy estimate.

| Label | Towns | Direct (highest) | Attributes | Keyword | IPE |
|---|---|---|---|---|---|
| 2 | 11 | +2.63 | +2.86 | +2.09 | +1.52 |
| 3 | 22 | +1.59 | +1.43 | +0.73 | +0.76 |
| 4 | 37 | +1.11 | +0.31 | +0.03 | -0.10 |
| 5 | 87 | +0.74 | +0.04 | -0.11 | -0.66 |
| 6 | 29 | -0.13 | -0.60 | -1.10 | -1.37 |
| 7 | 21 | -0.48 | -1.10 | -1.76 | -1.92 |
| 8 | 40 | -0.69 | -1.56 | -2.17 | -2.03 |
| 9 | 10 | -0.42 | -1.42 | -1.90 | -2.35 |
| 10 | 4 | -1.62 | -2.51 | -3.25 | -4.19 |
| 11 | 2 | -1.42 | -2.65 | -3.00 | -4.20 |

Of the 33 towns labeled II–III, 21 have a direct estimate that rounds to 4–6, 21 have an IPE estimate that does, and 14 are in both groups.
Mean error over all towns: direct (highest) +0.43, IPE -0.90.

IPE training rows (other earthquakes, same side of 105° W):

* 1886-charleston: east, 23,209 rows
* 1906-san-francisco: west, 64,612 rows
* 1915-pleasant-valley: west, 65,987 rows
* 1916-north-carolina: east, 23,209 rows
* 1916-alabama: east, 23,209 rows
* 1917-missouri: east, 23,209 rows
* 1918-san-jacinto: west, 65,987 rows
* 1925-charlevoix: east, 23,025 rows
* 1925-montana: west, 65,904 rows
* 1929-grand-banks: east, 23,057 rows
* 1933-long-beach: west, 65,817 rows
* 1935-timiskaming: east, 23,208 rows
* 1944-cornwall-massena: east, 22,985 rows
* 1959-hebgen-lake: west, 65,126 rows
