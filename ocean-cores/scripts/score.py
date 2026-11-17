"""Score a decide.py run against VOLCORE, the visual core description, and magnetic susceptibility.

Usage: python -I scripts/score.py RUN_NAME [RUN_NAME ...]
Writes results/<run>_scores.json and results/<run>_reliability.png.
"""
import glob
import json
import os
import sys

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HOLE = "U1424A"
MS = "data/raw/exp346/Magnetic_susceptibility_point_or_contact_system/data_by_hole/346-U1424A-MSPOINT.csv"


def auc(y, p):
    y, p = np.asarray(y), np.asarray(p)
    if y.min() == y.max():
        return np.nan
    r = pd.Series(p).rank().values
    n1 = y.sum()
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))


def ece(y, p, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    out, rows = 0.0, []
    for b in range(bins):
        m = idx == b
        if m.any():
            out += m.mean() * abs(y[m].mean() - p[m].mean())
            rows.append((p[m].mean(), y[m].mean(), int(m.sum())))
    return out, rows


def binary(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    e, rel = ece(y, p)
    pred = p >= 0.5
    tp, fp, fn = (pred & (y == 1)).sum(), (pred & (y == 0)).sum(), (~pred & (y == 1)).sum()
    return {
        "n": int(len(y)), "n_pos": int(y.sum()), "auc": auc(y, p), "brier": float(np.mean((p - y) ** 2)),
        "ece": e, "accuracy@0.5": float((pred == y).mean()),
        "false_discovery@0.5": float(fp / max(tp + fp, 1)), "miss_rate@0.5": float(fn / max(tp + fn, 1)),
        "reliability": rel,
    }


def load(run):
    rows = []
    for f in glob.glob(f"results/raw/{run}/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        a = json.load(open(f))["answers"]
        r = {"tile": os.path.basename(f)[:-5]}
        for k, v in a.items():
            if v["type"] == "noul":
                r[k] = v["noul"]
            elif v["type"] == "choice":
                r[k] = v["choice"]
                for o, pr in v["probabilities"].items():
                    r[f"{k}:{o}"] = pr
            else:
                r[k] = v["score"]
            r[f"{k}_conf"] = v.get("confidence")
        rows.append(r)
    return pd.DataFrame(rows)


def ms_peak(tiles):
    ms = pd.read_csv(MS)
    ms["v"] = pd.to_numeric(ms["Magnetic susceptibility (SI x 10^-5)"], errors="coerce")
    ms["sect"] = ms.Sect.astype(str)
    med = ms.groupby(["Core", "sect"]).v.transform("median")
    ms["rel"] = ms.v / med
    out = []
    for _, t in tiles.iterrows():
        s = ms[(ms.Core == t.core) & (ms.sect == str(t.sect)) & (ms["Offset (cm)"] >= t.top_cm)
               & (ms["Offset (cm)"] < t.bot_cm)]
        out.append(s.rel.max() if len(s) else np.nan)
    return out


def score(run):
    pred = load(run)
    tiles = pd.read_csv(f"data/interim/tiles_{HOLE}.csv")
    d = tiles.merge(pred, on="tile")
    d["ms_peak_rel"] = ms_peak(d)
    s = {"run": run, "n_tiles": len(d)}
    s["ash_vs_volcore"] = binary(d.ash_volcore, d.ash_present)
    # Discrete beds only: drop tiles whose only VOLCORE ash is ash-bearing mud (e.g. "tephra rich clay").
    m_disc = d.ash_ashy_only == 0
    s["ash_vs_discrete"] = binary(d.ash_discrete[m_disc], d.ash_present[m_disc])
    s["ash_ashy_only_mean_p"] = float(d.ash_present[d.ash_ashy_only == 1].mean()) if d.ash_ashy_only.any() else None
    s["ash_by_thickness"] = {}
    for lab, lo, hi in [("<1cm", 0, 1), ("1-2cm", 1, 2.01), ("2-5cm", 2.01, 5.01), (">5cm", 5.01, 1e9)]:
        m = (d.ash_volcore == 1) & (d.ash_volcore_max_thk_cm >= lo) & (d.ash_volcore_max_thk_cm < hi)
        s["ash_by_thickness"][lab] = {"n": int(m.sum()), "mean_p": float(d.ash_present[m].mean()) if m.any() else None,
                                      "detected@0.5": float((d.ash_present[m] >= 0.5).mean()) if m.any() else None}
    s["ash_negatives_mean_p"] = float(d.ash_present[d.ash_volcore == 0].mean())
    # Physical check: does P(ash) track magnetic susceptibility peaks?
    m = d.ms_peak_rel.notna()
    s["spearman_p_ash_vs_ms_peak"] = float(d.loc[m, "ash_present"].rank().corr(d.loc[m, "ms_peak_rel"].rank()))
    s["ms_peak_auc_vs_volcore"] = auc(d.loc[m, "ash_volcore"], d.loc[m, "ms_peak_rel"])
    # Recalibration with whole cores held out (5 folds), on the discrete-bed reference.
    dd = d[m_disc]
    p_cal = platt_cv(dd.ash_discrete, dd.ash_present, dd.core)
    s["ash_vs_discrete_recalibrated"] = binary(dd.ash_discrete, p_cal)
    if "laminated" in d:
        thk = {"none": 0, "lt1cm": 1, "1to5cm": 2, "5to20cm": 3, "gt20cm": 4}
        true_thk = pd.cut(d.ash_volcore_max_thk_cm, [-1, 0, 0.99, 5, 20, 1e9], labels=[0, 1, 2, 3, 4]).astype(int)
        s["thickness_class_accuracy"] = float((d.ash_thickness.map(thk) == true_thk).mean())
        s["thickness_within_one_class"] = float((abs(d.ash_thickness.map(thk) - true_thk) <= 1).mean())
        lith_map = {"clay": "clay", "silty clay": "clay", "diatom ooze": "diatom_ooze", "tephra": "tephra"}
        ml = d.lith_dominant.map(lith_map).notna()
        s["lithology_accuracy"] = float((d.loc[ml, "lithology"] == d.loc[ml, "lith_dominant"].map(lith_map)).mean())
        s["lithology_confusion"] = pd.crosstab(d.loc[ml, "lith_dominant"], d.loc[ml, "lithology"]).to_dict()
        s["laminated_vs_vcd"] = binary(d.laminated_vcd, d.laminated)
        s["disturbed_vs_vcd"] = binary(d.disturbed_vcd, d.disturbed)
        s["clasts_vs_vcd"] = binary(d.clasts_vcd, d.clasts)
        mb = d.biot_rank_vcd.notna()
        s["spearman_bioturbation_vs_vcd"] = float(
            d.loc[mb, "bioturbation"].rank().corr(d.loc[mb, "biot_rank_vcd"].rank()))
    s["mean_confidence"] = {c[:-5]: float(d[c].mean()) for c in d.columns if c.endswith("_conf")}

    u = pd.read_csv("results/usage.csv")
    u = u[(u.run == run) & (u.status == "ok")]
    s["cost"] = {"calls": int(len(u)), "mean_input_tokens": float(u.input_tokens.mean()),
                 "mean_image_tokens": float(pd.to_numeric(u.image_tokens, errors="coerce").mean()),
                 "usd_paid_tier_total": float(u.usd_paid_tier.sum()),
                 "usd_per_interval": float(u.usd_paid_tier.sum() / len(d)),
                 "median_latency_s": float(u.latency_s.median())}

    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    for name, key in [("ash raw", "ash_vs_discrete"), ("ash recalibrated", "ash_vs_discrete_recalibrated"),
                      ("laminated", "laminated_vs_vcd"), ("disturbed", "disturbed_vs_vcd")]:
        if key not in s:
            continue
        rel = s[key]["reliability"]
        if rel:
            x, y, n = zip(*rel)
            ax.plot(x, y, "o-", label=f"{name} (ECE {s[key]['ece']:.2f})")
    ax.plot([0, 1], [0, 1], color="#999", lw=1, ls="--")
    ax.set(xlabel="Predicted probability", ylabel="Observed frequency", title=run, xlim=(0, 1), ylim=(0, 1))
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f"results/{run}_reliability.png", dpi=150)
    d.to_csv(f"results/{run}_tiles.csv", index=False)
    json.dump(s, open(f"results/{run}_scores.json", "w"), indent=2, default=float)
    return s


def platt_cv(y, p, groups, folds=5):
    """Platt recalibration (logistic on logit p), fitted with whole cores held out. Returns out-of-fold probabilities."""
    y, p, groups = np.asarray(y, float), np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4), np.asarray(groups)
    z = np.log(p / (1 - p))
    ug = np.unique(groups)
    rng = np.random.default_rng(0)
    rng.shuffle(ug)
    out = np.empty_like(p)
    for k in range(folds):
        test = np.isin(groups, ug[k::folds])
        a, b = 1.0, 0.0
        for _ in range(100):  # Newton steps
            q = 1 / (1 + np.exp(-(a * z[~test] + b)))
            g = np.array([((q - y[~test]) * z[~test]).sum(), (q - y[~test]).sum()])
            w = q * (1 - q)
            H = np.array([[(w * z[~test] ** 2).sum(), (w * z[~test]).sum()], [(w * z[~test]).sum(), w.sum()]])
            a, b = np.array([a, b]) - np.linalg.solve(H + 1e-6 * np.eye(2), g)
        out[test] = 1 / (1 + np.exp(-(a * z[test] + b)))
    return out


if __name__ == "__main__":
    for r in sys.argv[1:]:
        s = score(r)
        a, c = s["ash_vs_discrete"], s["ash_vs_discrete_recalibrated"]
        extra = (f"| lam AUC={s['laminated_vs_vcd']['auc']:.2f} dist AUC={s['disturbed_vs_vcd']['auc']:.2f}"
                 if "laminated_vs_vcd" in s else "")
        print(f"{r}: n={s['n_tiles']} ash AUC={a['auc']:.3f} ECE={a['ece']:.3f} miss={a['miss_rate@0.5']:.2f} "
              f"FDR={a['false_discovery@0.5']:.2f} || recal ECE={c['ece']:.3f} Brier={c['brier']:.3f} "
              f"miss={c['miss_rate@0.5']:.2f} FDR={c['false_discovery@0.5']:.2f} {extra} "
              f"| ${s['cost']['usd_per_interval']:.6f}/interval")
