"""Project archive-wide cost from measured token usage in results/usage.csv."""
import pandas as pd

PRICE = 0.10 / 1e6
SECTIONS_UPPER = 330_000   # ~490 km of core at <=1.5 m per section (LIT_REVIEW.md estimate)
TILES_PER_SECTION = 836 / 110  # Hole U1424A: 836 tiles from 110 non-core-catcher sections

u = pd.read_csv("results/usage.csv")
u = u[(u.status == "ok") & (u.n_questions == 7)]
t = u.groupby(["variant", "resolution"]).input_tokens.mean().unstack(0).round(0)
print("Mean input tokens per 20 cm tile, 7 questions:\n", t, "\n")
tiles = SECTIONS_UPPER * TILES_PER_SECTION
for (v, r), tok in u.groupby(["variant", "resolution"]).input_tokens.mean().items():
    print(f"{v} {r:10s} per tile ${tok*PRICE:.6f}  per hole(836) ${836*tok*PRICE:.2f}  "
          f"archive(~{tiles/1e6:.1f}M tiles) ${tiles*tok*PRICE:,.0f}  "
          f"tokens {tiles*tok/1e9:.1f}B  hours@Tier1 1M TPM {tiles*tok/1e6/60:.0f}")
pr = pd.read_csv("results/usage.csv").query("run == 'probe' and status == 'ok'")
pv = pr.pivot_table(index=["variant", "resolution"], columns="n_questions", values="input_tokens")
q = ((pv[7] - pv[1]) / 6).mean()
print(f"\nMarginal tokens per extra question: ~{q:.0f}  -> archive cost per extra question ~${tiles*q*PRICE:,.0f}")
