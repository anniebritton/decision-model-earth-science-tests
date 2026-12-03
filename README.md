# Decision Model Earth Science Tests

This repository holds small, reproducible tests of decision models on Earth and environmental science data.
A decision model answers structured questions about an input (yes or no, multiple choice, or a score on a scale) and returns a probability for each answer rather than free text, at a fraction of a cent per image or document.
Each test pairs open data with an existing source of labels, holds out whole sites, holes, or years to check whether results transfer, and reports cost alongside accuracy.
All tests use Gemini Decision 1 (`gemini-decision-1`), and the full set of runs cost $4.51.

![Four real examples: a core photo, a river webcam image, a drought report, and a 1934 newspaper story, each with a plain-language question, the decision model's probability of yes, and the existing record it was checked against](docs/header.png)

The questions in the figure are shortened; the exact wording is in [`docs/make_header.py`](docs/make_header.py) and in each experiment's scripts.

## Tests

| Test | Data | Question | Status |
|---|---|---|---|
| [Ocean drilling cores](experiments/ocean-cores/) | IODP Expedition 346 core photographs, 2 holes | Where are the volcanic ash layers? | Two-hole transfer test done |
| [River ice](experiments/river-ice/) | USGS stream-gage webcams, 12 sites, winter 2024–25 | Is ice affecting flow at this gage? | Pilot done |
| [Drought reports](experiments/drought-reports/) | 3,000 public drought condition reports (text), 2018–2026 | Which reports say the drought map is behind? | Pilot done |
| [Newspaper drought](experiments/newspaper-drought/) | 2,911 newspaper articles from North Dakota, Montana, and Minnesota, 1931–1941 | Did local newspapers report the droughts that instruments measured? | Pilot done |
| [Earthquake intensity](experiments/earthquake-intensity/) | 4,326 newspaper passages describing 14 earthquakes, 1886–1959 | What intensity do the described effects indicate? | Pilot done |
| [Algal blooms](experiments/algal-blooms/) | Sentinel-2 images of western Lake Erie, 202 sampled station-days, 2017–2022 | Is a cyanobacteria bloom present at this station? | Pilot done |
| [Cost and time](cost-comparison/) | Usage logs from five tests (all but algal blooms) | What would a general LLM cost for the same work? | Estimates done |

## Two Ways to Ask

A decision model can be used in two ways.
The direct approach asks the question of interest ("Is ice present on the river?") and uses the returned probability as it is, with no training.
The attribute approach instead asks many small, observable questions ("Is open water visible?", "Is there shore ice?", "Is the lens obscured?") and trains a small, calibrated classifier on the answers against existing labels, which requires labeled examples but lets the classifier weigh evidence the model would not combine correctly on its own.

## Findings So Far

The results suggest that the better approach depends on how familiar the concept is to a general model.
For familiar concepts, the direct question was as good as or better than the attribute approach: river ice reached a day-level AUC of 0.86 with the direct question against 0.81 with trained attributes, drought report severity reached a Spearman correlation of 0.69 against 0.58, and earthquake intensity read from newspapers reached 0.66 against 0.61.
In the [newspaper test](experiments/newspaper-drought/), the direct question about local drought tracked measured drought about as well as a simple count of articles using the word "drought" (Spearman 0.51 against 0.48), so for a concept that writers name directly, the decision model's value lies less in detection than in the distinctions it adds, such as local versus distant drought, relief, and dust.
For a concept that requires specialist knowledge, the attribute approach was clearly better: volcanic ash layers in [ocean drilling core photographs](experiments/ocean-cores/) plateaued at an AUC of 0.80 with the direct question, while 39 attribute questions and a classifier reached 0.93 on a hole the classifier had not seen.

Newspaper text matched a magnitude-distance prediction only where the labels themselves came partly from newspapers.
In the [earthquake test](experiments/earthquake-intensity/), intensities read from newspaper accounts of 14 earthquakes matched the labeled intensities about as well as a prediction from magnitude and distance alone across all 263 towns (Spearman 0.66 against 0.71), and much better than a keyword baseline on the same passages (0.35).
But 180 of those towns come from the 1886 and 1906 earthquakes, whose labels were compiled partly from newspapers; on the 83 towns with labels from observer and questionnaire reports, the magnitude-distance prediction did better (0.80 against 0.58, a difference at the edge of statistical significance that holds when any one earthquake is left out).
For this kind of problem, a decision model can draft an intensity for each town from accounts that would otherwise be read by hand, for an expert to check against a magnitude-distance prediction, but this test does not show that it adds information that such a prediction lacks.

Decision-model answers can also add to an existing operational product rather than replace a human step.
In the [drought report test](experiments/drought-reports/), adding report answers to the current U.S. Drought Monitor state raised the AUC for predicting that a county's rating would worsen within four weeks from 0.72 to 0.77, a modest but consistent gain (95% CI for the difference, 0.02–0.08).
Against a physical index designed for the target, the gain was smaller and not statistically significant: in the [algal bloom test](experiments/algal-blooms/), the chlorophyll index NDCI alone reached an AUC of 0.82 (mean of per-year values) for cyanobacteria blooms in Sentinel-2 images of Lake Erie, and NDCI plus natural-color answers scored 0.86, but the difference was not statistically significant (95% CI −0.02 to +0.10) and a buoy check did not repeat it.
Showing the model red-edge false-color and index images raised its own direct answer from 0.70 to 0.80, mostly because it read the index image back.
A follow-up asking whether a bloom would be at the station a week later found no statistically significant gain over a baseline built from NDCI around the station and the date (+0.02, 95% CI −0.02 to +0.05).

In every test, the labels were the weakest part of the evaluation, because operational records rarely describe what is visible in the image or written in the text.
A gage record marks ice that affects measurement rather than ice in view, shipboard core descriptions miss or over-call thin layers, drought reporters check impact boxes they never mention in their reports, the set of digitized newspapers changes from year to year, and historical earthquake intensities were partly compiled from newspaper accounts like those the model read.
Several practices follow from this experience, and [CONTRIBUTING.md](CONTRIBUTING.md) lists them in full: compare every model with a cheap baseline (the calendar, a physical measurement, or the current operational product), hold out whole sites rather than random items, write questions before seeing the test data, and include a "none of these" option in every multiple-choice question.

On cost, the advantage depends on the alternative: for the same inputs and questions, the decision model was only 1.3–2.0 times cheaper than the least expensive OpenAI and Anthropic models (GPT-6 Luna and Claude Haiku 5.5) when those models answer without thinking, but 13–145 times cheaper than mid-tier models such as GPT-6.1 Terra, Gemini 3.8 Flash, and Claude Sonnet 5.5, because it bills no output tokens; the [cost comparison](cost-comparison/) gives the estimates and their assumptions.

## Repository Layout

```text
experiments/
  ocean-cores/         volcanic ash layers in core photographs (images)
  river-ice/           ice on rivers in stream-gage webcam images (images)
  drought-reports/     public drought condition reports (text)
  newspaper-drought/   1930s newspapers and the Dust Bowl droughts (historical text)
  earthquake-intensity/  earthquake intensity from newspaper accounts, 1886–1959 (historical text)
  algal-blooms/          cyanobacteria blooms in Sentinel-2 images of Lake Erie (images, several views per item)
cost-comparison/       actual decision-model spend and estimated LLM cost and time for five experiments (all but algal blooms)
docs/                  the figure at the top of this page and the script that draws it
requirements.txt       Python packages, pinned to the versions used for the published runs
```

Each experiment folder has the same parts:

* `README.md`: question, result, interpretation, data, method, and the commands to reproduce it
* `scripts/`: download the data, ask the decision model, and score the answers
* `results/`: tables, figures, and the API usage log, all committed
* `data/` and `results/raw/`: downloaded inputs and raw API responses, which are not committed and which the scripts recreate

## Reproducing the Results

Every number in the repository can be regenerated from open data and the committed scripts with a Gemini API key.
Set up the shared environment once, from the repository root:

```sh
uv venv --python 3.13 && uv pip install -r requirements.txt
echo "GEMINI_API_KEY=your-key" > .env
```

The scripts read the key from the `GEMINI_API_KEY` environment variable or from a `.env` file at the repository root or in the experiment's folder; git ignores `.env`, and no script prints the key.
Then follow the Reproduce section of each experiment's README, which runs from that experiment's folder.
The download steps need no key, and the scoring steps make no API calls.

Rerunning the decision-model calls costs about what the original runs cost (the table below), and the main run scripts take a `--max-usd` spending cap.
Some inputs are live public records, so a rerun can differ slightly from the published results: drought reports can be edited or withdrawn, USGS webcam archives can change, and NOAA republishes the drought index each month with small revisions.

| Experiment | Download | API cost to rerun |
|---|---|---|
| [Ocean cores](experiments/ocean-cores/) | about 1.4 GB of core photographs and labels (3.4 GB on disk after tiling) | $1.67 for every run, or $0.79 for the two-hole attribute test alone |
| [River ice](experiments/river-ice/) | about 190 MB of webcam images | $0.78 |
| [Drought reports](experiments/drought-reports/) | about 190 MB, mostly Drought Monitor county statistics | $0.45 |
| [Newspaper drought](experiments/newspaper-drought/) | about 12 GB streamed, 60 MB kept | $0.39 |
| [Earthquake intensity](experiments/earthquake-intensity/) | about 43 GB streamed, 65 MB kept, plus a 13 MB label file | $0.73 |
| [Algal blooms](experiments/algal-blooms/) | about 28 MB of labels from NCEI, plus small windows of Sentinel-2 scenes read from AWS (43 MB of chips) | $0.26 (the original runs cost $0.27, including 51 calls repeated after a fix), plus $0.21 for the two forecast-pilot runs |

The [cost comparison](cost-comparison/) makes no paid calls; it reads the usage logs and counts tokens with Google's free `countTokens` endpoint, which also needs the key.

## Contributing, License, and Citation

* Contributions and test ideas: [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md)
* Security reports: [SECURITY.md](SECURITY.md)
* License: [MIT](LICENSE)
* Citation: [CITATION.cff](CITATION.cff)
