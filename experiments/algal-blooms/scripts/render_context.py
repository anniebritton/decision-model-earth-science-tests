"""Forecast pilot: pick station pairs that have a sample about a week later, render a 24 km context view around each,
and compute neighborhood NDCI statistics as a no-model baseline.

Usage: python scripts/render_context.py
Needs data/pairs.csv, data/stations.csv and data/chip_values.csv (match_scenes.py, fetch_labels.py, render_chips.py).
Writes data/forecast_pairs.csv, data/chips/<chip_id>_{widenatural,widendci}.jpg (600 x 600 px, 40 m pixels, white
cross at the station) and data/context_values.csv.

* Forecast pairs: a station pair whose site was sampled again 5 to 10 days after the overpass (7 days for most).
  The label is that later sample.
* Water mask: a pixel is water when the scene classification calls it water in at least half of the site's scenes,
  so a bloom that one scene classes as vegetation still counts as water.
* Neighborhood statistics: over clear water pixels (scene classification not cloud, shadow, cirrus, or no data) within
  1, 3 and 12 km of the station, the 90th percentile of NDCI and the fraction of pixels with NDCI above 0.1.
* The water mask uses every forecast scene of the site, including later years; it depends only on the scene
  classification, not on any label.
* Views use the same fixed scales as the 6 km chips (render_chips.py).
"""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

import render_chips
from render_chips import NDCI_MAX, NDCI_MIN, colormaps, save, stretch

os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4",
                  GDAL_HTTP_RETRY_DELAY="2")
HALF = 12000  # meters
N = 600       # pixels, so 40 m per pixel
BAD = [0, 1, 3, 8, 9, 10]
assert N == render_chips.N, "save() draws the cross at the center of an N x N image from render_chips"
RADII = [1, 3, 12]  # km
client = Client.open("https://earth-search.aws.element84.com/v1")


def forecast_pairs():
    p = pd.read_csv("data/pairs.csv", parse_dates=["date", "scene_date"])
    p = p[p.label_set == "station"]
    st = pd.read_csv("data/stations.csv", parse_dates=["date"])
    nx = p.merge(st[["site", "date", "pc", "chla", "microcystin"]].rename(columns={"date": "date_next"}), on="site",
                 suffixes=("", "_next"))
    nx["lead_days"] = (nx.date_next - nx.scene_date).dt.days
    nx = nx[nx.lead_days.between(5, 10) & nx.pc_next.notna()]
    nx = nx.sort_values(["lead_days"]).drop_duplicates("chip_id").sort_values(["date", "site"])
    nx.to_csv("data/forecast_pairs.csv", index=False)
    print(f"forecast pairs: {len(nx)} from {nx.scene_date.nunique()} scene dates; later phycocyanin above 10 ug/L: "
          f"{(nx.pc_next > 10).sum()}, of which {((nx.pc <= 10) & (nx.pc_next > 10)).sum()} new")
    return nx


def read(item, asset, x, y, resampling):
    with rasterio.open(item.assets[asset].href) as s:
        w = from_bounds(x - HALF, y - HALF, x + HALF, y + HALF, s.transform)
        return s.read(1, window=w, out_shape=(N, N), resampling=resampling, boundless=True, fill_value=0), s.crs


def one(row, item):
    with rasterio.open(item.assets["red"].href) as s:
        crs = s.crs
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(row.lon, row.lat)
    b = {k: read(item, a, x, y, Resampling.average)[0].astype("float32") / 10000
         for k, a in {"blue": "blue", "green": "green", "red": "red", "re1": "rededge1"}.items()}
    scl = read(item, "scl", x, y, Resampling.nearest)[0]
    nodata = (b["red"] == 0) | (b["re1"] == 0)
    ndci = (b["re1"] - b["red"]) / np.maximum(b["re1"] + b["red"], 1e-6)
    out = f"data/chips/{row.chip_id}"
    if not os.path.exists(f"{out}_widendci.jpg"):
        save(np.dstack([stretch(b[k]) for k in ("red", "green", "blue")]), nodata, f"{out}_widenatural.jpg")
        cm = colormaps["viridis"](np.clip((ndci - NDCI_MIN) / (NDCI_MAX - NDCI_MIN), 0, 1))[..., :3]
        save(cm, nodata, f"{out}_widendci.jpg")
    return row.chip_id, row.site, str(crs), scl, ndci


def main():
    nx = forecast_pairs()
    ids = list(nx.item.unique())
    items = {}
    for i in range(0, len(ids), 100):
        items.update({it.id: it for it in client.search(ids=ids[i:i + 100], collections=["sentinel-2-l2a"]).items()})
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda r: one(r, items[r.item]), list(nx.itertuples())))
    # The water mask is built per site and projection, from every forecast scene of that site.
    groups = {}
    for cid, site, crs, scl, _ in res:
        groups.setdefault((site, crs), []).append(scl)
    water = {k: (np.stack(v) == 6).mean(0) >= 0.5 for k, v in groups.items()}
    yy, xx = np.mgrid[:N, :N]
    dist = np.hypot(yy - N / 2 + 0.5, xx - N / 2 + 0.5) * (2 * HALF / N) / 1000  # km
    rows = []
    for cid, site, crs, scl, ndci in res:
        ok = water[(site, crs)] & ~np.isin(scl, BAD)
        r = {"chip_id": cid, "n_site_scenes": len(groups[(site, crs)])}
        for km in RADII:
            m = ok & (dist <= km)
            v = ndci[m]
            r[f"water_frac_{km}km"] = float(m.sum() / (dist <= km).sum())
            r[f"ndci_p90_{km}km"] = float(np.percentile(v, 90)) if v.size >= 20 else np.nan
            r[f"ndci_gt01_{km}km"] = float((v > 0.1).mean()) if v.size >= 20 else np.nan
        rows.append(r)
    v = pd.DataFrame(rows)
    v.to_csv("data/context_values.csv", index=False)
    print(f"{len(v)} context views rendered; missing statistics: "
          f"{v[[c for c in v if c.startswith('ndci_')]].isna().sum().to_dict()}")


if __name__ == "__main__":
    main()
