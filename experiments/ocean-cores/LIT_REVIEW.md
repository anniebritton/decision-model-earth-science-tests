# Literature Review: Event Layers in the Ocean Drilling Core Archive

This review was compiled on 12 November 2026 from web searches by three research agents, as grounding for
[BRIEF.md](BRIEF.md).
Items marked "(unverified)" were recalled or seen only in secondary sources and should be checked before they are cited.

## Principal Findings

Tephra already has an archive-wide catalog: VOLCORE (Mahony et al. 2020) lists 34,696 visible tephra layers from DSDP
through IODP Exp. 381, compiled from visual core descriptions (VCDs).
The project's tephra contribution is therefore an audit and extension of VOLCORE rather than a first global catalog.
IRD, laminated versus bioturbated intervals, and turbidites, by contrast, have no archive-wide catalog, and their
existing syntheses are regional, period-specific, and built on different criteria.
No study has classified event layers across the whole archive with any method, and none has used a zero-shot or
vision-language model on sediment core imagery.
The closest ML precedent is Jasper et al. (2024), in which a supervised CNN counts IRD on X-ray images from one
expedition (Exp. 382) to produce a 3.3 Myr record.

Human VCDs have a measured error rate for tephra of about 19% false positives and 10% false negatives
(Mahony et al. 2014), and this rate, rather than perfect agreement, is the benchmark against which the model should be
compared.
Automatic tephra detection to date relies on hyperspectral, XRF, or magnetic susceptibility data rather than RGB images.
Felsic ash often has low magnetic susceptibility, and dispersed ash (30–40 wt% of some sediments) is invisible.

Turbidite paleoseismology is a poor fit for drilling cores, since most records come from piston and gravity cores, and
the field's dispute concerns correlating layers between cores rather than detecting them; basin-plain turbidite
frequency is a better target.
The archive spans at least four imaging regimes (film prints, ODP MrSID line-scans, SHIL line-scans, CT on Chikyu), so
every result must be stratified by regime.
Data access is better than the brief assumed, as bulk section-half images are on Globus and many expeditions are on
Zenodo under CC BY 4.0.

## Gemini Decision 1

The launch is confirmed by the [Gemini Decisions API (Google blog)](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/)
post of 11 November 2026, by Min Choi and Felix Yu (Google DeepMind).
The model id is `gemini-decision-1`, on the Gemini Developer API (`v1beta`) and AI Studio, with Google Cloud listed as
"coming soon."
It accepts text, images, audio, video, and PDF inputs, up to 256K tokens, and image resolution is tunable against token
cost.

Each request can carry up to 1,000 questions, in three types:

* `noul`: yes/no
* `choice`: 2–255 options with normalized probabilities
* `score`: ordered rubric with per-level probabilities

The model generates no text; options are scored in one forward pass at 150–250 ms for contexts up to 16K tokens.
Pricing is $0.10 per million input tokens, with free output and shared input billed once per request, and a free tier
exists.
The calibration claims are vendor benchmarks on general tasks, and secondary sources quote a top-1 calibration error of
0.025 (unverified; the blog shows numbers only in images).
Nothing guarantees calibration on core imagery, so it must be measured and will likely need recalibration.

## Machine Learning on Core Imagery

### Event Layers in Ocean Drilling Cores

* Jasper, C.E., Dyer, B., Reilly, B.T., Williams, T., Hemming, S., Raymo, M.E. (2024).
  A 3.3-million-year record of Antarctic iceberg rafted debris and ice sheet evolution quantified by machine learning.
  *Paleoceanography and Paleoclimatology* 39.
  [doi:10.1029/2024PA004897](https://doi.org/10.1029/2024PA004897)
  - CNN counts IRD on shipboard X-ray images from Exp. 382 (U1536–U1538) at human-level accuracy.
  - Code at `github.com/cejasper/ird-cnn`; data on Zenodo (record 13328432).
  - The project's novelty must be stated against this paper.
* Kikuchi, K., Naruse, H. (2024).
  Abundance of trace fossil *Phycosiphon incertum* in core sections measured using a convolutional neural network.
  *Sedimentary Geology* 461, 106570.
  [doi:10.1016/j.sedgeo.2023.106570](https://doi.org/10.1016/j.sedgeo.2023.106570)
  - Semantic segmentation of standard JR section-half images (Exp. 362, U1480), which is the same image type the project uses.
* Auer, G., De Vleeschouwer, D., et al. (2025).
  Automated detection and chemical characterization of anomalous grains in scientific ocean drilling legacy cores.
  EGUsphere preprint.
  [doi:10.5194/egusphere-2025-2760](https://doi.org/10.5194/egusphere-2025-2760)
  - ML on CT and µXRF of DSDP Site 266.
  - Many apparent IRD grains were drill-pipe metal flakes, a direct warning for legacy cores.
* Dorador, J., Rodríguez-Tovar, F.J. (2014).
  Quantitative estimation of bioturbation based on digital image analysis.
  *Marine Geology* 349, 55–60.
  [doi:10.1016/j.margeo.2014.01.003](https://doi.org/10.1016/j.margeo.2014.01.003)
  - Image-analysis bioturbation estimates on Exp. 339 cores, without ML.
* IODP³ Exp. 506S SIGNALS Scientific Prospectus (2026).
  [piodp.copernicus.org/articles/504/1/2026](https://piodp.copernicus.org/articles/504/1/2026/)
  - Plans deep-learning segmentation of line-scan images to mask bioturbation, voids, and drilling disturbance in
    legacy North Atlantic cores.
  - A possible collaborator, or a source of overlap.
* South Atlantic Transect data report, *Proc. IODP* 390/393, chapter 209 (authors and DOI unverified).
  [publications.iodp.org](https://publications.iodp.org/proceedings/390_393/209/390393_209.html)
  - 360° hard-rock imaging released as the first IODP dataset built for ML, though of hard rock rather than sediment.
* Doan, M.-L., et al. (2026).
  Real-time unwrapping of 3D X-ray CT scans for visual core description.
  *Scientific Drilling* 35, 55.
  [doi:10.5194/sd-35-55-2026](https://doi.org/10.5194/sd-35-55-2026)
  - Turns Chikyu CT into 2D images usable as model inputs.

### Event Layers in Other Cores

* Aymerich, I.F., et al. (2016).
  Detection of tephra layers in Antarctic sediment cores with hyperspectral imaging.
  *PLOS ONE* 11, e0146578.
  [doi:10.1371/journal.pone.0146578](https://doi.org/10.1371/journal.pone.0146578)
  - The main image-based tephra precedent, which needed hyperspectral data rather than RGB.
* Jacq, K., et al. (2020).
  XRF and hyperspectral analyses as an automatic way to detect flood events in sediment cores.
  *Sedimentary Geology* (DOI unverified).
  - Event-layer mapping at 0.96 accuracy in Lake Bourget.
* McCanta, M.C., et al. (2015).
  Identifying cryptotephra units using correlated rapid, nondestructive methods.
  *G-Cubed*.
  [doi:10.1002/2015GC005913](https://doi.org/10.1002/2015GC005913)
  - On IODP U1396C, magnetic susceptibility and a spectral parameter tracked tephra best.
* EGU26-11708 (2026): neural-network tephra detection in Lake Chala XRF-scanner data (abstract only).
* Fabijańska, A., Feder, A., Ridge, J. (2020).
  DeepVarveNet: automatic detection of glacial varves with deep neural networks.
  *Computers & Geosciences* 144, 104584.
  [doi:10.1016/j.cageo.2020.104584](https://doi.org/10.1016/j.cageo.2020.104584)
* Falivene, O., et al. (2022).
  Lithofacies identification in cores using deep learning segmentation: turbidite deposits.
  *AAPG Bulletin* 106, 1357–1372.
  [doi:10.1306/03112221015](https://doi.org/10.1306/03112221015)
* Timmer, E.R., Knudson, C., Gingras, M.K. (2021).
  Applying deep learning for identifying bioturbation from core photographs.
  *AAPG Bulletin* 105, 631–638.
  [doi:10.1306/08192019051](https://doi.org/10.1306/08192019051)
* Ayranci, K., et al. (2021).
  Deep learning applications in geosciences: insights into ichnological analysis.
  *Applied Sciences* 11, 7736.
  [doi:10.3390/app11167736](https://doi.org/10.3390/app11167736)
  - Ordinal bioturbation index, which maps onto a `score` question.
* Abdlmutalib, A.J., et al. (2025).
  Automated identification of sedimentary structures in core images using object detection algorithms.
  *PLOS ONE* 20, e0327738.
  [doi:10.1371/journal.pone.0327738](https://doi.org/10.1371/journal.pone.0327738)
  - mAP fell from about 93% to 74% on a held-out split, the size of drop to expect across imaging eras.
* Di Martino, A., et al. (2023).
  Sediment core analysis using artificial intelligence.
  *Scientific Reports* 13, 20409.
  [doi:10.1038/s41598-023-47546-2](https://doi.org/10.1038/s41598-023-47546-2)
* Cederstrøm, J.M., et al. (2021).
  Semi-automatic ice-rafted debris quantification with computed tomography.
  *Paleoceanography and Paleoclimatology*.
  [doi:10.1029/2021PA004293](https://doi.org/10.1029/2021PA004293)

### Foundation Models and Calibration

* No study evaluates GPT-4V-class, Gemini, or Claude models zero-shot on sediment or drill-core photographs.
* Nearest work:
  - Zero-shot SAM works on core-box images when a detector supplies prompts (*Applied Soft Computing*, 2026).
  - RockSAM (arXiv 2311.10865): zero-shot SAM fails on low-contrast rock CT and SEM without fine-tuning.
  - PetroMind (*Applied Computing and Geosciences*, 2026): a fine-tuned Qwen-VL for petrographic images.
  - LithoBench (arXiv 2605.07640): multimodal models on satellite lithology rather than core.
* Wang, Zuo, Kreuzer (2025).
  Uncertainty quantification of deep learning algorithms for lithological mapping.
  *Mathematical Geosciences*.
  [doi:10.1007/s11004-025-10235-z](https://doi.org/10.1007/s11004-025-10235-z)
  - One of very few geoscience image papers reporting calibration error.
* No paper reports calibration (ECE or reliability diagrams) for event-layer classification.

## Existing Compilations by Layer Type

### Tephra

* Mahony, S.H., Barnard, N.H., Sparks, R.S.J., Rougier, J.C. (2020).
  VOLCORE, a global database of visible tephra layers sampled by ocean drilling.
  *Scientific Data* 7, 330.
  [doi:10.1038/s41597-020-00673-1](https://doi.org/10.1038/s41597-020-00673-1);
  data at [PANGAEA.907331](https://doi.org/10.1594/PANGAEA.907331)
  - 34,696 layers, 285 expeditions, 3,886 holes (1,154 with tephra), DSDP through Exp. 381.
  - Built by hand from VCD forms, with text search where no VCD existed.
  - Includes only layers above 25% tephra; excludes "ashy" intervals, dispersed ash, and cryptotephra.
  - Ages interpolated from published age models, without uncertainty.
  - A 2021 update is mentioned on PANGAEA (not inspected).
* Mahony, S.H., Sparks, R.S.J., Barnard, N.H. (2014).
  Quantifying uncertainties in marine volcanic ash layer records from ocean drilling cores.
  *Marine Geology* 357, 218–224.
  [doi:10.1016/j.margeo.2014.08.010](https://doi.org/10.1016/j.margeo.2014.08.010)
  - About 19.2% false positives and 10.5% missed layers across 1,246 checked occurrences.
* Kennett, J.P., Thunell, R.C. (1975).
  Global increase in Quaternary explosive volcanism.
  *Science* 187, 497–503.
  [doi:10.1126/science.187.4176.497](https://doi.org/10.1126/science.187.4176.497)
  - Ash counts from about 320 DSDP sections; later disputed for drilling disturbance and sparse sampling.
* Straub, S.M., Schmincke, H.-U. (1998).
  Evaluating the tephra input into Pacific Ocean sediments.
  *Geologische Rundschau* 87, 461–476.
  [doi:10.1007/s005310050222](https://doi.org/10.1007/s005310050222)
  - Uses tephra-bearing sections rather than layers, an example of inconsistent metrics.
* Prueher, L.M., Rea, D.K. (2001).
  Tephrochronology of the Kamchatka–Kurile and Aleutian arcs.
  *Journal of Volcanology and Geothermal Research* 106, 67–84.
  - Later revisions keep only about a third of its ash beds (Straub et al. 2024, *G-Cubed*), a stress test for criteria.
* Kutterolf, S., et al. (2013).
  A detection of Milankovitch frequencies in global volcanic activity.
  *Geology* 41, 227–230.
  [doi:10.1130/G33419.1](https://doi.org/10.1130/G33419.1)
  - Kutterolf et al. (2019, *Quaternary Science Reviews*) warn that binary records create spurious frequencies.
* Scudder, R.P., Murray, R.W., Plank, T. (2009) and follow-ups (2014, 2016, 2018).
  [Review: doi:10.1186/s40645-015-0077-y](https://doi.org/10.1186/s40645-015-0077-y)
  - Dispersed ash is about 30–35 wt% of some sediments; visual catalogs miss most volcanic input.
* Freundt, A., et al. (2021).
  Tephra layers in the marine environment: a review of properties and emplacement processes.
  *Geological Society Special Publication* 520.
  [doi:10.1144/SP520-2021-50](https://doi.org/10.1144/SP520-2021-50)
  - Felsic ash generally has low magnetic susceptibility; GRA density rises for both mafic and felsic ash.
* Geochemistry databases (Tephrabase, RESET, GeoDIVA) are mostly terrestrial and are not marine occurrence catalogs.

### Ice-Rafted Debris

* Hemming, S.R. (2004).
  Heinrich events.
  *Reviews of Geophysics* 42, RG1005.
  [doi:10.1029/2003RG000128](https://doi.org/10.1029/2003RG000128)
* Hodell, D.A., et al. (2008).
  *Paleoceanography* 23, PA4218.
  [doi:10.1029/2008PA001591](https://doi.org/10.1029/2008PA001591)
  - XRF Ca/Sr and Si/Sr flag Heinrich layers at IODP U1308.
* Krissek, L.A. (1995).
  Late Cenozoic ice-rafting records from Leg 145 sites in the North Pacific.
  [*Proc. ODP Sci. Results* 145](https://www-odp.tamu.edu/publications/145_SR/VOLUME/CHAPTERS/sr145_11.pdf)
* St. John, K. (2008).
  Cenozoic ice-rafting history of the central Arctic Ocean.
  *Paleoceanography* 23, PA1S05.
  [doi:10.1029/2007PA001483](https://doi.org/10.1029/2007PA001483)
  - Sea-ice and iceberg rafting cannot be told apart.
* Patterson, M.O., et al. (2014).
  Orbital forcing of the East Antarctic ice sheet during the Pliocene and Early Pleistocene.
  *Nature Geoscience* 7, 841–847.
  [doi:10.1038/ngeo2273](https://doi.org/10.1038/ngeo2273)
  - IRD flux series at U1361.
* Bailey, I., et al. (2013).
  *Quaternary Science Reviews* 75, 181–194.
  - IRD presence alone cannot identify the source ice sheet.
* Ruddiman, W.F. (1977).
  *GSA Bulletin* 88, 1813–1827 (unverified).
* Definitions differ across studies: grain counts above 150 µm, clasts above 2 mm, sand fraction, detrital carbonate,
  CT and X-ray counts.

### Laminated Versus Bioturbated Intervals

* Kemp, A.E.S. (ed.) (1996).
  *Palaeoclimatology and Palaeoceanography from Laminated Sediments*.
  Geological Society Special Publication 116.
* Schimmelmann, A., et al. (2016).
  Varves in marine sediments: a review.
  *Earth-Science Reviews* 159, 215–246.
  [doi:10.1016/j.earscirev.2016.04.009](https://doi.org/10.1016/j.earscirev.2016.04.009)
  - 52 Quaternary marine varved sites; laminated does not automatically mean anoxic.
* Moffitt, S.E., et al. (2015).
  Paleoceanographic insights on recent oxygen minimum zone expansion.
  *PLOS ONE* 10, e0115246.
  [doi:10.1371/journal.pone.0115246](https://doi.org/10.1371/journal.pone.0115246)
  - 35 Pacific cores including ODP 893A, 1017E, 1019E, 1242 and DSDP 480.
* Rohling, E.J., Marino, G., Grant, K.M. (2015).
  Mediterranean climate and oceanography, and the periodic development of anoxic events (sapropels).
  *Earth-Science Reviews* 143, 62–97.
  [doi:10.1016/j.earscirev.2015.01.008](https://doi.org/10.1016/j.earscirev.2015.01.008)
  - With Emeis et al. (2000) on ODP Leg 160 sapropels, the densest dated anoxic-layer set in the archive.
* Behl, R.J., Kennett, J.P. (1996).
  *Nature* 379, 243–246 (unverified).
  - ODP 893 lamination index through Dansgaard-Oeschger cycles.
* Trabucho Alexandre, J., et al. (2010).
  *Paleoceanography* 25, PA4201.
  [doi:10.1029/2010PA001925](https://doi.org/10.1029/2010PA001925)
  - Cretaceous black shale sites, defined by organic carbon rather than lamination.
* Jaccard, S.L., Galbraith, E.D. (2012).
  *Nature Geoscience* 5, 151–156.
  [doi:10.1038/ngeo1352](https://doi.org/10.1038/ngeo1352)

### Turbidites

* Goldfinger, C., et al. (2012).
  USGS Professional Paper 1661-F.
  [doi:10.3133/pp1661F](https://doi.org/10.3133/pp1661F)
  - Cascadia event history from piston and gravity cores.
* Atwater, B.F., et al. (2014).
  Rethinking turbidite paleoseismology along the Cascadia subduction zone.
  *Geology* 42, 827–830.
  [doi:10.1130/G35902.1](https://doi.org/10.1130/G35902.1)
* Nieminski, N.M., et al. (2025).
  Turbidite correlation for paleoseismology.
  *GSA Bulletin* 137, 29–40.
  [doi:10.1130/B37343.1](https://doi.org/10.1130/B37343.1)
  - Few Cascadia core pairs correlate better than random stacked sequences.
* Strasser, M., et al. (2024).
  Japan Trench event stratigraphy: first results from IODP giant piston coring.
  *Marine Geology*.
  [HAL insu-04721119](https://hal.science/insu-04721119)
  - Exp. 386: 29 giant piston cores, 77 event beds; the one paleoseismology expedition in the archive.
* Sumner, E.J., et al. (2013), *Geology* 41, 763–766, [doi:10.1130/G34298.1](https://doi.org/10.1130/G34298.1),
  versus Patton, J.R., et al. (2015), *Geosphere* 11, [doi:10.1130/GES01066.1](https://doi.org/10.1130/GES01066.1)
  - Whether every great earthquake leaves a widespread turbidite.
* Bernhardt, A., et al. (2015).
  *Quaternary Science Reviews* 120, 71–92.
  [doi:10.1016/j.quascirev.2015.04.001](https://doi.org/10.1016/j.quascirev.2015.04.001)
  - Sediment supply, as well as earthquakes, controls turbidite frequency.
* Howarth, J.D., et al. (2021).
  *Nature Geoscience* 14, 161–167.
  [doi:10.1038/s41561-021-00692-6](https://doi.org/10.1038/s41561-021-00692-6)
* Clare, M.A., et al. (2014).
  Distal turbidites reveal a common distribution for large submarine landslide recurrence.
  *Geology* 42, 263–266.
  [doi:10.1130/G35160.1](https://doi.org/10.1130/G35160.1)
  - Uses ODP basin-plain records; ODP 898A (n=665) and 998 (n=1,069) have layer tabulations.
* Rothwell, R.G., et al. (2006).
  *Geological Society Special Publication* 267, 79–98.
  [doi:10.1144/GSL.SP.2006.267.01.06](https://doi.org/10.1144/GSL.SP.2006.267.01.06)
  - XRF-scanner turbidite detection and its artifacts.

## Archive-Wide Syntheses

* Sessa, J.A., Fraass, A.J., LeVay, L.J., Jamson, K.M., Peters, S.E. (2023).
  The extending Ocean Drilling Pursuits (eODP) project.
  *G-Cubed*.
  [doi:10.1029/2022GC010655](https://doi.org/10.1029/2022GC010655)
  - 79,899 lithological units from 1,125 holes, loaded into Macrostrat and the Paleobiology Database.
  - Janus-era lithology was transcribed by hand; shipboard terms were kept and mapped to a hierarchical vocabulary.
  - Code: [eODP/data-processing](https://github.com/eODP/data-processing).
* Childress, L.B., Acton, G.D., Percuoco, V.P., Hastedt, M. (2024).
  The LILY database.
  *G-Cubed* 25, e2023GC011287.
  [doi:10.1029/2023GC011287](https://doi.org/10.1029/2023GC011287)
  - Joins DESClogik lithology to 34M physical-property measurements, 42 expeditions (2009–2019), LIMS only.
  - Ready source of weak labels aligned with physical measurements.
* Open Core Data (Fils, Noren, Lehnert): a linked-data layer over Janus and CSDCO rather than a lithology harmonization.
* DSDP `SCREEN` file: a computer-generated, standardized lithology classification from smear slides
  ([DSDP 1989 documentation](https://epic.awi.de/id/eprint/28907/1/DSD1989k.pdf)).

## Description Consistency

* Classification schemes changed by era:
  - DSDP: JOIDES scheme from 1974, with leg-specific cutoffs.
  - ODP: Mazzullo, Meyer, Kidd (1988), ODP Tech. Note 8, [doi:10.2973/odp.tn.8.1988](https://doi.org/10.2973/odp.tn.8.1988).
  - IODP: modified per expedition; DESClogik from 2009, GEODESC from Exp. 397 (2022).
* Marsaglia, K.M., Milliken, K.L. (2023), IODP Tech. Note 5,
  [doi:10.14379/iodp.tn.5.2023](https://doi.org/10.14379/iodp.tn.5.2023)
  - The 1988 scheme "was increasingly disregarded," reducing consistency.
  - Leg 126 avoided the term "ash" and marked ash beds with an "A" in the structures column, so text search misses them.
* LILY reports that lithology headers varied hole to hole within one expedition before Exp. 339.
* Observer variability:
  - Phillips, S.C., Littler, K. (2022), *Scientific Drilling* 30, 59–74,
    [doi:10.5194/sd-30-59-2022](https://doi.org/10.5194/sd-30-59-2022): smear-slide estimates scatter up to ±25%,
    with shifts tied to individual observers.
  - Lokier, S.W., Al Junaibi, M. (2016), *Sedimentology* 63: 22–131 names for one carbonate sample.
  - No study quantifies inter-observer agreement on ocean drilling VCDs themselves.

## Data Access

* JR operations ended with Exp. 403 (June–August 2024); the JRSO award ended 30 September 2024.
  NSF set about five years for publication and data wind-down.
* IODP³ began 1 January 2025 under ECORD and Japan, using Chikyu and mission-specific platforms.
  SPARC expeditions (505S, 506S) work only from legacy cores and data.
* US coordination moved to SODCO (TAMU and LDEO); no funded US replacement vessel was found.
* JR laboratory instruments now sit at the Gulf Coast Repository, which still scans legacy cores.
* Sources:
  - [LORE](https://web.iodp.tamu.edu/LORE/): live; Exps. 301, 312, and 317–403.
  - Janus: ODP Legs 100–210 and IODP Exps. 302–311; the root returned 403, so specific query pages should be tested.
  - DSDP: Initial Reports on deepseadrilling.org and [Zenodo](https://zenodo.org/communities/iodp), plus structured
    per-hole data (VCDs, smear slides, GRAPE) from the 1989 CD-ROM.
    NCEI DSDP files are unavailable as of July 2026; a mirror exists.
  - [Globus](https://iodp.tamu.edu/database/globus.html) collections `IODP_GUEST`, `ODP_GUEST`, `DSDP_GUEST`:
    bulk high-resolution images, free account, roughly 200 GB–1 TB per expedition.
  - Zenodo records titled "IODP Expedition N Section-half images" and "… Visual core description", CC BY 4.0;
    [list of migrated expeditions](https://iodp.tamu.edu/database/zenodo.html).
  - MSP and Chikyu data at [PANGAEA](https://iodp.pangaea.de/) and JAMSTEC rather than LORE.
* Licensing: IODP publications and photos are CC BY 4.0; whether Globus and LORE images carry an explicit license is
  unverified.
* Scale: about 490 km of core in the three repositories, an upper bound of roughly 330,000 sections.
  No official section or image count was found.

## Imaging Regimes

* DSDP (1968–1983): film; close-ups from Leg 46.
  Low-resolution whole-core photos survive as 300 dpi PDFs.
* ODP: black-and-white and color film, then the Geotek line-scan Digital Imaging System from Legs 198/199–202
  (2001–2002), stored as MrSID at about 100 px/cm.
  Calibrated with a dark-current reading and white tile.
* IODP Exps. 301–312 (2004–2007): whole-core photos.
* JR after the 2009 refit: Section Half Imaging Logger (SHIL), TIFF with grayscale card and ruler,
  10 or 20 lines/mm depending on expedition.
  No documented color profile beyond the card.
* Chikyu: X-ray CT, which can be unwrapped to 2D images.
* Murton, Crowhurst (2019), *Quaternary Research* 93, 267–283,
  [doi:10.1017/qua.2019.59](https://doi.org/10.1017/qua.2019.59): cross-calibrates CIELAB between archive photographs
  and line-scans; L* is most affected by lighting and moisture.

## Implications for the Brief

The brief should reframe tephra as auditing and extending VOLCORE, covering post-Exp. 381 expeditions, ashy and thin
layers, consistent criteria, and probabilities in place of hard labels.
VOLCORE, together with the Mahony et al. (2014) error rates, should be the first test's reference, so that the
bar is the human false-positive and false-negative rates rather than perfect agreement.
The three types that lack archive-wide catalogs (IRD, lamination, turbidites) should lead as the novel contribution, and
basin-plain turbidite frequency should replace turbidite paleoseismology as the scientific target.

Because RGB alone is unproven for tephra, magnetic susceptibility, GRA density, and natural gamma tracks should be
added beside the images, and drilling artifacts (pipe metal, disturbance, voids) should be added as negative classes.
All scoring should be stratified by imaging regime, with whole expeditions held out, and overlap with IODP³ SIGNALS
should be checked before committing.

Candidate validation sets:

* Tephra: VOLCORE; Exp. 145 re-counts
* IRD: Jasper et al. (Exp. 382); Patterson et al. (U1361); Hodell et al. (U1308)
* Lamination: ODP Leg 160 sapropels; ODP 893; Moffitt et al. sites
* Turbidites: ODP 898A and 998 tabulations; Exp. 386 event beds
* General: LILY joined to physical properties
