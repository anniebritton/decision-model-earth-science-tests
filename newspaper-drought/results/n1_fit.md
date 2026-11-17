# Newspapers and Drought: n1

2911 articles from 3 states over 163 state-months (April–September, 1931–1941), 14 questions per article.
Label: statewide PDSI (NOAA nClimDiv); severe drought means PDSI ≤ -3 (47% of state-months).
Intervals: 95% bootstrap over state-years.

## Agreement With Measured Drought

| Index | Spearman with −PDSI | AUC for severe drought |
|---|---|---|
| keyword: share of all articles naming drought | 0.48 (0.24–0.66) | 0.73 (0.59–0.85) |
| keyword: share of weather articles naming drought | 0.48 (0.23–0.68) | 0.73 (0.59–0.85) |
| direct: mean P(local dry conditions) | 0.51 (0.29–0.66) | 0.76 (0.65–0.85) |
| direct: mean severity score | 0.49 (0.27–0.65) | 0.73 (0.60–0.84) |
| trained on all answers (leave one year out) | 0.37 (0.13–0.55) | 0.67 (0.54–0.79) |

## Spearman Within Each State

| Index | Minnesota | Montana | North Dakota |
|---|---|---|---|
| keyword: share of all articles naming drought | 0.49 | 0.46 | 0.55 |
| keyword: share of weather articles naming drought | 0.48 | 0.48 | 0.50 |
| direct: mean P(local dry conditions) | 0.55 | 0.50 | 0.57 |
| direct: mean severity score | 0.50 | 0.44 | 0.60 |
| trained on all answers (leave one year out) | 0.30 | 0.38 | 0.40 |

## By Year (Mean of the Three States, April–September)

| Year | PDSI | P(local dry) | P(dust) | P(relief) | P(drought elsewhere) | Share of all articles naming drought |
|---|---|---|---|---|---|---|
| 1931 | -3.9 | 0.17 | 0.07 | 0.12 | 0.25 | 0.009 |
| 1932 | -1.3 | 0.11 | 0.05 | 0.11 | 0.24 | 0.003 |
| 1933 | -1.4 | 0.10 | 0.05 | 0.19 | 0.24 | 0.004 |
| 1934 | -5.3 | 0.24 | 0.07 | 0.24 | 0.25 | 0.018 |
| 1935 | -1.8 | 0.12 | 0.08 | 0.19 | 0.19 | 0.005 |
| 1936 | -4.1 | 0.17 | 0.07 | 0.16 | 0.17 | 0.010 |
| 1937 | -4.5 | 0.17 | 0.09 | 0.13 | 0.23 | 0.007 |
| 1938 | 0.2 | 0.08 | 0.06 | 0.12 | 0.14 | 0.002 |
| 1939 | -1.4 | 0.10 | 0.05 | 0.12 | 0.13 | 0.002 |
| 1940 | -2.9 | 0.10 | 0.04 | 0.11 | 0.13 | 0.001 |
| 1941 | -0.9 | 0.07 | 0.04 | 0.08 | 0.16 | 0.001 |
