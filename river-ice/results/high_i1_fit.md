# River-Ice Pilot: high_i1

2553 images from 12 sites, December 2024 to March 2025; 32 attribute features plus 2 direct questions.
Label: approved daily discharge marked estimated. Trained models are leave-one-site-out.
Intervals: 95% bootstrap over site-weeks.

## Day Level (n=1288, 630 estimated, base rate 0.49)

| Model | AUC | Average precision | Accuracy at 0.5 | ECE |
|---|---|---|---|---|
| direct: ice present | 0.86 (0.81–0.90) | 0.79 (0.72–0.86) | 0.80 (0.76–0.84) | 0.068 |
| direct: ice affecting flow | 0.85 (0.80–0.90) | 0.76 (0.67–0.86) | 0.80 (0.76–0.84) | 0.105 |
| calendar only (trained) | 0.79 (0.73–0.84) | 0.71 (0.63–0.81) | 0.75 (0.71–0.80) | 0.088 |
| attributes (trained) | 0.81 (0.75–0.87) | 0.70 (0.62–0.81) | 0.79 (0.75–0.83) | 0.062 |
| attributes + direct (trained) | 0.81 (0.76–0.87) | 0.71 (0.62–0.81) | 0.79 (0.75–0.83) | 0.066 |
| attributes + direct + calendar (trained) | 0.81 (0.76–0.87) | 0.70 (0.61–0.81) | 0.79 (0.75–0.84) | 0.078 |

## Image Level (n=2553, 1238 estimated, base rate 0.48)

| Model | AUC | Average precision | Accuracy at 0.5 | ECE |
|---|---|---|---|---|
| direct: ice present | 0.85 (0.81–0.89) | 0.79 (0.71–0.86) | 0.80 (0.76–0.84) | 0.069 |
| direct: ice affecting flow | 0.85 (0.79–0.90) | 0.76 (0.66–0.85) | 0.79 (0.75–0.84) | 0.102 |
| calendar only (trained) | 0.79 (0.73–0.85) | 0.71 (0.62–0.80) | 0.75 (0.71–0.80) | 0.087 |
| attributes (trained) | 0.81 (0.75–0.86) | 0.70 (0.60–0.79) | 0.78 (0.74–0.83) | 0.066 |
| attributes + direct (trained) | 0.81 (0.75–0.86) | 0.70 (0.60–0.79) | 0.78 (0.74–0.83) | 0.065 |
| attributes + direct + calendar (trained) | 0.81 (0.75–0.87) | 0.69 (0.60–0.79) | 0.79 (0.75–0.83) | 0.077 |

## Day-Level AUC by Site

| Site | Days | Estimated | Direct: ice present | Attributes + direct | Calendar |
|---|---|---|---|---|---|
| MI_Clinton_River_at_Moravian_Drive_at_Mount_Clemens | 121 | 53 | 0.79 | 0.78 | 0.64 |
| MI_East_Branch_St_Joseph_River_at_Territorial_Road_near_Waldron | 121 | 64 | 0.82 | 0.83 | 0.68 |
| MI_River_Rouge_at_Detroit | 118 | 55 | 0.98 | 0.97 | 0.93 |
| MN_Cannon_River_at_Welch_MN | 120 | 67 | 0.98 | 0.92 | 0.89 |
| MN_MISSISSIPPI_RIVER_AT_HWY_610_IN_BROOKLYN_PARK_MN | 121 | 52 | 0.86 | 0.90 | 0.96 |
| MN_Thief_River_near_Thief_River_Falls | 116 | 60 | 0.49 | 0.31 | 0.24 |
| NY_East_Brook_East_of_Walton | 46 | 10 | 0.94 | 0.95 | 0.97 |
| NY_Neversink_River_at_Neversink | 121 | 61 | 0.96 | 0.95 | 0.96 |
| NY_Normans_Kill_at_Albany | 80 | 40 | 0.99 | 0.98 | 0.99 |
| PA_Oil_Creek_at_Rouseville | 82 | 49 | 0.99 | 0.98 | 1.00 |
| WI_South_Branch_Tenmile_Creek_near_Bancroft | 121 | 60 | 0.95 | 0.97 | 0.90 |
| WI_Sugar_River_near_Brodhead | 121 | 59 | 0.94 | 0.94 | 0.81 |

## Largest Standardized Coefficients (Attributes Only, All Sites)

* `ice_cover` +0.79
* `surface_look:gray_glassy` +0.43
* `slush_texture` +0.41
* `shore_ice` +0.39
* `dark_water` +0.35
* `view_blocked` +0.22
* `channel_like_ground` -0.27
* `fog` -0.23
* `surface_look:dark_liquid` -0.13
* `floating_ice` -0.11
* `reflections` -0.07
