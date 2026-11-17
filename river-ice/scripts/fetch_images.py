"""Download two daytime camera images per day for each pilot site, December 2024 to March 2025.

Images come from the public NIMS image bucket (documented in the NIMS API), at 720 px. For each local day the script
keeps the frames closest to two target local times, skipping days with no frame within 90 minutes of the target.

Usage: python scripts/fetch_images.py
Writes data/images/<camId>/<file>.jpg and data/images.csv (one row per image, with that day's discharge label).
"""
import concurrent.futures as cf
import os
import re
import time
import xml.etree.ElementTree as ET

import pandas as pd
import requests

BUCKET = "https://usgs-nims-images.s3.amazonaws.com"
NS = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
MONTHS = ["2024-12", "2025-01", "2025-02", "2025-03"]
UTC_OFFSET = {"AK": -9, "MN": -6, "WI": -6, "IA": -6, "ND": -6, "SD": -6, "IL": -6, "MT": -7, "WY": -7, "ID": -7}
TARGETS = {"AK": (12, 14)}  # short winter days in Alaska
DEFAULT_TARGETS = (11, 14)
STAMP = re.compile(r"___(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})Z")


def list_keys(cam, month):
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": f"720/{cam}/{cam}___{month}", "max-keys": "1000"}
        if token:
            params["continuation-token"] = token
        root = ET.fromstring(requests.get(BUCKET, params=params, timeout=60).content)
        keys += [k.text for k in root.findall("s:Contents/s:Key", NS)]
        t = root.find("s:NextContinuationToken", NS)
        if t is None:
            return keys
        token = t.text


def pick(cam, state):
    rows = []
    for m in MONTHS:
        for k in list_keys(cam, m):
            s = STAMP.search(k)
            if s:
                utc = pd.Timestamp(f"{s[1]}T{s[2]}:{s[3]}:{s[4]}")
                rows.append({"key": k, "utc": utc, "local": utc + pd.Timedelta(hours=UTC_OFFSET.get(state, -5))})
    if not rows:
        return pd.DataFrame()
    f = pd.DataFrame(rows)
    f["date"] = f.local.dt.strftime("%Y-%m-%d")
    f["hour"] = f.local.dt.hour + f.local.dt.minute / 60
    out = []
    for target in TARGETS.get(state, DEFAULT_TARGETS):
        g = f.assign(dist=(f.hour - target).abs())
        g = g[g.dist <= 1.5].sort_values("dist").groupby("date").head(1)
        out.append(g.assign(slot=target))
    return pd.concat(out)


def download(key):
    path = f"data/images/{key.split('/')[1]}/{key.split('/')[-1]}"
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for attempt in range(5):
            try:
                r = requests.get(f"{BUCKET}/{key}", timeout=60)
                break
            except requests.RequestException:
                time.sleep(2 ** attempt)
        else:
            return None
        if r.status_code != 200:
            return None
        open(path, "wb").write(r.content)
    return path


def main():
    sites = pd.read_csv("data/sites.csv", dtype={"nwisId": str})
    frames = []
    for _, s in sites.iterrows():
        p = pick(s.camId, s.state)
        if p.empty:
            print(f"{s.camId}: no images")
            continue
        d = pd.read_csv(f"data/daily/{s.nwisId}.csv")[["time", "value", "estimated", "qualifiers"]]
        p = p.merge(d.rename(columns={"time": "date", "value": "q_cfs"}), on="date", how="inner")
        frames.append(p.assign(camId=s.camId, nwisId=s.nwisId, state=s.state))
        print(f"{s.camId}: {len(p)} images over {p.date.nunique()} days, {p.drop_duplicates('date').estimated.sum()} "
              f"estimated days", flush=True)
    imgs = pd.concat(frames, ignore_index=True)
    with cf.ThreadPoolExecutor(8) as ex:
        imgs["path"] = list(ex.map(download, imgs.key))
    imgs = imgs.dropna(subset=["path"])
    imgs["image_id"] = imgs.path.str.split("/").str[-1].str[:-4]
    imgs.drop(columns=["dist"]).to_csv("data/images.csv", index=False)
    print(f"{len(imgs)} images, {imgs.estimated.mean():.2f} on estimated days")


if __name__ == "__main__":
    main()
