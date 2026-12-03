"""Score the forecast pilot: will phycocyanin at a station exceed 10 ug/L about a week after the overpass?

Usage: python scripts/fit_forecast.py [VERSION]   (f1, the default, or f1n: the same questions without the year)
Writes results/<VERSION>_fit.md, results/<VERSION>_fit.json and results/<VERSION>_predictions.csv.

Fixed before any answers were seen:
* Label: phycocyanin above 10 ug/L in the next sample at the same station, 5 to 10 days after the overpass.
* Reference: a logistic regression on the NDCI numbers the model is also given (NDCI at the station; 90th percentile
  and fraction above 0.1 within 1, 3 and 12 km) and day of year (and its square).
* Main comparison: that reference plus the model's f1 answers, against the reference alone, by within-year AUC.
  Everything else is secondary.
* Secondary: the persistence scores used as they are (NDCI today, measured phycocyanin today); the model's direct
  forecast answer used as it is; the same two trained models with today's measured phycocyanin added; the reference
  plus the b1 answers from the three-view arm; and all scores on the pairs below 10 ug/L today, where a bloom must
  form during the week.
* Training and intervals as in fit_blooms.py: leave-one-year-out with an inner leave-one-year-out penalty choice;
  bootstrap over scene dates within years, 2,000 resamples.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

from sklearn.metrics import roc_auc_score

import fit_blooms
from fit_blooms import PC_T, answers, boot, logit, loyo, within_year

fit_blooms.RES = "high"  # fit_blooms reads its resolution from argv, which here holds the question version

V = sys.argv[1] if len(sys.argv) > 1 else "f1"
RUN = f"results/raw/high_forecast_{V}"
REF = "Neighborhood NDCI (trained)"
NEIGHBORHOOD = ["ndci"] + [f"ndci_{s}_{km}km" for km in (1, 3, 12) for s in ("p90", "gt01")] + ["doy", "doy2"]


def forecast_answers():
    rows = []
    for f in glob.glob(f"{RUN}/*.json"):
        if os.path.basename(f).startswith("_"):
            continue
        r = {"chip_id": os.path.basename(f)[:-5]}
        for k, v in json.load(open(f))["answers"].items():
            if v["type"] == "noul":
                r[f"f1:{k}"] = logit(v["noul"])
            else:
                r.update({f"f1:{k}:{o}": p for o, p in v["probabilities"].items() if o != "other"})
        rows.append(r)
    return pd.DataFrame(rows)


def score_table(d, scores, title):
    y, years, dates = (d.pc_next > PC_T).astype(int).values, d.year.values, d.scene_date.values
    res = boot(y, {k: np.asarray(v) for k, v in scores.items()}, dates, years, ref=REF)
    res = {k: {kk.replace("diff_vs_ndci", "diff_vs_ref"): vv for kk, vv in r.items()} for k, r in res.items()}
    lines = [f"## {title}", "", f"{len(d)} pairs, {int(y.sum())} above 10 µg/L next week, {d.scene_date.nunique()} "
             f"scene dates.", "", "| Model | Pooled AUC (95% interval) | Within-year AUC (95% interval) | Within-year "
             f"minus reference (95% interval) |", "|---|---|---|---|"]
    for k, r in res.items():
        diff = "—" if k == REF else f"{r['wy_diff_vs_ref']:+.2f} ({r['wy_diff_lo']:+.2f} to {r['wy_diff_hi']:+.2f})"
        lines.append(f"| {k} | {r['auc']:.2f} ({r['auc_lo']:.2f}–{r['auc_hi']:.2f}) | {r['wy_auc']:.2f} "
                     f"({r['wy_auc_lo']:.2f}–{r['wy_auc_hi']:.2f}) | {diff} |")
    return res, lines


def main():
    f = pd.read_csv("data/forecast_pairs.csv", parse_dates=["date", "scene_date"])
    v = pd.read_csv("data/chip_values.csv")[["chip_id", "ndci"]]
    c = pd.read_csv("data/context_values.csv")
    fa = forecast_answers()
    b1 = answers("all")
    d = f.merge(v, on="chip_id").merge(c, on="chip_id").merge(fa, on="chip_id").merge(b1, on="chip_id")
    d = d.sort_values(["scene_date", "site"]).reset_index(drop=True)
    assert len(d) == len(f), f"{len(f) - len(d)} forecast pairs lack answers"
    d["doy"] = d.scene_date.dt.day_of_year
    d["doy2"] = d.doy ** 2
    d["pc_today"] = np.log1p(d.pc)
    y, years = (d.pc_next > PC_T).astype(int).values, d.year.values

    f1 = [k for k in fa.columns if k.startswith("f1:")]
    b1f = [k for k in b1.columns if k.startswith("all:") and ":d_" not in k]

    def trained(cols):
        return loyo(d[cols].values, y, years)

    scores = {
        REF: trained(NEIGHBORHOOD),
        "NDCI today": d.ndci.values,
        "Phycocyanin today (measured)": d.pc_today.values,
        "Direct forecast question": d["f1:f_week"].values,
        "Neighborhood NDCI + forecast answers (trained)": trained(NEIGHBORHOOD + f1),
        "Neighborhood NDCI + phycocyanin today (trained)": trained(NEIGHBORHOOD + ["pc_today"]),
        "Neighborhood NDCI + phycocyanin today + forecast answers (trained)": trained(NEIGHBORHOOD + ["pc_today"] + f1),
        "Neighborhood NDCI + b1 answers, three views (trained)": trained(NEIGHBORHOOD + b1f),
    }
    pred = d[["chip_id", "site", "scene_date", "year", "pc", "pc_next", "lead_days"]].copy()
    for k, s in scores.items():
        pred[k] = s
    pred.to_csv(f"results/{V}_predictions.csv", index=False)

    out, md = {}, [f"# Forecast Pilot (Questions `{V}`)", ""]
    res, lines = score_table(d, scores, "All Forecast Pairs")
    out["all"] = res
    md += lines + [""]
    onset = d[d.pc <= PC_T]
    res, lines = score_table(onset, {k: s[onset.index.values] for k, s in scores.items()},
                             "Pairs Below 10 µg/L Today (a Bloom Must Form)")
    out["onset"] = res
    md += lines + [""]
    onset_years = onset.year.values
    yo = (onset.pc_next > PC_T).astype(int).values
    out["onset_per_year"] = {k: {int(g): float(within_year(yo[onset_years == g], s[onset.index.values][onset_years == g],
                                                           onset_years[onset_years == g]))
                                 for g in np.unique(onset_years) if len(np.unique(yo[onset_years == g])) == 2}
                             for k, s in scores.items()}
    out["onset_counts"] = onset.groupby("year").agg(pairs=("chip_id", "size"),
                                                    blooms=("pc_next", lambda v: int((v > PC_T).sum())),
                                                    dates=("scene_date", "nunique")).to_dict("index")
    per_year = {k: {int(g): float(within_year(y[years == g], s[years == g], years[years == g]))
                    for g in np.unique(years) if len(np.unique(y[years == g])) == 2} for k, s in scores.items()}
    out["per_year"] = per_year
    single = {k: (float(roc_auc_score(y, d[k])), float(within_year(y, d[k].values, years))) for k in NEIGHBORHOOD[:-2]}
    out["single_feature"] = single
    md += ["## Single NDCI Features, No Training", "", "| Feature | Pooled AUC | Within-year AUC |", "|---|---|---|"]
    md += [f"| {k} | {a:.2f} | {w:.2f} |" for k, (a, w) in single.items()] + [""]
    md += ["## Within-Year AUC by Year", "", "| Model | " + " | ".join(str(g) for g in per_year[REF]) + " |",
           "|---|" + "---|" * len(per_year[REF])]
    md += [f"| {k} | " + " | ".join(f"{a:.2f}" for a in py.values()) + " |" for k, py in per_year.items()]
    oc = out["onset_counts"]
    md += ["", "## Within-Year AUC by Year, Pairs Below 10 µg/L Today", "",
           "Pairs, blooms and scene dates per year: " + "; ".join(f"{g}: {c['pairs']}, {c['blooms']}, {c['dates']}"
                                                                for g, c in oc.items()) + ".", "",
           "| Model | " + " | ".join(str(g) for g in out["onset_per_year"][REF]) + " |",
           "|---|" + "---|" * len(out["onset_per_year"][REF])]
    md += [f"| {k} | " + " | ".join(f"{a:.2f}" for a in py.values()) + " |" for k, py in out["onset_per_year"].items()]
    json.dump(out, open(f"results/{V}_fit.json", "w"), indent=1)
    open(f"results/{V}_fit.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
