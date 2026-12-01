# Cost and Time: Decision Model Versus General LLMs

This comparison records what each test cost and estimates what the same work would have cost with general-purpose LLMs from Google, OpenAI, and Anthropic asked the same questions.
The decision-model figures are actual, taken from each test's API usage log, whereas the LLM figures are estimates that include both input and output tokens, because no LLM calls were paid for.

![Cost per 1,000 items](results/cost_per_1000.png)

## Actual Spending

All five tests together made 18,034 decision-model calls for $4.02 at paid-tier prices.

| Test | Calls | Spend | Runs |
|---|---|---|---|
| [Ocean cores](../experiments/ocean-cores/) | 5,157 | $1.67 | 11 runs: probes, three image layouts, four resolutions, and attribute questions on two holes |
| [River ice](../experiments/river-ice/) | 2,557 | $0.78 | 4 probes and one run of 2,553 images |
| [Drought reports](../experiments/drought-reports/) | 3,003 | $0.45 | 3 probes and one run of 3,000 reports |
| [Newspaper drought](../experiments/newspaper-drought/) | 2,914 | $0.39 | 3 probes and one run of 2,911 articles |
| [Earthquake intensity](../experiments/earthquake-intensity/) | 4,403 | $0.73 | one run of 4,326 passages, plus 77 calls outside the final set (66 passages from an earlier 1916 window and 11 repeat calls) |

The cost of each run is in [results/actual_spend.csv](results/actual_spend.csv).

## Comparison

The table gives the cost per 1,000 items for the main run of each test, with the same inputs and the same questions for every model.
Each LLM range runs from an answer with no thinking to an answer preceded by 1,500 thinking tokens.

| Model | Ocean cores (35 questions per tile) | River ice (29 questions per image) | Drought reports (23 questions per text) | Newspapers (14 questions per article) | Earthquake accounts (18 questions per passage) |
|---|---|---|---|---|---|
| Gemini Decision 1 (actual) | $0.36 | $0.30 | $0.15 | $0.13 | $0.17 |
| GPT-6 Luna | $0.60–$1.35 | $0.39–$1.14 | $0.25–$1.00 | $0.18–$0.93 | $0.24–$0.99 |
| Claude Haiku 5.5 | $0.63–$1.38 | $0.47–$1.22 | $0.30–$1.05 | $0.22–$0.97 | $0.29–$1.04 |
| Gemini 3.5 Flash-Lite | $2.11–$5.86 | $1.83–$5.58 | $1.03–$4.78 | $0.71–$4.46 | $0.94–$4.69 |
| GPT-6.1 Terra | $6.04–$13.54 | $3.94–$11.44 | $2.48–$9.98 | $1.83–$9.33 | $2.43–$9.93 |
| Gemini 3.8 Flash | $8.10–$19.35 | $7.02–$18.27 | $3.72–$14.97 | $2.74–$13.99 | $3.65–$14.90 |
| Claude Sonnet 5.5 | $12.68–$27.68 | $9.36–$24.36 | $5.96–$20.96 | $4.39–$19.39 | $5.84–$20.84 |

For the five main runs together (14,198 items), the decision model cost $2.84, against an estimated $4.16–$14.80 for GPT-6 Luna, $4.86–$15.50 for Claude Haiku 5.5, $16.78–$70.02 for Gemini 3.5 Flash-Lite, $41.56–$148.05 for GPT-6.1 Terra, $63.91–$223.63 for Gemini 3.8 Flash, and $97.12–$310.09 for Claude Sonnet 5.5.

The size of the advantage depends heavily on which LLM is the alternative, and the charts use linear axes so that bar lengths show the actual differences in cost; the multiple of the decision model's cost is printed beside each bar.
Against the least expensive models from OpenAI and Anthropic (GPT-6 Luna and Claude Haiku 5.5, both $0.10 per million input tokens and $0.50 per million output tokens), the decision model was only 1.3–2.0 times cheaper without thinking and 3.7–7.2 times cheaper with it.
![The decision model against the least expensive OpenAI and Anthropic models](results/cost_cheapest.png)

Against Gemini 3.5 Flash-Lite, it was 5–7 times cheaper without thinking and 16–33 times cheaper with it, and against the mid-tier models (GPT-6.1 Terra, Gemini 3.8 Flash, and Claude Sonnet 5.5), the gap widens to 13–39 times without thinking and 37–145 times with it.

![Input versus output cost](results/cost_split.png)

The difference comes from output.
The decision model uses more input tokens than an LLM, since each question costs about 110 tokens, but it does not bill output; an LLM, by contrast, must write out every answer as JSON (158–583 tokens here) and usually reasons first, and output is billed at five to eight times the input rate.
Output accounted for 40–69% of each LLM's cost without thinking and 73–93% with it.

![Time per item](results/time_per_item.png)

The median time per request was 0.3–1.1 seconds for the decision model, against an estimated 1.1–4.9 seconds for the LLMs without thinking and 6.1–14.9 seconds with it.

## At Archive Scale

One year of daytime images from 1,000 USGS gage cameras, at 12 images per day, comes to about 4.4 million images.
At the per-image figures from the river-ice test, processing that year would cost the following:

| Model | Cost for one year of images |
|---|---|
| Gemini Decision 1 | about $1,300 |
| GPT-6 Luna | $1,700–$5,000 |
| Claude Haiku 5.5 | $2,100–$5,300 |
| Gemini 3.5 Flash-Lite | $8,000–$24,500 |
| GPT-6.1 Terra | $17,200–$50,100 |
| Gemini 3.8 Flash | $30,700–$80,000 |
| Claude Sonnet 5.5 | $41,000–$106,700 |

## How the Estimates Were Made

* Prices are paid-tier list prices per million tokens, first recorded on 17 November 2026 and rechecked unchanged on 30 November 2026, from the pricing pages of [Google](https://aistudio.google.com/docs/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing), and [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing).

  | Model | Input | Output |
  |---|---|---|
  | Gemini Decision 1 | $0.10 | not billed |
  | Gemini 3.5 Flash-Lite | $0.30 | $2.50 |
  | Gemini 3.8 Flash | $1.50 | $7.50 |
  | GPT-6 Luna | $0.10 | $0.50 |
  | GPT-6.1 Terra | $1.00 | $5.00 |
  | Claude Haiku 5.5 | $0.10 | $0.50 |
  | Claude Sonnet 5.5 | $2.00 | $10.00 |

  Gemini 3.8 Flash is shown at its list price from 1 January 2027 ($0.75 and $3.75 until then).
  The models released in November 2026 (GPT-6.2 Sol at $2.00 and $10.00, GPT-6.2 Astra at $8.00 and $40.00, and the Gemini 4 family at $1.50 to $4.00 input and $7.50 to $20.00 output) cost the same as or more than the mid-tier models compared here, so they would not change the comparison and are left out.
* Gemini input tokens are exact counts from the free `countTokens` endpoint, for the real prompt (instructions, the input text or image at high media resolution, and every question with its answer format) on 15 items from each test.
* OpenAI and Anthropic input tokens are estimates, since no credentials for their token-counting endpoints were used.
  The text portion is the Gemini count multiplied by 1.0 for OpenAI and 1.2 for Anthropic, whose current tokenizer produces more tokens per word.
  Image tokens follow each provider's published rule: for OpenAI (GPT-5.4 and later), 32-pixel patches within a 2,048-pixel box, capped at 2,500 patches and multiplied by 1.2; for Anthropic, width times height divided by 750, after scaling the long edge to at most 1,568 pixels.
* Output tokens are the JSON answer, counted the same way and scaled by the same factor, plus thinking tokens: none in the low estimate and 1,500 per call in the high estimate.
* LLM time is a fixed overhead (0.6 seconds for the least expensive models and 1.0 for the others) plus output tokens at an assumed 300 tokens per second for the least expensive models, 200 for Gemini 3.8 Flash and GPT-6.1 Terra, and 150 for Claude Sonnet 5.5; these figures are assumptions rather than measurements.
* Decision-model time is the measured median per request, with six requests in flight at once.
* All assumptions are constants at the top of [`scripts/estimate.py`](scripts/estimate.py), and the token counts behind every estimate are in [results/token_counts.csv](results/token_counts.csv).

## Limitations

The comparison leaves out four factors.
It does not compare accuracy, since an LLM might answer some questions better or worse, and measuring that would require paid runs; a less expensive LLM that answers less accurately may not be a true alternative.
It does not compare probabilities: the decision model returns a probability for each answer, whereas an LLM asked for a probability writes a number, which is often less well calibrated.
It does not include batch or cached pricing; batch requests cost half as much at all three providers, which narrows the gap against every LLM, and at batch prices GPT-6 Luna and Claude Haiku 5.5 without thinking would cost about the same as the decision model or less (for instance, $0.20 against $0.30 per 1,000 river-ice images for GPT-6 Luna), so the decision model's advantage over these two models rests mainly on speed, calibrated probabilities, and the cost of thinking rather than on the base price.
Finally, the OpenAI and Anthropic input counts are estimates that could differ from exact counts by perhaps 10–20%.

## Reproduce

From the repository root, with the five tests' data downloaded:

```sh
.venv/bin/python cost-comparison/scripts/estimate.py   # free: token counts only
.venv/bin/python cost-comparison/scripts/charts.py
```
