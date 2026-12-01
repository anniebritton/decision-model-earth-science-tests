"""Aggregate passage answers to event-towns, compare with the labels, and write the results.

Q1: does the text reproduce the labeled intensity?
Q2: does the text explain label variation that magnitude and distance do not?

All methods are scored on the same towns: those with at least one passage the model judged, with probability above
0.5, to describe the earthquake in that town. Intervals are 95% bootstrap intervals that resample whole earthquakes.
Writes results/q1_towns.csv, results/q1_fit.md, results/q1_scatter.png.
"""
import json
import math
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import roc_auc_score

from events import EVENTS, NEWSPAPER_SOURCES, labels

Q = "q1"
B = 2000
rng = np.random.default_rng(0)
ATTR = ["felt_indoors_only", "woke_sleepers", "rattled", "swung", "objects_fell", "broke_glass", "frightened", "ran_out",
        "plaster", "walls_cracked", "chimneys", "collapse", "ground", "deaths_injuries", "long_duration", "not_felt"]
EV = {e[0]: e for e in EVENTS}
lines = []


def say(s=""):
    print(s)
    lines.append(s)


# ---- passages and answers -------------------------------------------------------------------------------------------
p = pd.read_csv("data/passages.csv")
ans = []
for pid in p.pid:
    f = f"results/raw/{Q}/{pid}.json"
    if not os.path.exists(f):
        continue
    A = json.load(open(f))["answers"]
    d = {"pid": pid, "here": A["here_mainshock"]["noul"],
         "mmi_text": sum((int(k) + 1) * v for k, v in A["mmi"]["probabilities"].items())}
    d.update({a: A[a]["noul"] for a in ATTR})
    ans.append(d)
a = p.merge(pd.DataFrame(ans), on="pid")

# Keyword baseline: the highest level whose words appear in the 400 characters starting at the town name.
# The word lists were fixed before any results were computed; the slice start (at the town name) and the score of II
# for no match were revised after review. It scores only the passages the model's filter keeps, so it is a baseline
# for reading intensity, not for finding the passages.
KW = [(8, r"collaps|in ruins|wrecked|destroyed|demolished|killed"), (7, r"chimneys?"), (6, r"plaster|crack"),
      (5, r"frighten|panic|rushed|ran out|into the street|clocks? stop|broke|broken|fell"),
      (4, r"rattl|dishes|windows|awake|awoke|aroused|swayed"), (3, r"felt|shock|tremor|vibrat|quake")]


def keyword(text, at):
    t = text[at: at + 400].lower()
    return next((lvl for lvl, pat in KW if re.search(pat, t)), 2)


a["kw"] = [keyword(t, i) for t, i in zip(a.passage, a.town_at)]


def town(g):
    w = g.here.values
    sel = g[g.here > 0.5]
    out = {"mmi": g.mmi.iloc[0], "dist_km": g.dist_km.iloc[0], "clat": g.clat.iloc[0], "clon": g.clon.iloc[0],
           "n_passages": len(g), "n_described": len(sel),
           "text_max": sel.mmi_text.max() if len(sel) else np.nan,
           "text_mean": np.average(sel.mmi_text, weights=sel.here) if len(sel) else np.nan,
           "kw": sel.kw.max() if len(sel) else np.nan}
    for c in ATTR:
        out[c] = np.average(sel[c], weights=sel.here) if len(sel) else np.nan
    return pd.Series(out)


t = a.groupby(["event", "town", "state"]).apply(town, include_groups=False).reset_index()
n_named = len(t)
t = t[t.n_described > 0].copy()
t["label_group"] = np.where(t.event.map(lambda e: EV[e][5]).isin(NEWSPAPER_SOURCES), "newspaper", "observer")

# ---- baselines ------------------------------------------------------------------------------------------------------
# Distance only, fit within each earthquake on its other towns: optimistic, because it uses that earthquake's labels.
t["logd"] = np.log10(t.dist_km.clip(lower=1) + 10)
t["dist_pred"] = np.nan
for e, idx in t.groupby("event").indices.items():
    for k, i in enumerate(idx):
        tr = np.delete(idx, k)
        if len(tr) >= 3:
            m = LinearRegression().fit(t.logd.values[tr, None], t.mmi.values[tr])
            t.iloc[i, t.columns.get_loc("dist_pred")] = m.predict([[t.logd.values[i]]])[0]

# Intensity prediction equation (IPE): MMI = c0 + c1*M + c2*log10(R) + c3*R, R = sqrt(d^2 + 10^2), fit on database rows
# that have a magnitude, separately for epicenters east and west of 105 W (western-hemisphere epicenters only).
# For each target earthquake, every row dated within 2 days of it is left out, whatever its epicenter key.
# Training uses the database's magnitudes (mixed types); prediction uses the ComCat magnitude in events.py.
# For 1906, d is the distance to an approximate rupture trace (San Juan Bautista - Golden Gate - Point Arena - Shelter Cove).
lab = labels()
train = lab[lab.mag.notna() & lab.dist.notna() & lab.mmi.notna() & lab.lon.between(-180, 0)].copy()
train["date"] = pd.to_datetime(dict(year=train.year, month=train.month, day=train.day), errors="coerce")
TRACE_1906 = [(36.85, -121.54), (37.70, -122.50), (38.95, -123.73), (40.03, -124.07)]


def km(a1, o1, a2, o2):
    r = math.pi / 180
    h = math.sin((a2 - a1) * r / 2) ** 2 + math.cos(a1 * r) * math.cos(a2 * r) * math.sin((o2 - o1) * r / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def to_trace(la, lo):
    return min(km(la, lo, a1 + f * (a2 - a1), o1 + f * (o2 - o1))
               for (a1, o1), (a2, o2) in zip(TRACE_1906, TRACE_1906[1:]) for f in np.linspace(0, 1, 60))


def ipe_x(M, d):
    R = np.sqrt(np.asarray(d, float) ** 2 + 100)
    return np.column_stack([np.broadcast_to(M, R.shape), np.log10(R), R])


t["ipe"] = np.nan
ipe_info = []
for eid, key, _, _, M, _ in EVENTS:
    s = (t.event == eid).values
    if not s.any():
        continue
    day = pd.Timestamp(year=key[0], month=key[1], day=key[2])
    east = key[4] > -105
    tr = train[((train.date - day).abs() > pd.Timedelta(days=2)) & ((train.lon > -105) == east)]
    m = LinearRegression().fit(ipe_x(tr.mag.values, tr.dist.values), tr.mmi.values)
    d = [to_trace(x, y) for x, y in zip(t.clat[s], t.clon[s])] if eid == "1906-san-francisco" else t.dist_km[s].values
    t.loc[s, "ipe"] = m.predict(ipe_x(M, d))
    ipe_info.append((eid, "east" if east else "west", len(tr)))

# Attributes and the IPE combinations, each trained on all earthquakes except the one predicted.
t["attr_pred"] = t["ipe_cal"] = t["ipe_text"] = np.nan
X = t[ATTR].values
for e in t.event.unique():
    tr, te = (t.event != e).values, (t.event == e).values
    t.loc[te, "attr_pred"] = Ridge(alpha=1.0).fit(X[tr], t.mmi[tr]).predict(X[te])
    t.loc[te, "ipe_cal"] = LinearRegression().fit(t.loc[tr, ["ipe"]], t.mmi[tr]).predict(t.loc[te, ["ipe"]])
    t.loc[te, "ipe_text"] = LinearRegression().fit(t.loc[tr, ["ipe", "text_max"]], t.mmi[tr]).predict(t.loc[te, ["ipe", "text_max"]])
t.to_csv("results/q1_towns.csv", index=False)


# ---- statistics -----------------------------------------------------------------------------------------------------
def rho(df, col):
    return spearmanr(df[col], df.mmi)[0]


def mae(df, col):
    return np.mean(np.abs(df[col] - df.mmi))


def auc(df, col):
    y = df.mmi >= 6
    return roc_auc_score(y, df[col]) if 0 < y.sum() < len(y) else np.nan


def partial(df, x="text_max", z=("ipe",)):
    """Spearman partial correlation of x and the label given z: Pearson correlation of rank residuals."""
    Z = np.column_stack([np.ones(len(df))] + [rankdata(df[c]) if c in df else df[c] for c in z])
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return np.corrcoef(res(rankdata(df[x])), res(rankdata(df.mmi)))[0, 1]


def partial_within(df, x="text_max"):
    """As partial(), with earthquake indicators added to the IPE rank."""
    D = pd.get_dummies(df.event).values.astype(float)
    Z = np.column_stack([D, rankdata(df.ipe)])
    res = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return np.corrcoef(res(rankdata(df[x])), res(rankdata(df.mmi)))[0, 1]


def ci(df, fn, gen=None, b=None):
    """Resample whole earthquakes; with fewer than 5 earthquakes, resample towns within each earthquake instead."""
    gen = gen or rng
    groups = list(df.groupby("event").indices.values())
    v, failed = [], 0
    for _ in range(b or B):
        if len(groups) >= 5:
            pick = gen.integers(0, len(groups), len(groups))
            idx = np.concatenate([groups[i] for i in pick])
        else:
            idx = np.concatenate([gen.choice(g, len(g)) for g in groups])
        d = df.iloc[idx]
        try:
            v.append(fn(d))
        except (ValueError, np.linalg.LinAlgError):
            failed += 1
    if failed:
        print(f"note: {failed} of {b or B} bootstrap draws could not be computed")
    return np.nanpercentile(v, [2.5, 97.5])


def f2(v):
    return "–" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.2f}"


def iv(lo, hi):
    return f"{f2(lo)} to {f2(hi)}"


METHODS = [("text_max", "Direct: highest MMI among passages describing the town"),
           ("text_mean", "Direct: mean MMI over those passages, weighted by P(describes)"),
           ("attr_pred", "Attributes: ridge on 16 answers, earthquake left out"),
           ("kw", "Keyword baseline on the same passages"),
           ("ipe", "IPE: magnitude and distance, other earthquakes"),
           ("dist_pred", "Distance only, same earthquake's other towns (optimistic)")]


def q1_table(df, title):
    say(f"### {title}\n")
    k = df.event.nunique()
    say(f"{len(df)} towns, {k} earthquake{'s' if k > 1 else ''}."
        + ("" if k >= 5 else " Intervals resample towns, because there are too few earthquakes to resample.") + "\n")
    say("| Method | Spearman (95% interval) | MAE | Within ±1 | AUC for MMI ≥ VI |")
    say("|---|---|---|---|---|")
    for col, name in METHODS:
        d = df.dropna(subset=[col])
        lo, hi = ci(d, lambda x: rho(x, col))
        note = "" if len(d) == len(df) else f" ({len(d)} towns)"
        w1 = np.mean(np.abs(np.round(d[col]) - d.mmi) <= 1)
        say(f"| {name}{note} | {f2(rho(d, col))} ({iv(lo, hi)}) | {f2(mae(d, col))} | {f2(w1)} | {f2(auc(d, col))} |")
    say()


say("# Earthquake Intensity Results (Run `q1`)\n")
say(f"Passages answered: {len(a)} of {len(p)}.")
say(f"Event-towns named with their state: {n_named}; with at least one passage describing the earthquake there: {len(t)}.")
say("Intervals are 95% bootstrap intervals that resample whole earthquakes, except where a table has fewer than "
    "5 earthquakes; there they resample towns within each earthquake and are too narrow.\n")
say("## Towns by Earthquake\n")
say("| Earthquake | Label source code | Towns | MMI range |")
say("|---|---|---|---|")
for eid, *_ in EVENTS:
    x = t[t.event == eid]
    rng_ = f"{int(x.mmi.min())}–{int(x.mmi.max())}" if len(x) else "–"
    say(f"| {eid} | {EV[eid][5]} | {len(x)} | {rng_} |")
say()

say("## Q1: Does the Text Reproduce the Label?\n")
q1_table(t, "All earthquakes")
d = t.dropna(subset=["text_max", "ipe"])
diff = lambda x: rho(x, "text_max") - rho(x, "ipe")
lo, hi = ci(d, diff)
say(f"Difference in Spearman, direct (highest) minus IPE: {f2(diff(d))} (95% interval {iv(lo, hi)}).\n")
dm = lambda x: mae(x, "ipe") - mae(x, "text_max")
lo, hi = ci(d, dm)
say(f"Difference in MAE, IPE minus direct (highest): {f2(dm(d))} (95% interval {iv(lo, hi)}).\n")
q1_table(t[t.event == "1886-charleston"], "1886 Charleston")
q1_table(t[t.event == "1906-san-francisco"], "1906 San Francisco")
q1_table(t[t.label_group == "observer"], "The 12 earthquakes with labels from observer and questionnaire reports")

say("## Q2: Does the Text Add to Magnitude and Distance?\n")
say("* Partial correlation: Spearman partial correlation of text (highest MMI) and label given the IPE.")
say("* Within earthquakes: the same, also given earthquake indicators, so only differences between towns of one earthquake count.")
say("* Prediction: MAE of linear models trained on the other earthquakes; the gain is recalibrated IPE minus IPE + text.")
say("* The newspaper-compiled row has 2 earthquakes, so its intervals resample towns.\n")
say("| Towns | n | Partial correlation (95%) | Within earthquakes (95%) | MAE, recalibrated IPE | MAE, IPE + text | Gain (95%) |")
say("|---|---|---|---|---|---|---|")
gain = lambda x: mae(x, "ipe_cal") - mae(x, "ipe_text")
for name, df in [("All", t), ("Newspaper-compiled labels (1886, 1906)", t[t.label_group == "newspaper"]),
                 ("Observer and questionnaire labels (12 earthquakes)", t[t.label_group == "observer"])]:
    df = df.dropna(subset=["text_max", "ipe"])
    pc, pw, g = partial(df), partial_within(df), gain(df)
    plo, phi = ci(df, partial)
    wlo, whi = ci(df, partial_within)
    glo, ghi = ci(df, gain)
    say(f"| {name} | {len(df)} | {f2(pc)} ({iv(plo, phi)}) | {f2(pw)} ({iv(wlo, whi)}) | {f2(mae(df, 'ipe_cal'))} | "
        f"{f2(mae(df, 'ipe_text'))} | {f2(g)} ({iv(glo, ghi)}) |")
say()
say("IPE bias (mean IPE minus label) for earthquakes with at least 5 towns:\n")
for eid, x in t.groupby("event"):
    if len(x) >= 5:
        say(f"* {eid}: {np.mean(x.ipe - x.mmi):+.2f}")
say()
# Added after review. A separate generator keeps the intervals above unchanged.
rng2 = np.random.default_rng(1)
say("## Paired Differences\n")
say("Difference in Spearman between two methods on the same towns, with its 95% interval from 20,000 draws.")
say("The newspaper-compiled rows have 2 earthquakes, so their intervals resample towns and are too narrow.\n")
say("| Towns | Comparison | Difference (95% interval) |")
say("|---|---|---|")
for gname, df in [("All", t), ("Newspaper-compiled labels (1886, 1906)", t[t.label_group == "newspaper"]),
                  ("Observer and questionnaire labels (12 earthquakes)", t[t.label_group == "observer"])]:
    for other, oname in [("ipe", "IPE"), ("attr_pred", "attributes"), ("kw", "keyword baseline")]:
        if gname == "All" and other == "ipe":
            continue  # reported with the all-earthquakes table
        df2 = df.dropna(subset=["text_max", other])
        fn = lambda x, o=other: rho(x, "text_max") - rho(x, o)
        lo, hi = ci(df2, fn, rng2, 20000)
        say(f"| {gname} | Direct (highest) minus {oname} | {f2(fn(df2))} ({iv(lo, hi)}) |")
say()
obs = t[t.label_group == "observer"].dropna(subset=["text_max", "ipe"])
loo = [rho(obs[obs.event != e], "text_max") - rho(obs[obs.event != e], "ipe") for e in obs.event.unique()]
say(f"Observer and questionnaire labels, direct (highest) minus IPE with one earthquake left out at a time: "
    f"{min(loo):.2f} to {max(loo):.2f}.\n")
say("## Error by Labeled Intensity\n")
say(f"Mean estimate minus label, all {len(t)} towns. Grouping by the label produces some of this pattern for any "
    "noisy estimate.\n")
say("| Label | Towns | Direct (highest) | Attributes | Keyword | IPE |")
say("|---|---|---|---|---|---|")
for lvl, x in t.groupby("mmi"):
    say(f"| {int(lvl)} | {len(x)} | " + " | ".join(f"{np.mean(x[c] - x.mmi):+.2f}" for c in ["text_max", "attr_pred", "kw", "ipe"]) + " |")
lo3 = t[t.mmi.isin([2, 3])]
say(f"\nOf the {len(lo3)} towns labeled II–III, {int(np.sum(np.round(lo3.text_max).between(4, 6)))} have a direct estimate "
    f"that rounds to 4–6, {int(np.sum(np.round(lo3.ipe).between(4, 6)))} have an IPE estimate that does, and "
    f"{int(np.sum(np.round(lo3.text_max).between(4, 6) & np.round(lo3.ipe).between(4, 6)))} are in both groups.")
say(f"Mean error over all towns: direct (highest) {np.mean(t.text_max - t.mmi):+.2f}, IPE {np.mean(t.ipe - t.mmi):+.2f}.\n")
say("IPE training rows (other earthquakes, same side of 105° W):\n")
for eid, side, n in ipe_info:
    say(f"* {eid}: {side}, {n:,} rows")
open("results/q1_fit.md", "w").write("\n".join(lines) + "\n")

# ---- figure ---------------------------------------------------------------------------------------------------------
fig, ax = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)
jit = rng.uniform(-0.18, 0.18, len(t))
for k, (col, name) in enumerate([("text_max", "Newspaper text (direct question)"), ("ipe", "Magnitude and distance (IPE)")]):
    for g, c, lbl in [("newspaper", "#3b6ea8", "labels compiled partly from newspapers"),
                      ("observer", "#d9822b", "labels from observer and questionnaire reports")]:
        s = (t.label_group == g).values
        ax[k].scatter(t[col][s], t.mmi[s] + jit[s], s=14, alpha=0.6, color=c, label=lbl)
    ax[k].plot([1, 11], [1, 11], color="#888", lw=0.8)
    ax[k].set_xlim(1, 11)
    ax[k].set_ylim(1, 11.5)
    ax[k].set_xlabel(f"{name}, MMI")
    ax[k].set_title(f"{len(t)} towns: Spearman {rho(t, col):.2f}, MAE {mae(t, col):.2f}", fontsize=10)
ax[0].set_ylabel("Labeled MMI (jittered)")
ax[0].legend(fontsize=8, loc="upper left", frameon=False)
fig.tight_layout()
fig.savefig("results/q1_scatter.png", dpi=150)
