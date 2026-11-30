# Newspapers and the Dust Bowl Droughts

This test examines whether what local newspapers wrote about the weather tracks the droughts that instruments measured, using North Dakota, Montana, and Minnesota newspapers from the growing seasons (April–September) of 1931–1941.
The question belongs to environmental history as much as to climatology: newspapers record how communities experienced and described drought, and a cheap way to read them at scale would allow historians to ask which droughts were covered, which were not, and how the language of drought changed.
The test asks Gemini Decision 1 14 questions about each article and compares the monthly answers with NOAA's statewide Palmer Drought Severity Index (PDSI).

![Newspaper coverage of local dryness against measured drought, by state](results/n1_timeseries.png)

## Result (Run `n1`, November 2026)

Monthly newspaper coverage tracked measured drought moderately well.
The mean probability that an article describes dry conditions in its own state correlated with drought severity at a Spearman coefficient of 0.51 (95% interval 0.29–0.66) and separated severe-drought months (PDSI ≤ −3) from others at an AUC of 0.76 (0.65–0.85), across 163 state-months.
A keyword baseline that needs no model, the share of all articles in a state and month that use the word "drought" or "drouth," performed almost as well (Spearman 0.48; AUC 0.73), and the difference between the two (+0.03, 95% interval −0.11 to +0.19) is not distinguishable from zero.
A ridge regression trained on all 14 answers did worse when each year was held out (Spearman 0.37), which suggests that 163 state-months are too few to fit 14 features reliably.
The 2,911 articles cost $0.39 to process, or $0.00013 per article.

| Index (state-month) | Spearman with −PDSI | AUC for severe drought |
|---|---|---|
| Keyword: share of all articles naming drought | 0.48 (0.24–0.66) | 0.73 (0.59–0.85) |
| Keyword: share of weather articles naming drought | 0.48 (0.23–0.68) | 0.73 (0.59–0.85) |
| Direct: mean P(local dry conditions) | 0.51 (0.29–0.66) | 0.76 (0.65–0.85) |
| Direct: mean severity score | 0.49 (0.27–0.65) | 0.73 (0.60–0.84) |
| Trained on all answers (leave one year out) | 0.37 (0.13–0.55) | 0.67 (0.54–0.79) |

Coverage also varied in ways that measured drought does not explain.
Averaged over the three states, 1934 (mean PDSI −5.3) had the most coverage of local dryness (mean probability 0.24), the most mentions of relief programs (0.24), and the highest share of articles naming drought (1.8%), whereas 1936 and 1937, which were nearly as dry (−4.1 and −4.5), drew noticeably less (0.17 for local dryness and 0.7–1.0% of articles naming drought), and the dry summer of 1940 (−2.9) drew almost none (0.10 and 0.1%).
The full tables, including results by state and by year, are in [results/n1_fit.md](results/n1_fit.md).

## Interpretation

Drought is a familiar concept, and newspapers of the 1930s named it directly, so a keyword count already captures much of the signal; as in the [river-ice](../river-ice/) and [drought-report](../drought-reports/) tests, the decision model's direct question was about as good as the simple alternative rather than better.
The decision model adds structure that keywords lack: it separates local conditions from drought reported elsewhere (Washington crop reports and wire stories make up a large share of drought coverage), distinguishes relief programs, dust, insects, and feed shortages, and identifies articles that only mention the weather in passing.
These distinctions are what a historian would need to study coverage itself rather than drought, for instance whether attention declined after 1934 even as droughts recurred, which the yearly pattern above may suggest.

That suggestion requires caution, because the archive itself changes from year to year.
The newspapers digitized for each state differ by year (North Dakota has articles for only 31 of the 66 months), and a change in which papers are included can change coverage as much as a change in the weather.
A test of declining attention would need to hold the set of newspapers fixed, or model the newspaper as a factor, before attributing the pattern to readers or editors.

## Data

* Articles: American Stories (Dell et al. 2023, CC BY 4.0), the Library of Congress Chronicling America newspapers re-processed with layout detection and OCR and split into articles.
  The scripts stream each year's archive (about 1 GB per year for the 1930s) and keep articles from the three states that mention weather, moisture, or crops (35,812 articles over the 11 seasons).
* Sample: up to 18 articles per state and month, drawn at random, with each article cut to its first 2,000 characters.
* Label: the statewide monthly Palmer Drought Severity Index from NOAA's nClimDiv dataset (`climdiv-pdsist`); negative values are dry, and severe drought is PDSI ≤ −3 (47% of the state-months).
* Keyword baseline: counts of all articles and of articles containing "drought" or "drouth," per state and month, computed during streaming.
* Article text is not committed; the scripts download it again.

## Method

Each article received one API call with 14 questions: whether it describes local dry conditions (the direct question), local wet conditions, recent rain, crop damage, good crops, dust, heat, feed shortage, relief, insects, low water, drought elsewhere, and whether it is mainly about something other than weather, plus a seven-step dryness score; [`scripts/decide_articles.py`](scripts/decide_articles.py) lists them.
The context tells the model the article's state, newspaper, and date, and that the text comes from OCR and may contain errors.
Answers are averaged per state and month, months with fewer than 5 articles are dropped, and intervals are 95% bootstrap intervals over state-years.

## Reproduce

From this folder, with the repository's shared environment:

```sh
../../.venv/bin/python scripts/stream_articles.py 1931 1932 1933 1934 1935 1936 1937 1938 1939 1940 1941
../../.venv/bin/python scripts/sample_articles.py
../../.venv/bin/python scripts/decide_articles.py run --max-usd 1.0
../../.venv/bin/python scripts/fit_articles.py
```

`sample_articles.py` downloads NOAA's newest statewide PDSI file; run `n1` used the release of 5 November 2026 (`climdiv-pdsist-v1.0.0-20261105`), and NOAA revises past values slightly with each monthly release.
Streaming all 11 years takes about 40 minutes and downloads about 12 GB, of which only the kept articles (about 60 MB) are written to disk.

## Next Steps

* Hold the set of newspapers fixed across years, to test whether attention to drought declined after 1934.
* Extend to the 1950s drought and to the wetter decades before it, which would add contrast and test whether the questions transfer across eras of newspaper writing.
* Compare with tree-ring drought reconstructions (the Living Blended Drought Atlas) for the decades before instrumental records begin in 1895.
