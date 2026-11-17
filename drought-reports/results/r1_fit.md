# Drought Condition Reports: r1

3000 reports with at least 100 characters of text (1800 from 2018–2024 for training, 1200 from 2025–2026 for testing); 23 questions per report.
Intervals: 95% bootstrap over state-months.

## 1. Impacts Named in the Text Versus the Reporter's Checkboxes

No training. Precision and recall at P ≥ 0.5.

| Impact | Checked | AUC | Precision | Recall |
|---|---|---|---|---|
| sold livestock | 0.29 | 0.73 | 0.80 | 0.27 |
| feeding hay | 0.48 | 0.70 | 0.70 | 0.42 |
| hauling water | 0.21 | 0.68 | 0.72 | 0.17 |
| low ponds creeks | 0.53 | 0.63 | 0.63 | 0.54 |
| dry well | 0.11 | 0.64 | 0.43 | 0.13 |
| reduced yield | 0.36 | 0.69 | 0.46 | 0.72 |
| burn ban | 0.15 | 0.56 | 0.40 | 0.07 |
| more fires | 0.13 | 0.59 | 0.67 | 0.11 |
| dead trees | 0.09 | 0.64 | 0.38 | 0.15 |
| livestock deaths | 0.12 | 0.65 | 0.64 | 0.10 |

Most misses are impacts the reporter checked but never wrote about. Keyword check:

| Impact | Checked reports whose text names it | Model yes when text names it | Model yes when it does not |
|---|---|---|---|
| feeding hay | 0.56 | 0.72 | 0.03 |
| sold livestock | 0.25 | 0.90 | 0.06 |
| hauling water | 0.17 | 0.93 | 0.01 |
| burn ban | 0.06 | 0.96 | 0.01 |
| dry well | 0.22 | 0.53 | 0.02 |

## 2. Severity Versus the Reporter's Own Rating

Test set: 1200 reports, 60% rated severely dry.

| Model | Spearman correlation | AUC for severely dry |
|---|---|---|
| direct: severity score | 0.69 (0.63–0.74) | 0.87 (0.85–0.89) |
| trained on impact and descriptor answers | 0.58 (0.52–0.65) | 0.80 (0.77–0.83) |

## 3. Early Warning: Does the County Worsen Within 4 Weeks?

Label: county DSCI rises by 50 or more within 4 weeks. Test base rate 0.42.

| Model | AUC | Average precision | ΔAUC versus baseline |
|---|---|---|---|
| baseline: current Drought Monitor state | 0.72 (0.67–0.77) | 0.63 (0.53–0.71) | — |
| baseline + direct questions | 0.77 (0.73–0.81) | 0.71 (0.62–0.78) | 0.05 (0.02–0.08) |
| baseline + all report answers | 0.77 (0.73–0.81) | 0.71 (0.61–0.78) | 0.05 (0.01–0.08) |
| report answers only | 0.73 (0.69–0.77) | 0.65 (0.56–0.73) | 0.01 (-0.04–0.07) |
| direct: map behind (untrained) | 0.71 (0.67–0.74) | 0.60 (0.51–0.67) | -0.02 (-0.07–0.04) |
