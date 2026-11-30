"""Fit calibrated classifiers on Gemini Decision 1 attribute answers and compare them with direct questions.

Usage: python scripts/fit_attributes.py [RUN]   (default RUN = U1424A_A_high_a1; run without -I, imports rescore.py)
Writes results/<RUN>_fit.json, results/<RUN>_fit.md, and results/<RUN>_features.csv.

* Every prediction is out of fold: whole cores are held out (leave-one-core-out), and the L2 penalty is chosen by an
  inner leave-one-core-out loop on the training cores only.
* Intervals: section-cluster bootstrap, shared replicates for paired differences (as in rescore.py).
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from rescore import METRICS, boot_metrics, fmt, out_of_fold_fdr_point, paired_diff

HOLE = "U1424A"
RUN = sys.argv[1] if len(sys.argv) > 1 else f"{HOLE}_A_high_a1"
Q1 = f"{HOLE}_A_high_q1"
RAW = "data/raw/exp346"
CS = [0.01, 0.03, 0.1, 0.3, 1.0]


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def load_attributes(run):
    rows = []
    for f in glob.glob(f"results/raw/{run}/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        r = {"tile": os.path.basename(f)[:-5]}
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


def physical(tiles, hole=HOLE):
    """Lightness (L*) and magnetic susceptibility features per tile, relative to the section median."""
    r = pd.read_csv(f"{RAW}/Color_reflectance/data_by_hole/346-{hole}-RSC.csv")
    r["v"] = pd.to_numeric(r["Reflectance L*"], errors="coerce")
    m = pd.read_csv(f"{RAW}/Magnetic_susceptibility_point_or_contact_system/data_by_hole/346-{hole}-MSPOINT.csv")
    m["v"] = pd.to_numeric(m["Magnetic susceptibility (SI x 10^-5)"], errors="coerce")
    r, m = r.dropna(subset=["v"]).copy(), m.dropna(subset=["v"]).copy()
    for d in (r, m):
        d["sect"] = d.Sect.astype(str)
        d["rel"] = d.v - d.groupby(["Core", "sect"]).v.transform("median")
    out = []
    for _, t in tiles.iterrows():
        row = {}
        for name, d in (("L", r), ("MS", m)):
            s = d[(d.Core == t.core) & (d.sect == str(t.sect)) & (d["Offset (cm)"] >= t.top_cm)
                  & (d["Offset (cm)"] < t.bot_cm)].sort_values("Offset (cm)")
            ok = len(s) > 1
            row[f"p_{name}_min"] = s.rel.min() if ok else 0.0
            row[f"p_{name}_max"] = s.rel.max() if ok else 0.0
            row[f"p_{name}_step"] = s.v.diff().abs().max() if ok else 0.0
        out.append(row)
    return pd.DataFrame(out, index=tiles.index).fillna(0.0)


def fit_predict(X, y, groups):
    """Leave-one-core-out predictions with the L2 penalty picked by inner leave-one-core-out AUC."""
    out = np.zeros(len(y))
    chosen = []
    for g in np.unique(groups):
        te = groups == g
        Xtr, ytr, gtr = X[~te], y[~te], groups[~te]
        best, best_auc = CS[0], -1
        for c in CS:
            inner = np.zeros(len(ytr))
            for h in np.unique(gtr):
                v = gtr == h
                mdl = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=2000))
                inner[v] = mdl.fit(Xtr[~v], ytr[~v]).decision_function(Xtr[v])
            a = METRICS["auc"](ytr, inner)
            if a > best_auc:
                best, best_auc = c, a
        mdl = make_pipeline(StandardScaler(), LogisticRegression(C=best, max_iter=2000)).fit(Xtr, ytr)
        out[te] = mdl.predict_proba(X[te])[:, 1]
        chosen.append(best)
    return out, chosen


def main():
    rng = np.random.default_rng(0)
    tiles = pd.read_csv(f"data/interim/tiles_{HOLE}.csv")
    attrs = load_attributes(RUN)
    q1 = pd.read_csv(f"results/{Q1}_tiles.csv")[["tile", "ash_present", "laminated", "disturbed"]]
    q1.columns = ["tile", "q1_ash", "q1_laminated", "q1_disturbed"]
    d = tiles.merge(attrs, on="tile").merge(q1, on="tile").sort_values("tile").reset_index(drop=True)
    d = pd.concat([d, physical(d)], axis=1)
    acols = [c for c in d.columns if c.startswith("a_")]
    obs = [c for c in acols if c != "a_ash_present"]  # observable attributes only, no interpretive question
    pcols = [c for c in d.columns if c.startswith("p_")]
    d.to_csv(f"results/{RUN}_features.csv", index=False)

    out = {"run": RUN, "n_tiles": len(d), "n_attributes": len(acols), "tasks": {}}
    md = [f"# Attribute Features: {RUN}", "",
          f"{len(d)} tiles, {len(acols)} attribute answers per tile.",
          "Predictions are leave-one-core-out; intervals are a section-cluster bootstrap (95%).", ""]
    tasks = [("ash", "ash_discrete", "q1_ash", d.ash_ashy_only == 0),
             ("lamination", "laminated_vcd", "q1_laminated", pd.Series(True, index=d.index)),
             ("disturbance", "disturbed_vcd", "q1_disturbed", pd.Series(True, index=d.index))]
    for task, label, q1col, mask in tasks:
        x = d[mask.values].reset_index(drop=True)
        y = x[label].values.astype(int)
        groups = x.core.values
        clusters = (x.core.astype(str) + "-" + x.sect.astype(str)).values
        preds = {"q1 direct question": x[q1col].values}
        if task == "ash":
            preds["a1 direct question"] = 1 / (1 + np.exp(-x.a_ash_present.values))
        preds["physical only (L*, MS)"], _ = fit_predict(x[pcols].values, y, groups)
        preds["attributes only"], c_obs = fit_predict(x[obs].values, y, groups)
        preds["attributes + direct"], _ = fit_predict(x[acols].values, y, groups)
        preds["attributes + direct + physical"], _ = fit_predict(x[acols + pcols].values, y, groups)
        stats, reps = boot_metrics(y, preds, clusters, rng)
        oof = {k: out_of_fold_fdr_point(y, p, groups) for k, p in preds.items()}
        diffs = {f"{k} - q1 direct question": {m: paired_diff(reps, k, "q1 direct question", m, y, preds)
                                               for m in ("auc", "avg_precision")}
                 for k in preds if k != "q1 direct question"}
        full = make_pipeline(StandardScaler(), LogisticRegression(C=float(np.median(c_obs)), max_iter=2000))
        coef = pd.Series(full.fit(x[obs].values, y)[-1].coef_[0], index=obs).sort_values()
        out["tasks"][task] = {"n": int(len(y)), "n_pos": int(y.sum()), "metrics": stats, "out_of_fold_at_fdr0.19": oof,
                              "paired_differences_vs_q1": diffs, "attribute_coefficients": coef.to_dict()}
        md += [f"## {task.title()} (n={len(y)}, {y.sum()} positive, base rate {y.mean():.2f})", "",
               "| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% |", "|---|---|---|---|---|"]
        for k in preds:
            s = stats[k]
            md.append(f"| {k} | {fmt(s['auc'])} | {fmt(s['avg_precision'])} | {fmt(s['recall@fdr0.19'])} | "
                      f"{fmt(s['recall@top20%'])} |")
        md += ["", "| Versus q1 direct question | ΔAUC | ΔAverage precision |", "|---|---|---|"]
        for k, v in diffs.items():
            md.append(f"| {k.split(' - ')[0]} | {fmt(v['auc'])} | {fmt(v['avg_precision'])} |")
        top = pd.concat([coef.tail(6)[::-1], coef.head(4)])
        md += ["", "Largest standardized coefficients, attributes-only model (positive favors the label):", ""]
        md += [f"* `{k[2:]}` {v:+.2f}" for k, v in top.items()]
        md.append("")
    json.dump(out, open(f"results/{RUN}_fit.json", "w"), indent=2)
    open(f"results/{RUN}_fit.md", "w").write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
