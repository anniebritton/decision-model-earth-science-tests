"""Stream American Stories archives and keep earthquake articles from each event's date window.

American Stories (Dell et al. 2023, CC BY 4.0) is the Library of Congress Chronicling America collection, re-OCRed and
split into articles. Each year is one archive of 0.4-7 GB, read as a stream; only kept articles are written.

Usage: python scripts/stream_articles.py [YEAR ...]   (default: every year in events.py)
Writes data/articles_<YEAR>.jsonl.
"""
import datetime as dt
import json
import re
import sys
import tarfile

import requests

from events import EVENTS

URL = "https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/main/faro_{}.tar.gz"
EQ = re.compile(r"\b(earthquakes?|quakes?|temblors?|seismic|tremors?)\b", re.I)
MIN_CHARS = 200


def stream(year, windows):
    r = requests.get(URL.format(year), stream=True, timeout=120)
    r.raise_for_status()
    r.raw.decode_content = True
    seen = kept = 0
    with open(f"data/articles_{year}.jsonl", "w") as f, tarfile.open(fileobj=r.raw, mode="r|gz") as t:
        for m in t:
            if not m.isfile() or not m.name.endswith(".json"):
                continue
            try:
                d = json.load(t.extractfile(m))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            date = (d.get("edition") or {}).get("date", "")
            try:
                day = dt.date.fromisoformat(date[:10])
            except ValueError:
                continue
            if not any(a <= day <= b for a, b in windows):
                continue
            for a in d.get("full articles", []):
                text = (a.get("article") or "").strip()
                seen += 1
                if len(text) >= MIN_CHARS and EQ.search(text):
                    f.write(json.dumps({"lccn": d.get("lccn") or {}, "date": date, "page": d.get("page_number"),
                                        "headline": a.get("headline", ""), "text": text}) + "\n")
                    kept += 1
    print(f"{year}: {seen} articles in the windows, {kept} kept", flush=True)


if __name__ == "__main__":
    by_year = {}
    for _, _, (a, b), *_ in EVENTS:
        by_year.setdefault(a[:4], []).append((dt.date.fromisoformat(a), dt.date.fromisoformat(b)))
    for y in sys.argv[1:] or sorted(by_year):
        stream(y, by_year[y])
