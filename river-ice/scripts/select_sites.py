"""Choose camera gages for the winter 2024-25 river-ice pilot.

A site qualifies when its HIVIS camera was installed before the winter, and its approved daily discharge record for
December-March has at least 10 days marked estimated (the usual sign of ice-affected flow) and at least 10 days not.

Usage: python scripts/select_sites.py
Writes data/cameras.json (full camera catalog), data/candidates.csv (every northern site checked), and
data/sites.csv (the chosen sites, at most 3 per state).
"""
import json
import os

import pandas as pd
import requests

NIMS = "https://api.waterdata.usgs.gov/nims/v0"
DV = "https://waterservices.usgs.gov/nwis/dv/"
STATES = ["AK", "WI", "MN", "MI", "NY", "VT", "NH", "ME", "ND", "SD", "IA", "MT", "WY", "ID", "IL", "PA", "MA"]
START, END = "2024-12-01", "2025-03-31"
PER_STATE, N_SITES = 3, 14


def daily(sites):
    """Daily mean discharge with qualifiers for the winter, from the legacy NWIS service (no API key needed)."""
    out = {}
    for i in range(0, len(sites), 50):
        params = {"format": "json", "sites": ",".join(sites[i:i + 50]), "parameterCd": "00060", "statCd": "00003",
                  "startDT": START, "endDT": END, "siteStatus": "all"}
        for ts in requests.get(DV, params=params, timeout=180).json()["value"]["timeSeries"]:
            site = ts["sourceInfo"]["siteCode"][0]["value"]
            rows = [{"time": v["dateTime"][:10], "value": float(v["value"]), "qualifiers": ",".join(v["qualifiers"])}
                    for v in ts["values"][0]["value"]]
            if rows and site not in out:  # first time series per site (the primary gage)
                d = pd.DataFrame(rows)
                d["estimated"] = d.qualifiers.str.split(",").apply(lambda q: "e" in q)
                d["ice_code"] = d.qualifiers.str.contains("Ice")
                d["approved"] = d.qualifiers.str.split(",").apply(lambda q: "A" in q)
                out[site] = d
    return out


def main():
    os.makedirs("data/daily", exist_ok=True)
    if not os.path.exists("data/cameras.json"):
        json.dump(requests.get(f"{NIMS}/cameras", timeout=120).json(), open("data/cameras.json", "w"))
    c = pd.DataFrame(json.load(open("data/cameras.json")))
    c = c[c.stateAbrv.isin(STATES) & c.nwisId.notna() & (c.hideCam != True)  # noqa: E712
          & (c.createdDate < "2024-11-01") & (c.newestImageDT > END)]
    c = c[c.nwisId.str.fullmatch(r"\d{8,15}") & (c.nwisId.str.strip("0") != "")].drop_duplicates("nwisId")
    print(f"{len(c)} northern cameras installed before winter")

    dv = daily(sorted(c.nwisId))
    rows = []
    for _, row in c.iterrows():
        d = dv.get(row.nwisId)
        if d is None:
            continue
        d.to_csv(f"data/daily/{row.nwisId}.csv", index=False)
        rows.append({"camId": row.camId, "nwisId": row.nwisId, "state": row.stateAbrv, "days": len(d),
                     "est_days": int(d.estimated.sum()), "ice_code_days": int(d.ice_code.sum()),
                     "approved": bool(d.approved.all())})
    cand = pd.DataFrame(rows).sort_values(["state", "camId"])
    cand.to_csv("data/candidates.csv", index=False)
    ok = cand[(cand.days >= 110) & (cand.est_days >= 10) & (cand.days - cand.est_days >= 10) & cand.approved]
    print(f"{len(cand)} with winter discharge; {len(ok)} with both estimated and normal days")
    # Balance the share of estimated days, then cap per state so no region dominates.
    ok = ok.assign(balance=(ok.est_days / ok.days - 0.5).abs()).sort_values("balance")
    chosen = ok.groupby("state").head(PER_STATE).head(N_SITES).sort_values(["state", "camId"])
    chosen.drop(columns="balance").to_csv("data/sites.csv", index=False)
    print(chosen.drop(columns="balance").to_string(index=False))


if __name__ == "__main__":
    main()
