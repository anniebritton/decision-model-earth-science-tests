# Attribute Features: U1424A_A_high_a1

836 tiles, 39 attribute answers per tile.
Predictions are leave-one-core-out; intervals are a section-cluster bootstrap (95%).

## Ash (n=826, 94 positive, base rate 0.11)

| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% |
|---|---|---|---|---|
| q1 direct question | 0.80 (0.74–0.85) | 0.38 (0.28–0.49) | 0.05 (0.01–0.16) | 0.56 (0.45–0.68) |
| a1 direct question | 0.80 (0.74–0.85) | 0.38 (0.28–0.49) | 0.05 (0.01–0.16) | 0.56 (0.45–0.68) |
| physical only (L*, MS) | 0.68 (0.61–0.74) | 0.27 (0.19–0.38) | 0.00 (0.00–0.11) | 0.44 (0.35–0.54) |
| attributes only | 0.82 (0.75–0.88) | 0.48 (0.37–0.59) | 0.15 (0.05–0.29) | 0.64 (0.54–0.74) |
| attributes + direct | 0.82 (0.75–0.88) | 0.48 (0.37–0.59) | 0.14 (0.04–0.27) | 0.64 (0.54–0.74) |
| attributes + direct + physical | 0.82 (0.75–0.88) | 0.47 (0.37–0.58) | 0.10 (0.04–0.30) | 0.64 (0.52–0.73) |

| Versus q1 direct question | ΔAUC | ΔAverage precision |
|---|---|---|
| a1 direct question | 0.00 (0.00–0.00) | 0.00 (0.00–0.00) |
| physical only (L*, MS) | -0.12 (-0.18–-0.06) | -0.11 (-0.22–0.02) |
| attributes only | 0.02 (-0.01–0.06) | 0.10 (0.03–0.17) |
| attributes + direct | 0.02 (-0.01–0.06) | 0.10 (0.03–0.16) |
| attributes + direct + physical | 0.02 (-0.02–0.06) | 0.09 (0.02–0.16) |

Largest standardized coefficients, attributes-only model (positive favors the label):

* `crumbly` +0.45
* `speckled_light` +0.28
* `sharp_base` +0.22
* `irregular_base` +0.21
* `band_lighter` +0.19
* `surface_smear` +0.18
* `host_color:light_gray_white` -0.19
* `host_color:brown` -0.14
* `burrow_fill` -0.13
* `clasts` -0.13

## Lamination (n=836, 22 positive, base rate 0.03)

| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% |
|---|---|---|---|---|
| q1 direct question | 0.88 (0.75–0.98) | 0.24 (0.05–0.53) | 0.00 (0.00–0.08) | 0.82 (0.62–1.00) |
| physical only (L*, MS) | 0.78 (0.67–0.92) | 0.18 (0.03–0.36) | 0.09 (0.00–0.22) | 0.64 (0.31–0.93) |
| attributes only | 0.80 (0.57–0.97) | 0.33 (0.06–0.60) | 0.14 (0.00–0.27) | 0.73 (0.35–1.00) |
| attributes + direct | 0.86 (0.69–0.96) | 0.33 (0.06–0.60) | 0.14 (0.00–0.30) | 0.77 (0.50–1.00) |
| attributes + direct + physical | 0.93 (0.86–0.97) | 0.45 (0.10–0.68) | 0.27 (0.00–0.55) | 0.86 (0.68–1.00) |

| Versus q1 direct question | ΔAUC | ΔAverage precision |
|---|---|---|
| physical only (L*, MS) | -0.10 (-0.27–0.11) | -0.06 (-0.36–0.20) |
| attributes only | -0.08 (-0.19–-0.01) | 0.09 (-0.13–0.22) |
| attributes + direct | -0.02 (-0.09–0.04) | 0.10 (-0.13–0.23) |
| attributes + direct + physical | 0.05 (-0.03–0.15) | 0.21 (0.00–0.32) |

Largest standardized coefficients, attributes-only model (positive favors the label):

* `dark_massive_layer` +0.26
* `sharp_base` +0.23
* `laminae` +0.18
* `voids` +0.18
* `cracks` +0.17
* `graded` +0.15
* `mottled` -0.27
* `bioturbation` -0.23
* `dispersed_patches` -0.21
* `band_darker` -0.17

## Disturbance (n=836, 30 positive, base rate 0.04)

| Model | AUC | Average precision | Recall at FDR 0.19 | Recall in top 20% |
|---|---|---|---|---|
| q1 direct question | 0.76 (0.57–0.95) | 0.27 (0.08–0.52) | 0.07 (0.00–0.34) | 0.70 (0.41–1.00) |
| physical only (L*, MS) | 0.49 (0.32–0.67) | 0.05 (0.02–0.11) | 0.00 (0.00–0.00) | 0.23 (0.10–0.43) |
| attributes only | 0.72 (0.53–0.91) | 0.24 (0.09–0.44) | 0.03 (0.00–0.24) | 0.53 (0.29–0.81) |
| attributes + direct | 0.72 (0.54–0.91) | 0.25 (0.09–0.45) | 0.03 (0.00–0.28) | 0.53 (0.29–0.81) |
| attributes + direct + physical | 0.68 (0.45–0.91) | 0.25 (0.09–0.45) | 0.00 (0.00–0.30) | 0.57 (0.30–0.84) |

| Versus q1 direct question | ΔAUC | ΔAverage precision |
|---|---|---|
| physical only (L*, MS) | -0.27 (-0.38–-0.18) | -0.23 (-0.44–-0.05) |
| attributes only | -0.04 (-0.12–0.02) | -0.03 (-0.17–0.12) |
| attributes + direct | -0.04 (-0.11–0.03) | -0.02 (-0.16–0.14) |
| attributes + direct + physical | -0.09 (-0.17–-0.00) | -0.02 (-0.14–0.13) |

Largest standardized coefficients, attributes-only model (positive favors the label):

* `surface_smear` +0.45
* `clasts` +0.41
* `soupy_smeared` +0.40
* `bioturbation` +0.31
* `voids` +0.24
* `band_thick` +0.23
* `mottled` -0.31
* `color_banding` -0.29
* `gritty` -0.29
* `irregular_base` -0.27
