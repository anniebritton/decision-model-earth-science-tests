"""Pair each label with a cloud-free Sentinel-2 L2A scene from the Earth Search STAC catalog (AWS open data).

Usage: python scripts/match_scenes.py
Writes data/scenes_checked.csv (every scene examined) and data/pairs.csv (one row per usable label-scene pair).

* Station pairs: a scene within +/-1 day of a station-day from 2017 on (the L2A archive starts in 2017 here).
* Buoy pairs: buoy phycocyanin, median of QC-passed readings within +/-60 minutes of the overpass.
* Clear: in the scene classification (SCL) band, none of the 7 x 7 pixels (140 m) around the point is no data,
  saturated, cloud shadow, cloud, or thin cirrus. Dense surface scum can be classed as vegetation, so vegetation
  counts as clear. Haze that SCL misses is left in on purpose: telling haze from a bloom is part of the test.
* When several clear scenes qualify, the one closest in time, then with the least tile cloud, is kept.
* Buoy pairs on the same site and overpass as a station pair are dropped, so the buoy check uses other images.
* Buoy positions are the median coordinates of the boat station of the same name, not the surveyed mooring.
"""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from pystac_client import Client
from rasterio.windows import Window

os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4",
                  GDAL_HTTP_RETRY_DELAY="2")
STAC = "https://earth-search.aws.element84.com/v1"
COLLECTION = "sentinel-2-l2a"
BAD = [0, 1, 3, 8, 9, 10]
BUOY_SITES = ["WE2", "WE4", "WE8", "WE13"]
client = Client.open(STAC)


def scl_clear(item, lon, lat):
    with rasterio.open(item.assets["scl"].href) as s:
        x, y = Transformer.from_crs(4326, s.crs, always_xy=True).transform(lon, lat)
        r, c = s.index(x, y)
        a = s.read(1, window=Window(c - 3, r - 3, 7, 7), boundless=True, fill_value=0)
    return bool(a.size == 49 and not np.isin(a, BAD).any())


def scene_row(item, lon, lat):
    return dict(item=item.id, scene_time=item.properties["datetime"], tile_cloud=item.properties.get("eo:cloud_cover"),
                clear=scl_clear(item, lon, lat))


def station_scenes(r):
    d0 = (r.date - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    d1 = (r.date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    out = []
    for it in client.search(collections=[COLLECTION], intersects={"type": "Point", "coordinates": [r.lon, r.lat]},
                            datetime=f"{d0}/{d1}").items():
        out.append(dict(label_set="station", site=r.site, date=r.date, lat=r.lat, lon=r.lon, **scene_row(it, r.lon, r.lat)))
    return out


def buoy_scenes(args):
    site, lat, lon, buoy = args
    out = []
    t0, t1 = buoy.t.min().strftime("%Y-%m-%d"), buoy.t.max().strftime("%Y-%m-%d")
    for it in client.search(collections=[COLLECTION], intersects={"type": "Point", "coordinates": [lon, lat]},
                            datetime=f"{t0}/{t1}").items():
        t = pd.Timestamp(it.properties["datetime"])
        w = buoy[(buoy.t - t).abs() <= pd.Timedelta(minutes=60)]
        if w.empty:
            continue
        out.append(dict(label_set="buoy", site=site, date=t.tz_convert(None).normalize(), lat=lat, lon=lon,
                        buoy_pc=w.phycocyanin.median(), buoy_chl=w.chlorophylla.median(),
                        buoy_turb=w.turbidity.median(), n_readings=len(w), **scene_row(it, lon, lat)))
    return out


def main():
    st = pd.read_csv("data/stations.csv", parse_dates=["date"])
    buoy = pd.read_csv("data/buoy.csv", parse_dates=["t"])
    recent = st[st.date.dt.year >= 2017]
    with ThreadPoolExecutor(12) as ex:
        rows = [x for xs in ex.map(station_scenes, list(recent.itertuples())) for x in xs]
    loc = st[st.site.isin(BUOY_SITES)].groupby("site")[["lat", "lon"]].median()
    jobs = [(s, loc.loc[s, "lat"], loc.loc[s, "lon"], buoy[buoy.site == s]) for s in BUOY_SITES]
    with ThreadPoolExecutor(4) as ex:
        rows += [x for xs in ex.map(buoy_scenes, jobs) for x in xs]
    sc = pd.DataFrame(rows)
    sc["scene_time"] = pd.to_datetime(sc.scene_time, utc=True, format="mixed")
    sc["scene_date"] = sc.scene_time.dt.tz_convert(None).dt.normalize()
    sc["lag_days"] = (sc.scene_date - sc.date).dt.days
    sc.to_csv("data/scenes_checked.csv", index=False)

    p = sc[sc.clear].assign(abs_lag=lambda d: d.lag_days.abs())
    p = p.sort_values(["abs_lag", "tile_cloud"]).drop_duplicates(["label_set", "site", "date"])
    p = p.merge(st[["date", "site", "pc", "chla", "microcystin", "turb"]], on=["date", "site"], how="left")
    p.loc[p.label_set == "buoy", ["pc", "chla", "microcystin", "turb"]] = np.nan
    p["chip_id"] = p.site + "_" + p.scene_date.dt.strftime("%Y%m%d")
    # A buoy pair on the same site and overpass as a station pair would reuse that station's image, so it is not an
    # independent check; drop it. This also keeps one chip per chip_id, rendered from its own pair's item and point.
    dup = (p.label_set == "buoy") & p.chip_id.isin(p.loc[p.label_set == "station", "chip_id"])
    print(f"dropping {dup.sum()} buoy pairs that share a site and overpass with a station pair")
    p = p[~dup]
    p["year"] = p.scene_date.dt.year
    p = p.drop(columns=["clear", "abs_lag"]).sort_values(["label_set", "date", "site"])
    p.to_csv("data/pairs.csv", index=False)
    for ls, g in p.groupby("label_set"):
        n_days = recent.shape[0] if ls == "station" else sc[sc.label_set == "buoy"].drop_duplicates(["site", "date"]).shape[0]
        print(f"{ls}: {len(g)} clear pairs of {n_days} candidates, {g.scene_date.nunique()} scene dates, "
              f"years {g.year.value_counts().sort_index().to_dict()}")
    print(f"distinct chips: {p.chip_id.nunique()}")


if __name__ == "__main__":
    main()
