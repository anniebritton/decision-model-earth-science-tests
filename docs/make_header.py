"""Draw the header figure for the repository README: one real example from each experiment.

Usage (from the repository root, after running the experiments so their data/ folders exist):
    .venv/bin/python docs/make_header.py
Writes docs/header.png.

Each card shows the input, the question in plain words, the model's probability from the saved API response, and what
the existing record says. The questions are shortened for display; QUESTIONS below gives the exact wording sent to the
model. The examples were chosen to illustrate the kind of question each experiment asks; accuracy over all items is
reported in each experiment's README.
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
SURFACE, PAPER, INK, INK2, GRID = "#f4f2ec", "#f6f3ea", "#0b0b0b", "#52514e", "#e4e3df"
ACCENT = ["#2a78d6", "#1baf7a", "#eb6834", "#6250d6"]  # one hue per card, in the palette's fixed order
SANS = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
SERIF = ["Georgia", "DejaVu Serif"]
MARGIN_PX = 60

# Exact wording sent to the model (the cards show a shortened version).
QUESTIONS = {
    "ocean-cores": "Does this core interval contain a discrete volcanic ash (tephra) layer, lens, or pod?",
    "river-ice": "Is ice present on the river or stream surface in this image?",
    "drought-reports": "The U.S. Drought Monitor rated this county as no drought for the week of this report. Does "
                       "the report describe conditions more severe than that rating suggests?",
    "newspaper-drought": "Does the article describe dry or drought conditions in the newspaper's own state or local "
                         "area at the time of publication?",
}


def answer(folder, run, item, key):
    return json.load(open(os.path.join(EXP, folder, "results/raw", run, f"{item}.json")))["answers"][key]["noul"]


def examples():
    tile = "346-U1424A-4H-6-040"
    core = Image.open(os.path.join(EXP, "ocean-cores/data/interim/tiles/U1424A/A", f"{tile}.jpg")).convert("RGB")
    core = core.crop((118, 0, core.width, core.height)).rotate(90, expand=True)  # drop the scale bar; depth runs right
    core = core.crop((330, 0, core.width - 130, core.height))
    ice_id = "MN_Cannon_River_at_Welch_MN___2025-02-07T17-00-05Z"
    images = pd.read_csv(os.path.join(EXP, "river-ice/data/images.csv")).set_index("image_id")
    ice = Image.open(os.path.join(EXP, "river-ice", images.loc[ice_id, "path"])).convert("RGB")
    ice = ice.crop((0, int(ice.height * 0.12), ice.width, ice.height))  # drop the camera's caption strip
    return [
        {"title": "Ocean drilling cores", "sub": "Seafloor core photo, Japan Sea, 33.7 m deep", "image": core,
         "question": "Is there a volcanic ash layer in this core?",
         "p": answer("ocean-cores", "U1424A_A_high_q1", tile, "ash_present"),
         "record": "Ship's log: a 2 cm ash layer"},
        {"title": "River ice", "sub": "USGS webcam, Cannon River, Minnesota, Feb 2025", "image": ice,
         "question": "Is there ice on the river?",
         "p": answer("river-ice", "high_i1", ice_id, "ice_present"),
         "record": "USGS log: ice affected the flow"},
        {"title": "Drought reports", "sub": "Public drought report, Missouri, June 2023",
         "text": "“The drought map shows us just a little dry. It is not accurate. We are burnt up and feeding "
                 "hay the first of June.”",
         "question": "Is it worse than the official “no drought” rating?",
         "p": answer("drought-reports", "r1", "11371", "map_behind"),
         "record": "Rating worsened within 4 weeks"},
        {"title": "Newspapers, 1930s", "sub": "Red Lodge Daily News, Montana, May 1934",
         "text": "WATER SITUATION ACUTE\nIN COUNTY\n“…the water level of Rock creek at its lowest ebb for this "
                 "time of the year…”",
         "question": "Does it report drought here and now?",
         "p": answer("newspaper-drought", "n1", "MO-1934-05-02-18486", "local_dry"),
         "record": "NOAA: Montana in drought"},
    ]


def card(fig, x, y, w, h, ex, accent):
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.018",
                                      transform=fig.transFigure, facecolor="white", edgecolor=GRID, lw=1, zorder=-1))
    pad, top = 0.028, y + h
    fig.patches.append(FancyBboxPatch((x + pad, top - 0.046), 0.011, 0.02, boxstyle="round,pad=0,rounding_size=0.004",
                                      transform=fig.transFigure, facecolor=accent, lw=0))
    fig.text(x + pad + 0.02, top - 0.045, ex["title"], fontsize=22, weight="bold", color=INK)
    fig.text(x + pad, top - 0.072, ex["sub"], fontsize=14, color=INK2)
    in_top, in_h = top - 0.088, 0.14
    ax = fig.add_axes((x + pad, in_top - in_h, w - 2 * pad, in_h))
    ax.set_axis_off()
    if "image" in ex:
        ax.imshow(ex["image"], aspect="auto")
    else:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.add_patch(Rectangle((0, 0), 1, 1, facecolor=PAPER, lw=0))
        lines = []
        for para in ex["text"].split("\n"):
            lines += textwrap.wrap(para, 32) or [""]
        ax.text(0.05, 0.5, "\n".join(lines), va="center", fontsize=17, family=SERIF, color=INK, linespacing=1.3)
    fig.text(x + pad, in_top - in_h - 0.02, "\n".join(textwrap.wrap(ex["question"], 30)), va="top", fontsize=25,
             weight="bold", color=INK, linespacing=1.15)
    a_y = y + 0.058
    pct = f"{ex['p']:.0%}"
    t = fig.text(x + pad, a_y, pct, fontsize=50, weight="bold", color=accent, va="baseline")
    fig.canvas.draw()
    bb = t.get_window_extent().transformed(fig.transFigure.inverted())
    fig.text(bb.x1 + 0.012, a_y + 0.004, "chance\nof yes", fontsize=16, color=INK2, va="baseline", linespacing=1.0)
    bx = fig.add_axes((x + pad, a_y - 0.022, w - 2 * pad, 0.012))
    bx.set_axis_off()
    bx.set_xlim(0, 1)
    bx.set_ylim(0, 1)
    bx.add_patch(Rectangle((0, 0), 1, 1, facecolor=GRID, lw=0))
    bx.add_patch(Rectangle((0, 0), ex["p"], 1, facecolor=accent, lw=0))
    fig.text(x + pad, y + 0.014, ex["record"], fontsize=15, color=INK2)


def main():
    plt.rcParams["font.family"] = SANS
    fig = plt.figure(figsize=(12, 14))
    fig.patch.set_facecolor(SURFACE)
    fig.text(0.035, 0.962, "Ask a question. Get a probability.", fontsize=36, weight="bold", color=INK)
    fig.text(0.035, 0.935, "Four real answers from Gemini Decision 1, each for a fraction of a cent", fontsize=18,
             color=INK2)
    w, h, gx, gy = 0.455, 0.435, 0.03, 0.025
    for i, ex in enumerate(examples()):
        col, row = i % 2, i // 2
        card(fig, gx + col * (w + gx), 0.465 - row * (h + gy), w, h, ex, ACCENT[i])
    out = os.path.join(ROOT, "docs", "header.png")
    fig.savefig(out, dpi=100, facecolor=SURFACE)
    img = Image.open(out)
    framed = Image.new(img.mode, (img.width, img.height + 2 * MARGIN_PX), SURFACE)  # breathing room above and below
    framed.paste(img, (0, MARGIN_PX))
    framed.save(out)


if __name__ == "__main__":
    main()
