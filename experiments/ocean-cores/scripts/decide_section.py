"""Whole-section variant (C): one image per core section, questions asked per 20 cm interval.

The image is billed once per request and each question adds ~110 tokens, so this costs roughly a third of tiling.
Answers are written per tile in the same format as decide.py, so score.py works unchanged.

Usage:
  python -I scripts/decide_section.py render
  python -I scripts/decide_section.py run --resolution R --questions all|ash [--limit N]

A hard cap (BUDGET_USD) applies to the sum of all variant C calls in results/usage.csv.
"""
import argparse
import base64
import glob
import json
import os
import re
import time

import pandas as pd
import requests
from PIL import Image, ImageDraw

import build_tiles as bt
import decide as dc

BUDGET_USD = 1.00
HOLE = dc.HOLE
OUT_IMG = f"data/interim/sections/{HOLE}/C"
PX_CM = bt.PROTOCOL["px_per_mm"] * 10
BAND_PX = 260

CONTEXT = (
    "The image shows one complete core section (up to 150 cm long) of a split marine sediment core "
    "(the flat face of a section half) from scientific ocean drilling, photographed with a line-scan camera. "
    "Up-core is at the top of the image. "
    "The margin at the left is divided into 20 cm depth bands with alternating shading, each labeled with its "
    "range in centimeters from the top of the section (for example 20-40). "
    "Each question refers to one band; consider only the core beside that band."
)


def render():
    os.makedirs(OUT_IMG, exist_ok=True)
    ss = pd.read_csv(f"{bt.RAW}/Section_summary/data_by_hole/{bt.EXP}-{HOLE}-SECTSUM.csv")
    ss["sect"] = ss.Sect.astype(str)
    imgs = {}
    for p in glob.glob(f"{bt.RAW}/Section-half_images/{HOLE}_trim/*_trim.jpg"):
        m = re.search(r"-(\d+)([a-z])-(\w+)-a_", os.path.basename(p))
        imgs[(float(m.group(1)), m.group(3).upper())] = p
    Image.MAX_IMAGE_PIXELS = None
    f = bt.font(64)
    n = 0
    for _, s in ss.iterrows():
        key = (float(s.Core), s.sect)
        if s.sect == "CC" or key not in imgs:
            continue
        L = s["Curated length (m)"] * 100
        src = Image.open(imgs[key])
        im = src.resize((round(src.width * PX_CM * L / src.height), round(L * PX_CM)), Image.LANCZOS)
        canvas = Image.new("RGB", (im.width + BAND_PX, im.height), "white")
        canvas.paste(im, (BAND_PX, 0))
        dr = ImageDraw.Draw(canvas)
        for i, top in enumerate(range(0, int(L), 20)):
            bot = min(top + 20, L)
            if bot - top < bt.PROTOCOL["min_tile_cm"]:
                continue
            y0, y1 = round(top * PX_CM), round(bot * PX_CM)
            dr.rectangle([0, y0, BAND_PX - 12, y1 - 1], fill="#d9d9d9" if i % 2 else "#ffffff", outline="black", width=3)
            dr.text((14, (y0 + y1) // 2 - 34), f"{top}-{int(bot)}", fill="black", font=f)
        sid = f"{bt.EXP}-{HOLE}-{int(s.Core)}{s.Type}-{s.sect}"
        canvas.save(f"{OUT_IMG}/{sid}.jpg", quality=bt.PROTOCOL["jpeg_quality"])
        n += 1
    print(n, "section images")


def spent():
    if not os.path.exists("results/usage.csv"):
        return 0.0
    u = pd.read_csv("results/usage.csv")
    return float(u[u.variant == "C"].usd_paid_tier.sum())


def run(args):
    tiles = pd.read_csv(dc.TILES)
    tiles["section"] = tiles.tile.str.rsplit("-", n=1).str[0]
    qbase = dc.QUESTIONS if args.questions == "all" else {"ash_present": dc.QUESTIONS["ash_present"]}
    name = f"{HOLE}_C_{args.resolution}_{args.questions}_q1"
    out = f"results/raw/{name}"
    os.makedirs(out, exist_ok=True)
    json.dump({"model": dc.MODEL, "context": CONTEXT, "questions": qbase, "band_px": BAND_PX},
              open(f"{out}/_protocol.json", "w"), indent=2)
    sections = sorted(tiles.section.unique())
    if args.limit:
        sections = sections[: args.limit]
    for sec in sections:
        st = tiles[tiles.section == sec]
        if all(os.path.exists(f"{out}/{t}.json") for t in st.tile):
            continue
        if spent() >= BUDGET_USD:
            print(f"stopping: variant C budget ${BUDGET_USD} reached")
            break
        qs = {}
        for _, t in st.iterrows():
            band = f"{int(t.top_cm)}-{int(t.bot_cm)}"
            for k, q in qbase.items():
                q = dict(q)
                q["instructions"] = f"In the depth band labeled {band} cm only: " + q["instructions"]
                qs[f"{k}__{int(t.top_cm):03d}"] = q
        img = base64.b64encode(open(f"{OUT_IMG}/{sec}.jpg", "rb").read()).decode()
        body = {"model": dc.MODEL,
                "input": [{"type": "text", "text": CONTEXT + "\n"},
                          {"type": "image", "mime_type": "image/jpeg", "data": img, "resolution": args.resolution}],
                "questions": qs}
        for attempt in range(6):
            t0 = time.time()
            r = requests.post(dc.URL, json=body, headers={"x-goog-api-key": dc.key()}, timeout=180)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(min(60, 5 * 2 ** attempt))
                continue
            break
        lat = time.time() - t0
        resp = r.json() if r.status_code == 200 else None
        err = None if resp else {"status": r.status_code, "error": r.text[:300]}
        dc.log_usage(name, sec, "C", args.resolution, len(qs), resp, err, lat)
        if not resp:
            print("error", sec, err)
            continue
        for _, t in st.iterrows():
            suf = f"__{int(t.top_cm):03d}"
            ans = {k[: -len(suf)]: v for k, v in resp["answers"].items() if k.endswith(suf)}
            json.dump({"answers": ans, "usage": resp.get("usage", {}), "section": sec},
                      open(f"{out}/{t.tile}.json", "w"))
    print(f"{name}: variant C spend so far ${spent():.4f} of ${BUDGET_USD}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("render")
    pr = sub.add_parser("run")
    pr.add_argument("--resolution", default="ultra_high")
    pr.add_argument("--questions", choices=["all", "ash"], default="all")
    pr.add_argument("--limit", type=int, default=0)
    a = p.parse_args()
    render() if a.cmd == "render" else run(a)
