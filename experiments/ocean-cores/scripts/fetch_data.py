"""Download the open data the ocean-cores experiment uses.

Usage (from experiments/ocean-cores): python scripts/fetch_data.py [HOLE ...]   (default U1424A U1430A)
Writes under data/raw/:
  volcore/volcore.xlsx                                  VOLCORE tephra catalog (Mahony et al. 2020), PANGAEA.907331
  exp346/<dataset>/data_by_hole/*                       IODP Expedition 346 shipboard records from Zenodo
  exp346/Section-half_images/<HOLE>_trim/*_trim.jpg     section-half line-scan photographs (620–760 MB per hole)

No key is needed. Files already on disk are skipped, so the script can be rerun after an interruption.
"""
import os
import sys
import zipfile

import requests

RAW = "data/raw"
VOLCORE = "https://doi.pangaea.de/10.1594/PANGAEA.907331?format=textfile"
ZENODO = "https://zenodo.org/api/records/{}/files/{}/content"
# Zenodo record ids for the Expedition 346 datasets read by scripts/build_tiles.py.
RECORDS = {
    "Visual_core_description": 15271918,
    "Section_summary": 15272365,
    "Magnetic_susceptibility_point_or_contact_system": 15272330,
    "Bulk_Density_GRA": 15272148,
    "Color_reflectance": 15272355,
}
IMAGES = 15272192


def get(url, dest):
    if os.path.exists(dest):
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"downloading {url}", flush=True)
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dest + ".part", "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    os.replace(dest + ".part", dest)


def main():
    holes = sys.argv[1:] or ["U1424A", "U1430A"]
    get(VOLCORE, f"{RAW}/volcore/volcore.xlsx")  # PANGAEA serves this dataset as an Excel workbook
    for name, rec in RECORDS.items():
        z = f"{RAW}/exp346/{name}/data_by_hole.zip"
        get(ZENODO.format(rec, "data_by_hole.zip"), z)
        zipfile.ZipFile(z).extractall(f"{RAW}/exp346/{name}/data_by_hole")
    for hole in holes:
        z = f"{RAW}/exp346/Section-half_images/{hole}.zip"
        get(ZENODO.format(IMAGES, f"{hole}.zip"), z)
        out = f"{RAW}/exp346/Section-half_images/{hole}_trim"
        os.makedirs(out, exist_ok=True)
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if n.endswith("_trim.jpg") and not os.path.exists(f"{out}/{os.path.basename(n)}"):
                    with open(f"{out}/{os.path.basename(n)}", "wb") as f:
                        f.write(zf.read(n))
        print(f"{hole}: {len(os.listdir(out))} trimmed section images", flush=True)


if __name__ == "__main__":
    main()
