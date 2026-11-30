# Contributing

Ideas, questions, and new tests are welcome, and every contributor is expected to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to Contribute

* Suggest a test by opening an issue with the **New test idea** template.
  The strongest ideas have open data, an existing source of labels, and a person or team who currently reads or inspects that material by hand.
* Report a problem by opening an issue with the **Bug report** template, including the command, the error, and the commit.
* Add a test by opening a pull request that follows the structure below.
* Improve an existing test by rerunning it on new data, adding a baseline, or checking a result, and state which in the pull request.

## Structure of a Test

Each test is a folder under `experiments/`:

```text
experiments/<test-name>/
  README.md          question, result, interpretation, data, method, reproduce, next steps
  scripts/           download, ask the decision model, score
  results/           tables, figures, and the API usage log (committed)
  data/              downloaded inputs (not committed)
  results/raw/       raw API responses (not committed)
```

A new test should also be added to the table in the top-level [README](README.md) and, if it has a main run, to the cost comparison in [`cost-comparison/scripts/estimate.py`](cost-comparison/scripts/estimate.py).

## Standards for a Test

The tests in this repository follow a common set of practices, most of which came from problems encountered in the first three tests.

* Data must be open, with a documented source and license, and the scripts must be able to download it again from scratch.
* The README should state where the labels come from and how they could be wrong.
* Every test needs at least one inexpensive baseline that requires no model, such as the calendar, a physical measurement, the current operational product, or keyword rules.
* Transfer must be tested by holding out whole sites, holes, regions, or years, rather than random items from the same place and time.
* Questions should be written before looking at the test data; any later change is saved under a new version name and scored only on data not yet seen.
* Every multiple-choice question should include a "none of these" option.
* Intervals should be 95% bootstrap intervals, clustered by the unit held out.
* Every API call is logged (tokens, cost, latency, and status) to `results/usage.csv`, and every run has a spending cap.
* Results that do not work should be reported as plainly as results that do.

## Secrets and Personal Information

* API keys are never committed; scripts read them from `GEMINI_API_KEY` or a `.env` file, which git ignores.
* Text written by members of the public (for instance, the descriptions in drought reports) is not committed; derived answers and labels are committed, and the scripts download the text again.
* Names, email addresses, and exact locations of private individuals are not committed.

## Code and Writing Style

* Python 3.12 or later, with the standard scientific stack (pandas, numpy, scikit-learn, and matplotlib).
* Each script begins with a docstring giving its purpose, usage, and outputs.
* Markdown uses one sentence per line, Title Case headings, and American English, with lists reserved for items that are separate.
* Charts use thin marks, labeled values, a single y-axis, and a colorblind-safe palette.

## Pull Requests

* Each pull request covers one test or one change.
* The description states what changed, how it was checked, and what it cost to run.
* Results and figures in a pull request must come from the committed scripts.
