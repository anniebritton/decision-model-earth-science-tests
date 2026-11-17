# Decision Model Earth Science Tests

Small, reproducible tests of decision models on Earth and environmental science data.

A decision model answers structured questions about an input (yes/no, multiple choice, or a score) and returns
probabilities instead of free text.
These tests use Gemini Decision 1, which costs a fraction of a cent per image.
Each test pairs open data with an existing label source, holds out whole sites or holes to check transfer,
and reports cost alongside accuracy.

## Tests

| Test | Data | Question | Status |
|---|---|---|---|
| [Ocean drilling cores](ocean-cores/) | IODP Expedition 346 core photographs, 2 holes | Where are the volcanic ash layers? | Two-hole transfer test done |
| [River ice](river-ice/) | USGS stream-gage webcams, 12 sites, winter 2024–25 | Is ice affecting flow at this gage? | Pilot done |

## Two Ways to Ask

* **Direct:** ask the question you care about ("Is ice present on the river?") and use the probability as is.
* **Attributes:** ask many small observable questions ("open water visible?", "shore ice?", "lens obscured?"),
  then train a small calibrated classifier on the answers against existing labels.

## What We Have Learned So Far

* Ask directly when the concept is familiar.
  - River ice: the direct question reached AUC 0.86 with no training; trained attributes reached 0.81.
* Break the question down when the concept needs specialist knowledge.
  - [Volcanic ash layers](ocean-cores/) in ocean-drilling core photos: the direct question plateaued at AUC 0.80,
    while 39 attribute questions plus a classifier reached AUC 0.93 on a hole it was not trained on.
* Labels are the hardest part.
  Operational records rarely record what is visible in the image: a gage record marks ice that affects
  measurement, not ice in view, and core descriptions miss or over-call thin layers.
* Always compare with a cheap baseline, such as the calendar for seasonal targets or a physical measurement.
* Hold out whole sites, not random images, or transfer is overstated.
* Keep question sets small and written before seeing the test data; add a "none of these" option to every
  multiple-choice question.

## Running a Test

Each folder has its own README with data sources, method, results, and commands.
Tests share one Python environment at the repository root:

```sh
uv venv && uv pip install pandas numpy scikit-learn requests matplotlib pillow
```

Set `GEMINI_API_KEY` in the environment or in a `.env` file in the test folder.
Large data and raw API responses are not committed; scripts download and regenerate them.
