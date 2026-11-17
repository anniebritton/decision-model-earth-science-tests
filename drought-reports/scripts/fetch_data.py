"""Download drought condition reports (CMOR) and weekly county U.S. Drought Monitor statistics, and build the sample.

Usage: python scripts/fetch_data.py
Writes:
* data/reports_all.csv: every CMOR report (public ArcGIS layer behind the NDMC map)
* data/usdm/<STATE>.csv: weekly percent of county area in each category, 2018 to present
* data/sample.csv: the pilot sample with labels (train: 2018-2024 reports; test: 2025-2026)
"""
import os
import re

import numpy as np
import pandas as pd
import requests

LAYER = ("https://services5.arcgis.com/0OTVzJS4K09zlixn/arcgis/rest/services/CMOR_Unified_view/FeatureServer/0/"
         "query")
USDM = "https://usdmdataservices.unl.edu/api/CountyStatistics/GetDroughtSeverityStatisticsByAreaPercent"
START, END = "2017-12-01", "2026-11-17"
LAST_REPORT = "2026-10-13"  # need 4 weeks of Drought Monitor maps after the report
MIN_CHARS = 100
N_TRAIN, N_TEST = 1800, 1200
SEVERITY = {"SeverelyWet": -3, "ModeratelyWet": -2, "MildlyWet": -1, "NearNormal": 0, "MildlyDry": 1,
            "ModeratelyDry": 2, "SeverelyDry": 3}
IMPACT_FIELDS = ["crops", "livestock", "water_supply", "fire", "household", "recreation", "wildlife", "forestry",
                 "home_garden", "agr_impacts", "water_impacts"]
IMPACTS = {  # label: checkbox values, matched case-insensitively after trimming underscores
    "sold_livestock": ["sold_livestock", "selling_livestock"],
    "feeding_hay": ["feeding_hay_early", "purchased_hay", "supplemental_feed"],
    "hauling_water": ["hauled_water", "hauling_water", "transport_water"],
    "low_ponds_creeks": ["less_water_in_ponds_creeks_etc", "low_rivers__ponds__springs"],
    "dry_well": ["low_or_dry_well", "dry_well"],
    "reduced_yield": ["reduced_yield"],
    "burn_ban": ["burn_or_fireworks_bans", "burn_bans", "firworks_banned"],
    "more_fires": ["more_fires_than_usual", "property_damage"],
    "dead_trees": ["dead_trees"],
    "livestock_deaths": ["mortality"],
}


def fetch_reports():
    if os.path.exists("data/reports_all.csv"):
        d = pd.read_csv("data/reports_all.csv", low_memory=False)
        d["date"] = pd.to_datetime(d.date)
        return d
    rows, offset = [], 0
    while True:
        params = {"where": "1=1", "outFields": "*", "returnGeometry": "false", "resultOffset": offset,
                  "resultRecordCount": 2000, "orderByFields": "OBJECTID", "f": "json"}
        feats = requests.get(LAYER, params=params, timeout=180).json().get("features", [])
        if not feats:
            break
        rows += [f["attributes"] for f in feats]
        offset += len(feats)
    d = pd.DataFrame(rows)
    d["date"] = pd.to_datetime(d.date_1.fillna(d.CreationDate), unit="ms").dt.normalize()
    d.to_csv("data/reports_all.csv", index=False)
    return d


def fetch_usdm(state):
    path = f"data/usdm/{state}.csv"
    if not os.path.exists(path):
        s, e = pd.Timestamp(START), pd.Timestamp(END)
        params = {"aoi": state, "startdate": f"{s.month}/{s.day}/{s.year}", "enddate": f"{e.month}/{e.day}/{e.year}",
                  "statisticsType": 2}
        r = requests.get(USDM, params=params, headers={"Accept": "application/json"}, timeout=600)
        pd.DataFrame(r.json()).to_csv(path, index=False)
    if os.path.getsize(path) < 5:
        return pd.DataFrame()
    u = pd.read_csv(path, dtype={"fips": str})
    u["week"] = pd.to_datetime(u.mapDate)
    u["dsci"] = u.d0 + 2 * u.d1 + 3 * u.d2 + 4 * u.d3 + 5 * u.d4  # Drought Severity and Coverage Index, 0-500
    pct = u[["none", "d0", "d1", "d2", "d3", "d4"]].values
    u["category"] = np.argmax(pct, axis=1) - 1  # dominant category by area, -1 = none
    u["key"] = u.county.str.lower().str.replace(r"\s+(county|parish|borough|census area|municipality|city and "
                                                r"borough)$", "", regex=True).str.replace(r"[^a-z]", "", regex=True)
    return u


def norm(name):
    return re.sub(r"[^a-z]", "", re.sub(r"\s+(county|parish)$", "", str(name).lower()))


def label_impacts(d):
    tokens = d[IMPACT_FIELDS].fillna("").astype(str).agg(",".join, axis=1).str.lower()
    tokens = tokens.apply(lambda s: {t.strip("_") for t in s.split(",") if t})
    for k, vals in IMPACTS.items():
        d[f"y_{k}"] = tokens.apply(lambda t: int(any(v in t for v in vals)))
    return d


def main():
    os.makedirs("data/usdm", exist_ok=True)
    d = fetch_reports()
    print(f"{len(d)} reports")
    d["text"] = d.description.fillna("").str.strip()
    d = d[(d.text.str.len() >= MIN_CHARS) & d.dry_wet.isin(SEVERITY) & d.state_1.notna() & d.county_label.notna()
          & (d.date >= "2018-01-01") & (d.date <= LAST_REPORT)].copy()
    d["severity"] = d.dry_wet.map(SEVERITY)
    d["state"] = d.state_1.str.upper()
    d["ckey"] = d.county_label.map(norm)
    print(f"{len(d)} eligible reports with text, severity, and county")

    out = []
    for st, g in d.groupby("state"):
        u = fetch_usdm(st)
        if u.empty:
            continue
        u = u.sort_values("week")
        for ckey, gc in g.groupby("ckey"):
            uc = u[u.key == ckey].set_index("week")
            if uc.empty:
                continue
            for _, r in gc.iterrows():
                prior = uc[uc.index <= r.date]
                if len(prior) < 5:
                    continue
                now = prior.iloc[-1]
                ahead = uc[(uc.index > prior.index[-1]) & (uc.index <= prior.index[-1] + pd.Timedelta(weeks=4))]
                if len(ahead) < 4:
                    continue
                rec = r.to_dict()
                rec.update({"fips": now.fips, "usdm_week": prior.index[-1].date(), "dsci_now": now.dsci,
                            "dsci_change_prior4": now.dsci - prior.iloc[-5].dsci, "category_now": int(now.category),
                            "dsci_ahead4": ahead.iloc[-1].dsci, "dsci_max_ahead4": ahead.dsci.max()})
                out.append(rec)
    s = pd.DataFrame(out)
    s["y_worsened"] = ((s.dsci_max_ahead4 - s.dsci_now) >= 50).astype(int)
    s = label_impacts(s)
    print(f"{len(s)} matched to county Drought Monitor history")
    train = s[s.date < "2025-01-01"].sample(min(N_TRAIN, (s.date < "2025-01-01").sum()), random_state=0)
    test = s[s.date >= "2025-01-01"].sample(min(N_TEST, (s.date >= "2025-01-01").sum()), random_state=0)
    sample = pd.concat([train.assign(split="train"), test.assign(split="test")])
    keep = ["OBJECTID", "split", "date", "state", "county_label", "fips", "text", "severity", "dry_wet", "DM",
            "usdm_week", "category_now", "dsci_now", "dsci_change_prior4", "dsci_ahead4", "dsci_max_ahead4",
            "y_worsened"] + [f"y_{k}" for k in IMPACTS]
    sample[keep].to_csv("data/sample.csv", index=False)
    print(sample.groupby("split").agg(n=("OBJECTID", "size"), worsened=("y_worsened", "mean"),
                                      severe=("severity", lambda x: (x == 3).mean())))
    print(sample[[f"y_{k}" for k in IMPACTS]].mean().round(2).to_string())


if __name__ == "__main__":
    main()
