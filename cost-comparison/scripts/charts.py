"""Charts comparing the decision model with general LLMs on cost and time, from results/estimates.csv.

Usage (from the repository root): .venv/bin/python cost-comparison/scripts/charts.py
Writes cost-comparison/results/*.png.

Bars show the decision model's actual figures and the LLMs' low (no thinking) estimates; a thin line on each LLM bar
extends to the high estimate (1,500 thinking tokens per call).
"""
import os

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "cost-comparison", "results")
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
SERIES = [("gemini-decision-1", "Gemini Decision 1 (actual)", "#2a78d6"),
          ("gemini-3.5-flash-lite", "Gemini 3.5 Flash-Lite (estimate)", "#eb6834"),
          ("gemini-3.8-flash", "Gemini 3.8 Flash (estimate)", "#1baf7a")]
TESTS = ["ocean-cores", "river-ice", "drought-reports"]
NAMES = {"ocean-cores": "Ocean cores\n(photo tiles, 35 questions)", "river-ice": "River ice\n(webcam images, 29 questions)",
         "drought-reports": "Drought reports\n(text, 23 questions)"}

plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "figure.facecolor": SURFACE,
                     "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE})


def grouped(ax, e, col, fmt, log=False):
    x = np.arange(len(TESTS))
    w = 0.26
    for i, (mdl, label, color) in enumerate(SERIES):
        lo, hi = [], []
        for t in TESTS:
            g = e[(e.test == t) & (e.model == mdl)]
            lo.append(g[g.scenario.isin(["actual", "low"])][col].iloc[0])
            hi.append(g[g.scenario.isin(["actual", "high"])][col].iloc[0])
        xs = x + (i - 1) * w
        ax.bar(xs, lo, w - 0.03, color=color, label=label, zorder=2, edgecolor=SURFACE, linewidth=2)
        for xi, a, b in zip(xs, lo, hi):
            if b > a:
                ax.plot([xi, xi], [a, b], color=color, lw=2, zorder=2, solid_capstyle="round")
                ax.plot([xi - 0.05, xi + 0.05], [b, b], color=color, lw=2, zorder=2)
            top = b if b > a else a
            text = fmt(a) if b <= a else f"{fmt(a)}–\n{fmt(b)}"
            ax.text(xi, top * (1.12 if log else 1.03), text, ha="center", va="bottom", fontsize=8, color=INK2)
    ax.set_xticks(x, [NAMES[t] for t in TESTS])
    if log:
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(FixedLocator([0.1, 0.3, 1, 3, 10, 30, 100]))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.13), ncol=3, fontsize=9)


def save(fig, name):
    fig.savefig(os.path.join(RES, name), dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    e = pd.read_csv(os.path.join(RES, "estimates.csv"))

    fig, ax = plt.subplots(figsize=(9, 4.8))
    grouped(ax, e, "usd_per_1000", lambda v: f"${v:.2f}" if v < 10 else f"${v:.0f}", log=True)
    ax.set_ylabel("US dollars per 1,000 items (log scale)")
    ax.set_title("Cost per 1,000 items", loc="left", fontsize=12, pad=34)
    save(fig, "cost_per_1000.png")

    fig, ax = plt.subplots(figsize=(9, 4.8))
    grouped(ax, e, "seconds_per_item", lambda v: f"{v:.1f} s")
    ax.set_ylabel("Seconds per item, one request")
    ax.set_title("Time per item", loc="left", fontsize=12, pad=34)
    save(fig, "time_per_item.png")

    fig, ax = plt.subplots(figsize=(9, 4.8))
    grouped(ax, e, "usd_run", lambda v: f"${v:.2f}" if v < 10 else f"${v:.0f}", log=True)
    ax.set_ylabel("US dollars for the run as done (log scale)")
    ax.set_title("Cost of each main run (1,331 tiles; 2,553 images; 3,000 reports)", loc="left", fontsize=12, pad=34)
    save(fig, "cost_per_run.png")


if __name__ == "__main__":
    main()
