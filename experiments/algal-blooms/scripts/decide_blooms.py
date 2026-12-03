"""Ask Gemini Decision 1 about each Sentinel-2 chip, in three arms that differ only in which views the model sees.

* natural:  the natural-color image
* rededge:  natural color plus red-edge false color
* all:      natural color, red-edge false color, and the NDCI index image
Each view is a separate image, preceded by a text line that says what it shows. Every arm asks the natural-color
questions and the direct questions; the red-edge and index questions are asked only in the arms that show that view.

The questions (version b1) were written after inspecting four example chips and a four-chip test call, and before
any answers on the remaining chips were seen. Those four chips stay in the data.

Reads GEMINI_API_KEY from the environment or a .env file (this folder or the repository root). Never prints it.

Usage:
  python scripts/decide_blooms.py probe CHIP_ID [--arm all]
  python scripts/decide_blooms.py run [--arms natural rededge all] [--resolution high] [--max-usd 1.0]

Responses are cached at results/raw/<resolution>_<arm>_b1/<chip_id>.json; every call is logged to results/usage.csv.
"""
import argparse
import base64
import concurrent.futures as cf
import csv
import datetime as dt
import json
import os
import sys
import threading
import time

import pandas as pd
import requests

MODEL = "gemini-decision-1"
URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
PRICE_PER_MTOK = 0.10
QVERSION = "b1"
WORKERS = 6
ARMS = {"natural": ["natural"], "rededge": ["natural", "rededge"], "all": ["natural", "rededge", "ndci"]}

CONTEXT = ("These are Sentinel-2 satellite images of the same 6 km by 6 km area of western Lake Erie, taken on one "
           "summer or autumn day. A white cross marks a water-quality sampling station at the center. Gray areas have "
           "no data. Every scene is drawn with the same fixed brightness and color scales, so colors can be compared "
           "between scenes.")
VIEW_TEXT = {
    "natural": "Natural-color image (Sentinel-2 bands 4, 3 and 2 as red, green and blue):",
    "rededge": ("Red-edge false-color image (band 5 at 705 nm as red, band 4 as green, band 3 as blue). Water rich in "
                "chlorophyll looks pink to magenta; clear water looks blue; clouds and haze look white:"),
    "ndci": ("NDCI chlorophyll index image, colored from -0.2 (dark purple) through blue and teal to +0.4 (yellow) on "
             "the same scale in every scene. Higher values mean more chlorophyll; land also shows high values:"),
}


def yn(instr, true=None, false=None):
    q = {"type": "noul", "instructions": instr}
    if true:
        q["criteria"] = {"true_description": true, "false_description": false}
    return q


NATURAL_Q = {
    "n_green_tint": yn("In the natural-color image, does the water at the marked station have a distinct green or "
                       "yellow-green tint?"),
    "n_scum": yn("In the natural-color image, is there bright green surface scum, paint-like slicks, or mats of algae "
                 "on the water at or near the marked station?"),
    "n_streaks": yn("In the natural-color image, are there green streaks, swirls, or filaments on the water surface "
                    "anywhere in the image?"),
    "n_brown": yn("In the natural-color image, is the water at the marked station brown, tan, or muddy, as from "
                  "suspended sediment?"),
    "n_haze": yn("In the natural-color image, is the water at the marked station seen through haze, thin cloud, or "
                 "smoke, so that its color is washed out?"),
    "n_glint": yn("In the natural-color image, is there bright sun glint or glare on the water near the marked "
                  "station?"),
    "n_cloud_near": yn("In the natural-color image, are there clouds or cloud shadows within about 1 km of the marked "
                       "station?"),
    "n_land": yn("Is land or shoreline visible anywhere in the natural-color image?"),
    "n_color": {
        "type": "choice",
        "instructions": "In the natural-color image, which best describes the water color at the marked station?",
        "criteria": {"blue_dark": "Blue, dark blue, or dark gray-green", "green": "Green or blue-green",
                     "bright_green": "Bright green or yellow-green", "brown": "Brown or tan",
                     "white": "Milky, white, or washed out", "other": "None of these"},
    },
}
REDEDGE_Q = {
    "r_pink": yn("In the red-edge false-color image, is the water at the marked station pink, magenta, or purple "
                 "rather than blue?"),
    "r_patches": yn("In the red-edge false-color image, are there pink or magenta patches, streaks, or swirls on the "
                    "water anywhere in the image?"),
}
INDEX_Q = {
    "i_high": yn("In the NDCI index image, is the water at the marked station teal, green, or yellow rather than dark "
                 "purple or blue?"),
    "i_very_high": yn("In the NDCI index image, is the water at the marked station yellow or yellow-green, the top of "
                      "the scale?"),
    "i_patchy": yn("In the NDCI index image, does the water show patchy or streaky high values rather than a smooth, "
                   "even field?"),
}
DIRECT_Q = {
    "d_bloom": yn("Is a cyanobacteria (blue-green algae) bloom present in the water at the marked station?"),
    "d_dense": yn("Is a dense cyanobacteria bloom, with visible surface scum or streaks, present at the marked "
                  "station?"),
}


def questions(arm):
    q = dict(NATURAL_Q)
    if "rededge" in ARMS[arm]:
        q.update(REDEDGE_Q)
    if "ndci" in ARMS[arm]:
        q.update(INDEX_Q)
    q.update(DIRECT_Q)
    return q


def key():
    k = os.environ.get("GEMINI_API_KEY")
    for env in (".env", "../../.env"):
        if not k and os.path.exists(env):
            for line in open(env):
                if line.startswith("GEMINI_API_KEY="):
                    k = line.strip().split("=", 1)[1]
    if not k:
        sys.exit("GEMINI_API_KEY is not set")
    return k


def call(chip_id, arm, resolution):
    parts = [{"type": "text", "text": CONTEXT}]
    for v in ARMS[arm]:
        img = base64.b64encode(open(f"data/chips/{chip_id}_{v}.jpg", "rb").read()).decode()
        parts += [{"type": "text", "text": VIEW_TEXT[v]},
                  {"type": "image", "mime_type": "image/jpeg", "data": img, "resolution": resolution}]
    body = {"model": MODEL, "input": parts, "questions": questions(arm)}
    r = None
    for attempt in range(6):
        t0 = time.time()
        try:
            r = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=180)
        except requests.RequestException:
            r = None
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    lat = time.time() - t0
    if r is None or r.status_code != 200:
        return None, {"status": getattr(r, "status_code", "network"), "error": getattr(r, "text", "")[:500]}, lat
    return r.json(), None, lat


def log_usage(run, chip_id, resolution, n_q, resp, err, latency):
    os.makedirs("results", exist_ok=True)
    u = (resp or {}).get("usage", {})
    row = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "run": run, "image": chip_id,
           "resolution": resolution, "n_questions": n_q, "input_tokens": u.get("total_input_tokens", ""),
           "usd_paid_tier": (u.get("total_input_tokens", 0) or 0) * PRICE_PER_MTOK / 1e6,
           "latency_s": round(latency, 3), "status": "ok" if resp else err.get("status")}
    new = not os.path.exists("results/usage.csv")
    with open("results/usage.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def run(chips, arms, resolution, max_usd):
    state = {"spent": 0.0, "done": 0}
    lock = threading.Lock()
    for arm in arms:
        name = f"{resolution}_{arm}_{QVERSION}"
        out = f"results/raw/{name}"
        os.makedirs(out, exist_ok=True)
        json.dump({"model": MODEL, "context": CONTEXT, "views": {v: VIEW_TEXT[v] for v in ARMS[arm]},
                   "questions": questions(arm)}, open(f"{out}/_protocol.json", "w"), indent=2)
        todo = [c for c in chips if not os.path.exists(f"{out}/{c}.json")]

        def one(c):
            if state["spent"] > max_usd:
                return
            resp, err, lat = call(c, arm, resolution)
            with lock:
                row = log_usage(name, c, resolution, len(questions(arm)), resp, err, lat)
                if resp:
                    json.dump(resp, open(f"{out}/{c}.json", "w"))
                    state["spent"] += row["usd_paid_tier"]
                    state["done"] += 1
                else:
                    print("error", c, err, flush=True)

        with cf.ThreadPoolExecutor(WORKERS) as ex:
            list(ex.map(one, todo))
        print(f"{name}: done, running total {state['done']} calls, ${state['spent']:.4f}", flush=True)
        if state["spent"] > max_usd:
            print(f"stopped: spend cap ${max_usd} reached")
            return


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe")
    pp.add_argument("chips", nargs="+")
    pp.add_argument("--arm", default="all", choices=list(ARMS))
    pp.add_argument("--resolution", default="high")
    pr = sub.add_parser("run")
    pr.add_argument("--arms", nargs="+", default=list(ARMS), choices=list(ARMS))
    pr.add_argument("--resolution", default="high")
    pr.add_argument("--max-usd", type=float, default=1.0)
    a = p.parse_args()
    if a.cmd == "probe":
        for c in a.chips:
            resp, err, lat = call(c, a.arm, a.resolution)
            row = log_usage("probe", c, a.resolution, len(questions(a.arm)), resp, err, lat)
            print(c, a.arm, row["input_tokens"], f"${row['usd_paid_tier']:.5f}", f"{lat:.1f}s", err or "")
            if resp:
                for k, v in resp["answers"].items():
                    print(f"  {k:14s} {v.get('noul', v.get('probabilities'))}")
    else:
        chips = sorted(pd.read_csv("data/chip_values.csv").chip_id)
        run(chips, a.arms, a.resolution, a.max_usd)
