# Earthquake Intensity from Newspaper Accounts

This test asks whether Gemini Decision 1 can read how an earthquake was felt in a town, as described in a historical newspaper, and assign the Modified Mercalli Intensity (MMI) that seismologists assigned to the same town.
Historical seismologists do this step by hand, and for earthquakes before instruments, intensities read from newspapers are the main evidence for magnitude and location.
Ian Pritchard proposed the test in [issue #1](https://github.com/anniebritton/decision-model-earth-science-tests/issues/1).

![Newspaper text and magnitude-distance predictions against labeled intensity](results/q1_scatter.png)

## Result (Run `q1`, November 2026)

The text reproduced labeled intensities moderately well.
Across all towns it did about as well as a prediction from magnitude and distance alone,
but on towns whose labels came from observer and questionnaire reports rather than newspaper compilations, magnitude and distance did better.
Across 263 towns in 14 earthquakes, the highest intensity the model read for each town correlated with the label at a Spearman coefficient of 0.66 (95% interval 0.52–0.74), with a mean absolute error of 1.15 MMI and 74% of towns within one step.
An intensity prediction equation (IPE) fit on the database's other earthquakes, using only magnitude and distance, reached 0.71 with an error of 1.28.
Neither difference is distinguishable from zero: −0.06 in Spearman (interval −0.28 to 0.05) and 0.13 in error (−0.30 to 0.28).
A keyword baseline did worst (Spearman 0.35).
On the 83 towns whose labels came from observer and questionnaire reports, the IPE reached 0.80 against 0.58 for the text,
a difference of −0.22 (interval −0.40 to −0.01) at the edge of excluding zero;
it stays negative when any one earthquake is left out (−0.25 to −0.14).

Whether the text adds to magnitude and distance depends on where the labels came from.
For the 1886 and 1906 earthquakes, whose labels were compiled partly from newspaper accounts, the text and the label agreed well beyond the IPE (partial Spearman 0.46), and adding the text to the IPE cut the error by 0.23 MMI.
For the 12 earthquakes with labels from observer and questionnaire reports, the partial correlation was 0.25 (interval 0.04 to 0.50), only 0.19 within earthquakes (−0.03 to 0.52), and the gain in error was 0.08 (−0.05 to 0.19).
The larger partial correlation where labels were compiled partly from newspapers is what circularity would produce, so this test cannot show that the text finds what magnitude and distance miss.

| Method (263 towns) | Spearman (95% interval) | MAE | Within ±1 | AUC for MMI ≥ VI |
|---|---|---|---|---|
| Direct: highest MMI among passages describing the town | 0.66 (0.52–0.74) | 1.15 | 0.74 | 0.82 |
| Direct: mean MMI over those passages | 0.65 (0.48–0.76) | 1.17 | 0.70 | 0.81 |
| Attributes: ridge on 16 answers, earthquake left out | 0.61 (0.39–0.75) | 1.19 | 0.67 | 0.81 |
| Keyword baseline on the same passages | 0.35 (0.21–0.48) | 1.63 | 0.56 | 0.65 |
| IPE: magnitude and distance, other earthquakes | 0.71 (0.54–0.85) | 1.28 | 0.65 | 0.86 |
| Distance only, same earthquake's other towns (optimistic, 260 towns) | 0.73 (0.56–0.85) | 1.00 | 0.78 | 0.86 |

The 4,326 passages cost $0.73 to process.
The full tables, by earthquake and by label source, are in [results/q1_fit.md](results/q1_fit.md).

## Interpretation

The original design, which matched each article to the town where the newspaper was printed, does not work with this archive.
For most events the digitized papers come from states far from the epicenter; in the 30 days after the 1959 Hebgen Lake earthquake, the archive has no articles at all from Idaho, Wyoming, or Utah.
Wire roundups solve part of the problem: a story printed in Ohio often lists a dozen towns with a line on each ("TENNILLE, GA, Aug. 31. Heavy shocks of earthquake were felt here").
This test reads those lines instead, which yields 180 towns for Charleston and San Francisco, but only 1–12 towns for each of the other earthquakes.

The model's errors are not random.
Of the 33 towns labeled II–III, 21 received direct estimates that round to 4–6,
and the IPE, whose inputs are only magnitude and distance, also places 21 of them at 4–6 (14 in common).
Both methods compress the scale toward the middle, and grouping errors by the label produces some of this pattern for any noisy estimate.
So this test cannot separate the press bias Ian's issue anticipated (newspapers report the dramatic and seldom report weak shaking)
from that compression, or from which weakly shaken towns made the news.
The direct estimate runs higher than the IPE at every labeled level (mean error +0.43 against −0.90 over all towns):
it overestimates the weakest towns more and underestimates the strongest less
([results/q1_fit.md](results/q1_fit.md), error by labeled intensity).
The IPE in turn underpredicted 8 of the 10 earthquakes with at least five towns, most of all Montana 1925 (by 1.4 MMI on average) and Charleston (by 1.2).

The distance-only row is optimistic: it fits each earthquake on that earthquake's own labels, which a seismologist working on an unstudied event would not have.

Reading did much better than matching words.
The keyword baseline scored the same passages at Spearman 0.35, against 0.66 for the model (difference 0.31, interval 0.12 to 0.48),
and its error was larger (1.63 against 1.15 MMI).
The direct question was also enough on its own: the 16 effect questions combined by ridge regression reached 0.61,
not distinguishable from the direct question (difference 0.05, interval −0.04 to 0.16).
As in the [river-ice](../river-ice/) and [drought-report](../drought-reports/) tests, the concept is a familiar one,
and the direct question, with each level described by its effects, needed no training.

The model's filter question kept 263 of the 486 event-towns that had a matching passage; whether the 223 it rejected were correctly rejected was not checked.
Only 2 of the 14 earthquakes yielded more than 12 described towns.

## What This Means for Decision Models

* Decision models are well suited to turning large amounts of descriptive text into a structured scale.
  For earthquakes before seismometers, felt reports are the main evidence, and the model read 4,326 OCR passages for $0.73,
  placing about three-quarters of towns within one intensity step (two-thirds where labels came from observer and questionnaire reports).
* They did not beat a magnitude-distance prediction here.
  Where the labels came from observer and questionnaire reports, a prediction from magnitude and distance ranked towns better,
  so the model's estimates are best used alongside a magnitude-distance prediction rather than in place of one.
* The model fits triage and drafting better than final assessment.
  It can sort passages, draft an intensity for each town, and flag towns where the text and the IPE disagree,
  leaving a seismologist to resolve them.
* A mid-scale estimate (IV–VI) may hide weaker shaking.
  About two-thirds of towns labeled II–III received text estimates of 4–6, so these need a check against other reports.
* Agreement with labels does not show that the model adds information.
  Where labels and inputs share sources, agreement can be circular,
  and only labels known to be independent of the text can settle it.
* Finding the text was the main bottleneck.
  The archive and the town-and-state matching left 12 of the 14 earthquakes with 12 or fewer described towns.

## Data

* Articles: American Stories (Dell et al. 2023, CC BY 4.0), the Library of Congress Chronicling America newspapers with layout detection and re-OCR, split into articles.
  The scripts stream each year's archive and keep articles that mention an earthquake within about 30 days of an event (29,536 articles for the 14 events).
* Passages: every place where an article names a labeled town together with its state, from 150 characters before the name to 1,000 after (4,326 passages, 486 event-towns, 421 distinct towns).
* Labels: the U.S. Earthquake Intensity Database, 1638–1985 (NOAA NCEI, accession 0303634), from its [PANGAEA mirror](https://doi.org/10.1594/PANGAEA.981234), taking each town's highest intensity for the main shock.
  NOAA decommissioned the original page on 5 May 2025.
* Label sources, from the database's source codes: 1886 from Bollinger and Stover (1976), who reassessed Dutton's (1889) compilation of newspaper and questionnaire reports; 1906 from Scott (1965), based on the Lawson commission report; 1915–1918 from Weather Bureau seismological reports; 1925 from Coast and Geodetic Survey quarterly reports; 1929–1959 from *United States Earthquakes*.
  The database's documentation says its data were compiled from sources that include newspaper articles, so the later labels may also draw on the press.
* Magnitudes: the USGS ComCat preferred magnitude, because the database has none for five of the events.
  Most are moment magnitudes; the 1916 and 1917 values are body-wave or felt-area magnitudes.

| Earthquake | Magnitude | Towns described |
|---|---|---|
| 1886 Charleston, South Carolina | 7.0 | 125 |
| 1906 San Francisco, California | 7.9 | 55 |
| 1915 Pleasant Valley, Nevada | 6.8 | 6 |
| 1916 Asheville area, North Carolina | 5.2 | 10 |
| 1916 Irondale, Alabama | 5.1 | 9 |
| 1917 Missouri–Illinois border | 5.1 | 4 |
| 1918 San Jacinto, California | 6.7 | 11 |
| 1925 Charlevoix, Quebec | 6.3 | 11 |
| 1925 Clarkston Valley, Montana | 6.6 | 12 |
| 1929 Grand Banks | 7.2 | 4 |
| 1933 Long Beach, California | 6.4 | 8 |
| 1935 Timiskaming, Quebec | 6.2 | 5 |
| 1944 Cornwall–Massena | 5.7 | 2 |
| 1959 Hebgen Lake, Montana | 7.2 | 1 |

The issue proposed the 1886, 1906, 1925 Charlevoix, and 1929–1959 events.
The five 1915–1918 events and 1925 Montana were added because they had the most labeled towns among earthquakes from 1870–1925, when the archive is densest.

## Method

Each passage received one API call with 18 questions, listed in [`scripts/decide_passages.py`](scripts/decide_passages.py):

* A filter: does the passage describe how this earthquake was felt in this town, as opposed to a passing mention, another place, or a later aftershock?
* The direct question: a `score` over MMI I–X, each level described by its effects (after Wood and Neumann 1931); the expected value gives a continuous intensity.
  The scale stops at X, while two of the described 1906 towns are labeled XI.
* 16 yes/no questions on specific effects, such as woke sleepers, plaster fell, chimneys damaged, and not felt.

The context gives the newspaper, its state, and the publication date, names the earthquake's date and the town, and says the text is an OCR excerpt.

A town counts as described when at least one passage has a filter probability above 0.5, and every method is scored on those 263 towns.
The direct estimate is the highest intensity among those passages, or their mean weighted by the filter probability.

Comparisons:

* Keyword baseline: in the 400 characters starting at the town name, the highest level among fixed word lists (quake, shock, felt, tremor, or vibrate → III, matched as word stems anywhere, so "quake" also matches "earthquake"; rattled, dishes, windows, awake, awoke, aroused, or swayed → IV; frightened, panic, rushed, ran out, into the street, clocks stopped, broke, or fell → V; plaster or crack → VI; chimney → VII; collapsed, in ruins, wrecked, destroyed, demolished, or killed → VIII), or II if none match.
  It scores the same passages the model's filter keeps, so it tests reading the intensity, not finding the passages.
* IPE: `MMI = c0 + c1·M + c2·log10(R) + c3·R`, with `R` the distance to the epicenter (to the rupture trace for 1906) plus a 10 km depth term.
  It is fit separately for epicenters east and west of 105° W, on database rows that have a magnitude, leaving out every row dated within two days of the earthquake being predicted.
  It is trained on the database's magnitudes, which mix types, and applied with the ComCat magnitudes.
* Attributes: ridge regression on the 16 yes/no answers, trained on all earthquakes except the one being predicted.
* Q2: the Spearman partial correlation of text and label given the IPE, with and without earthquake indicators, and the error of a linear model combining the IPE and the text against the IPE alone, both trained with the earthquake left out.

Intervals are 95% bootstrap intervals that resample whole earthquakes.
Where a comparison has fewer than five earthquakes (a single earthquake, or the two newspaper-compiled ones), they resample towns within each earthquake instead and are too narrow.

## Limitations

* Two earthquakes supply 180 of the 263 towns, and the other 12 supply 1–12 each.
* The label is each town's highest reported intensity, while a passage may describe one person's experience.
* Matching requires the town and state to appear together; towns named without a state, or misspelled by OCR, are missed.
* The IPE is fit on the label database itself, with mixed magnitude types, rather than taken from a published equation.
* The 1906 rupture trace is a four-point approximation.
* The run used an earlier version of these scripts, with passage IDs based on position in the article file.
  The cached responses and `results/usage.csv` were re-keyed to the content-based IDs that `build_passages.py` now writes.
  The usage log keeps 77 calls that are not in the final set (66 passages outside the final 1916 windows and 11 repeat calls), and one passage reuses the cached answer for an identical passage in another article.

## Reproduce

From this folder, with the repository's shared environment:

```sh
../../.venv/bin/python scripts/fetch_labels.py
../../.venv/bin/python scripts/stream_articles.py
../../.venv/bin/python scripts/build_passages.py
../../.venv/bin/python scripts/decide_passages.py run --max-usd 2.0
../../.venv/bin/python scripts/fit_intensity.py
```

Streaming all 12 years downloads about 43 GB, of which about 65 MB of articles is written to disk.
`decide_passages.py probe 10` runs ten random passages and prints the answers next to the labels.

## Next Steps

* Test on earthquakes whose labels are known to be independent of newspapers, such as recent events with "Did You Feel It?" reports, to separate circularity from information the text adds.
* Read whole roundup articles and extract every town and its description, rather than requiring a town and state together.
* Compare with a published IPE (for example Atkinson, Worden, and Wald 2014) using consistent moment magnitudes.
