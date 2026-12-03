# Forecast Pilot (Questions `f1n`)

## All Forecast Pairs

162 pairs, 82 above 10 µg/L next week, 29 scene dates.

| Model | Pooled AUC (95% interval) | Within-year AUC (95% interval) | Within-year minus reference (95% interval) |
|---|---|---|---|
| Neighborhood NDCI (trained) | 0.68 (0.60–0.74) | 0.73 (0.66–0.82) | — |
| NDCI today | 0.66 (0.58–0.74) | 0.70 (0.60–0.78) | -0.04 (-0.11 to +0.02) |
| Phycocyanin today (measured) | 0.75 (0.68–0.81) | 0.75 (0.64–0.81) | +0.02 (-0.10 to +0.06) |
| Direct forecast question | 0.74 (0.67–0.79) | 0.77 (0.70–0.82) | +0.03 (-0.02 to +0.06) |
| Neighborhood NDCI + forecast answers (trained) | 0.69 (0.62–0.75) | 0.74 (0.67–0.81) | +0.01 (-0.04 to +0.04) |
| Neighborhood NDCI + phycocyanin today (trained) | 0.69 (0.61–0.75) | 0.72 (0.60–0.79) | -0.02 (-0.11 to +0.02) |
| Neighborhood NDCI + phycocyanin today + forecast answers (trained) | 0.72 (0.66–0.77) | 0.75 (0.68–0.82) | +0.02 (-0.06 to +0.08) |
| Neighborhood NDCI + b1 answers, three views (trained) | 0.70 (0.62–0.78) | 0.72 (0.65–0.80) | -0.02 (-0.06 to +0.03) |

## Pairs Below 10 µg/L Today (a Bloom Must Form)

87 pairs, 27 above 10 µg/L next week, 24 scene dates.

| Model | Pooled AUC (95% interval) | Within-year AUC (95% interval) | Within-year minus reference (95% interval) |
|---|---|---|---|
| Neighborhood NDCI (trained) | 0.57 (0.47–0.65) | 0.55 (0.41–0.72) | — |
| NDCI today | 0.48 (0.36–0.60) | 0.48 (0.32–0.66) | -0.07 (-0.22 to +0.07) |
| Phycocyanin today (measured) | 0.48 (0.40–0.59) | 0.45 (0.34–0.62) | -0.10 (-0.27 to +0.06) |
| Direct forecast question | 0.67 (0.56–0.74) | 0.63 (0.54–0.77) | +0.08 (-0.01 to +0.23) |
| Neighborhood NDCI + forecast answers (trained) | 0.63 (0.54–0.71) | 0.60 (0.47–0.72) | +0.05 (-0.12 to +0.17) |
| Neighborhood NDCI + phycocyanin today (trained) | 0.48 (0.35–0.61) | 0.49 (0.35–0.66) | -0.06 (-0.23 to +0.06) |
| Neighborhood NDCI + phycocyanin today + forecast answers (trained) | 0.63 (0.53–0.72) | 0.63 (0.53–0.77) | +0.08 (-0.04 to +0.21) |
| Neighborhood NDCI + b1 answers, three views (trained) | 0.62 (0.50–0.71) | 0.57 (0.45–0.66) | +0.02 (-0.15 to +0.16) |

## Single NDCI Features, No Training

| Feature | Pooled AUC | Within-year AUC |
|---|---|---|
| ndci | 0.66 | 0.70 |
| ndci_p90_1km | 0.70 | 0.73 |
| ndci_gt01_1km | 0.70 | 0.70 |
| ndci_p90_3km | 0.72 | 0.73 |
| ndci_gt01_3km | 0.73 | 0.73 |
| ndci_p90_12km | 0.72 | 0.73 |
| ndci_gt01_12km | 0.72 | 0.73 |

## Within-Year AUC by Year

| Model | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|---|
| Neighborhood NDCI (trained) | 0.87 | 0.66 | 0.65 | 0.77 | 0.64 | 0.82 |
| NDCI today | 0.87 | 0.71 | 0.54 | 0.67 | 0.60 | 0.81 |
| Phycocyanin today (measured) | 0.93 | 0.67 | 0.67 | 0.78 | 0.65 | 0.79 |
| Direct forecast question | 0.87 | 0.70 | 0.81 | 0.78 | 0.63 | 0.82 |
| Neighborhood NDCI + forecast answers (trained) | 0.87 | 0.67 | 0.69 | 0.76 | 0.65 | 0.82 |
| Neighborhood NDCI + phycocyanin today (trained) | 0.80 | 0.65 | 0.67 | 0.77 | 0.67 | 0.73 |
| Neighborhood NDCI + phycocyanin today + forecast answers (trained) | 0.87 | 0.76 | 0.71 | 0.76 | 0.65 | 0.74 |
| Neighborhood NDCI + b1 answers, three views (trained) | 0.67 | 0.72 | 0.63 | 0.75 | 0.67 | 0.87 |

## Within-Year AUC by Year, Pairs Below 10 µg/L Today

Pairs, blooms and scene dates per year: 2017: 4, 1, 2; 2018: 14, 5, 4; 2019: 16, 7, 4; 2020: 17, 3, 5; 2021: 28, 8, 5; 2022: 8, 3, 4.

| Model | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|---|
| Neighborhood NDCI (trained) | 0.33 | 0.76 | 0.62 | 0.57 | 0.54 | 0.47 |
| NDCI today | 0.33 | 0.76 | 0.46 | 0.64 | 0.43 | 0.27 |
| Phycocyanin today (measured) | 0.67 | 0.49 | 0.54 | 0.33 | 0.34 | 0.33 |
| Direct forecast question | 0.33 | 0.80 | 0.92 | 0.69 | 0.54 | 0.47 |
| Neighborhood NDCI + forecast answers (trained) | 0.33 | 0.78 | 0.89 | 0.57 | 0.54 | 0.47 |
| Neighborhood NDCI + phycocyanin today (trained) | 0.67 | 0.49 | 0.70 | 0.38 | 0.48 | 0.20 |
| Neighborhood NDCI + phycocyanin today + forecast answers (trained) | 0.67 | 0.80 | 0.81 | 0.50 | 0.52 | 0.47 |
| Neighborhood NDCI + b1 answers, three views (trained) | 0.00 | 0.89 | 0.60 | 0.43 | 0.63 | 0.87 |
