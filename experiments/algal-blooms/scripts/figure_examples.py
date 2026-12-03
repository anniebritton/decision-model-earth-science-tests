"""Draw four example chips in the three views, with the label, NDCI and the model's answers.

Usage: python scripts/figure_examples.py
Writes results/b1_examples.png. Needs data/chips/ (render_chips.py) and results/b1_pairs.csv (fit_blooms.py).
"""
import matplotlib
import numpy as np
import pandas as pd
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

EXAMPLES = [("WE4_20210802", "Clear water"), ("WE12_20170425", "Haze, no bloom"),
            ("WE4_20190729", "Bloom"), ("WE9_20200728", "Bloom near shore")]
VIEWS = [("natural", "Natural color"), ("rededge", "Red-edge false color"), ("ndci", "NDCI, −0.2 to +0.4")]


def p(x):
    return 1 / (1 + np.exp(-x))


d = pd.read_csv("results/b1_pairs.csv")
d = d[d.label_set == "station"].set_index("chip_id")
fig, ax = plt.subplots(len(EXAMPLES), 3, figsize=(9.6, 3.35 * len(EXAMPLES)))
for i, (cid, tag) in enumerate(EXAMPLES):
    r = d.loc[cid]
    for j, (v, title) in enumerate(VIEWS):
        a = ax[i, j]
        a.imshow(Image.open(f"data/chips/{cid}_{v}.jpg"))
        a.set_xticks([])
        a.set_yticks([])
        if i == 0:
            a.set_title(title, fontsize=10)
    ax[i, 0].set_ylabel(f"{tag}\n{r.site}, {r.date[:10]}\nphycocyanin {r.pc:.1f} µg/L", fontsize=9)
    ax[i, 2].set_xlabel(f"NDCI {r.ndci:+.2f}   P(bloom): natural {p(r['natural:d_bloom']):.2f}, "
                        f"all views {p(r['all:d_bloom']):.2f}", fontsize=8)
plt.tight_layout()
plt.savefig("results/b1_examples.png", dpi=110)
