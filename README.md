# Decision Model Earth Science Tests

This repository holds small, reproducible tests of decision models on Earth and environmental science data.
A decision model answers structured questions about an input (yes or no, multiple choice, or a score on a scale) and returns a probability for each answer rather than free text, at a fraction of a cent per image or document.
Each test pairs open data with an existing source of labels, holds out whole sites, holes, or years to check whether results transfer, and reports cost alongside accuracy.
All tests use Gemini Decision 1 (`gemini-decision-1`), and the full set of runs cost $3.29.

## Tests

| Test | Data | Question | Status |
|---|---|---|---|
| [Ocean drilling cores](ocean-cores/) | IODP Expedition 346 core photographs, 2 holes | Where are the volcanic ash layers? | Two-hole transfer test done |
| [River ice](river-ice/) | USGS stream-gage webcams, 12 sites, winter 2024–25 | Is ice affecting flow at this gage? | Pilot done |
| [Drought reports](drought-reports/) | 3,000 public drought condition reports (text), 2018–2026 | Which reports say the drought map is behind? | Pilot done |
| [Newspaper drought](newspaper-drought/) | 2,911 newspaper articles from North Dakota, Montana, and Minnesota, 1931–1941 | Did local newspapers report the droughts that instruments measured? | Pilot done |
| [Cost and time](cost-comparison/) | Usage logs from all four tests | What would a general LLM cost for the same work? | Estimates done |

## Two Ways to Ask

A decision model can be used in two ways.
The direct approach asks the question of interest ("Is ice present on the river?") and uses the returned probability as it is, with no training.
The attribute approach instead asks many small, observable questions ("Is open water visible?", "Is there shore ice?", "Is the lens obscured?") and trains a small, calibrated classifier on the answers against existing labels, which requires labeled examples but lets the classifier weigh evidence the model would not combine correctly on its own.

## Findings So Far

The results suggest that the better approach depends on how familiar the concept is to a general model.
For familiar concepts, the direct question was as good as or better than the attribute approach: river ice reached a day-level AUC of 0.86 with the direct question against 0.81 with trained attributes, and drought report severity reached a Spearman correlation of 0.69 against 0.58.
In the [newspaper test](newspaper-drought/), the direct question about local drought tracked measured drought about as well as a simple count of articles using the word "drought" (Spearman 0.51 against 0.48), so for a concept that writers name directly, the decision model's value lies less in detection than in the distinctions it adds, such as local versus distant drought, relief, and dust.
For a concept that requires specialist knowledge, the attribute approach was clearly better: volcanic ash layers in [ocean drilling core photographs](ocean-cores/) plateaued at an AUC of 0.80 with the direct question, while 39 attribute questions and a classifier reached 0.93 on a hole the classifier had not seen.

Decision-model answers can also add to an existing operational product rather than replace a human step.
In the [drought report test](drought-reports/), adding report answers to the current U.S. Drought Monitor state raised the AUC for predicting that a county's rating would worsen within four weeks from 0.72 to 0.77, a modest but consistent gain (95% interval for the difference, 0.02–0.08).

In every test, the labels were the weakest part of the evaluation, because operational records rarely describe what is visible in the image or written in the text.
A gage record marks ice that affects measurement rather than ice in view, shipboard core descriptions miss or over-call thin layers, drought reporters check impact boxes they never mention in their reports, and the set of digitized newspapers changes from year to year.
Several practices follow from this experience, and [CONTRIBUTING.md](CONTRIBUTING.md) lists them in full: compare every model with a cheap baseline (the calendar, a physical measurement, or the current operational product), hold out whole sites rather than random items, write questions before seeing the test data, and include a "none of these" option in every multiple-choice question.

On cost, the advantage depends on the alternative: for the same inputs and questions, the decision model was only 1.3–2.0 times cheaper than the least expensive OpenAI and Anthropic models (GPT-6 Luna and Claude Haiku 5.5) when those models answer without thinking, but 13–145 times cheaper than mid-tier models such as GPT-6.1 Terra, Gemini 3.8 Flash, and Claude Sonnet 5.5, because it bills no output tokens; the [cost comparison](cost-comparison/) gives the estimates and their assumptions.

## Running a Test

Each folder has its own README with data sources, method, results, and commands.
The tests share one Python environment at the repository root:

```sh
uv venv && uv pip install pandas numpy scikit-learn requests matplotlib pillow
```

Set `GEMINI_API_KEY` in the environment or in a `.env` file in the test folder.
Downloaded data and raw API responses are not committed; each test's scripts download and regenerate them.

## Contributing, License, and Citation

* Contributions and test ideas: [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md)
* Security reports: [SECURITY.md](SECURITY.md)
* License: [MIT](LICENSE)
* Citation: [CITATION.cff](CITATION.cff)
