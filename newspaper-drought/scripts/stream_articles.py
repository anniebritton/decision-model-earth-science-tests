"""Stream one year of the American Stories newspaper archive and keep weather and crop articles.

American Stories (Dell et al. 2023, CC BY 4.0) is the Library of Congress Chronicling America collection,
re-OCRed and split into articles. Each year is one archive of 1-8 GB, so this script reads it as a stream and keeps
only articles that mention weather, moisture, or crops; nothing else is written to disk.

Usage: python scripts/stream_articles.py YEAR [YEAR ...]   (keeps articles from STATES only; counts cover all states)
Writes, per year:
* data/articles_<YEAR>.jsonl: kept articles (state, newspaper, date, headline, text)
* data/counts_<YEAR>.csv: per state and month, all articles and articles naming drought ("drought" or "drouth")
"""
import collections
import json
import re
import sys
import tarfile

import pandas as pd
import requests

URL = "https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/main/faro_{}.tar.gz"
KEEP = re.compile(r"\b(drouth|drought|dry spell|rain(s|fall|ed)?|moisture|crops?|wheat|corn|pastures?|dust|"
                  r"hot winds?|heat wave|weather|showers?)\b", re.I)
DROUGHT = re.compile(r"\b(drouth|drought)\b", re.I)
MIN_CHARS = 300
STATES = {"North Dakota", "Montana", "Minnesota"}


def stream(year):
    r = requests.get(URL.format(year), stream=True, timeout=120)
    r.raise_for_status()
    r.raw.decode_content = True
    counts = collections.Counter()
    kept = 0
    with open(f"data/articles_{year}.jsonl", "w") as out, tarfile.open(fileobj=r.raw, mode="r|gz") as t:
        for m in t:
            if not m.isfile() or not m.name.endswith(".json"):
                continue
            try:
                d = json.load(t.extractfile(m))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            lc = d.get("lccn") or {}
            state = lc.get("state") or "unknown"
            date = (d.get("edition") or {}).get("date", "")
            month = date[:7]
            for a in d.get("full articles", []):
                text = (a.get("article") or "").strip()
                counts[(state, month, "all")] += 1
                if DROUGHT.search(text):
                    counts[(state, month, "drought_word")] += 1
                if state in STATES and len(text) >= MIN_CHARS and KEEP.search(text):
                    out.write(json.dumps({"state": state, "newspaper": lc.get("title", ""), "lccn": lc.get("lccn", ""),
                                          "date": date, "page": d.get("page_number"),
                                          "headline": a.get("headline", ""), "text": text}) + "\n")
                    kept += 1
    rows = [{"state": s, "month": mo, "kind": k, "n": n} for (s, mo, k), n in counts.items()]
    c = pd.DataFrame(rows).pivot_table(index=["state", "month"], columns="kind", values="n", fill_value=0)
    c.reset_index().to_csv(f"data/counts_{year}.csv", index=False)
    print(f"{year}: {int(c['all'].sum())} articles, {kept} kept", flush=True)


if __name__ == "__main__":
    for y in sys.argv[1:]:
        stream(y)
