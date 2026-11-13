"""Ask Gemini Decision 1 many small visual-attribute questions per tile, to use as features for a trained classifier.

Instead of one interpretive question ("is there ash?"), each tile gets ~35 observable questions (sharp base, gritty
texture, darker band, pod, cracks...). The answers become a feature vector; scripts/fit_attributes.py fits a small
calibrated classifier on them against the shipboard labels.

Reads GEMINI_API_KEY from the environment or .env. Never prints it.

Usage (run without -I, since it imports decide.py from this directory):
  python scripts/decide_attributes.py probe TILE_ID [TILE_ID ...]
  python scripts/decide_attributes.py run [--hole U1424A] [--resolution high] [--limit N] [--max-usd 1.0]

Responses are cached at results/raw/<run>/<tile>.json; every call is logged to results/usage.csv.
"""
import argparse
import base64
import json
import os
import time

import pandas as pd
import requests

from decide import CONTEXT, HOLE, MODEL, URL, key, log_usage

AVERSION = "a1"
BAND = "a discrete band, bed, or layer that differs from the surrounding sediment"


def yn(instr, true=None, false=None):
    q = {"type": "noul", "instructions": instr}
    if true:
        q["criteria"] = {"true_description": true, "false_description": false}
    return q


ATTRS = {
    # Bands and their color relative to the host sediment
    "band_any": yn(f"Does this interval contain {BAND}?",
                   "A distinct band, bed, or layer is visible, of any thickness, contrasting in color or texture.",
                   "The sediment looks uniform, or varies only by gradual mottling."),
    "band_lighter": yn("Does this interval contain a band, bed, lens, or pod that is clearly lighter in color than the "
                       "sediment around it?"),
    "band_darker": yn("Does this interval contain a band, bed, lens, or pod that is clearly darker in color than the "
                      "sediment around it?"),
    "band_neutral_gray": yn("Does this interval contain a band or patch of neutral gray, black, or white color (no "
                            "green, olive, or brown tint) set in more greenish, olive, or brownish sediment?"),
    "band_thin": yn("Does this interval contain a distinct band thinner than 1 cm, measured with the ruler?"),
    "band_medium": yn("Does this interval contain a distinct band between 1 and 5 cm thick, measured with the ruler?"),
    "band_thick": yn("Does this interval contain a distinct band thicker than 5 cm, measured with the ruler?"),
    "contrast_strength": {
        "type": "score",
        "instructions": "How strong is the strongest color or texture contrast between any two parts of this interval?",
        "criteria": ["None: uniform sediment", "Faint: barely visible differences", "Moderate: clearly visible",
                     "Strong: sharp, obvious contrast", "Very strong: striking contrast"],
    },
    # Contacts and internal structure
    "sharp_base": yn("Does any band in this interval have a sharp, well-defined lower boundary?",
                     "A band's lower boundary is a crisp line, changing over a millimeter or two.",
                     "No band, or all lower boundaries are gradual or diffuse."),
    "sharp_top": yn("Does any band in this interval have a sharp, well-defined upper boundary?"),
    "gradational_top": yn("Does any band in this interval fade gradually upward into the sediment above it?"),
    "irregular_base": yn("Does any band in this interval have an irregular, wavy, or scoured lower boundary?"),
    "graded": yn("Does any band in this interval change in color or texture progressively from its base to its top "
                 "(graded)?"),
    "laminae": yn("Does this interval contain fine, parallel laminae thinner than about 1 cm?"),
    "color_banding": yn("Does this interval show broad, diffuse color bands with gradual boundaries?"),
    "dark_massive_layer": yn("Does this interval contain a dark brown, olive-black, or black layer with gradual "
                             "boundaries and a smooth, uniform texture?"),
    # Texture of the cut surface
    "gritty": yn("Does any part of this interval have a granular, sandy, or gritty-looking texture, unlike smooth mud?",
                 "Individual grains or a sandy, granular surface texture are visible in some part of the interval.",
                 "The whole cut surface looks smooth and fine-grained like mud or clay."),
    "speckled_dark": yn("Are there many small dark or black specks or grains concentrated in part of this interval?"),
    "speckled_light": yn("Are there many small white, bright, or glassy-looking specks or grains concentrated in part "
                         "of this interval?"),
    "crumbly": yn("Does any band look crumbly, loose, or friable, with a rough or pitted cut surface, unlike the "
                  "smooth cohesive mud around it?"),
    "sand_silt_bed": yn("Does this interval contain a bed of sand or coarse silt?"),
    # Shapes
    "lens_or_pod": yn("Does this interval contain a discontinuous lens, pod, or patch of contrasting sediment that does "
                      "not extend across the full core width?"),
    "dispersed_patches": yn("Are there several scattered patches or blebs of lighter, grainy sediment dispersed "
                            "through the mud?"),
    "burrow_fill": yn("Are there burrows filled with sediment of a contrasting color?"),
    "mottled": yn("Is the sediment mottled, with irregular blotches of slightly different color?"),
    "bioturbation": {
        "type": "score",
        "instructions": "How intensely is this interval bioturbated (burrowed)?",
        "criteria": ["None: primary layering fully intact", "Slight: a few discrete burrows",
                     "Moderate: common burrows, layering partly disrupted",
                     "Heavy: abundant burrows, layering largely destroyed",
                     "Complete: thoroughly mixed, no primary layering visible"],
    },
    "clasts": yn("Does this interval contain isolated gravel-sized clasts (larger than 2 mm) set in fine sediment?"),
    # Host sediment
    "host_color": {
        "type": "choice",
        "instructions": "What is the color of the dominant (host) sediment in this interval?",
        "criteria": {"greenish_gray": "Greenish gray or gray-green", "olive": "Olive or olive gray",
                     "brown": "Brown or brownish gray", "dark_gray_black": "Dark gray or black",
                     "light_gray_white": "Light gray or white"},
    },
    # Drilling disturbance and image artifacts
    "cracks": yn("Does the cut surface show open cracks or fractures?"),
    "biscuits": yn("Is the core broken into separate drilling biscuits, with gaps or smeared sediment between them?"),
    "soupy_smeared": yn("Does any part look soupy, flowed, smeared, or arched upward at the edges from coring?"),
    "voids": yn("Are there gaps, voids, or holes in the sediment?"),
    "surface_smear": yn("Is the cut surface smeared or scraped, obscuring the sediment structure?"),
    "image_poor": yn("Is the photograph too dark, blurry, washed out, or uneven in lighting to judge the sediment?"),
    # Direct interpretive question, same wording as q1, for comparison within the same call
    "ash_present": yn("Does this core interval contain a discrete volcanic ash (tephra) layer, lens, or pod?",
                      "A distinct bed or pod of volcanic ash is visible: sand- or silt-sized volcanic glass or scoria "
                      "that contrasts in color or texture with the surrounding mud, often with a sharp base, at any "
                      "thickness including a few millimeters.",
                      "No discrete ash bed, lens, or pod; the interval is ordinary mud, ooze, or other sediment, "
                      "possibly with color banding, burrows, or drilling disturbance."),
}


def call(tile, resolution, hole=HOLE):
    img = base64.b64encode(open(f"data/interim/tiles/{hole}/A/{tile}.jpg", "rb").read()).decode()
    body = {"model": MODEL,
            "input": [{"type": "text", "text": CONTEXT["A"] + "\n"},
                      {"type": "image", "mime_type": "image/jpeg", "data": img, "resolution": resolution}],
            "questions": ATTRS}
    for attempt in range(6):
        t0 = time.time()
        r = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=180)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    lat = time.time() - t0
    if r.status_code != 200:
        return None, {"status": r.status_code, "error": r.text[:500]}, lat
    return r.json(), None, lat


def run(tiles, resolution, max_usd, hole=HOLE):
    name = f"{hole}_A_{resolution}_{AVERSION}"
    out = f"results/raw/{name}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": MODEL, "context": CONTEXT["A"], "questions": ATTRS}, open(f"{out}/_protocol.json", "w"),
              indent=2)
    spent, done = 0.0, 0
    for t in tiles:
        f = f"{out}/{t}.json"
        if os.path.exists(f):
            continue
        resp, err, lat = call(t, resolution, hole)
        row = log_usage(name, t, "A", resolution, len(ATTRS), resp, err, lat)
        if resp:
            json.dump(resp, open(f, "w"))
            spent += row["usd_paid_tier"]
            done += 1
        else:
            print("error", t, err)
        if spent > max_usd:
            print(f"stopping: spend cap ${max_usd} reached")
            break
        if done and done % 100 == 0:
            print(f"{done} calls, ${spent:.3f}", flush=True)
    print(f"{name}: {done} new calls, ${spent:.4f} at paid-tier prices")
    return name


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe")
    pp.add_argument("tiles", nargs="+")
    pp.add_argument("--resolution", default="high")
    pr = sub.add_parser("run")
    pr.add_argument("--hole", default=HOLE)
    pr.add_argument("--resolution", default="high")
    pr.add_argument("--limit", type=int, default=0)
    pr.add_argument("--max-usd", type=float, default=1.0)
    a = p.parse_args()
    if a.cmd == "probe":
        for t in a.tiles:
            resp, err, lat = call(t, a.resolution)
            row = log_usage("probe_a1", t, "A", a.resolution, len(ATTRS), resp, err, lat)
            print(t, row["input_tokens"], f"${row['usd_paid_tier']:.5f}", f"{lat:.1f}s", err or "")
            if resp:
                for k, v in resp["answers"].items():
                    print(f"  {k:20s} {v.get('noul', v.get('score', v.get('choice')))}")
    else:
        tiles = pd.read_csv(f"data/interim/tiles_{a.hole}.csv").tile
        if a.limit:
            tiles = tiles.sample(a.limit, random_state=0)
        run(tiles, a.resolution, a.max_usd, a.hole)
