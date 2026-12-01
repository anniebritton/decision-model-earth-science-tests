"""Charts comparing the decision model with general LLMs on cost and time, from results/estimates.csv.

Usage (from the repository root): .venv/bin/python cost-comparison/scripts/charts.py
Writes cost-comparison/results/cost_per_1000.png, cost_cheapest.png, cost_split.png, and time_per_item.png.

Bars show the decision model's actual figures and each LLM's low estimate (no thinking); a thin line extends to the
high estimate (1,500 thinking tokens per call). All axes are linear and shared across the panels of a figure.
"""
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "cost-comparison", "results")
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
ORDER = ["gemini-decision-1", "gpt-6-luna", "claude-haiku-5-5", "gemini-3.5-flash-lite", "gpt-6.1-terra",
         "gemini-3.8-flash", "claude-sonnet-5-5"]
PROVIDER_COLOR = {"Decision model": "#2a78d6", "Google": "#eb6834", "OpenAI": "#1baf7a", "Anthropic": "#6250d6"}
INPUT_COLOR, OUTPUT_COLOR = "#2a78d6", "#eb6834"
TESTS = [("ocean-cores", "Ocean cores\nphoto tiles, 35 questions"), ("river-ice", "River ice\nwebcam images, 29 questions"),
         ("drought-reports", "Drought reports\ntext, 23 questions"),
         ("newspaper-drought", "Newspapers, 1931–1941\nhistorical text, 14 questions"),
         ("earthquake-intensity", "Earthquake accounts, 1886–1959\nhistorical text, 18 questions")]

plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK, "text.color": INK, "figure.facecolor": SURFACE,
                     "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE})


def color(row):
    return PROVIDER_COLOR["Decision model"] if row.model == "gemini-decision-1" else PROVIDER_COLOR[row.provider]


def rows(e, test):
    g = e[e.test == test]
    lo = g[g.scenario.isin(["actual", "low"])].set_index("model").loc[ORDER]
    hi = g[g.scenario.isin(["actual", "high"])].set_index("model").loc[ORDER]
    return lo.reset_index(), hi.reset_index()


def style(ax, title):
    ax.set_title(title, loc="left", fontsize=9.5, color=INK)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.tick_params(length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)


def ranged(e, col, fname, title, xlabel, fmt, models=ORDER, multiples=False):
    """One panel per test, models as rows, linear axis shared across panels so panels compare directly."""
    fig, axes = plt.subplots(1, len(TESTS), figsize=(4.125 * len(TESTS), 0.55 * len(models) + 1.6), sharey=True, sharex=True)
    xmax = e[e.model.isin(models)][col].max()
    pad = xmax * 0.015
    for ax, (test, name) in zip(axes, TESTS):
        lo, hi = rows(e, test)
        lo, hi = lo[lo.model.isin(models)], hi[hi.model.isin(models)]
        base = lo[lo.model == "gemini-decision-1"][col].iloc[0]
        y = np.arange(len(models))[::-1]
        for yi, (_, a), (_, b) in zip(y, lo.iterrows(), hi.iterrows()):
            c = color(a)
            ax.barh(yi, a[col], height=0.62, color=c, zorder=2)
            end = a[col]
            if b[col] > a[col]:
                ax.plot([a[col], b[col]], [yi, yi], color=c, lw=2, zorder=2, solid_capstyle="round")
                ax.plot([b[col], b[col]], [yi - 0.18, yi + 0.18], color=c, lw=2, zorder=2)
                end = b[col]
            text = fmt(a[col]) if b[col] <= a[col] else f"{fmt(a[col])}–{fmt(b[col])}"
            if multiples and a.model != "gemini-decision-1":
                lo_x, hi_x = a[col] / base, b[col] / base
                text += f"  ({lo_x:.1f}–{hi_x:.1f}×)" if hi_x < 10 else f"  ({lo_x:.0f}–{hi_x:.0f}×)"
            ax.text(end + pad, yi, text, va="center", fontsize=7.5, color=INK2)
        ax.set_yticks(y, list(lo.model_label))
        ax.set_xlim(0, xmax * 1.75)
        if xlabel.startswith("US dollars"):
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
        ax.set_xlabel(xlabel)
        style(ax, name)
    handles = [Patch(color=PROVIDER_COLOR["Decision model"], label="Decision model (actual)")]
    handles += [Patch(color=PROVIDER_COLOR[p], label=f"{p} LLM (estimate)") for p in ("Google", "OpenAI", "Anthropic")
                if e[e.model.isin(models) & (e.model != "gemini-decision-1") & (e.provider == p)].shape[0]]
    handles.append(Line2D([0], [0], color=INK2, lw=2, label="bar: no thinking; line: up to 1,500 thinking tokens"))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 1.02), ncol=5, frameon=False, fontsize=8.5)
    fig.suptitle(title, x=0.01, y=1.1, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(RES, fname), dpi=160, bbox_inches="tight")
    plt.close(fig)


def split(e):
    fig, axes = plt.subplots(1, len(TESTS), figsize=(4.125 * len(TESTS), 4.4), sharey=True)
    for ax, (test, name) in zip(axes, TESTS):
        lo, _ = rows(e, test)
        y = np.arange(len(ORDER))[::-1]
        inp, out = lo.usd_input_per_item * 1000, lo.usd_output_per_item * 1000
        ax.barh(y, inp, height=0.62, color=INPUT_COLOR, zorder=2, edgecolor=SURFACE, linewidth=1)
        ax.barh(y, out, left=inp, height=0.62, color=OUTPUT_COLOR, zorder=2, edgecolor=SURFACE, linewidth=1)
        for yi, a, b in zip(y, inp, out):
            share = "" if b == 0 else f"  ({b / (a + b):.0%} output)"
            ax.text(a + b + 0.15, yi, f"${a + b:.2f}{share}", va="center", fontsize=8, color=INK2)
        ax.set_yticks(y, lo.model_label)
        ax.set_xlim(0, (inp + out).max() * 1.6)
        ax.set_xlabel("US dollars per 1,000 items, no thinking")
        style(ax, name)
    fig.legend(handles=[Patch(color=INPUT_COLOR, label="input tokens"), Patch(color=OUTPUT_COLOR, label="output tokens")],
               loc="upper left", bbox_to_anchor=(0.01, 1.02), ncol=2, frameon=False, fontsize=8.5)
    fig.suptitle("Where the cost comes from: input versus output (LLMs without thinking)", x=0.01, y=1.1, ha="left",
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(os.path.join(RES, "cost_split.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    e = pd.read_csv(os.path.join(RES, "estimates.csv"))
    usd = lambda v: f"\\${v:.2f}" if v < 10 else f"\\${v:.0f}"  # noqa: E731
    ranged(e, "usd_per_1000", "cost_per_1000.png",
           "Cost per 1,000 items, input and output included (multiple of the decision model's cost in brackets)",
           "US dollars per 1,000 items", usd, multiples=True)
    ranged(e, "usd_per_1000", "cost_cheapest.png",
           "The close comparison: the decision model against the least expensive OpenAI and Anthropic models",
           "US dollars per 1,000 items", usd, models=["gemini-decision-1", "gpt-6-luna", "claude-haiku-5-5"],
           multiples=True)
    split(e)
    ranged(e, "seconds_per_item", "time_per_item.png", "Time per item, one request", "Seconds",
           lambda v: f"{v:.1f} s")
    old = os.path.join(RES, "cost_per_run.png")
    if os.path.exists(old):
        os.remove(old)


if __name__ == "__main__":
    main()
