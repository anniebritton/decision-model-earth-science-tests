"""Train attribute classifiers on one hole and test them, frozen, on another.

Usage: python scripts/transfer_attributes.py [TRAIN_HOLE] [TEST_HOLE]   (defaults U1424A U1430A; run without -I)
Writes results/transfer_<TRAIN>_to_<TEST>.json and .md.

* Transfer: fit on every tile of the training hole (penalty chosen by leave-one-core-out there), predict the test hole
  with no refitting or recalibration.
* Same-hole reference: leave-one-core-out within the test hole, the best case if labels from that hole were available.
* Baselines need no training: the direct ash question, or the single closest attribute for the other tasks.
* Intervals: section-cluster bootstrap on the test hole (95%).
"""
import json
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fit_attributes import CS, fit_predict, load_attributes, physical
from rescore import METRICS, boot_metrics, fmt, paired_diff
from score import ece

TRAIN = sys.argv[1] if len(sys.argv) > 1 else "U1424A"
TEST = sys.argv[2] if len(sys.argv) > 2 else "U1430A"
TASKS = [  # name, label, training-free baseline column, baseline name
    ("ash", "ash_discrete", "a_ash_present", "direct ash question"),
    ("lamination", "laminated_vcd", "a_laminae", "single attribute: laminae"),
    ("disturbance", "disturbed_vcd", "a_soupy_smeared", "single attribute: soupy or smeared"),
]


def load(hole):
    d = pd.read_csv(f"data/interim/tiles_{hole}.csv").merge(load_attributes(f"{hole}_A_high_a1"), on="tile")
    d = d.sort_values("tile").reset_index(drop=True)
    return pd.concat([d, physical(d, hole)], axis=1)


def choose_c(X, y, groups):
    best, best_auc = CS[0], -1
    for c in CS:
        p = np.zeros(len(y))
        for g in np.unique(groups):
            v = groups == g
            p[v] = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=2000)).fit(
                X[~v], y[~v]).decision_function(X[v])
        a = METRICS["auc"](y, p)
        if a > best_auc:
            best, best_auc = c, a
    return best


def main():
    rng = np.random.default_rng(0)
    tr, te = load(TRAIN), load(TEST)
    acols = sorted(c for c in tr.columns if c.startswith("a_") and c in te.columns)
    obs = [c for c in acols if c != "a_ash_present"]
    pcols = [c for c in tr.columns if c.startswith("p_")]
    sets = {"attributes": obs, "attributes + direct": acols, "attributes + direct + physical": acols + pcols}
    out = {"train": TRAIN, "test": TEST, "n_train": len(tr), "n_test": len(te), "tasks": {}}
    md = [f"# Transfer Test: Train {TRAIN}, Test {TEST}", "",
          f"{len(tr)} training tiles, {len(te)} test tiles; models frozen after training on {TRAIN}.",
          f"Intervals: section-cluster bootstrap on {TEST}, 95%.", ""]
    for task, label, base_col, base_name in TASKS:
        mtr = (tr.ash_ashy_only == 0).values if task == "ash" else np.ones(len(tr), bool)
        mte = (te.ash_ashy_only == 0).values if task == "ash" else np.ones(len(te), bool)
        a, b = tr[mtr].reset_index(drop=True), te[mte].reset_index(drop=True)
        ytr, yte = a[label].values.astype(int), b[label].values.astype(int)
        preds, cal = {base_name: 1 / (1 + np.exp(-b[base_col].values))}, {}
        for name, cols in sets.items():
            c = choose_c(a[cols].values, ytr, a.core.values)
            mdl = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=2000)).fit(a[cols].values, ytr)
            preds[f"transfer: {name}"] = mdl.predict_proba(b[cols].values)[:, 1]
        preds[f"same-hole: attributes + direct"], _ = fit_predict(b[acols].values, yte, b.core.values)
        for k, p in preds.items():
            if not k.startswith(base_name):
                cal[k] = {"ece": float(ece(yte.astype(float), p)[0]), "mean_p": float(p.mean())}
        clusters = (b.core.astype(str) + "-" + b.sect.astype(str)).values
        stats, reps = boot_metrics(yte, preds, clusters, rng)
        diffs = {k: {m: paired_diff(reps, k, base_name, m, yte, preds) for m in ("auc", "avg_precision")}
                 for k in preds if k != base_name}
        out["tasks"][task] = {"n_train_pos": int(ytr.sum()), "n_test": int(len(yte)), "n_test_pos": int(yte.sum()),
                              "metrics": stats, "calibration": cal, "paired_differences_vs_baseline": diffs}
        md += [f"## {task.title()} ({TEST}: n={len(yte)}, {yte.sum()} positive, base rate {yte.mean():.2f}; "
               f"{TRAIN}: {ytr.sum()} positive)", "",
               "| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% | ECE | Mean p |",
               "|---|---|---|---|---|---|---|"]
        for k in preds:
            s, cc = stats[k], cal.get(k, {})
            e = f"{cc['ece']:.3f}" if cc else "—"
            mp = f"{cc['mean_p']:.2f}" if cc else "—"
            md.append(f"| {k} | {fmt(s['auc'])} | {fmt(s['avg_precision'])} | {fmt(s['recall@fdr0.19'])} | "
                      f"{fmt(s['recall@top20%'])} | {e} | {mp} |")
        md += ["", f"| Versus {base_name} | ΔAUC | ΔAverage precision |", "|---|---|---|"]
        for k, v in diffs.items():
            md.append(f"| {k} | {fmt(v['auc'])} | {fmt(v['avg_precision'])} |")
        md.append("")
    json.dump(out, open(f"results/transfer_{TRAIN}_to_{TEST}.json", "w"), indent=2)
    open(f"results/transfer_{TRAIN}_to_{TEST}.md", "w").write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
