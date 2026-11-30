# Transfer Test: Train U1424A, Test U1430A

836 training tiles, 1331 test tiles; models frozen after training on U1424A.
Intervals: section-cluster bootstrap on U1430A, 95%.

## Ash (U1430A: n=1317, 72 positive, base rate 0.05; U1424A: 94 positive)

| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% | ECE | Mean p |
|---|---|---|---|---|---|---|
| direct ash question | 0.80 (0.75–0.85) | 0.24 (0.16–0.34) | 0.04 (0.00–0.10) | 0.61 (0.48–0.73) | — | — |
| transfer: attributes | 0.93 (0.89–0.96) | 0.62 (0.49–0.75) | 0.42 (0.00–0.64) | 0.88 (0.79–0.95) | 0.023 | 0.05 |
| transfer: attributes + direct | 0.93 (0.89–0.96) | 0.61 (0.48–0.75) | 0.40 (0.00–0.64) | 0.88 (0.79–0.95) | 0.024 | 0.05 |
| transfer: attributes + direct + physical | 0.94 (0.90–0.97) | 0.63 (0.50–0.76) | 0.43 (0.02–0.65) | 0.88 (0.78–0.95) | 0.027 | 0.04 |
| same-hole: attributes + direct | 0.95 (0.93–0.97) | 0.66 (0.52–0.78) | 0.36 (0.00–0.68) | 0.90 (0.82–0.97) | 0.008 | 0.05 |

| Versus direct ash question | ΔAUC | ΔAverage precision |
|---|---|---|
| transfer: attributes | 0.13 (0.08–0.18) | 0.38 (0.27–0.49) |
| transfer: attributes + direct | 0.13 (0.08–0.18) | 0.37 (0.26–0.49) |
| transfer: attributes + direct + physical | 0.14 (0.08–0.19) | 0.39 (0.28–0.50) |
| same-hole: attributes + direct | 0.15 (0.10–0.21) | 0.42 (0.28–0.53) |

## Lamination (U1430A: n=1331, 244 positive, base rate 0.18; U1424A: 22 positive)

| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% | ECE | Mean p |
|---|---|---|---|---|---|---|
| single attribute: laminae | 0.88 (0.84–0.90) | 0.72 (0.64–0.79) | 0.49 (0.33–0.62) | 0.68 (0.62–0.74) | — | — |
| transfer: attributes | 0.83 (0.79–0.87) | 0.59 (0.47–0.68) | 0.18 (0.04–0.35) | 0.58 (0.50–0.65) | 0.158 | 0.02 |
| transfer: attributes + direct | 0.83 (0.79–0.87) | 0.59 (0.47–0.68) | 0.18 (0.05–0.35) | 0.57 (0.50–0.65) | 0.158 | 0.02 |
| transfer: attributes + direct + physical | 0.81 (0.76–0.84) | 0.54 (0.43–0.64) | 0.18 (0.01–0.31) | 0.52 (0.47–0.60) | 0.161 | 0.02 |
| same-hole: attributes + direct | 0.87 (0.84–0.90) | 0.71 (0.62–0.79) | 0.47 (0.17–0.62) | 0.69 (0.62–0.75) | 0.030 | 0.18 |

| Versus single attribute: laminae | ΔAUC | ΔAverage precision |
|---|---|---|
| transfer: attributes | -0.04 (-0.07–-0.02) | -0.14 (-0.21–-0.08) |
| transfer: attributes + direct | -0.04 (-0.07–-0.02) | -0.13 (-0.20–-0.08) |
| transfer: attributes + direct + physical | -0.07 (-0.10–-0.04) | -0.18 (-0.25–-0.12) |
| same-hole: attributes + direct | -0.00 (-0.03–0.02) | -0.01 (-0.05–0.02) |

## Disturbance (U1430A: n=1331, 54 positive, base rate 0.04; U1424A: 30 positive)

| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% | ECE | Mean p |
|---|---|---|---|---|---|---|
| single attribute: soupy or smeared | 0.64 (0.53–0.79) | 0.08 (0.05–0.15) | 0.00 (0.00–0.00) | 0.41 (0.23–0.67) | — | — |
| transfer: attributes | 0.89 (0.85–0.92) | 0.26 (0.15–0.41) | 0.00 (0.00–0.19) | 0.76 (0.62–0.86) | 0.008 | 0.03 |
| transfer: attributes + direct | 0.89 (0.85–0.92) | 0.26 (0.15–0.42) | 0.00 (0.00–0.22) | 0.76 (0.62–0.86) | 0.008 | 0.03 |
| transfer: attributes + direct + physical | 0.87 (0.83–0.91) | 0.24 (0.14–0.40) | 0.00 (0.00–0.18) | 0.74 (0.61–0.84) | 0.008 | 0.03 |
| same-hole: attributes + direct | 0.78 (0.71–0.85) | 0.17 (0.10–0.29) | 0.00 (0.00–0.07) | 0.50 (0.34–0.68) | 0.017 | 0.04 |

| Versus single attribute: soupy or smeared | ΔAUC | ΔAverage precision |
|---|---|---|
| transfer: attributes | 0.24 (0.10–0.35) | 0.18 (0.07–0.30) |
| transfer: attributes + direct | 0.24 (0.10–0.35) | 0.18 (0.07–0.31) |
| transfer: attributes + direct + physical | 0.23 (0.10–0.32) | 0.17 (0.07–0.29) |
| same-hole: attributes + direct | 0.14 (-0.00–0.24) | 0.09 (0.02–0.19) |
