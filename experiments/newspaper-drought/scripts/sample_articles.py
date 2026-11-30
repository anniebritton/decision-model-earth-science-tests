"""Draw the pilot sample of newspaper articles and attach the drought label for each state and month.

Usage: python scripts/sample_articles.py
Reads data/articles_<YEAR>.jsonl and data/counts_<YEAR>.csv from stream_articles.py, and data/pdsi_state.txt (NOAA
nClimDiv statewide Palmer Drought Severity Index, climdiv-pdsist), which it downloads if missing.
NOAA keeps only the newest monthly release; run n1 used climdiv-pdsist-v1.0.0-20261105, and later releases can revise
past values slightly.
Writes data/sample.csv (articles) and data/state_months.csv (one row per state and month, with PDSI and keyword counts).

* Segment: North Dakota, Montana, and Minnesota newspapers, April to September, 1931-1941.
* Up to PER_CELL articles per state and month, drawn at random from articles that mention weather, moisture, or crops.
* Article text is cut to MAX_CHARS characters to keep the cost per call low.
"""
import glob
import json
import os
import re

import numpy as np
import pandas as pd
import requests

STATES = {"Minnesota": "021", "Montana": "024", "North Dakota": "032"}
YEARS = range(1931, 1942)
MONTHS = range(4, 10)
PER_CELL = 18
MAX_CHARS = 2000
CLIMDIV = "https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/"


def fetch_pdsi():
    if os.path.exists("data/pdsi_state.txt"):
        return
    name = sorted(set(re.findall(r"climdiv-pdsist-v[\d.]+-\d{8}", requests.get(CLIMDIV, timeout=60).text)))[-1]
    print(f"downloading {name}")
    r = requests.get(CLIMDIV + name, timeout=120)
    r.raise_for_status()
    open("data/pdsi_state.txt", "w").write(r.text)


def pdsi():
    rows = []
    for line in open("data/pdsi_state.txt"):
        code, elem, year = line[:3], line[3:6], int(line[6:10])
        if elem != "005" or year not in YEARS:
            continue
        for st, c in STATES.items():
            if code == c:
                vals = [float(v) for v in line[10:].split()]
                rows += [{"state": st, "month": f"{year}-{m:02d}", "pdsi": vals[m - 1]} for m in MONTHS]
    return pd.DataFrame(rows)


def main():
    fetch_pdsi()
    arts = []
    for f in sorted(glob.glob("data/articles_*.jsonl")):
        arts += [json.loads(line) for line in open(f)]
    a = pd.DataFrame(arts)
    a["month"] = a.date.str[:7]
    a = a[a.state.isin(STATES) & a.month.isin({f"{y}-{m:02d}" for y in YEARS for m in MONTHS})]
    a = a.drop_duplicates(subset=["state", "date", "text"]).reset_index(drop=True)
    a["article_id"] = (a.state.str[:2].str.upper() + "-" + a.date + "-" + a.index.astype(str))

    counts = pd.concat([pd.read_csv(f) for f in glob.glob("data/counts_*.csv")])
    counts = counts[counts.state.isin(STATES)].groupby(["state", "month"])[["all", "drought_word"]].sum().reset_index()
    cells = pdsi().merge(counts, on=["state", "month"], how="left").fillna({"all": 0, "drought_word": 0})
    kept = a.groupby(["state", "month"]).size().rename("weather_articles").reset_index()
    kw = a.assign(d=a.text.str.contains(r"\b(?:drouth|drought)\b", case=False, regex=True)).groupby(
        ["state", "month"]).d.mean().rename("drought_share_weather").reset_index()
    cells = cells.merge(kept, on=["state", "month"], how="left").merge(kw, on=["state", "month"], how="left")
    cells["drought_share_all"] = cells.drought_word / cells["all"].replace(0, np.nan)
    cells.to_csv("data/state_months.csv", index=False)

    s = a.sample(frac=1, random_state=0).groupby(["state", "month"]).head(PER_CELL).copy()
    s["text"] = s.text.str.slice(0, MAX_CHARS)
    s = s.merge(cells[["state", "month", "pdsi"]], on=["state", "month"])
    s[["article_id", "state", "newspaper", "date", "month", "headline", "text", "pdsi"]].to_csv("data/sample.csv",
                                                                                            index=False)
    print(f"{len(a)} weather articles; {len(s)} sampled from {s.groupby(['state', 'month']).ngroups} state-months")
    print(cells.groupby("state").agg(months=("month", "size"), with_articles=("weather_articles", "count"),
                                     median_articles=("weather_articles", "median")))


if __name__ == "__main__":
    main()
