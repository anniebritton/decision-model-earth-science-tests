"""Draw the header figure for the repository README: one real example from each experiment.

Usage (from the repository root, after running the experiments so their data/ folders exist):
    .venv/bin/python docs/make_header.py
Writes docs/header.png.

Each card shows the input, the question as the model received it (shortened), the model's probability from the saved
API response, and what the existing record says. The examples were chosen to illustrate the kind of question each
experiment asks; accuracy over all items is reported in each experiment's README.
"""
import json
import os
import textwrap

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXP = os.path.join(ROOT, "experiments")
SURFACE, CARD, INK, INK2, GRID, BLUE = "#f6f5f1", "#f6f5f1", "#0b0b0b", "#52514e", "#e4e3df", "#2a78d6"
SERIF = ["Georgia", "DejaVu Serif"]


def answer(folder, run, item, key):
    a = json.load(open(os.path.join(EXP, folder, "results/raw", run, f"{item}.json")))["answers"][key]
    return a["noul"]


def examples():
    tile = "346-U1424A-4H-6-040"
    core = Image.open(os.path.join(EXP, "ocean-cores/data/interim/tiles/U1424A/A", f"{tile}.jpg")).convert("RGB")
    core = core.crop((118, 0, core.width, core.height)).rotate(90, expand=True)
    core = core.crop((200, 0, core.width, core.height))  # drop the scale bar, turn so depth runs left to right, keep 3:1
    ice_id = "MN_Cannon_River_at_Welch_MN___2025-02-07T17-00-05Z"
    images = pd.read_csv(os.path.join(EXP, "river-ice/data/images.csv")).set_index("image_id")
    ice = Image.open(os.path.join(EXP, "river-ice", images.loc[ice_id, "path"])).convert("RGB")
    ice = ice.crop((0, int(ice.height * 0.12), ice.width, ice.height))  # drop the camera's caption strip
    return [
        {"title": "Ocean drilling cores", "sub": "IODP Expedition 346, Japan Sea, 33.7 m below the seafloor (photo turned sideways)",
         "image": core,
         "question": "Does this core interval contain a discrete volcanic ash (tephra) layer, lens, or pod?",
         "p": answer("ocean-cores", "U1424A_A_high_q1", tile, "ash_present"),
         "record": "the shipboard description notes a 2 cm ash layer"},
        {"title": "River ice", "sub": "USGS webcam, Cannon River at Welch, Minnesota, 7 February 2025",
         "image": ice,
         "question": "Is ice present on the river or stream surface in this image?",
         "p": answer("river-ice", "high_i1", ice_id, "ice_present"),
         "record": "USGS estimated the flow that day because of ice"},
        {"title": "Drought reports", "sub": "Public condition report, Laclede County, Missouri, 8 June 2023",
         "text": "“The drought map shows us just a little dry. It is not accurate. We are burnt up and feeding hay "
                 "the first of June. My hay crop [made] 1/3 of what it usually does.”",
         "question": "The U.S. Drought Monitor rated this county as no drought this week. Does the report describe "
                     "conditions more severe than that rating suggests?",
         "p": answer("drought-reports", "r1", "11371", "map_behind"),
         "record": "the Drought Monitor worsened the county's rating within four weeks"},
        {"title": "Newspapers, 1931–1941", "sub": "Red Lodge Daily News, Montana, 2 May 1934 (OCR text)",
         "text": "WATER SITUATION ACUTE IN COUNTY\n“With the water level of Rock creek at its lowest ebb for "
                 "this time of the year … steps were taken here this week … for a rigid control over the "
                 "use of the creeks waters for irrigation purposes.”",
         "question": "Does the article describe dry or drought conditions in the newspaper's own state or local "
                     "area at the time of publication?",
         "p": answer("newspaper-drought", "n1", "MO-1934-05-02-18486", "local_dry"),
         "record": "NOAA puts Montana in moderate drought that month (PDSI −2.4)"},
    ]


def card(fig, x, y, w, h, ex):
    """One example: source, input, question in large type, and the answer as a number and a bar."""
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.016",
                                      transform=fig.transFigure, facecolor="white", edgecolor=GRID, lw=0.8,
                                      zorder=-1))
    pad, top = 0.022, y + h
    fig.text(x + pad, top - 0.033, ex["title"], fontsize=13, weight="bold", color=INK)
    fig.text(x + pad, top - 0.055, ex["sub"], fontsize=10, color=INK2)
    in_top, in_h = top - 0.07, 0.13
    ax = fig.add_axes((x + pad, in_top - in_h, w - 2 * pad, in_h))
    ax.set_axis_off()
    if "image" in ex:
        ax.imshow(ex["image"], aspect="auto")
    else:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.add_patch(Rectangle((0, 0), 1, 1, facecolor=CARD, lw=0))
        lines = []
        for para in ex["text"].split("\n"):
            lines += textwrap.wrap(para, 58) or [""]
        ax.text(0.035, 0.5, "\n".join(lines), va="center", fontsize=13, family=SERIF, color=INK, linespacing=1.4)
    q_top = in_top - in_h - 0.022
    fig.text(x + pad, q_top, "QUESTION", fontsize=9, weight="bold", color=INK2)
    fig.text(x + pad, q_top - 0.012, "\n".join(textwrap.wrap(ex["question"], 50)), va="top", fontsize=16,
             color=INK, linespacing=1.3)
    a_y = y + 0.044
    fig.text(x + pad, a_y + 0.042, "ANSWER  ·  probability of yes", fontsize=9, weight="bold", color=INK2)
    fig.text(x + pad, a_y, f"{ex['p']:.2f}", fontsize=30, weight="bold", color=BLUE, va="bottom")
    bx = fig.add_axes((x + pad + 0.095, a_y + 0.008, w - 2 * pad - 0.095, 0.014))
    bx.set_axis_off()
    bx.set_xlim(0, 1)
    bx.set_ylim(0, 1)
    bx.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.5", facecolor=GRID, lw=0,
                                mutation_aspect=0.02))
    bx.add_patch(FancyBboxPatch((0, 0), ex["p"], 1, boxstyle="round,pad=0,rounding_size=0.5", facecolor=BLUE,
                                lw=0, mutation_aspect=0.02))
    fig.text(x + pad, y + 0.018, "Record: " + ex["record"], fontsize=10.5, color=INK2)


def main():
    plt.rcParams["font.family"] = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
    fig = plt.figure(figsize=(14, 12.4))
    fig.patch.set_facecolor(SURFACE)
    fig.text(0.03, 0.968, "Ask a question about an image or a document. Get back a probability.",
             fontsize=22, weight="bold", color=INK)
    fig.text(0.03, 0.942, "One real example from each experiment, answered by Gemini Decision 1 for a fraction of "
             "a cent and checked against an existing record", fontsize=12.5, color=INK2)
    w, h, gx, gy = 0.46, 0.44, 0.026, 0.022
    for i, ex in enumerate(examples()):
        col, row = i % 2, i // 2
        card(fig, gx + col * (w + gx), 0.475 - row * (h + gy), w, h, ex)
    fig.savefig(os.path.join(ROOT, "docs", "header.png"), dpi=110, facecolor=SURFACE)


if __name__ == "__main__":
    main()
