# Event Layers in the Scientific Ocean Drilling Core Archive

This idea note, recorded on 12 November 2026 and revised the same day after a literature review, describes a standalone
project to be picked up by a new agent; nothing has been built yet.
Sources and details are in [LIT_REVIEW.md](LIT_REVIEW.md), and facts marked "to verify" were recalled rather than
checked, so they should be checked before anyone relies on them.

## Question

Can a multimodal decision model, asked one fixed set of questions about every core section in the scientific ocean
drilling archive (DSDP, ODP, and IODP), produce consistent global catalogs of event layers that match expert core
descriptions and shipboard physical measurements well enough to be used as scientific records?

The event layers of interest are:

* Ice-rafted debris, toward the timing of ice-sheet instability.
* Laminated versus bioturbated (burrowed) intervals, toward where and when the seafloor lacked oxygen.
* Turbidites, toward basin-plain sediment-flow frequency through time.
* Volcanic ash (tephra) layers, toward a consistent and extended global record of explosive volcanism.

The first three have no archive-wide catalog and exist only as regional, period-specific syntheses built with
different criteria (for instance, IRD defined by grain counts, clast size, sand fraction, detrital carbonate, or CT
counts), so these three are the project's main new contribution.

Tephra already has one: VOLCORE (Mahony et al. 2020) lists 34,696 visible tephra layers from DSDP through IODP
Exp. 381, compiled by hand from visual core descriptions.
For tephra, the project therefore audits and extends VOLCORE rather than building a first catalog, adding:

* Expeditions after Exp. 381
* Thin and "ashy" layers that VOLCORE excludes (it counts only layers above 25% tephra)
* One set of criteria applied to every expedition
* Probabilities in place of hard labels

## Why Now

Gemini Decision 1 (Google, launched 11 November 2026, model id `gemini-decision-1`) reads text, images, audio, video,
and PDFs, up to 256K tokens per request, and answers up to 1,000 typed questions per input (yes/no, single choice, or
ordered rubric) with probabilities and no generated text.
Because it needs no task-specific training, one question set can be applied across five decades of heterogeneous
imagery.
Its pricing is $0.10 per million input tokens with free output, and the shared input is billed once per request, which
suits one section image with many questions.
Calibrated probabilities, rather than hard labels, let counts and frequencies of layers carry their uncertainty into any
downstream record.

The archive is also close to fixed.
JOIDES Resolution operations ended with Exp. 403 in August 2024, and the US operator's award ended 30 September 2024,
while IODP³ continues with Chikyu and mission-specific platforms, and its SPARC expeditions work from legacy cores.
The data are newly easy to reach in bulk, with section-half images on Globus and per-expedition Zenodo records under
CC BY 4.0.
Furthermore, no study has classified event layers across the whole archive with any method, and none has applied a
zero-shot or vision-language model to sediment core imagery.

## Prior Work

Jasper et al. (2024) is the closest precedent: a supervised CNN counts IRD on shipboard X-ray images from one expedition
(Exp. 382), giving a 3.3 Myr record at human-level accuracy.
The project's novelty should be stated against this study, as training-free, archive-wide, covering several layer
types, and calibrated.
Kikuchi and Naruse (2024) segment bioturbation with a CNN on standard JR section-half images, the same image type this
project uses, whereas automatic tephra detection to date has used hyperspectral, XRF, or magnetic susceptibility data
rather than RGB images.
Supervised core-image classifiers report 88–99% accuracy in-domain but drop sharply under distribution shift (for
instance, from about 93% to 74% mAP in Abdlmutalib et al. 2025).
IODP³ Exp. 506S (SIGNALS) plans deep-learning segmentation of legacy North Atlantic line-scan images, so overlap and
possible collaboration should be checked before committing.

Archive-wide description syntheses already exist and can supply labels:

* eODP (Sessa et al. 2023): 79,899 lithological units from 1,125 holes, in Macrostrat.
* LILY (Childress et al. 2024): DESClogik lithology joined to 34M physical-property measurements, 42 expeditions.

## Data

* IODP (JR, Exps. 301, 312, 317–403): images and descriptions in LIMS through the
  [LORE](https://web.iodp.tamu.edu/LORE/) interface, which is still live.
  Section Half Imaging Logger (SHIL) line-scans are TIFF with a grayscale card, at 10 or 20 lines/mm depending on
  expedition.
* ODP (Legs 100–210) and IODP Exps. 302–311: Janus database; line-scan images from about Leg 198 onward as MrSID at
  about 100 px/cm, and film photographs before that.
* DSDP (Legs 1–96): Initial Reports PDFs on deepseadrilling.org and Zenodo, plus structured per-hole data (visual core
  descriptions, smear slides, GRAPE density, and the standardized `SCREEN` lithology file).
* Bulk access: Globus collections `IODP_GUEST`, `ODP_GUEST`, and `DSDP_GUEST` (free account, roughly
  200 GB–1 TB per expedition), and Zenodo records "IODP Expedition N Section-half images" and
  "IODP Expedition N Visual core description" under CC BY 4.0.
* Shipboard physical properties for objective checks: magnetic susceptibility, GRA density, natural gamma radiation,
  and color reflectance.
* Chikyu and mission-specific platform data are at JAMSTEC and PANGAEA rather than LORE, and Chikyu X-ray CT can be
  unwrapped into 2D images.
* Scale: about 490 km of core across the three repositories, an upper bound of roughly 330,000 sections.
  No official section or image count exists (to verify with the repositories).
* Licensing: whether Globus and LORE images carry an explicit license is not stated (to verify).

## Validation

The model should be scored against three kinds of reference, so that it is not judged only on agreement with human
labels.

* **Expert labels.**
  Visual core descriptions and published layer lists, for which both agreement and calibration (reliability diagrams
  and Brier score) should be reported, rather than accuracy alone.
* **The measured human error rate.**
  For tephra, shipboard descriptions have about 19% false positives and 10% missed layers (Mahony et al. 2014).
  A model within or below that error is competitive with the existing record, so the bar is the human error rate
  rather than perfect agreement with descriptions.
* **Physical measurements.**
  These test whether the model's probabilities track physical signatures in sections the model did not see labeled.
  - Tephra: magnetic susceptibility peaks for mafic ash; GRA density for both mafic and felsic ash, since felsic ash
    often has low susceptibility.
  - Turbidites: magnetic susceptibility, density, and XRF ratios where available.
  - IRD: XRF Ca/Sr and Si/Sr at sites with scanner data; CT counts where available.
  - Lithology changes: natural gamma radiation and color reflectance.

Skill should be estimated by holding out whole expeditions rather than core sections, because neighboring sections from
one hole are not independent, and every metric should be reported separately for each imaging regime (film, ODP
line-scan, SHIL line-scan, CT).

Candidate reference sets:

* Tephra: VOLCORE; ODP Leg 145 counts and their later revisions
* IRD: Jasper et al. (Exp. 382); Patterson et al. 2014 (U1361); Hodell et al. 2008 (U1308)
* Laminated versus bioturbated: ODP Leg 160 Mediterranean sapropels; ODP Site 893 (Santa Barbara Basin); Pacific
  oxygen-minimum-zone sites from Moffitt et al. 2015
* Turbidites: ODP 898A and 998 layer tabulations; Exp. 386 (Japan Trench) event beds
* General: LILY lithology joined to physical properties

## First Test (One to Two Days)

1. Pick one SHIL-era IODP expedition after Exp. 381, or one in VOLCORE with dense tephra, that has high-quality
   line-scan images and magnetic susceptibility and GRA density data.
2. Fix the rendering in advance (image resolution, section length per request, color handling), the question
   wording, and how physical-property tracks are supplied (for instance as a plotted strip beside the image), and
   record all three.
3. Ask, per interval:
   - Is an ash layer present?
   - Its approximate thickness class
   - The dominant lithology
   - Is a drilling artifact present (disturbance, void, or foreign material)?
4. Score agreement with VOLCORE or the visual core description against the 19% and 10% human error rates, and score
   probabilities against magnetic susceptibility and density peaks.
5. Run once with images only and once with images plus physical-property tracks, to measure what RGB alone can do.
6. Decide go or no-go on whether calibration and agreement are good enough to scale to the archive.

## Risks

* **Calibration in this domain.**
  Google's calibration claims come from general benchmarks and hold in expectation over its training distribution
  rather than on core imagery, so calibration should be measured and will likely need recalibration.
* **Tephra from RGB alone is unproven.**
  Prior automatic detection used hyperspectral, XRF, or magnetic data, and felsic ash can be faint in images and weak
  in magnetic susceptibility.
* **Invisible volcanic input.**
  Dispersed ash makes up 30–40 wt% of some sediments with no visible layer, so any visual catalog undercounts volcanic
  input, and claims must be limited to discrete layers.
* **Drilling artifacts.**
  In legacy cores, drill-pipe metal flakes mimic IRD (Auer et al. 2025), and rotary drilling disturbance mimics or
  destroys layering, so artifacts should be treated as an explicit class.
* **Interpretation limits.**
  Laminated does not always mean anoxic (Schimmelmann et al. 2016), and IRD presence does not identify the source ice
  sheet or separate sea ice from icebergs.
  Turbidite frequency reflects sediment supply as well as earthquakes; the project does not attempt turbidite
  paleoseismology, whose main dispute is correlation between cores, and most of whose records come from piston cores
  outside this archive.
* **Imaging changes over time.**
  The archive spans at least four imaging regimes with different color and resolution.
  A shift in layer frequency could come from a change of imaging rather than geology, so every catalog needs a check
  that results do not jump at a change of imaging system or expedition era.
* **Inconsistent reference labels.**
  Classification schemes changed by era (DSDP 1974, ODP 1988, per-expedition IODP templates, GEODESC from Exp. 397).
  Some legs avoided the term "ash" (for instance, Leg 126 marked ash beds only with "A"), so text-derived labels miss
  layers.
  This inconsistency is part of the motivation, but it also limits labels as ground truth.
* **Rendering and question wording.**
  Both can change the answers, so they should be fixed before scoring, and any change should be reported.
* **Access and cost.**
  The Decisions API needs a Google API key and sends imagery to an external service, and the study lead decides on
  both before any call is made.
* **Vendor model.**
  The model is new and closed, so the model version should be pinned and recorded with every result.
* **Overlap.**
  IODP³ SIGNALS works on legacy core imagery, so its scope should be checked before committing.

## Possible Extensions

* Onshore core repositories (for instance the USGS Core Research Center and national geological survey
  collections; to verify) for lithology, fracture density, and alteration logging.
* Outcrop photograph archives, for the same event-layer questions on land.
* Comparison against a CNN trained on a subset of expert labels, such as the Jasper et al. IRD model, to show what a
  training-free model gains or loses.
* Chikyu X-ray CT, unwrapped to 2D, as an additional input for bioturbation and IRD.

## Sources

* [LIT_REVIEW.md](LIT_REVIEW.md) for the full reference list
* [Gemini Decisions API announcement (Google blog)](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/)
* [Mahony et al. 2020, VOLCORE (Scientific Data)](https://doi.org/10.1038/s41597-020-00673-1)
* [Mahony et al. 2014, uncertainties in marine ash layer records (Marine Geology)](https://doi.org/10.1016/j.margeo.2014.08.010)
* [Jasper et al. 2024, IRD quantified by machine learning (Paleoceanography and Paleoclimatology)](https://doi.org/10.1029/2024PA004897)
* [Childress et al. 2024, LILY database (G-Cubed)](https://doi.org/10.1029/2023GC011287)
* [Sessa et al. 2023, eODP (G-Cubed)](https://doi.org/10.1029/2022GC010655)
* [IODP Globus image collections](https://iodp.tamu.edu/database/globus.html)
