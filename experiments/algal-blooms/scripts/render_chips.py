"""Render three views of a 6 km Sentinel-2 chip around each sampling point, and compute the NDCI baseline there.

Usage: python scripts/render_chips.py
Writes data/chips/<chip_id>_{natural,rededge,ndci}.jpg (600 x 600 px, 10 m pixels, white cross at the point) and
data/chip_values.csv (NDCI and band reflectances averaged over the 13 x 13 pixels, 130 m, around the point).

Every scene uses the same fixed scales, so a color means the same reflectance or index value in every chip:
* natural color: bands 4, 3, 2 as red, green, blue, reflectance 0 to 0.15, gamma 0.6
* red-edge false color: band 5 (705 nm, 20 m, resampled to 10 m), band 4 and band 3, same stretch
* NDCI = (B5 - B4) / (B5 + B4), viridis colormap from -0.2 to +0.4
Pixels with no data are drawn gray.
"""
import os
from concurrent.futures import ThreadPoolExecutor

import matplotlib
import numpy as np
import pandas as pd
import rasterio
from PIL import Image, ImageDraw
from pyproj import Transformer
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

matplotlib.use("Agg")
from matplotlib import colormaps  # noqa: E402

os.environ.update(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4",
                  GDAL_HTTP_RETRY_DELAY="2")
HALF = 3000  # metres
N = 600      # pixels, so 10 m per pixel
REFL_MAX, GAMMA = 0.15, 0.6
NDCI_MIN, NDCI_MAX = -0.2, 0.4
BANDS = {"blue": "blue", "green": "green", "red": "red", "re1": "rededge1"}
client = Client.open("https://earth-search.aws.element84.com/v1")


def read(href, x, y):
    with rasterio.open(href) as s:
        w = from_bounds(x - HALF, y - HALF, x + HALF, y + HALF, s.transform)
        a = s.read(1, window=w, out_shape=(N, N), resampling=Resampling.bilinear, boundless=True, fill_value=0)
    return a.astype("float32") / 10000  # Earth Search has already removed the processing-baseline 4 offset


def stretch(a):
    return np.clip(a / REFL_MAX, 0, 1) ** GAMMA


def save(rgb, nodata, path):
    rgb = rgb.copy()
    rgb[nodata] = 0.5
    im = Image.fromarray((rgb * 255).round().astype("uint8"))
    d = ImageDraw.Draw(im)
    c, r = N // 2, 14
    for w, col in ((5, (0, 0, 0)), (2, (255, 255, 255))):
        d.line([(c - r, c), (c + r, c)], fill=col, width=w)
        d.line([(c, c - r), (c, c + r)], fill=col, width=w)
    im.save(path, quality=92)


def one(row, item):
    out = f"data/chips/{row.chip_id}"
    with rasterio.open(item.assets["red"].href) as s:
        crs = s.crs
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(row.lon, row.lat)
    b = {k: read(item.assets[a].href, x, y) for k, a in BANDS.items()}
    nodata = (b["red"] == 0) | (b["re1"] == 0)
    ndci = (b["re1"] - b["red"]) / np.maximum(b["re1"] + b["red"], 1e-6)
    if not os.path.exists(f"{out}_ndci.jpg"):
        save(np.dstack([stretch(b[k]) for k in ("red", "green", "blue")]), nodata, f"{out}_natural.jpg")
        save(np.dstack([stretch(b[k]) for k in ("re1", "red", "green")]), nodata, f"{out}_rededge.jpg")
        cm = colormaps["viridis"](np.clip((ndci - NDCI_MIN) / (NDCI_MAX - NDCI_MIN), 0, 1))[..., :3]
        save(cm, nodata, f"{out}_ndci.jpg")
    c = slice(N // 2 - 6, N // 2 + 7)
    vals = {k: float(v[c, c].mean()) for k, v in b.items()}
    return dict(chip_id=row.chip_id, item=item.id, ndci=(vals["re1"] - vals["red"]) / (vals["re1"] + vals["red"]),
                **{f"refl_{k}": v for k, v in vals.items()}, nodata_frac=float(nodata.mean()))


def main():
    os.makedirs("data/chips", exist_ok=True)
    p = pd.read_csv("data/pairs.csv")
    chips = p.drop_duplicates("chip_id")
    items = {}
    ids = list(chips.item.unique())
    for i in range(0, len(ids), 100):
        items.update({it.id: it for it in client.search(ids=ids[i:i + 100], collections=["sentinel-2-l2a"]).items()})
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(lambda r: one(r, items[r.item]), list(chips.itertuples())))
    v = pd.DataFrame(rows)
    v.to_csv("data/chip_values.csv", index=False)
    print(f"{len(v)} chips rendered; NDCI at point: median {v.ndci.median():+.3f}, range {v.ndci.min():+.3f} to "
          f"{v.ndci.max():+.3f}; chips with any no-data pixels: {(v.nodata_frac > 0).sum()}")


if __name__ == "__main__":
    main()
