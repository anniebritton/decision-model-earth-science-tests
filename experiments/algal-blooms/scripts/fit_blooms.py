"""Score the algal-bloom test: decision-model answers against NDCI and a calendar baseline.

Usage: python scripts/fit_blooms.py [RESOLUTION]   (default high)
Writes results/b1_fit.md, results/b1_fit.json, results/b1_pairs.csv (labels, NDCI and answers per pair),
results/b1_predictions.csv, results/b1_buoy_check.csv and results/b1_auc.png.

* Main label: station surface phycocyanin above 10 ug/L (laboratory extraction), 2017-2022.
* Second label: station chlorophyll a above 20 ug/L.
* Outside check: buoy phycocyanin fluorescence, 2017-2018, above the reading that matches 10 ug/L in a log-log fit
  of buoy readings (14:00-17:00 UTC median) to same-day station samples. Models are trained on station pairs from
  the other years only.
* Calendar baseline: a logistic curve in day of year (and its square) fitted to the 2012-2016 station samples, which
  no other part of the test uses, then applied unchanged. A leave-one-year-out calendar is not used because pooling
  its predictions across years gives a below-chance AUC (each held-out year's bloom rate runs opposite to the rate
  in the years it was trained on).
* Trained models are logistic regressions scored leave-one-year-out, with the L2 penalty picked by an inner
  leave-one-year-out loop. Untrained scores (NDCI, the direct question) are used as they are.
* Two AUCs: pooled over all held-out years, and the mean of per-year AUCs. Pooling leave-one-year-out predictions
  penalizes trained models, whose scale shifts from fold to fold, but not untrained scores such as NDCI, so the
  within-year AUC is the fairer comparison between them.
* Intervals: 95% bootstrap over scene dates (stations on one date share a scene), resampled within each year, 2,000
  resamples, redrawing any resample in which a year loses one of the two classes. Differences from NDCI are paired over the same resamples. CONTRIBUTING asks for clustering by the unit
  held out (year here); with six years that would be too few clusters, so between-year variation is not captured.
"""
import glob
import json
import os
import sys

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RES = sys.argv[1] if len(sys.argv) > 1 else "high"
ARMS = ["natural", "rededge", "all"]
CS = [0.01, 0.03, 0.1, 0.3, 1.0]
B = 2000
PC_T, CHL_T = 10.0, 20.0
rng = np.random.default_rng(0)


def logit(p):
    p = np.clip(np.asarray(p, float), 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def answers(arm):
    rows = []
    for f in glob.glob(f"results/raw/{RES}_{arm}_b1/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        r = {"chip_id": os.path.basename(f)[:-5]}
        for k, v in json.load(open(f))["answers"].items():
            if v["type"] == "noul":
                r[f"{arm}:{k}"] = logit(v["noul"])
            else:
                for o, p in v["probabilities"].items():
                    r[f"{arm}:{k}:{o}"] = p
        rows.append(r)
    return pd.DataFrame(rows)


def model(c):
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=5000))


def fit_predict(Xtr, ytr, gtr, Xte):
    """Fit with the penalty chosen by inner leave-one-year-out AUC, predict Xte."""
    best, best_auc = CS[0], -1
    if len(np.unique(gtr)) > 2:
        for c in CS:
            inner = np.zeros(len(ytr))
            for g in np.unique(gtr):
                m = gtr == g
                if len(np.unique(ytr[~m])) < 2:
                    inner[m] = ytr[~m].mean()
                    continue
                inner[m] = model(c).fit(Xtr[~m], ytr[~m]).predict_proba(Xtr[m])[:, 1]
            a = roc_auc_score(ytr, inner) if len(np.unique(ytr)) > 1 else 0
            if a > best_auc:
                best, best_auc = c, a
    return model(best).fit(Xtr, ytr).predict_proba(Xte)[:, 1]


def loyo(X, y, years):
    out = np.zeros(len(y))
    for g in np.unique(years):
        te = years == g
        out[te] = fit_predict(X[~te], y[~te], years[~te], X[te])
    return out


def within_year(y, v, years):
    """Mean of per-year AUCs over years that have both classes; immune to year-to-year shifts in a model's scale."""
    a = [roc_auc_score(y[years == g], v[years == g]) for g in np.unique(years) if len(np.unique(y[years == g])) == 2]
    return float(np.mean(a)) if a else np.nan


def boot(y, scores, clusters, years, ref="NDCI"):
    """Pooled and within-year AUC with 95% intervals, and paired differences from the reference score (NDCI).

    Each resample draws scene dates with replacement within each year, so every year keeps its share of the data.
    A resample in which any year loses one of the two classes is rejected and redrawn, so every resample averages the
    same years as the point estimate."""
    by_year = {g: np.unique(clusters[years == g]) for g in np.unique(years)}
    keep = [g for g in by_year if len(np.unique(y[years == g])) == 2]
    idx = {c: np.where(clusters == c)[0] for c in np.unique(clusters)}
    pooled = {k: [] for k in scores}
    within = {k: [] for k in scores}
    n, tries = 0, 0
    while n < B and tries < 50 * B:
        tries += 1
        s = np.concatenate([idx[c] for g, u in by_year.items() for c in rng.choice(u, len(u))])
        if any(len(np.unique(y[s][years[s] == g])) < 2 for g in keep):
            continue
        n += 1
        for k, v in scores.items():
            pooled[k].append(roc_auc_score(y[s], v[s]))
            within[k].append(within_year(y[s], v[s], years[s]))
    out = {}
    for k, v in scores.items():
        r = {}
        for tag, draws, point in (("", pooled, lambda x: roc_auc_score(y, x)), ("wy_", within, lambda x: within_year(y, x, years))):
            dk, db = np.array(draws[k]), np.array(draws[ref])
            r.update({f"{tag}auc": float(point(v)), f"{tag}auc_lo": float(np.nanpercentile(dk, 2.5)),
                      f"{tag}auc_hi": float(np.nanpercentile(dk, 97.5)),
                      f"{tag}diff_vs_ndci": float(point(v) - point(scores[ref])),
                      f"{tag}diff_lo": float(np.nanpercentile(dk - db, 2.5)),
                      f"{tag}diff_hi": float(np.nanpercentile(dk - db, 97.5))})
        r["ap"] = float(average_precision_score(y, v))
        out[k] = r
    return out


def buoy_threshold(st):
    buoy = pd.read_csv("data/buoy.csv", parse_dates=["t"])
    buoy = buoy[(buoy.t.dt.hour >= 14) & (buoy.t.dt.hour < 17)]
    buoy["date"] = buoy.t.dt.tz_convert(None).dt.normalize()
    v = (buoy.groupby(["site", "date"]).phycocyanin.median().reset_index()
         .merge(st[["site", "date", "pc"]], on=["site", "date"]).dropna())
    v = v[v.pc > 0]
    k = np.polyfit(np.log(v.pc), np.log(v.phycocyanin.clip(lower=0.01)), 1)
    return float(np.exp(np.polyval(k, np.log(PC_T)))), len(v), float(spearmanr(v.phycocyanin, v.pc)[0])


def main():
    pairs = pd.read_csv("data/pairs.csv", parse_dates=["date", "scene_date"])
    vals = pd.read_csv("data/chip_values.csv").drop(columns=["item"])
    st_all = pd.read_csv("data/stations.csv", parse_dates=["date"])
    A = vals[["chip_id"]]
    for arm in ARMS:
        A = A.merge(answers(arm), on="chip_id", how="left")
    d = pairs.merge(vals, on="chip_id").merge(A, on="chip_id")
    d["doy"] = d.scene_date.dt.day_of_year
    d.to_csv(f"results/b1_pairs.csv", index=False)

    feats = {arm: [c for c in A.columns if c.startswith(f"{arm}:") and ":d_" not in c] for arm in ARMS}
    early = st_all[(st_all.date.dt.year < 2017) & st_all.pc.notna()]
    edoy = early.date.dt.day_of_year.values
    calm = model(1.0).fit(np.column_stack([edoy, edoy ** 2]), (early.pc > PC_T).astype(int).values)
    d["calendar"] = calm.predict_proba(np.column_stack([d.doy, d.doy ** 2]))[:, 1]

    def score_set(sub, y):
        yr = sub.year.values
        s = {"NDCI": sub.ndci.values,
             "Calendar (2012-2016 fit)": sub.calendar.values}
        for arm in ARMS:
            s[f"Direct question, {arm}"] = sub[f"{arm}:d_bloom"].values
            s[f"Attributes, {arm} (trained)"] = loyo(sub[feats[arm]].values, y, yr)
            s[f"NDCI + attributes, {arm} (trained)"] = loyo(sub[feats[arm] + ["ndci"]].values, y, yr)
        s["NDCI + direct, all (trained)"] = loyo(sub[["ndci", "all:d_bloom"]].values, y, yr)
        return s

    res = {}
    st = d[d.label_set == "station"].reset_index(drop=True)
    st.index = d[d.label_set == "station"].index
    preds = st[["chip_id", "site", "date", "year", "pc", "chla"]].copy()
    for name, lab, sub in [("station_pc", "pc", st[st.pc.notna()]), ("station_chla", "chla", st[st.chla.notna()]),
                           ("station_pc_haze_screened", "pc", st[st.pc.notna() & (st.refl_blue < 0.07)])]:
        y = (sub[lab] > (PC_T if lab == "pc" else CHL_T)).astype(int).values
        s = score_set(sub, y)
        res[name] = {"n": int(len(sub)), "positives": int(y.sum()), "scene_dates": int(sub.scene_date.nunique()),
                     "scores": boot(y, s, sub.scene_date.values, sub.year.values)}
        if name == "station_pc":
            for k, v in s.items():
                preds.loc[sub.index, k] = v

    # Outside check on buoys: train on station pairs from other years, score buoy pairs.
    thr, n_val, rho_val = buoy_threshold(st_all)
    bu = d[d.label_set == "buoy"].copy()
    yb = (bu.buoy_pc > thr).astype(int).values
    sp = st[st.pc.notna()]
    ys = (sp.pc > PC_T).astype(int).values
    sb = {"NDCI": bu.ndci.values, "Calendar (2012-2016 fit)": bu.calendar.values}
    for arm in ARMS:
        sb[f"Direct question, {arm}"] = bu[f"{arm}:d_bloom"].values
        sb[f"Attributes, {arm} (trained)"] = np.zeros(len(bu))
        sb[f"NDCI + attributes, {arm} (trained)"] = np.zeros(len(bu))
    sb["NDCI + direct, all (trained)"] = np.zeros(len(bu))
    for yv in bu.year.unique():
        tr, te = (sp.year != yv).values, (bu.year == yv).values
        for arm in ARMS:
            for k, cols in [(f"Attributes, {arm} (trained)", feats[arm]),
                            (f"NDCI + attributes, {arm} (trained)", feats[arm] + ["ndci"])]:
                sb[k][te] = fit_predict(sp[cols].values[tr], ys[tr], sp.year.values[tr], bu[cols].values[te])
        sb["NDCI + direct, all (trained)"][te] = fit_predict(sp[["ndci", "all:d_bloom"]].values[tr], ys[tr],
                                                             sp.year.values[tr], bu[["ndci", "all:d_bloom"]].values[te])
    res["buoy_pc"] = {"n": int(len(bu)), "positives": int(yb.sum()), "scene_dates": int(bu.scene_date.nunique()),
                      "threshold_rfu": thr, "validation_n": n_val, "validation_spearman": rho_val,
                      "scores": boot(yb, sb, bu.scene_date.values, bu.year.values)}
    bu.assign(**{k: v for k, v in sb.items()})[["chip_id", "site", "date", "buoy_pc"] + list(sb)].to_csv(
        "results/b1_buoy_check.csv", index=False)
    preds.to_csv("results/b1_predictions.csv", index=False)
    json.dump(res, open("results/b1_fit.json", "w"), indent=1)

    # Tables
    lines = ["# Algal Bloom Test, Questions b1", ""]
    titles = {"station_pc": f"Station phycocyanin > {PC_T:g} µg/L (main label)",
              "station_chla": f"Station chlorophyll a > {CHL_T:g} µg/L",
              "station_pc_haze_screened": "Station phycocyanin, pairs with blue reflectance < 0.07 (haze screen)",
              "buoy_pc": "Buoy phycocyanin, 2017–2018"}
    for k, r in res.items():
        lines += [f"## {titles[k]}", "",
                  f"{r['n']} pairs, {r['positives']} positive, {r['scene_dates']} scene dates."
                  + (" Models are trained on station pairs from the other years." if k == "buoy_pc" else "")
                  + (f" Threshold {r['threshold_rfu']:.2f} RFU from {r['validation_n']} buoy–station matches "
                     f"(Spearman {r['validation_spearman']:.2f})." if k == "buoy_pc" else ""), "",
                  "| Model | Pooled AUC (95% interval) | Minus NDCI | Within-year AUC (95% interval) | Minus NDCI |",
                  "|---|---|---|---|---|"]
        for m, s in r["scores"].items():
            def diff(t):
                return "—" if m == "NDCI" else (f"{s[t + 'diff_vs_ndci']:+.2f} ({s[t + 'diff_lo']:+.2f} to "
                                                f"{s[t + 'diff_hi']:+.2f})")
            lines.append(f"| {m} | {s['auc']:.2f} ({s['auc_lo']:.2f}–{s['auc_hi']:.2f}) | {diff('')} | "
                         f"{s['wy_auc']:.2f} ({s['wy_auc_lo']:.2f}–{s['wy_auc_hi']:.2f}) | {diff('wy_')} |")
        lines.append("")
    open("results/b1_fit.md", "w").write("\n".join(lines))
    print("\n".join(lines))

    # Figure: main label, pooled and within-year AUC
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
    order = list(res["station_pc"]["scores"])[::-1]
    for ax, (k, t, sub) in zip(axes, [("station_pc", "", "pooled"), ("station_pc", "wy_", "mean of per-year AUCs")]):
        sc = {m: {kk[len(t):]: vv for kk, vv in v.items() if kk.startswith(t)} for m, v in res[k]["scores"].items()}
        for i, m in enumerate(order):
            s = sc[m]
            col = "#555555" if m in ("NDCI", "Calendar (2012-2016 fit)") else ("#0072B2" if "NDCI +" in m else "#E69F00")
            ax.plot([s["auc_lo"], s["auc_hi"]], [i, i], color=col, lw=1.2)
            ax.plot(s["auc"], i, "o", color=col, ms=5)
            ax.text(s["auc_hi"] + 0.01, i, f"{s['auc']:.2f}", va="center", fontsize=8)
        ax.axvline(sc["NDCI"]["auc"], color="#555555", lw=0.6, ls=":")
        ax.set_xlim(0.4, 1.02)
        ax.set_title(f"{titles[k].replace(' (main label)', '')}: {sub}\n{res[k]['n']} pairs, "
                     f"{res[k]['scene_dates']} scene dates, 2017–2022", fontsize=9)
        ax.set_xlabel("AUC with 95% interval (bootstrap over scene dates)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(order)), order, fontsize=8)
    plt.tight_layout()
    plt.savefig("results/b1_auc.png", dpi=130)


if __name__ == "__main__":
    main()
