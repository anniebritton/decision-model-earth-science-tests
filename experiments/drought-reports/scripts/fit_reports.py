"""Score the drought-report pilot: impact extraction, severity, and early warning of Drought Monitor degradation.

Usage: python scripts/fit_reports.py [RUN]   (default RUN = r1)
Writes results/<RUN>_fit.md, results/<RUN>_fit.json, results/<RUN>_features.csv.

* Impacts: each impact question's probability against the reporter's own checkbox (no training), on all reports.
* Severity: the reporter's 7-step rating. Direct score question versus a ridge regression on the other answers.
* Early warning: did the county's Drought Severity and Coverage Index (DSCI, 0-500) rise by 50 or more within 4 weeks
  of the report? Baseline uses only the current Drought Monitor state (current DSCI, its 4-week change, season).
* Trained models fit on 2018-2024 reports and are scored on 2025-2026 reports.
* Intervals: 95% bootstrap over state-months of the test reports.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegressionCV, RidgeCV
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
B = 1000
IMPACTS = ["sold_livestock", "feeding_hay", "hauling_water", "low_ponds_creeks", "dry_well", "reduced_yield",
           "burn_ban", "more_fires", "dead_trees", "livestock_deaths"]

KEYWORDS = {"feeding_hay": r"\bhay\b|feed", "sold_livestock": r"\bs[eo]l(?:d|l|ling)\b|cull|reduc\w* (?:the )?herd",
            "hauling_water": r"haul", "burn_ban": r"\bban", "dry_well": r"\bwells?\b"}


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def load(run):
    rows = []
    for f in glob.glob(f"results/raw/{run}/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        r = {"OBJECTID": int(os.path.basename(f)[:-5])}
        for k, v in json.load(open(f))["answers"].items():
            r[f"a_{k}"] = logit(v["noul"]) if v["type"] == "noul" else v["score"]
        rows.append(r)
    return pd.DataFrame(rows)


def boot(y, preds, clusters, fns, rng):
    ids = np.unique(clusters)
    members = {c: np.where(clusters == c)[0] for c in ids}
    out = {}
    reps = {k: {m: [] for m in fns} for k in preds}
    for _ in range(B):
        idx = np.concatenate([members[c] for c in rng.choice(ids, len(ids))])
        if np.unique(y[idx]).size < 2:
            continue
        for k, p in preds.items():
            for m, fn in fns.items():
                reps[k][m].append(fn(y[idx], p[idx]))
    for k, p in preds.items():
        out[k] = {m: [fn(y, p), *np.percentile(reps[k][m], [2.5, 97.5])] for m, fn in fns.items()}
    return out


def fmt(v):
    return f"{v[0]:.2f} ({v[1]:.2f}–{v[2]:.2f})"


def main():
    rng = np.random.default_rng(0)
    s = pd.read_csv("data/sample.csv").merge(load(RUN), on="OBJECTID")
    s["date"] = pd.to_datetime(s.date)
    m = s.date.dt.month
    s["c_sin"], s["c_cos"] = np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)
    s["chars"] = np.log(s.text.str.len())
    acols = [c for c in s.columns if c.startswith("a_")]
    desc = [c for c in acols if c not in ("a_severity", "a_map_behind")]
    s.drop(columns=["text"]).to_csv(f"results/{RUN}_features.csv", index=False)  # report text stays in data/
    tr, te = s[s.split == "train"], s[s.split == "test"]
    clusters = (te.state + "-" + te.date.dt.strftime("%Y-%m")).values
    md = [f"# Drought Condition Reports: {RUN}", "",
          f"{len(s)} reports with at least 100 characters of text ({len(tr)} from 2018–2024 for training, "
          f"{len(te)} from 2025–2026 for testing); {len(acols)} questions per report.",
          "Intervals: 95% bootstrap over state-months.", ""]
    out = {"run": RUN, "n": len(s)}

    # 1. Impacts: model answer versus reporter's checkbox, all reports, no training.
    md += ["## 1. Impacts Named in the Text Versus the Reporter's Checkboxes", "",
           "No training. Precision and recall at P ≥ 0.5.", "",
           "| Impact | Checked | AUC | Precision | Recall |", "|---|---|---|---|---|"]
    imp = {}
    for k in IMPACTS:
        y, p = s[f"y_{k}"].values, 1 / (1 + np.exp(-s[f"a_{k}"].values))
        hit = p >= 0.5
        prec = (y[hit] == 1).mean() if hit.any() else np.nan
        rec = hit[y == 1].mean()
        imp[k] = {"checked_rate": y.mean(), "auc": roc_auc_score(y, p), "precision": prec, "recall": rec}
        md.append(f"| {k.replace('_', ' ')} | {y.mean():.2f} | {imp[k]['auc']:.2f} | {prec:.2f} | {rec:.2f} |")
    out["impacts"] = imp
    md += ["", "Most misses are impacts the reporter checked but never wrote about. Keyword check:", "",
           "| Impact | Checked reports whose text names it | Model yes when text names it | Model yes when it does not |",
           "|---|---|---|---|"]
    for k, pat in KEYWORDS.items():
        y, hit, yes = s[f"y_{k}"] == 1, s.text.str.contains(pat, case=False, regex=True), s[f"a_{k}"] > 0
        md.append(f"| {k.replace('_', ' ')} | {hit[y].mean():.2f} | {yes[y & hit].mean():.2f} | "
                  f"{yes[y & ~hit].mean():.2f} |")
    md.append("")

    # 2. Severity.
    ytr, yte = tr.severity.values, te.severity.values
    ridge = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 12))).fit(tr[desc + ["chars"]], ytr)
    sev = {"direct: severity score": te.a_severity.values,
           "trained on impact and descriptor answers": ridge.predict(te[desc + ["chars"]])}
    sev_bin = {k: v for k, v in sev.items()}
    fns = {"spearman": lambda y, p: spearmanr(y, p)[0], "auc_severely_dry": lambda y, p: roc_auc_score(y == 3, p)}
    sstats = boot(yte, sev_bin, clusters, fns, rng)
    md += ["## 2. Severity Versus the Reporter's Own Rating", "",
           f"Test set: {len(te)} reports, {(yte == 3).mean():.0%} rated severely dry.", "",
           "| Model | Spearman correlation | AUC for severely dry |", "|---|---|---|"]
    for k, v in sstats.items():
        md.append(f"| {k} | {fmt(v['spearman'])} | {fmt(v['auc_severely_dry'])} |")
    out["severity"] = sstats
    md.append("")

    # 3. Early warning.
    base = ["dsci_now", "dsci_change_prior4", "c_sin", "c_cos"]
    sets = {"baseline: current Drought Monitor state": base,
            "baseline + direct questions": base + ["a_severity", "a_map_behind"],
            "baseline + all report answers": base + acols + ["chars"],
            "report answers only": acols + ["chars"]}
    preds = {}
    for name, cols in sets.items():
        mdl = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=5, max_iter=5000, scoring="roc_auc"))
        preds[name] = mdl.fit(tr[cols], tr.y_worsened).predict_proba(te[cols])[:, 1]
    preds["direct: map behind (untrained)"] = 1 / (1 + np.exp(-te.a_map_behind.values))
    yw = te.y_worsened.values
    wstats = boot(yw, preds, clusters, {"auc": roc_auc_score, "avg_precision": average_precision_score}, rng)
    diffs = {}
    ids = np.unique(clusters)
    members = {c: np.where(clusters == c)[0] for c in ids}
    for k in preds:
        if k.startswith("baseline:"):
            continue
        d = []
        for _ in range(B):
            idx = np.concatenate([members[c] for c in rng.choice(ids, len(ids))])
            if np.unique(yw[idx]).size < 2:
                continue
            d.append(roc_auc_score(yw[idx], preds[k][idx])
                     - roc_auc_score(yw[idx], preds["baseline: current Drought Monitor state"][idx]))
        point = roc_auc_score(yw, preds[k]) - roc_auc_score(yw, preds["baseline: current Drought Monitor state"])
        diffs[k] = [point, *np.percentile(d, [2.5, 97.5])]
    md += ["## 3. Early Warning: Does the County Worsen Within 4 Weeks?", "",
           f"Label: county DSCI rises by 50 or more within 4 weeks. Test base rate {yw.mean():.2f}.", "",
           "| Model | AUC | Average precision | ΔAUC versus baseline |", "|---|---|---|---|"]
    for k, v in wstats.items():
        dd = fmt(diffs[k]) if k in diffs else "—"
        md.append(f"| {k} | {fmt(v['auc'])} | {fmt(v['avg_precision'])} | {dd} |")
    out["early_warning"] = {"metrics": wstats, "delta_auc_vs_baseline": diffs}
    json.dump(out, open(f"results/{RUN}_fit.json", "w"), indent=2, default=float)
    open(f"results/{RUN}_fit.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
