"""Cut section-half line-scan images into fixed-length tiles and attach reference labels.

Usage: python -I scripts/build_tiles.py [HOLE]   (default U1424A, Expedition 346)

Outputs, under data/interim/:
  tiles_<HOLE>.csv            one row per tile, with labels from VOLCORE and the visual core description
  tiles/<HOLE>/A/<tile>.jpg   variant A: image plus centimeter ruler
  tiles/<HOLE>/B/<tile>.jpg   variant B: variant A plus magnetic susceptibility, GRA density, and L* strips
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

# Rendering protocol, fixed before scoring. Changing any of these is a new protocol version.
PROTOCOL = {
    "version": "r1",
    "tile_cm": 20,          # tile length along core
    "min_tile_cm": 5,       # drop trailing tiles shorter than this
    "px_per_mm": 10,        # render scale (source is ~20 px/mm SHIL line-scan)
    "ruler_px": 110,        # left margin with cm ruler
    "strip_px": 170,        # width of each measurement strip (variant B)
    "jpeg_quality": 90,
}

EXP = "346"
HOLE = sys.argv[1] if __name__ == "__main__" and len(sys.argv) > 1 else "U1424A"
RAW = "data/raw/exp346"
OUT = "data/interim"
LABELS_ONLY = os.environ.get("LABELS_ONLY") == "1"


def font(size):
    for p in ["/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def overlaps(df, top, bot, t="top", b="bot"):
    return df[(df[t] < bot) & (df[b] > top)]


def load_vcd():
    src = f"{RAW}/Visual_core_description/data_by_hole/{EXP}_description_{HOLE}.XLSX"
    fixed = f"{OUT}/vcd_{HOLE}.xlsx"
    if not os.path.exists(fixed):
        os.system(f"'{sys.executable}' -I scripts/fix_xlsx.py '{src}' '{fixed}'")
    gen = pd.read_excel(fixed, "General")
    dist = pd.read_excel(fixed, "Drilling disturbance")
    for d in (gen, dist):
        parts = d["Sample"].str.extract(r"-(\d+)([A-Z])-(\w+)-A$")
        d["core"], d["sect"] = parts[0].astype(float), parts[2]
        d["top"], d["bot"] = d["Top [cm]"], d["Bottom [cm]"]
    gen["lith"] = gen["MAJ Lith. Principal name"].fillna("").str.replace(r"\[.*\]", "", regex=True).str.strip()
    gen["biot_rank"] = gen["Bioturbation intensity"].fillna("").str.extract(r"^(\w+)")[0].map(
        {"slight": 1, "moderate": 2, "heavy": 3, "complete": 4})
    return gen, dist


def load_volcore():
    lay = pd.read_excel("data/raw/volcore/volcore.xlsx", "Layers")
    v = lay[(lay.Exp.astype(str) == EXP) & (lay.Hole == HOLE)].copy()
    v["core"] = v.Core.astype(str).str.extract(r"(\d+)")[0].astype(float)
    v["sect"] = v.Section.astype(str)
    v["top"], v["bot"] = v.Top_offset_m * 100, v.Bottom_offset_m * 100
    v["thk_cm"] = v.Thickness_m * 100
    return v


def load_tracks():
    base = f"{RAW}/{{}}/data_by_hole/{EXP}-{HOLE}-{{}}.csv"
    ms = pd.read_csv(base.format("Magnetic_susceptibility_point_or_contact_system", "MSPOINT"))
    gra = pd.read_csv(base.format("Bulk_Density_GRA", "GRA"))
    rsc = pd.read_csv(base.format("Color_reflectance", "RSC"))
    out = {}
    for name, d, col in [("MS", ms, "Magnetic susceptibility (SI x 10^-5)"),
                         ("GRA", gra, "Bulk density (GRA)(g/cm^3)"),
                         ("L*", rsc, "Reflectance L*")]:
        d = d.copy()
        d["v"] = pd.to_numeric(d[col], errors="coerce")
        d["sect"] = d.Sect.astype(str)
        d = d.dropna(subset=["v"])
        lo, hi = d.v.quantile([0.01, 0.99])
        out[name] = (d[["Core", "sect", "Offset (cm)", "v"]], lo, hi)
    return out


def draw_ruler(img, top_cm, bot_cm, px_cm):
    w = PROTOCOL["ruler_px"]
    canvas = Image.new("RGB", (img.width + w, img.height), "white")
    canvas.paste(img, (w, 0))
    dr = ImageDraw.Draw(canvas)
    f = font(22)
    for cm in range(int(np.ceil(top_cm)), int(bot_cm) + 1):
        y = round((cm - top_cm) * px_cm)
        major = cm % 5 == 0
        dr.line([(w - (40 if major else 18), y), (w - 1, y)], fill="black", width=2)
        if major:
            dr.text((6, max(0, min(y - 11, img.height - 24))), f"{cm}", fill="black", font=f)
    return canvas


def draw_strips(canvas, tracks, core, sect, top_cm, bot_cm, px_cm):
    sw = PROTOCOL["strip_px"]
    out = Image.new("RGB", (canvas.width + sw * len(tracks), canvas.height), "white")
    out.paste(canvas, (0, 0))
    dr = ImageDraw.Draw(out)
    f = font(20)
    for i, (name, (d, lo, hi)) in enumerate(tracks.items()):
        x0 = canvas.width + i * sw + 8
        x1 = x0 + sw - 16
        dr.rectangle([x0, 0, x1, out.height - 1], outline="#999999")
        dr.text((x0 + 4, 4), name, fill="black", font=f)
        s = d[(d.Core == core) & (d.sect == sect)]
        s = s[(s["Offset (cm)"] >= top_cm - 3) & (s["Offset (cm)"] <= bot_cm + 3)].sort_values("Offset (cm)")
        pts = [(x0 + (x1 - x0) * float(np.clip((v - lo) / (hi - lo + 1e-9), 0, 1)),
                (o - top_cm) * px_cm) for o, v in zip(s["Offset (cm)"], s.v)]
        if len(pts) > 1:
            dr.line(pts, fill="#c0392b", width=3)
        for x, y in pts:
            dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill="#c0392b")
    return out


def main():
    gen, dist = load_vcd()
    vol = load_volcore()
    tracks = load_tracks()
    ss = pd.read_csv(f"{RAW}/Section_summary/data_by_hole/{EXP}-{HOLE}-SECTSUM.csv")
    ss["sect"] = ss.Sect.astype(str)
    imgs = {}
    for p in glob.glob(f"{RAW}/Section-half_images/{HOLE}_trim/*_trim.jpg"):
        m = re.search(r"-(\d+)([a-z])-(\w+)-a_", os.path.basename(p))
        imgs[(float(m.group(1)), m.group(3).upper())] = p

    for v in "AB":
        os.makedirs(f"{OUT}/tiles/{HOLE}/{v}", exist_ok=True)
    rows = []
    Image.MAX_IMAGE_PIXELS = None
    for _, s in ss.iterrows():
        key = (float(s.Core), s.sect)
        if s.sect == "CC" or key not in imgs:
            continue
        L = s["Curated length (m)"] * 100
        src = Image.open(imgs[key])
        src_px_cm = src.height / L  # header read only; pixels load lazily
        px_cm = PROTOCOL["px_per_mm"] * 10
        for top in np.arange(0, L, PROTOCOL["tile_cm"]):
            bot = min(top + PROTOCOL["tile_cm"], L)
            if bot - top < PROTOCOL["min_tile_cm"]:
                continue
            tid = f"{EXP}-{HOLE}-{int(s.Core)}{s.Type}-{s.sect}-{int(top):03d}"
            if LABELS_ONLY:
                crop = None
            else:
                crop = src.crop((0, round(top * src_px_cm), src.width, round(bot * src_px_cm)))
                scale = px_cm / src_px_cm
                crop = crop.resize((round(crop.width * scale), round(crop.height * scale)), Image.LANCZOS)
            if not LABELS_ONLY:
                a = draw_ruler(crop, top, bot, px_cm)
                a.save(f"{OUT}/tiles/{HOLE}/A/{tid}.jpg", quality=PROTOCOL["jpeg_quality"])
                b = draw_strips(a, tracks, s.Core, s.sect, top, bot, px_cm)
                b.save(f"{OUT}/tiles/{HOLE}/B/{tid}.jpg", quality=PROTOCOL["jpeg_quality"])

            g = overlaps(gen[(gen.core == s.Core) & (gen.sect == s.sect)], top, bot)
            vv = overlaps(vol[(vol.core == s.Core) & (vol.sect == s.sect)], top, bot)
            dd = overlaps(dist[(dist.core == s.Core) & (dist.sect == s.sect)], top, bot)
            ov = (g[["bot"]].clip(upper=bot).bot - g[["top"]].clip(lower=top).top)
            lith = g.assign(ov=ov.values).groupby("lith").ov.sum()
            biot = g.assign(ov=ov.values).dropna(subset=["biot_rank"])
            rows.append({
                "tile": tid, "core": int(s.Core), "sect": s.sect, "top_cm": top, "bot_cm": bot,
                "depth_top_m": s["Top depth CSF-A (m)"] + top / 100,
                "ash_volcore": int(len(vv) > 0),
                "ash_volcore_n": len(vv),
                "ash_volcore_max_thk_cm": vv.thk_cm.max() if len(vv) else 0.0,
                "ash_vcd": int((g.lith == "tephra").any()),
                # Discrete bed: principal lithology is tephra. Ashy: tephra named only as a prefix (e.g. tephra rich clay).
                "ash_discrete": int((g.lith == "tephra").any()),
                "ash_ashy_only": int(len(vv) > 0 and not (g.lith == "tephra").any()),
                "lith_dominant": lith.idxmax() if len(lith) else "",
                "laminated_vcd": int(g["Sediment structures"].fillna("").str.contains("lamination").any()),
                "biot_rank_vcd": (biot.biot_rank * biot.ov).sum() / biot.ov.sum() if len(biot) else np.nan,
                "clasts_vcd": int(g["Clast abundance"].notna().any()),
                "disturbed_vcd": int(len(dd) > 0),
            })
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/tiles_{HOLE}.csv", index=False)
    pd.Series(PROTOCOL).to_json(f"{OUT}/render_protocol_{PROTOCOL['version']}.json", indent=2)
    print(len(df), "tiles")
    print(df[["ash_volcore", "ash_vcd", "laminated_vcd", "clasts_vcd", "disturbed_vcd"]].sum().to_dict())
    print(df.lith_dominant.value_counts().to_dict())


if __name__ == "__main__":
    main()
