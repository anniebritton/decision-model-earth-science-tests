"""Re-score pilot runs with bootstrap confidence intervals and precision-recall at human error rates.

Reads only the committed results/<run>_tiles.csv files, so it needs no API calls and no raw data.
Usage: python -I scripts/rescore.py
Writes results/rescore.json, results/rescore.md, and results/rescore_pr.png.

* Bootstrap resamples whole sections (clusters), since neighboring 20 cm intervals are correlated.
* Human benchmark (Mahony et al. 2014): describers over-report about 19% of tephra layers (FDR 0.19)
  and miss about 10% (recall 0.90).
* Thresholds picked on the same data are optimistic, so the FDR operating point is also chosen out of fold,
  on whole cores held out, and applied to the held-out cores.
"""
import json

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HOLE = "U1424A"
RUNS = {
    "A ultra_high": "A_ultra_high_q1",
    "A high": "A_high_q1",
    "B ultra_high": "B_ultra_high_q1",
    "C ultra_high": "C_ultra_high_all_q1",
    "C high, ash only": "C_high_ash_q1",
    "C medium, ash only": "C_medium_ash_q1",
    "C low, ash only": "C_low_ash_q1",
}
HUMAN_FDR, HUMAN_RECALL = 0.19, 0.90
N_BOOT, SEED = 2000, 0


def auc(y, p):
    y, p = np.asarray(y), np.asarray(p)
    n1 = y.sum()
    if n1 == 0 or n1 == len(y):
        return np.nan
    r = pd.Series(p).rank().values
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))


def pr_curve(y, p):
    """Precision and recall at every distinct threshold, highest threshold first."""
    o = np.argsort(-p, kind="stable")
    y, p = y[o], p[o]
    tp, fp = np.cumsum(y), np.cumsum(1 - y)
    last = np.r_[p[1:] != p[:-1], True]  # keep the last index of each tied block
    tp, fp, thr = tp[last], fp[last], p[last]
    return tp / (tp + fp), tp / max(y.sum(), 1), thr


def avg_precision(y, p):
    prec, rec, _ = pr_curve(y, p)
    return float(np.sum(np.diff(np.r_[0, rec]) * prec))


def recall_at_fdr(y, p, fdr=HUMAN_FDR):
    prec, rec, _ = pr_curve(y, p)
    ok = prec >= 1 - fdr
    return float(rec[ok].max()) if ok.any() else 0.0


def fdr_at_recall(y, p, recall=HUMAN_RECALL):
    prec, rec, _ = pr_curve(y, p)
    ok = rec >= recall
    return float(1 - prec[ok].max()) if ok.any() else 1.0


def threshold_for_fdr(y, p, fdr=HUMAN_FDR):
    """Lowest threshold whose precision meets the target; None if no threshold does."""
    prec, rec, thr = pr_curve(y, p)
    ok = prec >= 1 - fdr
    return float(thr[ok][np.argmax(rec[ok])]) if ok.any() else None


def out_of_fold_fdr_point(y, p, groups, folds=5, fdr=HUMAN_FDR):
    """Pick the FDR threshold on training cores, apply it to held-out cores, pool the results."""
    ug = np.unique(groups)
    rng = np.random.default_rng(SEED)
    rng.shuffle(ug)
    flag = np.zeros(len(y), bool)
    for k in range(folds):
        test = np.isin(groups, ug[k::folds])
        t = threshold_for_fdr(y[~test], p[~test], fdr)
        if t is not None:
            flag[test] = p[test] >= t
    tp, fp = (flag & (y == 1)).sum(), (flag & (y == 0)).sum()
    return {"recall": float(tp / y.sum()), "fdr": float(fp / max(tp + fp, 1)), "flagged": int(flag.sum())}


def recall_at_top(y, p, frac=0.20):
    """Share of positives caught when a reviewer checks only the top-ranked fraction of intervals."""
    k = int(round(frac * len(y)))
    return float(y[np.argsort(-p, kind="stable")[:k]].sum() / max(y.sum(), 1))


METRICS = {"auc": auc, "avg_precision": avg_precision, "recall@fdr0.19": recall_at_fdr,
           "fdr@recall0.90": fdr_at_recall, "recall@top20%": recall_at_top}


def boot_idx(clusters, rng):
    """Row indices for one cluster bootstrap replicate."""
    uc = np.unique(clusters)
    pick = rng.choice(uc, len(uc), replace=True)
    groups = {c: np.flatnonzero(clusters == c) for c in uc}
    return np.concatenate([groups[c] for c in pick])


def summarize(point, reps):
    reps = np.asarray(reps, float)
    reps = reps[~np.isnan(reps)]
    lo, hi = np.percentile(reps, [2.5, 97.5])
    return {"est": float(point), "lo": float(lo), "hi": float(hi)}


def boot_metrics(y, preds, clusters, rng):
    """Bootstrap every metric for every prediction column on shared replicates (allows paired differences)."""
    reps = {name: {m: [] for m in METRICS} for name in preds}
    idx_list = [boot_idx(clusters, rng) for _ in range(N_BOOT)]
    for idx in idx_list:
        for name, p in preds.items():
            for m, f in METRICS.items():
                reps[name][m].append(f(y[idx], p[idx]))
    out = {name: {m: summarize(METRICS[m](y, p), reps[name][m]) for m in METRICS} for name, p in preds.items()}
    return out, reps


def paired_diff(reps, a, b, metric, y, preds):
    d = np.asarray(reps[a][metric]) - np.asarray(reps[b][metric])
    d = d[~np.isnan(d)]
    lo, hi = np.percentile(d, [2.5, 97.5])
    est = METRICS[metric](y, preds[a]) - METRICS[metric](y, preds[b])
    return {"est": float(est), "lo": float(lo), "hi": float(hi)}


def fmt(c):
    return f"{c['est']:.2f} ({c['lo']:.2f}–{c['hi']:.2f})"


def main():
    rng = np.random.default_rng(SEED)
    data = {k: pd.read_csv(f"results/{HOLE}_{v}_tiles.csv").sort_values("tile").reset_index(drop=True)
            for k, v in RUNS.items()}
    base = data["A ultra_high"]
    for d in data.values():
        assert (d.tile.values == base.tile.values).all()
    out = {"hole": HOLE, "n_boot": N_BOOT, "cluster": "section", "human_fdr": HUMAN_FDR, "human_recall": HUMAN_RECALL}
    md = [f"# Pilot Re-Score: Hole {HOLE}", "",
          f"Cluster bootstrap over sections, {N_BOOT} replicates, 95% intervals in parentheses.",
          f"Human benchmark: FDR {HUMAN_FDR}, recall {HUMAN_RECALL} (Mahony et al. 2014).", ""]

    # Ash against discrete beds, dropping ash-bearing-mud-only intervals.
    m = (base.ash_ashy_only == 0).values
    y = base.ash_discrete.values[m].astype(int)
    clusters = (base.core.astype(str) + "-" + base.sect.astype(str)).values[m]
    cores = base.core.values[m]
    preds = {k: d.ash_present.values[m] for k, d in data.items()}
    preds["MS peak only"] = base.ms_peak_rel.fillna(0).values[m]
    stats, reps = boot_metrics(y, preds, clusters, rng)
    oof = {k: out_of_fold_fdr_point(y, p, cores) for k, p in preds.items()}
    out["ash"] = {"n": int(len(y)), "n_pos": int(y.sum()), "base_rate": float(y.mean()), "metrics": stats,
                  "out_of_fold_at_fdr0.19": oof}
    md += [f"## Ash Against Discrete Beds (n={len(y)}, {y.sum()} positive, base rate {y.mean():.2f})", "",
           "| Setup | AUC | Average precision | Recall at FDR 0.19 | FDR at recall 0.90 | Recall in top 20% "
           "| Out-of-fold recall / FDR |",
           "|---|---|---|---|---|---|---|"]
    for k in preds:
        s, o = stats[k], oof[k]
        md.append(f"| {k} | {fmt(s['auc'])} | {fmt(s['avg_precision'])} | {fmt(s['recall@fdr0.19'])} | "
                  f"{fmt(s['fdr@recall0.90'])} | {fmt(s['recall@top20%'])} | {o['recall']:.2f} / {o['fdr']:.2f} |")
    pairs = [("A ultra_high", "A high"), ("B ultra_high", "A ultra_high"), ("C ultra_high", "A ultra_high"),
             ("C low, ash only", "C ultra_high"), ("A ultra_high", "MS peak only"), ("C low, ash only", "MS peak only")]
    out["ash"]["paired_differences"] = {}
    md += ["", "Paired differences (first minus second):", "",
           "| Comparison | ΔAUC | ΔAverage precision |", "|---|---|---|"]
    for a, b in pairs:
        da, dp = (paired_diff(reps, a, b, mt, y, preds) for mt in ("auc", "avg_precision"))
        out["ash"]["paired_differences"][f"{a} - {b}"] = {"auc": da, "avg_precision": dp}
        md.append(f"| {a} − {b} | {fmt(da)} | {fmt(dp)} |")

    # Lamination and disturbance (runs that asked all questions).
    full = [k for k, d in data.items() if "laminated" in d]
    clusters_all = (base.core.astype(str) + "-" + base.sect.astype(str)).values
    for task, col, pcol in [("lamination", "laminated_vcd", "laminated"), ("disturbance", "disturbed_vcd", "disturbed")]:
        yt = base[col].values.astype(int)
        pt = {k: data[k][pcol].values for k in full}
        st, rt = boot_metrics(yt, pt, clusters_all, rng)
        out[task] = {"n": int(len(yt)), "n_pos": int(yt.sum()), "base_rate": float(yt.mean()), "metrics": st,
                     "paired_differences": {f"{a} - {b}": paired_diff(rt, a, b, "auc", yt, pt)
                                            for a, b in [("A ultra_high", "A high"), ("C ultra_high", "A ultra_high"),
                                                         ("B ultra_high", "A ultra_high")]}}
        md += ["", f"## {task.title()} Against the VCD (n={len(yt)}, {yt.sum()} positive, base rate {yt.mean():.2f})",
               "", "| Setup | AUC | Average precision | Recall at FDR 0.19 |", "|---|---|---|---|"]
        for k in full:
            s = st[k]
            md.append(f"| {k} | {fmt(s['auc'])} | {fmt(s['avg_precision'])} | {fmt(s['recall@fdr0.19'])} |")
        md += ["", "| Comparison | ΔAUC |", "|---|---|"]
        for pair, c in out[task]["paired_differences"].items():
            md.append(f"| {pair.replace(' - ', ' − ')} | {fmt(c)} |")

    fig, ax = plt.subplots(figsize=(5, 4.5))
    for k in ["A ultra_high", "C ultra_high", "C low, ash only", "MS peak only"]:
        prec, rec, _ = pr_curve(y, preds[k])
        ax.step(np.r_[0, rec], np.r_[prec[0], prec], where="post", label=f"{k} (AP {avg_precision(y, preds[k]):.2f})")
    ax.axhline(y.mean(), color="#999", lw=1, ls="--", label=f"base rate {y.mean():.2f}")
    ax.plot(HUMAN_RECALL, 1 - HUMAN_FDR, "k*", ms=10, label="shipboard describers")
    ax.set(xlabel="Recall", ylabel="Precision", title=f"Ash vs discrete beds, {HOLE}", xlim=(0, 1), ylim=(0, 1.02))
    ax.legend(fontsize=7, loc="center right", bbox_to_anchor=(1, 0.58))
    fig.tight_layout()
    fig.savefig("results/rescore_pr.png", dpi=150)

    json.dump(out, open("results/rescore.json", "w"), indent=2)
    open("results/rescore.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
