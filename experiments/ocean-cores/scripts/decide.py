"""Run Gemini Decision 1 over rendered core tiles, with caching and cost logging.

Reads GEMINI_API_KEY from the environment or a .env file (this folder or the repository root). Never prints it.

Usage:
  python -I scripts/decide.py probe TILE_ID              cost probe: one tile at every resolution and question set
  python -I scripts/decide.py run --variant A|B --resolution R [--limit N] [--sample balanced|all] [--seed S]

Every response is cached at results/raw/<run>/<tile>.json and every call is appended to results/usage.csv,
so reruns cost nothing and spending is auditable.
"""
import argparse
import base64
import csv
import datetime as dt
import json
import os
import sys
import time

import pandas as pd
import requests

MODEL = "gemini-decision-1"
URL = "https://generativelanguage.googleapis.com/v1beta/decisions"
PRICE_PER_MTOK = 0.10  # USD, paid tier, input only; output is free
HOLE = "U1424A"
TILES = f"data/interim/tiles_{HOLE}.csv"
QVERSION = "q1"

CONTEXT = {
    "A": (
        "The image shows a 20 cm interval of a split marine sediment core (the flat face of a section half) "
        "from scientific ocean drilling, photographed with a line-scan camera. "
        "Up-core is at the top of the image. "
        "The ruler at the left gives centimeters from the top of the 150 cm core section."
    ),
    "B": (
        "The image shows a 20 cm interval of a split marine sediment core (the flat face of a section half) "
        "from scientific ocean drilling, photographed with a line-scan camera. "
        "Up-core is at the top of the image. "
        "The ruler at the left gives centimeters from the top of the 150 cm core section. "
        "To the right of the photograph are three measurement curves on the same depth scale as the photograph, "
        "each scaled from low (left) to high (right) across the whole hole: "
        "MS is point magnetic susceptibility every 2 cm, GRA is gamma-ray bulk density every 2.5 cm, "
        "and L* is color lightness every 1 cm."
    ),
}

QUESTIONS = {
    "ash_present": {
        "type": "noul",
        "instructions": "Does this core interval contain a discrete volcanic ash (tephra) layer, lens, or pod?",
        "criteria": {
            "true_description": (
                "A distinct bed or pod of volcanic ash is visible: sand- or silt-sized volcanic glass or "
                "scoria that contrasts in color or texture with the surrounding mud, often with a sharp base, "
                "at any thickness including a few millimeters."
            ),
            "false_description": (
                "No discrete ash bed, lens, or pod; the interval is ordinary mud, ooze, or other sediment, "
                "possibly with color banding, burrows, or drilling disturbance."
            ),
        },
    },
    "ash_thickness": {
        "type": "choice",
        "instructions": (
            "What is the thickness of the thickest discrete volcanic ash layer in this interval, "
            "measured along the core using the ruler?"
        ),
        "criteria": {
            "none": "No discrete ash layer is present",
            "lt1cm": "Thinner than 1 cm",
            "1to5cm": "1 to 5 cm",
            "5to20cm": "5 to 20 cm",
            "gt20cm": "Fills the interval; thicker than the 20 cm shown",
        },
    },
    "lithology": {
        "type": "choice",
        "instructions": "What is the dominant sediment type over most of this interval?",
        "criteria": {
            "clay": "Clay or silty clay (terrigenous mud)",
            "diatom_ooze": "Diatom ooze or diatom-rich mud (biosiliceous)",
            "carbonate_ooze": "Nannofossil or foraminiferal ooze (calcareous)",
            "tephra": "Volcanic ash (tephra)",
            "sand_silt": "Terrigenous sand or silt",
            "other": "Something else",
        },
    },
    "laminated": {
        "type": "noul",
        "instructions": "Does this interval contain laminations?",
        "criteria": {
            "true_description": (
                "Fine, laterally continuous, parallel layers less than about 1 cm thick that are largely "
                "undisturbed by burrowing."
            ),
            "false_description": (
                "No laminations; the sediment is massive, mottled, burrowed, or shows only broad color bands."
            ),
        },
    },
    "bioturbation": {
        "type": "score",
        "instructions": "How intensely is this interval bioturbated (burrowed)?",
        "criteria": [
            "None: primary layering fully intact, no burrows",
            "Slight: a few discrete burrows, layering mostly intact",
            "Moderate: common burrows, layering partly disrupted",
            "Heavy: abundant burrows, layering largely destroyed",
            "Complete: sediment thoroughly mixed, no primary layering visible",
        ],
    },
    "clasts": {
        "type": "noul",
        "instructions": "Does this interval contain isolated gravel-sized clasts (larger than 2 mm) set in fine sediment?",
    },
    "disturbed": {
        "type": "noul",
        "instructions": "Does this interval show drilling disturbance?",
        "criteria": {
            "true_description": (
                "Drilling disturbance such as soupy or mousse-like texture, flow-in, upward-arched or smeared "
                "layers, fracturing into biscuits, gas voids, or cracks from coring."
            ),
            "false_description": "Sediment appears intact, with original structures preserved.",
        },
    },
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


def call(tile, variant, resolution, qkeys):
    path = f"data/interim/tiles/{HOLE}/{variant}/{tile}.jpg"
    img = base64.b64encode(open(path, "rb").read()).decode()
    body = {
        "model": MODEL,
        "input": [
            {"type": "text", "text": CONTEXT[variant] + "\n"},
            {"type": "image", "mime_type": "image/jpeg", "data": img, "resolution": resolution},
        ],
        "questions": {k: QUESTIONS[k] for k in qkeys},
    }
    for attempt in range(6):
        t0 = time.time()
        r = requests.post(URL, json=body, headers={"x-goog-api-key": key()}, timeout=120)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        break
    latency = time.time() - t0
    if r.status_code != 200:
        return None, {"status": r.status_code, "error": r.text[:500]}, latency
    return r.json(), None, latency


def log_usage(run, tile, variant, resolution, nq, resp, err, latency):
    os.makedirs("results", exist_ok=True)
    u = (resp or {}).get("usage", {})
    mods = {m["modality"]: m["tokens"] for m in u.get("input_tokens_by_modality", [])}
    row = {
        "utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "run": run, "tile": tile, "variant": variant, "resolution": resolution, "n_questions": nq,
        "input_tokens": u.get("total_input_tokens", ""), "image_tokens": mods.get("IMAGE", mods.get("image", "")),
        "text_tokens": mods.get("TEXT", mods.get("text", "")),
        "usd_paid_tier": (u.get("total_input_tokens", 0) or 0) * PRICE_PER_MTOK / 1e6,
        "latency_s": round(latency, 3), "status": "ok" if resp else err.get("status"),
    }
    new = not os.path.exists("results/usage.csv")
    with open("results/usage.csv", "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return row


def probe(tile):
    for variant in "AB":
        for res in ["low", "medium", "high", "ultra_high"]:
            for qs in (["ash_present"], list(QUESTIONS)):
                resp, err, lat = call(tile, variant, res, qs)
                row = log_usage("probe", tile, variant, res, len(qs), resp, err, lat)
                ash = resp["answers"]["ash_present"]["noul"] if resp else err
                print(f"{variant} {res:10s} q={len(qs)} tokens={row['input_tokens']} image={row['image_tokens']} "
                      f"${row['usd_paid_tier']:.6f} {lat:.2f}s P(ash)={ash}")


def run(args):
    tiles = pd.read_csv(TILES)
    if args.sample == "balanced":
        pos = tiles[tiles.ash_volcore == 1]
        neg = tiles[tiles.ash_volcore == 0]
        n = args.limit // 2
        tiles = pd.concat([pos.sample(min(n, len(pos)), random_state=args.seed),
                           neg.sample(min(n, len(neg)), random_state=args.seed)])
    elif args.limit:
        tiles = tiles.sample(args.limit, random_state=args.seed)
    name = f"{HOLE}_{args.variant}_{args.resolution}_{QVERSION}"
    out = f"results/raw/{name}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": MODEL, "context": CONTEXT[args.variant], "questions": QUESTIONS},
              open(f"{out}/_protocol.json", "w"), indent=2)
    spent, done = 0.0, 0
    for t in tiles.tile:
        f = f"{out}/{t}.json"
        if os.path.exists(f):
            continue
        resp, err, lat = call(t, args.variant, args.resolution, list(QUESTIONS))
        row = log_usage(name, t, args.variant, args.resolution, len(QUESTIONS), resp, err, lat)
        if resp:
            json.dump(resp, open(f, "w"))
            spent += row["usd_paid_tier"]
            done += 1
        else:
            print("error", t, err)
        if args.max_usd and spent > args.max_usd:
            print(f"stopping: spend cap ${args.max_usd} reached")
            break
        time.sleep(args.sleep)
    print(f"{name}: {done} new calls, ${spent:.4f} at paid-tier prices")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("probe")
    pp.add_argument("tile")
    pr = sub.add_parser("run")
    pr.add_argument("--variant", choices="AB", required=True)
    pr.add_argument("--resolution", default="high")
    pr.add_argument("--limit", type=int, default=0)
    pr.add_argument("--sample", choices=["balanced", "all"], default="all")
    pr.add_argument("--seed", type=int, default=0)
    pr.add_argument("--max-usd", type=float, default=1.0)
    pr.add_argument("--sleep", type=float, default=0.0)
    a = p.parse_args()
    probe(a.tile) if a.cmd == "probe" else run(a)
