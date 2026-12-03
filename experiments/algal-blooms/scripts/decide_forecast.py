"""Forecast pilot: ask Gemini Decision 1 whether a bloom will be at a station about a week after the overpass.

The model sees five images in one request: the 24 km natural-color and NDCI context views (render_context.py) and the
6 km natural-color, red-edge and NDCI views (render_chips.py). A text line gives the date and three of the NDCI numbers
that the no-model baseline uses (at the station, and the 90th percentile within 3 and 12 km).

The questions (version f1) were written after looking at one context view of a scored pair, before any answers were
seen. With --no-year the same questions are asked with the year left out of the date (run f1n), so the model cannot
draw on remembered reports of a particular year's bloom.

Usage:
  python scripts/decide_forecast.py probe CHIP_ID
  python scripts/decide_forecast.py run [--no-year] [--max-usd 0.5]

Responses are cached at results/raw/high_forecast_f1/<chip_id>.json (f1n with --no-year); every call is logged to results/usage.csv.
"""
import argparse
import base64
import concurrent.futures as cf
import json
import os
import threading
import time

import pandas as pd
import requests

from decide_blooms import MODEL, URL, VIEW_TEXT, key, log_usage, yn

QVERSION = "f1"
RES = "high"
WORKERS = 6
RUN = f"{RES}_forecast_{QVERSION}"
NO_YEAR = False

CONTEXT = ("These are Sentinel-2 satellite images of western Lake Erie, all taken on {date}. A white cross marks a "
           "water-quality sampling station at the center of every image. The first two images cover 24 km by 24 km "
           "around the station; the last three zoom in to 6 km by 6 km. Gray areas have no data. Every scene is drawn "
           "with the same fixed brightness and color scales, so colors can be compared between scenes. Water at the "
           "station will be sampled again about one week after this date.\n"
           "Measured from the same image: NDCI at the station (averaged over 130 m) is {ndci:+.3f}; the 90th "
           "percentile of NDCI over open water is {p3:+.3f} within 3 km and {p12:+.3f} within 12 km. NDCI runs from "
           "about -0.1 in clear water to above +0.3 in dense blooms; higher means more chlorophyll.")
WIDE_TEXT = {
    "widenatural": "24 km natural-color image (bands 4, 3 and 2 as red, green and blue):",
    "widendci": ("24 km NDCI image, colored from -0.2 (dark purple) through blue and teal to +0.4 (yellow). Land also "
                 "shows high values:"),
}
VIEWS = ["widenatural", "widendci", "natural", "rededge", "ndci"]
ZOOM_PREFIX = "6 km view. "

QUESTIONS = {
    "f_week": yn("Will a cyanobacteria (blue-green algae) bloom be present in the water at the marked station about "
                 "one week after these images were taken?"),
    "f_now": yn("Is a cyanobacteria bloom present in the water at the marked station on the day of these images?"),
    "f_nearby": yn("In the 24 km views, is there bloom-colored water (green or yellow-green in natural color, teal to "
                   "yellow in NDCI) within about 5 km of the marked station?"),
    "f_widespread": yn("In the 24 km views, does bloom-colored water cover a large part of the open water?"),
    "f_edge": yn("Is the marked station at or near the edge of a patch or band of bloom-colored water, rather than "
                 "well inside one or far from any?"),
    "f_streaks": yn("In any view, are there green streaks, swirls, or scum lines on the water within about 5 km of the "
                    "marked station?"),
    "f_plume": yn("In the 24 km natural-color view, does brown or muddy river water reach to within about 3 km of the "
                  "marked station?"),
    "f_spread": yn("Does the pattern of bloom-colored water suggest a bloom is growing or spreading toward the marked "
                   "station?"),
    "f_stage": {
        "type": "choice",
        "instructions": ("Judging from the date and the images, which best describes the bloom season around the "
                         "marked station?"),
        "criteria": {"before": "Before any bloom has formed", "developing": "A bloom is starting or developing",
                     "peak": "A bloom is at or near its peak", "declining": "A bloom is fading or breaking up",
                     "other": "None of these"},
    },
}


def call(r):
    date = pd.Timestamp(r.scene_date).strftime("%B %-d") if NO_YEAR else r.scene_date[:10]
    parts = [{"type": "text", "text": CONTEXT.format(date=date, ndci=r.ndci, p3=r.ndci_p90_3km,
                                                      p12=r.ndci_p90_12km)}]
    for v in VIEWS:
        text = WIDE_TEXT[v] if v in WIDE_TEXT else ZOOM_PREFIX + VIEW_TEXT[v]
        img = base64.b64encode(open(f"data/chips/{r.chip_id}_{v}.jpg", "rb").read()).decode()
        parts += [{"type": "text", "text": text},
                  {"type": "image", "mime_type": "image/jpeg", "data": img, "resolution": RES}]
    body = {"model": MODEL, "input": parts, "questions": QUESTIONS}
    resp, t0 = None, time.time()
    for attempt in range(6):
        t0 = time.time()
        try:
            resp = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=180)
        except requests.RequestException:
            resp = None
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        if resp.status_code == 429 or resp.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    lat = time.time() - t0
    if resp is None or resp.status_code != 200:
        return None, {"status": getattr(resp, "status_code", "network"), "error": getattr(resp, "text", "")[:500]}, lat
    return resp.json(), None, lat


def rows():
    f = pd.read_csv("data/forecast_pairs.csv")
    v = pd.read_csv("data/chip_values.csv")[["chip_id", "ndci"]]
    c = pd.read_csv("data/context_values.csv")
    return f.merge(v, on="chip_id").merge(c, on="chip_id")


def run(max_usd):
    out = f"results/raw/{RUN}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": MODEL, "context": CONTEXT, "date_without_year": NO_YEAR, "views": VIEWS, "questions": QUESTIONS},
              open(f"{out}/_protocol.json", "w"), indent=2)
    todo = [r for r in rows().itertuples() if not os.path.exists(f"{out}/{r.chip_id}.json")]
    state, lock = {"spent": 0.0, "done": 0}, threading.Lock()

    def one(r):
        if state["spent"] > max_usd:
            return
        resp, err, lat = call(r)
        with lock:
            row = log_usage(RUN, r.chip_id, RES, len(QUESTIONS), resp, err, lat)
            if resp:
                json.dump(resp, open(f"{out}/{r.chip_id}.json", "w"))
                state["spent"] += row["usd_paid_tier"]
                state["done"] += 1
            else:
                print("error", r.chip_id, err, flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    print(f"{RUN}: {state['done']} calls, ${state['spent']:.4f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("probe").add_argument("chip")
    pr = sub.add_parser("run")
    pr.add_argument("--max-usd", type=float, default=0.5)
    pr.add_argument("--no-year", action="store_true")
    a = p.parse_args()
    if getattr(a, "no_year", False):
        NO_YEAR, RUN = True, f"{RES}_forecast_{QVERSION}n"
    if a.cmd == "probe":
        r = next(x for x in rows().itertuples() if x.chip_id == a.chip)
        resp, err, lat = call(r)
        row = log_usage("probe_forecast", r.chip_id, RES, len(QUESTIONS), resp, err, lat)
        print(r.chip_id, row["input_tokens"], f"${row['usd_paid_tier']:.5f}", f"{lat:.1f}s", err or "")
        for k, v in (resp or {}).get("answers", {}).items():
            print(f"  {k:14s} {v.get('noul', v.get('probabilities'))}")
    else:
        run(a.max_usd)
