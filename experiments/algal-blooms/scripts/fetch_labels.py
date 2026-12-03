"""Download western Lake Erie bloom labels from the NCEI archive and tidy them into two tables.

Usage: python scripts/fetch_labels.py
Writes data/raw/*.csv (downloads), data/stations.csv (one row per station-day, surface sample) and data/buoy.csv
(15-minute buoy phycocyanin readings that pass every QC flag).

* Station labels: NOAA GLERL and CIGLR weekly boat sampling, 2012-2022, NCEI accessions 0187718, 0209116, 0254720
  and 0292222. Extracted phycocyanin and chlorophyll a are laboratory measurements on surface water.
* Buoy labels: YSI EXO2 phycocyanin fluorescence (relative units) at buoys WE02, WE04, WE08 and WE13, 2017-2018, NCEI
  accessions 0190201, 0190729, 0194301 and 0194302. Later buoy years are not in the NCEI archive.
"""
import os

import numpy as np
import pandas as pd
import requests

BASE = "https://www.ncei.noaa.gov/data/oceans/archive"
STATION_FILES = [
    "arc0135/0187718/2.2/data/0-data/lake_erie_habs_field_sampling_results_2012_2018_v2.csv",
    "arc0152/0209116/1.1/data/0-data/lake_erie_habs_field_sampling_results_2019.csv",
    "arc0204/0254720/1.1/data/0-data/noaa-glerl-erie-habs-field-sampling-results-2020-2021.csv",
    "arc0225/0292222/1.1/data/0-data/noaa-glerl-erie-habs-field-sampling-results-2022.csv",
]
BUOYS = {"WE2": "arc0140/0190201", "WE4": "arc0140/0190729", "WE8": "arc0142/0194301", "WE13": "arc0142/0194302"}
BUOY_YEARS = [2017, 2018]  # the years that overlap the Sentinel-2 L2A archive

RENAME = {
    "Date": "date", "Site": "site", "Sample Depth (category)": "depth_cat", "Latitude (decimal deg)": "lat",
    "Longitude (decimal deg)": "lon", "Particulate Microcystin (µg/L)": "microcystin",
    "Extracted Phycocyanin (µg/L)": "pc", "Extracted Chlorophyll a (µg/L)": "chla", "Turbidity (NTU)": "turb",
    "station_name": "site", "sample_depth_category": "depth_cat", "particulate_microcystin": "microcystin",
    "extracted_phycocyanin": "pc", "extracted_chla": "chla", "turbidity": "turb",
}


def get(path, dest):
    if os.path.exists(dest):
        return dest
    r = requests.get(f"{BASE}/{path}", timeout=300)
    r.raise_for_status()
    open(dest, "wb").write(r.content)
    return dest


def number(s):
    # Values below detection are written "<0.1" (kept as the detection limit) or "bdl"/"nd" (kept as 0), and one
    # value carries an uncertainty ("2778.75 ± 294", kept as the central value).
    s = s.astype(str).str.strip().str.lower()
    s = s.mask(s.isin(["bdl", "nd"]), "0")
    s = s.str.replace("<", "", regex=False).str.replace(">", "", regex=False).str.split("±").str[0]
    return pd.to_numeric(s, errors="coerce")


def stations():
    frames = []
    for p in STATION_FILES:
        d = pd.read_csv(get(p, f"data/raw/{os.path.basename(p)}"), encoding="latin1", low_memory=False)
        d = d.rename(columns=RENAME)
        frames.append(d[["date", "site", "depth_cat", "lat", "lon", "pc", "chla", "microcystin", "turb"]])
    d = pd.concat(frames, ignore_index=True)
    d["date"] = pd.to_datetime(d["date"], format="mixed", errors="coerce")
    for c in ["lat", "lon", "pc", "chla", "microcystin", "turb"]:
        d[c] = number(d[c])
    d = d[d.depth_cat.astype(str).str.strip().str.lower().isin(["surface", "s"])]
    d["site"] = d.site.astype(str).str.replace(" ", "")
    s = (d.groupby(["date", "site"], as_index=False)
         .agg(lat=("lat", "mean"), lon=("lon", "mean"), pc=("pc", "mean"), chla=("chla", "mean"),
              microcystin=("microcystin", "mean"), turb=("turb", "mean")))
    s = s.dropna(subset=["date", "lat", "lon"])
    s.to_csv("data/stations.csv", index=False)
    print(f"stations: {len(s)} surface station-days, {s.date.dt.year.min()}-{s.date.dt.year.max()}, "
          f"{s.site.nunique()} sites")


def buoys():
    frames = []
    for site, arc in BUOYS.items():
        for y in BUOY_YEARS:
            name = f"{'WE%02d' % int(site[2:])}_{y}_annual_summary.csv"
            f = get(f"{arc}/1.1/data/0-data/{name}", f"data/raw/{name}")
            b = pd.read_csv(f, skiprows=[1, 2], low_memory=False,
                            usecols=["timestamp", "phycocyanin", "phycocyanin_flags", "chlorophylla", "turbidity"])
            b["site"] = site
            frames.append(b)
    b = pd.concat(frames, ignore_index=True)
    n = len(b)
    b = b[b.phycocyanin_flags.astype(str).str.strip() == "1 1 1 1"].copy()  # every QC test passed
    b["t"] = pd.to_datetime(b.timestamp, format="mixed", utc=True)
    for c in ["phycocyanin", "chlorophylla", "turbidity"]:
        b[c] = pd.to_numeric(b[c], errors="coerce")
    b = b.dropna(subset=["phycocyanin"])[["site", "t", "phycocyanin", "chlorophylla", "turbidity"]]
    b.to_csv("data/buoy.csv", index=False)
    print(f"buoys: {len(b)} of {n} readings pass QC, {b.site.nunique()} buoys, {np.unique(b.t.dt.year).tolist()}")


if __name__ == "__main__":
    os.makedirs("data/raw", exist_ok=True)
    stations()
    buoys()
