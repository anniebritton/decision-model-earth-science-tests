"""Download the U.S. Earthquake Intensity Database, 1638-1985 (PANGAEA mirror of NCEI accession 0303634).

Writes data/eqint.tab (about 13 MB). NOAA decommissioned the original page on 5 May 2025.
"""
import os

import requests

URL = "https://doi.pangaea.de/10.1594/PANGAEA.981234?format=textfile"

os.makedirs("data", exist_ok=True)
r = requests.get(URL, timeout=600)
r.raise_for_status()
open("data/eqint.tab", "wb").write(r.content)
print(f"data/eqint.tab: {len(r.content) / 1e6:.1f} MB")
