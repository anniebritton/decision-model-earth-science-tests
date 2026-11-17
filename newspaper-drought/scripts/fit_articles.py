"""Score the newspaper pilot: does what local newspapers wrote track measured drought?

Usage: python scripts/fit_articles.py [RUN]   (default RUN = n1)
Writes results/<RUN>_fit.md, results/<RUN>_fit.json, results/<RUN>_state_months.csv, results/<RUN>_timeseries.png.

* Unit: one state and month (North Dakota, Montana, Minnesota; April-September 1931-1941).
* Label: NOAA nClimDiv statewide Palmer Drought Severity Index (PDSI); negative is dry. Scores use -PDSI, so a
  positive correlation means the newspaper index rises with drought.
* Newspaper indexes: the mean of each answer over the state-month's sampled articles.
* Baselines need no model: the share of all articles in the state-month that use the word "drought" or "drouth", and
  the same share among weather and crop articles.
* Trained index: ridge regression of PDSI on all mean answers, scored leave-one-year-out (each year held out across
  all three states).
* Intervals: 95% bootstrap over state-years.
"""
import glob
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RUN = sys.argv[1] if len(sys.argv) > 1 else "n1"
B = 2000
SEVERE = -3.0


def load(run):
    rows = []
    for f in glob.glob(f"results/raw/{run}/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        r = {"article_id": os.path.basename(f)[:-5]}
        for k, v in json.load(open(f))["answers"].items():
            r[f"a_{k}"] = v["noul"] if v["type"] == "noul" else v["score"]
        rows.append(r)
    return pd.DataFrame(rows)


def metrics(y, p):
    """y is -PDSI (higher = drier)."""
    return {"spearman": spearmanr(y, p)[0], "auc_severe": roc_auc_score(y >= -SEVERE, p)}


def boot(y, preds, clusters, rng):
    ids = np.unique(clusters)
    members = {c: np.where(clusters == c)[0] for c in ids}
    reps = {k: [] for k in preds}
    for _ in range(B):
        idx = np.concatenate([members[c] for c in rng.choice(ids, len(ids))])
        if (y[idx] >= -SEVERE).all() or (y[idx] < -SEVERE).all():
            continue
        for k, p in preds.items():
            reps[k].append(metrics(y[idx], p[idx]))
    out = {}
    for k, p in preds.items():
        point = metrics(y, p)
        out[k] = {m: [point[m], *np.nanpercentile([r[m] for r in reps[k]], [2.5, 97.5])] for m in point}
    return out


def fmt(v):
    return f"{v[0]:.2f} ({v[1]:.2f}–{v[2]:.2f})"


def main():
    rng = np.random.default_rng(0)
    s = pd.read_csv("data/sample.csv").merge(load(RUN), on="article_id")
    acols = [c for c in s.columns if c.startswith("a_")]
    cells = pd.read_csv("data/state_months.csv")
    agg = s.groupby(["state", "month"]).agg(n_articles=("article_id", "size"), **{c: (c, "mean") for c in acols})
    d = cells.merge(agg.reset_index(), on=["state", "month"]).dropna(subset=["drought_share_all"])
    d = d[d.n_articles >= 5].reset_index(drop=True)
    d["year"] = d.month.str[:4].astype(int)
    y = -d.pdsi.values

    mdl = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20)))
    trained = np.zeros(len(d))
    for yr in d.year.unique():
        te = (d.year == yr).values
        trained[te] = -mdl.fit(d.loc[~te, acols], d.pdsi[~te]).predict(d.loc[te, acols])
    preds = {"keyword: share of all articles naming drought": d.drought_share_all.values,
             "keyword: share of weather articles naming drought": d.drought_share_weather.fillna(0).values,
             "direct: mean P(local dry conditions)": d.a_local_dry.values,
             "direct: mean severity score": d.a_severity.values,
             "trained on all answers (leave one year out)": trained}
    clusters = (d.state + "-" + d.year.astype(str)).values
    stats = boot(y, preds, clusters, rng)
    d["trained_index"] = trained
    d.to_csv(f"results/{RUN}_state_months.csv", index=False)

    within = {}
    for k, p in preds.items():
        within[k] = {st: spearmanr(y[(d.state == st).values], p[(d.state == st).values])[0] for st in d.state.unique()}

    yearly = d.groupby("year").agg(pdsi=("pdsi", "mean"), local_dry=("a_local_dry", "mean"), dust=("a_dust", "mean"),
                                   relief=("a_relief", "mean"), elsewhere=("a_elsewhere", "mean"),
                                   drought_word=("drought_share_all", "mean"))

    md = [f"# Newspapers and Drought: {RUN}", "",
          f"{len(s)} articles from {d.state.nunique()} states over {len(d)} state-months (April–September, "
          f"{d.year.min()}–{d.year.max()}), {len(acols)} questions per article.",
          f"Label: statewide PDSI (NOAA nClimDiv); severe drought means PDSI ≤ {SEVERE:g} "
          f"({(y >= -SEVERE).mean():.0%} of state-months).",
          "Intervals: 95% bootstrap over state-years.", "",
          "## Agreement With Measured Drought", "",
          "| Index | Spearman with −PDSI | AUC for severe drought |", "|---|---|---|"]
    for k, v in stats.items():
        md.append(f"| {k} | {fmt(v['spearman'])} | {fmt(v['auc_severe'])} |")
    md += ["", "## Spearman Within Each State", "", "| Index | " + " | ".join(d.state.unique()) + " |",
           "|---|" + "---|" * d.state.nunique()]
    for k, v in within.items():
        md.append(f"| {k} | " + " | ".join(f"{v[st]:.2f}" for st in d.state.unique()) + " |")
    md += ["", "## By Year (Mean of the Three States, April–September)", "",
           "| Year | PDSI | P(local dry) | P(dust) | P(relief) | P(drought elsewhere) | Share of all articles naming "
           "drought |", "|---|---|---|---|---|---|---|"]
    for yr, r in yearly.iterrows():
        md.append(f"| {yr} | {r.pdsi:.1f} | {r.local_dry:.2f} | {r.dust:.2f} | {r.relief:.2f} | {r.elsewhere:.2f} | "
                  f"{r.drought_word:.3f} |")
    json.dump({"run": RUN, "n_articles": len(s), "n_cells": len(d), "metrics": stats, "within_state": within,
               "yearly": yearly.reset_index().to_dict("records")}, open(f"results/{RUN}_fit.json", "w"), indent=2,
              default=float)
    open(f"results/{RUN}_fit.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))

    # Small multiples: standardized -PDSI and the newspaper index on a common scale.
    surface, ink2, grid = "#fcfcfb", "#52514e", "#e4e3df"
    fig, axes = plt.subplots(3, 1, figsize=(11, 7.2), sharex=True)
    for ax, (st, g) in zip(axes, d.groupby("state")):
        g = g.sort_values("month")
        x = pd.to_datetime(g.month)
        z = lambda v: (v - d_mean[v.name]) / d_std[v.name]  # noqa: E731
        d_mean, d_std = {"pdsi": d.pdsi.mean(), "a_local_dry": d.a_local_dry.mean()}, \
            {"pdsi": d.pdsi.std(), "a_local_dry": d.a_local_dry.std()}
        for yr in g.year.unique():
            m = (g.year == yr).values
            ax.plot(x[m], -z(g.pdsi)[m], color="#2a78d6", lw=2, label="measured drought (−PDSI)" if yr == g.year.min()
                    else None)
            ax.plot(x[m], z(g.a_local_dry)[m], color="#eb6834", lw=2, ls="-", marker="o", ms=3,
                    label="newspapers: P(local dry conditions)" if yr == g.year.min() else None)
        ax.axhline(0, color=grid, lw=0.8)
        ax.set_title(st, loc="left", fontsize=10)
        ax.set_yticks([])
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.set_facecolor(surface)
    axes[0].legend(frameon=False, loc="upper right", fontsize=8.5, ncol=2)
    axes[-1].set_xlabel("April–September of each year; both series standardized (higher = drier)", color=ink2)
    fig.patch.set_facecolor(surface)
    fig.suptitle("What local newspapers wrote versus measured drought, 1931–1941", x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(f"results/{RUN}_timeseries.png", dpi=160)


if __name__ == "__main__":
    main()
