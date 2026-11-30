"""Ask Gemini Decision 1 observable questions about each gage-camera image, to use as classifier features.

Same recipe as the IODP core pilot: many small visual questions per image, then a small calibrated classifier on the
answers (scripts/fit_ice.py). Two interpretive questions (ice present, ice affecting flow) are asked in the same call
for comparison.

Reads GEMINI_API_KEY from the environment or a .env file (this folder or the repository root). Never prints it.

Usage:
  python scripts/decide_ice.py probe IMAGE_ID [IMAGE_ID ...]
  python scripts/decide_ice.py run [--resolution high] [--limit N] [--max-usd 2.0]

Responses are cached at results/raw/<run>/<image_id>.json; every call is logged to results/usage.csv.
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
QVERSION = "i1"
WORKERS = 6
CONTEXT = ("The image is a winter still frame from a fixed U.S. Geological Survey webcam at a stream-gaging station, "
           "looking at a river or stream channel. Text overlays give the station name and timestamp.")


def yn(instr, true=None, false=None):
    q = {"type": "noul", "instructions": instr}
    if true:
        q["criteria"] = {"true_description": true, "false_description": false}
    return q


QUESTIONS = {
    # Water surface
    "open_water": yn("Is open, unfrozen water surface visible in the channel?",
                     "Some liquid water surface is visible: dark, reflective, rippled, or flowing.",
                     "No liquid water surface is visible; the channel is ice- or snow-covered, hidden, or not shown."),
    "reflections": yn("Does the water surface show clear reflections of trees, banks, structures, or sky?"),
    "ripples_flow": yn("Does the water surface show ripples, waves, riffles, or a visibly flowing texture?"),
    "dark_water": yn("Is there a dark band or patch of water that contrasts with white snow or ice nearby?"),
    # Ice
    "ice_cover": {
        "type": "score",
        "instructions": "How much of the visible channel surface is covered by ice (including snow-covered ice)?",
        "criteria": ["None: no ice on the channel", "Border ice only: thin strips along the banks",
                     "Partial: less than half of the channel surface", "Most: more than half of the channel surface",
                     "Complete: bank to bank"],
    },
    "complete_cover": yn("Is the visible channel surface covered by ice or snow from bank to bank, with no open water?"),
    "shore_ice": yn("Are there shelves or rims of ice attached along the banks or edges of the channel?"),
    "floating_ice": yn("Are there floating pieces of ice, ice pans, or slush on the water?"),
    "slush_texture": yn("Does part of the water surface look slushy, grainy, or mottled white, like frazil or slush ice?"),
    "open_lead": yn("Is there a lane, hole, or strip of open water through an otherwise ice-covered surface?"),
    "ice_jam": yn("Are there jumbled, piled, or upended blocks of ice?"),
    "thin_clear_ice": yn("Is there a smooth, glassy, gray or translucent sheet of thin ice on the water surface?"),
    "ice_on_structures": yn("Is ice built up on rocks, logs, bridge piers, banks, or gaging structures at the water line?"),
    "snow_on_channel": yn("Is there a smooth white snow layer lying on the channel surface itself?"),
    "tracks_on_channel": yn("Are there footprints, animal tracks, or ski or vehicle tracks across the channel surface?"),
    "channel_like_ground": yn("Does the channel look indistinguishable from the snow-covered ground around it?"),
    "surface_look": {
        "type": "choice",
        "instructions": "Which best describes most of the visible channel surface?",
        "criteria": {"dark_liquid": "Dark or colored liquid water", "white_matte": "White, matte, snow-like",
                     "gray_glassy": "Gray, smooth, glassy", "mottled": "Mottled or patchy white and dark",
                     "not_visible": "The channel surface is not visible",
                     "other": "None of these"},
    },
    # Surroundings and weather
    "snow_on_banks": yn("Is there snow on the banks or ground?"),
    "snow_falling": yn("Is snow or rain visibly falling?"),
    "frost_on_vegetation": yn("Is there frost or rime on trees, grass, or other vegetation?"),
    "bright_sun": yn("Is the scene in bright, direct sunlight with sharp shadows?"),
    "fog": yn("Is the scene hazy or foggy?"),
    # Image quality and view
    "lens_obscured": yn("Is the camera lens partly obscured by water droplets, frost, snow, ice, or condensation?"),
    "view_blocked": yn("Do branches, vegetation, or structures hide most of the channel from view?"),
    "channel_share": {
        "type": "score",
        "instructions": "How much of the image area shows the river or stream channel surface?",
        "criteria": ["None", "Small: under 10%", "Moderate: 10-30%", "Large: 30-60%", "Most: over 60%"],
    },
    "too_dark": yn("Is the image too dark to see the channel surface?"),
    "image_poor": yn("Is the photograph blurry, washed out, overexposed, or otherwise too poor to judge the water "
                     "surface?"),
    # Direct interpretive questions, for comparison
    "ice_present": yn("Is ice present on the river or stream surface in this image?"),
    "ice_affected": yn("Is ice likely to be affecting streamflow at this gage, so that the water level would not give "
                       "a reliable discharge?",
                       "The channel has substantial ice: cover, shore ice, jams, or slush that would alter the "
                       "relation between water level and flow.",
                       "The channel is open, or ice is negligible."),
}


def key():
    k = os.environ.get("GEMINI_API_KEY")
    for env in (".env", "../../.env"):  # this experiment's folder, then the repository root
        if not k and os.path.exists(env):
            for line in open(env):
                if line.startswith("GEMINI_API_KEY="):
                    k = line.strip().split("=", 1)[1]
    if not k:
        sys.exit("GEMINI_API_KEY is not set")
    return k


def call(path, resolution):
    img = base64.b64encode(open(path, "rb").read()).decode()
    body = {"model": MODEL,
            "input": [{"type": "text", "text": CONTEXT + "\n"},
                      {"type": "image", "mime_type": "image/jpeg", "data": img, "resolution": resolution}],
            "questions": QUESTIONS}
    for attempt in range(6):
        t0 = time.time()
        try:
            r = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=180)
        except requests.RequestException as e:
            time.sleep(min(60, 5 * 2 ** attempt))
            r = None
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    lat = time.time() - t0
    if r is None or r.status_code != 200:
        return None, {"status": getattr(r, "status_code", "network"), "error": getattr(r, "text", "")[:500]}, lat
    return r.json(), None, lat


def log_usage(run, image_id, resolution, resp, err, latency):
    os.makedirs("results", exist_ok=True)
    u = (resp or {}).get("usage", {})
    row = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "run": run, "image": image_id,
           "resolution": resolution, "n_questions": len(QUESTIONS), "input_tokens": u.get("total_input_tokens", ""),
           "usd_paid_tier": (u.get("total_input_tokens", 0) or 0) * PRICE_PER_MTOK / 1e6,
           "latency_s": round(latency, 3), "status": "ok" if resp else err.get("status")}
    new = not os.path.exists("results/usage.csv")
    with open("results/usage.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def run(images, resolution, max_usd):
    name = f"{resolution}_{QVERSION}"
    out = f"results/raw/{name}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": MODEL, "context": CONTEXT, "questions": QUESTIONS}, open(f"{out}/_protocol.json", "w"),
              indent=2)
    todo = [im for _, im in images.iterrows() if not os.path.exists(f"{out}/{im.image_id}.json")]
    state = {"spent": 0.0, "done": 0}
    lock = threading.Lock()

    def one(im):
        if state["spent"] > max_usd:
            return
        resp, err, lat = call(im.path, resolution)
        with lock:
            row = log_usage(name, im.image_id, resolution, resp, err, lat)
            if resp:
                json.dump(resp, open(f"{out}/{im.image_id}.json", "w"))
                state["spent"] += row["usd_paid_tier"]
                state["done"] += 1
                if state["done"] % 200 == 0:
                    print(f"{state['done']} calls, ${state['spent']:.3f}", flush=True)
            else:
                print("error", im.image_id, err, flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    if state["spent"] > max_usd:
        print(f"stopped: spend cap ${max_usd} reached")
    print(f"{name}: {state['done']} new calls, ${state['spent']:.4f} at paid-tier prices")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe")
    pp.add_argument("images", nargs="+")
    pp.add_argument("--resolution", default="high")
    pr = sub.add_parser("run")
    pr.add_argument("--resolution", default="high")
    pr.add_argument("--limit", type=int, default=0)
    pr.add_argument("--max-usd", type=float, default=2.0)
    a = p.parse_args()
    imgs = pd.read_csv("data/images.csv")
    if a.cmd == "probe":
        for i in a.images:
            im = imgs[imgs.image_id == i].iloc[0]
            resp, err, lat = call(im.path, a.resolution)
            row = log_usage("probe", i, a.resolution, resp, err, lat)
            print(i, "estimated" if im.estimated else "normal", row["input_tokens"], f"${row['usd_paid_tier']:.5f}",
                  f"{lat:.1f}s", err or "")
            if resp:
                for k, v in resp["answers"].items():
                    print(f"  {k:22s} {v.get('noul', v.get('score', v.get('choice')))}")
    else:
        if a.limit:
            imgs = imgs.sample(a.limit, random_state=0)
        run(imgs, a.resolution, a.max_usd)
