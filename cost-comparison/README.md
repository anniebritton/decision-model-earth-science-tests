# Cost and Time: Decision Model Versus General LLMs

This comparison records what each test cost and estimates what the same work would have cost with a general-purpose LLM asked the same questions.
The decision-model figures are actual, taken from each test's API usage log, whereas the LLM figures are estimates, because no LLM calls were paid for.

![Cost per 1,000 items](results/cost_per_1000.png)

## Actual Spending

All three tests together made 10,717 decision-model calls for $2.90 at paid-tier prices.

| Test | Calls | Spend | Runs |
|---|---|---|---|
| [Ocean cores](../ocean-cores/) | 5,157 | $1.67 | 11 runs: probes, three image layouts, four resolutions, and attribute questions on two holes |
| [River ice](../river-ice/) | 2,557 | $0.78 | 4 probes and one run of 2,553 images |
| [Drought reports](../drought-reports/) | 3,003 | $0.45 | 3 probes and one run of 3,000 reports |

The cost of each run is in [results/actual_spend.csv](results/actual_spend.csv).

## Comparison

The table compares the main run of each test, with the same inputs and the same questions for every model.

| Test | Items | Gemini Decision 1 (actual) | Gemini 3.5 Flash-Lite (estimate) | Gemini 3.8 Flash (estimate) |
|---|---|---|---|---|
| Ocean cores, 35 questions per photo tile | 1,331 | $0.48 | $2.80–$7.79 | $10.78–$25.75 |
| River ice, 29 questions per webcam image | 2,553 | $0.78 | $4.68–$14.26 | $17.91–$46.63 |
| Drought reports, 23 questions per text | 3,000 | $0.45 | $3.08–$14.33 | $11.17–$44.92 |
| All three runs | 6,884 | $1.71 | $10.57–$36.38 | $39.86–$117.30 |

The decision model was 6–32 times cheaper than Flash-Lite and 22–100 times cheaper than Flash for these runs.
It uses more input tokens than an LLM, since each question costs about 110 tokens, but output is not billed; an LLM, by contrast, must write out its answers and usually reasons first, and these LLMs charge 5–8 times as much per output token as per input token.

![Time per item](results/time_per_item.png)

The median time per request was 0.3–1.1 seconds for the decision model, against an estimated 1.5–3.4 seconds for the LLMs without thinking and 6.5–10.9 seconds with it.

![Cost of each main run](results/cost_per_run.png)

## At Archive Scale

One year of daytime images from 1,000 USGS gage cameras, at 12 images per day, comes to about 4.4 million images.
At the per-image figures from the river-ice test, processing that year would cost the following:

| Model | Cost for one year of images |
|---|---|
| Gemini Decision 1 | about $1,300 |
| Gemini 3.5 Flash-Lite | $8,000–$24,000 |
| Gemini 3.8 Flash | $31,000–$80,000 |

## How the Estimates Were Made

* Prices are paid-tier prices per million tokens, taken from the [Gemini API pricing page](https://ai.google.dev/gemini-api/docs/pricing) on 17 November 2026.
  - Gemini Decision 1: $0.10 for input; output is not billed.
  - Gemini 3.5 Flash-Lite: $0.30 for input and $2.50 for output.
  - Gemini 3.8 Flash: $1.50 for input and $7.50 for output, the list price from 1 January 2027 ($0.75 and $3.75 until then).
* LLM input tokens are exact counts from the free `countTokens` endpoint, for the real prompt (instructions, the input text or image at high media resolution, and every question with its answer format) on 15 items from each test.
* LLM output tokens are the JSON answer, counted the same way (283–486 tokens), plus thinking tokens: none in the low estimate and 1,500 per call in the high estimate.
* LLM time is a fixed overhead (0.6 seconds for Flash-Lite and 1.0 for Flash) plus output tokens at an assumed 300 and 200 tokens per second; these figures are assumptions rather than measurements.
* Decision-model time is the measured median per request, with six requests in flight at once.
* All assumptions are constants at the top of [`scripts/estimate.py`](scripts/estimate.py).

## Limitations

The comparison leaves out three factors.
It does not compare accuracy, since an LLM might answer some questions better or worse, and measuring that would require paid runs.
It does not compare probabilities: the decision model returns a probability for each answer, whereas an LLM asked for a probability writes a number, which is often less well calibrated.
It also does not include batch pricing; Gemini batch requests cost half as much, which narrows the gap but still leaves the LLMs 3–50 times more expensive for these runs.

## Reproduce

From the repository root, with the three tests' data downloaded:

```sh
.venv/bin/python cost-comparison/scripts/estimate.py   # free: token counts only
.venv/bin/python cost-comparison/scripts/charts.py
```
