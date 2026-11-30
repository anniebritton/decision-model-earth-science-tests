"""Score the river-ice pilot: attribute classifier versus direct questions versus a calendar baseline.

Usage: python scripts/fit_ice.py [RUN]   (default RUN = high_i1)
Writes results/<RUN>_fit.json, results/<RUN>_fit.md, results/<RUN>_features.csv, results/<RUN>_predictions.csv.

* Label: the gage's approved daily discharge is marked estimated ("e"), the usual sign of ice-affected flow in winter.
* Every trained model is scored leave-one-site-out, with the L2 penalty chosen by an inner leave-one-site-out loop.
* Day level: the two images per day are averaged (mean log-odds), since the label is daily.
* Intervals: 95% bootstrap over site-weeks.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RUN = sys.argv[1] if len(sys.argv) > 1 else "high_i1"
CS = [0.01, 0.03, 0.1, 0.3, 1.0]
DIRECT = ["a_ice_present", "a_ice_affected"]
B = 1000


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def load_answers(run):
    rows = []
    for f in glob.glob(f"results/raw/{run}/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        r = {"image_id": os.path.basename(f)[:-5]}
        for k, v in json.load(open(f))["answers"].items():
            if v["type"] == "noul":
                r[f"a_{k}"] = logit(v["noul"])
            elif v["type"] == "score":
                r[f"a_{k}"] = v["score"]
            else:
                for o, p in v["probabilities"].items():
                    r[f"a_{k}:{o}"] = p
        rows.append(r)
    return pd.DataFrame(rows)


def ece(y, p, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    return float(sum(abs(y[idx == b].mean() - p[idx == b].mean()) * (idx == b).mean()
                     for b in range(bins) if (idx == b).any()))


def model(c):
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=3000))


def loso(X, y, groups):
    """Leave-one-site-out probabilities with the penalty picked by inner leave-one-site-out AUC."""
    out = np.zeros(len(y))
    for g in np.unique(groups):
        te = groups == g
        Xtr, ytr, gtr = X[~te], y[~te], groups[~te]
        best, best_auc = CS[0], -1
        for c in CS:
            inner = np.zeros(len(ytr))
            for h in np.unique(gtr):
                v = gtr == h
                inner[v] = model(c).fit(Xtr[~v], ytr[~v]).decision_function(Xtr[v])
            a = roc_auc_score(ytr, inner)
            if a > best_auc:
                best, best_auc = c, a
        out[te] = model(best).fit(Xtr, ytr).predict_proba(X[te])[:, 1]
    return out


def metrics(y, p):
    return {"auc": roc_auc_score(y, p), "avg_precision": average_precision_score(y, p),
            "accuracy@0.5": float(((p >= 0.5) == y).mean())}


def boot(y, preds, clusters, rng):
    ids = np.unique(clusters)
    members = {c: np.where(clusters == c)[0] for c in ids}
    reps = {k: [] for k in preds}
    for _ in range(B):
        idx = np.concatenate([members[c] for c in rng.choice(ids, len(ids))])
        if y[idx].min() == y[idx].max():
            continue
        for k, p in preds.items():
            reps[k].append(metrics(y[idx], p[idx]))
    out = {}
    for k, p in preds.items():
        point = metrics(y, p)
        out[k] = {m: [point[m], *np.percentile([r[m] for r in reps[k]], [2.5, 97.5])] for m in point}
        out[k]["ece"] = ece(y, p)
    return out, reps


def fmt(v):
    return f"{v[0]:.2f} ({v[1]:.2f}–{v[2]:.2f})"


def table(stats, title, n, pos):
    md = [f"## {title} (n={n}, {pos} estimated, base rate {pos / n:.2f})", "",
          "| Model | AUC | Average precision | Accuracy at 0.5 | ECE |", "|---|---|---|---|---|"]
    for k, s in stats.items():
        md.append(f"| {k} | {fmt(s['auc'])} | {fmt(s['avg_precision'])} | {fmt(s['accuracy@0.5'])} | {s['ece']:.3f} |")
    return md + [""]


def main():
    rng = np.random.default_rng(0)
    imgs = pd.read_csv("data/images.csv")
    d = imgs.merge(load_answers(RUN), on="image_id").sort_values(["camId", "date", "slot"]).reset_index(drop=True)
    acols = [c for c in d.columns if c.startswith("a_")]
    obs = [c for c in acols if c not in DIRECT]
    doy = pd.to_datetime(d.date).dt.dayofyear
    d["c_sin"], d["c_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    y = d.estimated.values.astype(int)
    g = d.camId.values
    preds = {"direct: ice present": sigmoid(d.a_ice_present.values),
             "direct: ice affecting flow": sigmoid(d.a_ice_affected.values),
             "calendar only (trained)": loso(d[["c_sin", "c_cos"]].values, y, g),
             "attributes (trained)": loso(d[obs].values, y, g),
             "attributes + direct (trained)": loso(d[acols].values, y, g),
             "attributes + direct + calendar (trained)": loso(d[acols + ["c_sin", "c_cos"]].values, y, g)}
    d.to_csv(f"results/{RUN}_features.csv", index=False)
    pr = d[["image_id", "camId", "date", "slot", "estimated"]].copy()
    for k, p in preds.items():
        pr[k] = p
    pr.to_csv(f"results/{RUN}_predictions.csv", index=False)

    week = pd.to_datetime(d.date).dt.isocalendar().week.astype(str).values
    img_stats, _ = boot(y, preds, (d.camId + "-" + week).values, rng)

    # Day level: mean log-odds of the two images.
    day = pr.groupby(["camId", "date"]).agg({"estimated": "first", **{k: lambda s: sigmoid(logit(s).mean())
                                                                      for k in preds}}).reset_index()
    yd = day.estimated.values.astype(int)
    dweek = pd.to_datetime(day.date).dt.isocalendar().week.astype(str).values
    day_stats, _ = boot(yd, {k: day[k].values for k in preds}, (day.camId + "-" + dweek).values, rng)

    per_site = []
    for cam, s in day.groupby("camId"):
        row = {"site": cam, "days": len(s), "estimated": int(s.estimated.sum())}
        for k in ("direct: ice present", "attributes + direct (trained)", "calendar only (trained)"):
            row[k] = roc_auc_score(s.estimated, s[k]) if s.estimated.nunique() == 2 else np.nan
        per_site.append(row)
    per_site = pd.DataFrame(per_site)

    full = model(0.1).fit(d[obs].values, y)
    coef = pd.Series(full[-1].coef_[0], index=obs).sort_values()

    md = [f"# River-Ice Pilot: {RUN}", "",
          f"{len(d)} images from {d.camId.nunique()} sites, December 2024 to March 2025; {len(obs)} attribute "
          "features plus 2 direct questions.",
          "Label: approved daily discharge marked estimated. Trained models are leave-one-site-out.",
          "Intervals: 95% bootstrap over site-weeks.", ""]
    md += table(day_stats, "Day Level", len(yd), yd.sum())
    md += table(img_stats, "Image Level", len(y), y.sum())
    md += ["## Day-Level AUC by Site", "", "| Site | Days | Estimated | Direct: ice present | Attributes + direct | "
           "Calendar |", "|---|---|---|---|---|---|"]
    for _, r in per_site.iterrows():
        md.append(f"| {r.site} | {r.days} | {r.estimated} | {r['direct: ice present']:.2f} | "
                  f"{r['attributes + direct (trained)']:.2f} | {r['calendar only (trained)']:.2f} |")
    md += ["", "## Largest Standardized Coefficients (Attributes Only, All Sites)", ""]
    md += [f"* `{k[2:]}` {v:+.2f}" for k, v in pd.concat([coef.tail(6)[::-1], coef.head(5)]).items()]
    json.dump({"run": RUN, "n_images": len(d), "n_days": len(day), "day": day_stats, "image": img_stats,
               "per_site": per_site.to_dict("records"), "coefficients": coef.to_dict()},
              open(f"results/{RUN}_fit.json", "w"), indent=2, default=float)
    open(f"results/{RUN}_fit.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
