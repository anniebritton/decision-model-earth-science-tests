"""Compare when the camera model sees ice start and end with when the gage record's estimated runs start and end.

Usage: python scripts/timing_ice.py [RUN] [MODEL_COLUMN]
  (defaults high_i1, "direct: ice present"; reads results/<RUN>_predictions.csv from fit_ice.py)
Writes results/<RUN>_timing.md, results/<RUN>_timing.csv, and results/<RUN>_timing.png.

* Camera ice: day-level probability (mean log-odds of the day's two images) at or above 0.5, with gaps and blips
  shorter than MIN_RUN days removed so single-image noise does not create transitions.
* Events: starts and ends of estimated runs of at least MIN_RUN days, excluding runs touching the window edges.
* For each event, the signed offset to the nearest camera transition of the same kind
  (negative: the camera changed first).
"""
import sys

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RUN = sys.argv[1] if len(sys.argv) > 1 else "high_i1"
COL = sys.argv[2] if len(sys.argv) > 2 else "direct: ice present"
MIN_RUN = 3
WINDOW = 14  # days; an event with no camera transition this close counts as unmatched


def logit(p):
    p = np.clip(p, 1e-3, 1 - 1e-3)
    return np.log(p / (1 - p))


def runs(flags):
    """Start and end indices (inclusive) of True runs."""
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        if not f and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def clean(flags):
    """Drop True runs and fill False gaps shorter than MIN_RUN days."""
    f = np.array(flags, bool)
    for a, b in runs(~f):
        if b - a + 1 < MIN_RUN and a > 0 and b < len(f) - 1:
            f[a:b + 1] = True
    for a, b in runs(f):
        if b - a + 1 < MIN_RUN:
            f[a:b + 1] = False
    return f


def transitions(f):
    r = runs(f)
    return [a for a, _ in r if a > 0], [b for _, b in r if b < len(f) - 1]


def main():
    p = pd.read_csv(f"results/{RUN}_predictions.csv")
    p["lo"] = logit(p[COL].values)
    day = p.groupby(["camId", "date"]).agg(estimated=("estimated", "first"), lo=("lo", "mean")).reset_index()
    day["p"] = 1 / (1 + np.exp(-day.lo))
    rows, sites = [], []
    for cam, s in day.groupby("camId"):
        s = s.sort_values("date").reset_index(drop=True)
        dates = pd.to_datetime(s.date)
        if (dates.diff().dt.days.fillna(1) > 3).any():
            note = "gaps in images"
        else:
            note = ""
        est = clean(s.estimated.values)
        cam_ice = clean(s.p.values >= 0.5)
        e_on, e_off = transitions(est)
        c_on, c_off = transitions(cam_ice)
        for kind, events, cands in (("start", e_on, c_on), ("end", e_off, c_off)):
            for i in events:
                if cands:
                    j = min(cands, key=lambda c: abs((dates[c] - dates[i]).days))
                    off = (dates[j] - dates[i]).days
                else:
                    off = None
                rows.append({"site": cam, "kind": kind, "gage_date": s.date[i],
                             "camera_date": s.date[j] if off is not None else "",
                             "offset_days": off, "matched": off is not None and abs(off) <= WINDOW})
        sites.append({"site": cam, "agree": float((est == cam_ice).mean()), "est_days": int(est.sum()),
                      "camera_ice_days": int(cam_ice.sum()), "note": note, "s": s, "est": est, "cam": cam_ice})
    ev = pd.DataFrame(rows)
    ev.to_csv(f"results/{RUN}_timing.csv", index=False)
    m = ev[ev.matched]

    md = [f"# Ice Timing: {RUN}, {COL}", "",
          f"Camera ice is day-level P ≥ 0.5; runs and gaps shorter than {MIN_RUN} days are removed from both series.",
          f"An event matches when a camera transition of the same kind lies within {WINDOW} days.",
          "Negative offsets mean the camera changed before the gage record.", "",
          "## Events", "",
          "| Kind | Events | Matched | Median offset (days) | Within 3 days | Camera first | Gage first |",
          "|---|---|---|---|---|---|---|"]
    for kind in ("start", "end"):
        e, mm = ev[ev.kind == kind], m[m.kind == kind]
        md.append(f"| {kind} | {len(e)} | {len(mm)} | {mm.offset_days.median():+.0f} | "
                  f"{(mm.offset_days.abs() <= 3).sum()} | {(mm.offset_days < 0).sum()} | {(mm.offset_days > 0).sum()} |")
    md += ["", "## Daily Agreement by Site", "", "| Site | Agreement | Estimated days | Camera ice days | Note |",
           "|---|---|---|---|---|"]
    for s in sites:
        md.append(f"| {s['site']} | {s['agree']:.2f} | {s['est_days']} | {s['camera_ice_days']} | {s['note']} |")
    md += ["", "## Event List", "", "| Site | Kind | Gage date | Camera date | Offset |", "|---|---|---|---|---|"]
    for _, r in ev.iterrows():
        off = f"{r.offset_days:+.0f}" if pd.notna(r.offset_days) else "none"
        md.append(f"| {r.site} | {r.kind} | {r.gage_date} | {r.camera_date} | {off} |")

    fig, axes = plt.subplots(len(sites), 1, figsize=(10, 1.1 * len(sites)), sharex=True)
    for ax, s in zip(axes, sites):
        x = pd.to_datetime(s["s"].date)
        ax.fill_between(x, 0, 1, where=s["est"], step="mid", color="#9db7d5", alpha=0.8, label="gage estimated")
        ax.plot(x, s["s"].p, color="#1f3b5c", lw=0.9, label="camera P(ice)")
        ax.axhline(0.5, color="grey", lw=0.5, ls=":")
        ax.set_ylim(0, 1)
        ax.set_yticks([])
        ax.text(1.005, 0.5, s["site"].split("_", 1)[1].replace("_", " ")[:28], transform=ax.transAxes,
                fontsize=7, va="center")
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    axes[0].legend(loc="upper left", fontsize=7, ncol=2, frameon=False, bbox_to_anchor=(0, 1.6))
    fig.subplots_adjust(right=0.78, hspace=0.15, top=0.95)
    fig.savefig(f"results/{RUN}_timing.png", dpi=150)
    open(f"results/{RUN}_timing.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md[:24]))


if __name__ == "__main__":
    main()
