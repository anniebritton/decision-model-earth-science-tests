# Pilot Re-Score: Hole U1424A

Cluster bootstrap over sections, 2000 replicates, 95% intervals in parentheses.
Human benchmark: FDR 0.19, recall 0.9 (Mahony et al. 2014).

## Ash Against Discrete Beds (n=826, 94 positive, base rate 0.11)

| Setup | AUC | Average precision | Recall at FDR 0.19 | FDR at recall 0.90 | Recall in top 20% | Out-of-fold recall / FDR |
|---|---|---|---|---|---|---|
| A ultra_high | 0.80 (0.74–0.85) | 0.38 (0.29–0.48) | 0.03 (0.00–0.12) | 0.81 (0.75–0.87) | 0.56 (0.48–0.67) | 0.02 / 0.33 |
| A high | 0.80 (0.74–0.85) | 0.38 (0.28–0.49) | 0.05 (0.01–0.16) | 0.81 (0.74–0.89) | 0.56 (0.45–0.68) | 0.04 / 0.20 |
| B ultra_high | 0.80 (0.75–0.85) | 0.36 (0.28–0.46) | 0.05 (0.01–0.12) | 0.81 (0.74–0.86) | 0.53 (0.44–0.63) | 0.01 / 0.67 |
| C ultra_high | 0.78 (0.72–0.84) | 0.39 (0.30–0.50) | 0.13 (0.04–0.21) | 0.83 (0.76–0.88) | 0.53 (0.41–0.63) | 0.12 / 0.15 |
| C high, ash only | 0.77 (0.71–0.83) | 0.33 (0.23–0.44) | 0.05 (0.00–0.18) | 0.80 (0.74–0.89) | 0.51 (0.40–0.61) | 0.04 / 0.43 |
| C medium, ash only | 0.76 (0.71–0.82) | 0.27 (0.20–0.37) | 0.01 (0.00–0.04) | 0.82 (0.78–0.89) | 0.51 (0.42–0.61) | 0.00 / 0.00 |
| C low, ash only | 0.78 (0.73–0.83) | 0.31 (0.24–0.40) | 0.02 (0.00–0.11) | 0.81 (0.75–0.87) | 0.48 (0.39–0.62) | 0.01 / 0.50 |
| MS peak only | 0.60 (0.53–0.67) | 0.22 (0.15–0.30) | 0.03 (0.00–0.08) | 0.88 (0.84–0.90) | 0.31 (0.21–0.40) | 0.02 / 0.00 |

Paired differences (first minus second):

| Comparison | ΔAUC | ΔAverage precision |
|---|---|---|
| A ultra_high − A high | 0.01 (-0.02–0.03) | -0.00 (-0.05–0.05) |
| B ultra_high − A ultra_high | -0.00 (-0.03–0.03) | -0.01 (-0.07–0.04) |
| C ultra_high − A ultra_high | -0.02 (-0.07–0.02) | 0.02 (-0.08–0.10) |
| C low, ash only − C ultra_high | 0.00 (-0.04–0.05) | -0.08 (-0.16–-0.00) |
| A ultra_high − MS peak only | 0.20 (0.13–0.28) | 0.16 (0.05–0.28) |
| C low, ash only − MS peak only | 0.18 (0.12–0.26) | 0.10 (0.01–0.19) |

## Lamination Against the VCD (n=836, 22 positive, base rate 0.03)

| Setup | AUC | Average precision | Recall at FDR 0.19 |
|---|---|---|---|
| A ultra_high | 0.91 (0.82–0.99) | 0.39 (0.08–0.71) | 0.23 (0.00–0.53) |
| A high | 0.88 (0.75–0.98) | 0.24 (0.05–0.53) | 0.00 (0.00–0.08) |
| B ultra_high | 0.87 (0.73–0.98) | 0.26 (0.07–0.53) | 0.00 (0.00–0.22) |
| C ultra_high | 0.89 (0.81–0.96) | 0.20 (0.04–0.42) | 0.05 (0.00–0.13) |

| Comparison | ΔAUC |
|---|---|
| A ultra_high − A high | 0.03 (0.00–0.08) |
| C ultra_high − A ultra_high | -0.02 (-0.05–0.01) |
| B ultra_high − A ultra_high | -0.04 (-0.10–-0.00) |

## Disturbance Against the VCD (n=836, 30 positive, base rate 0.04)

| Setup | AUC | Average precision | Recall at FDR 0.19 |
|---|---|---|---|
| A ultra_high | 0.77 (0.60–0.94) | 0.26 (0.08–0.51) | 0.07 (0.00–0.21) |
| A high | 0.76 (0.57–0.95) | 0.27 (0.08–0.52) | 0.07 (0.00–0.34) |
| B ultra_high | 0.74 (0.60–0.90) | 0.23 (0.06–0.45) | 0.03 (0.00–0.28) |
| C ultra_high | 0.82 (0.63–0.99) | 0.52 (0.24–0.78) | 0.27 (0.04–0.59) |

| Comparison | ΔAUC |
|---|---|
| A ultra_high − A high | 0.01 (-0.04–0.05) |
| C ultra_high − A ultra_high | 0.05 (0.01–0.10) |
| B ultra_high − A ultra_high | -0.03 (-0.09–0.02) |
