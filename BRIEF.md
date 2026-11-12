# Event Layers in the Scientific Ocean Drilling Core Archive

An idea note, recorded on 12 November 2026, for a standalone project to be picked up by a new agent.
Nothing has been built yet.
Facts marked "to verify" were recalled rather than checked; check them before relying on them.

## Question

Can a multimodal decision model, asked one fixed set of questions about every core section in the scientific ocean
drilling archive (DSDP, ODP, and IODP), produce consistent global catalogs of event layers that match expert core
descriptions and shipboard physical measurements well enough to be used as scientific records?

The event layers of interest are:

* Volcanic ash (tephra) layers, toward a global history of explosive volcanism.
* Ice-rafted debris, toward the timing of ice-sheet instability.
* Laminated versus bioturbated (burrowed) intervals, toward where and when the seafloor lacked oxygen.
* Turbidites, toward sediment-flow histories and, on active margins, records of past earthquakes.

Each currently exists only as regional compilations built with different criteria by different shipboard teams.

## Why Now

* Gemini Decision 1 (Google, launched 11 November 2026, model id `gemini-decision-1`) reads images, video, audio,
  and PDFs, up to about 256K tokens per request.
  It answers up to 1,000 typed questions per input (yes/no, single choice, or rubric rating) with calibrated
  probabilities and no generated text.
  It needs no task-specific training, so one question set can be applied across five decades of
  heterogeneous imagery.
* Calibrated probabilities, rather than hard labels, let counts and frequencies of layers carry their uncertainty
  into any downstream record.
* The archive is close to fixed: the JOIDES Resolution's US-funded operations ended in 2024 (to verify), so a
  consistent reanalysis of the legacy collection is well timed.
* Older expedition reports are PDFs, which the model reads directly.

## Prior Work Found (Web Search, 12 November 2026)

* Convolutional neural networks classify lithology from drill-core photographs at 93-99% accuracy.
  Each is trained on labeled photographs from its own mining or reservoir site.
  Examples: Alzubaidi et al. (CNN lithology from core trays), Fu et al. 2022 (PLOS ONE), a 2025 multi-input
  visible and ultraviolet study (Natural Resources Research), and a 2026 weakly supervised workflow
  (Computers & Geosciences).
* An IODP data report released high-resolution imaging of hard-rock cores from the South Atlantic Transect
  (Expeditions 390C, 395E, 390, 393), described by its authors as the first such dataset generated for machine
  learning.
* The search did not find any work classifying event layers consistently across the whole ocean drilling
  archive.
  Do a proper literature check before committing, including tephra databases, ice-rafted debris compilations,
  and turbidite paleoseismology (for instance the Cascadia work of Goldfinger and colleagues; to verify).

## Data (All To Verify)

* IODP core images and visual core descriptions from the JOIDES Resolution LIMS database and its reporting
  interface (LORE).
* ODP-era images and descriptions in the Janus database.
* DSDP core photographs and descriptions, likely as scanned PDFs in the Initial Reports.
* Shipboard physical properties for objective checks: magnetic susceptibility, natural gamma radiation, and color
  reflectance.
* Core images from other platforms (for instance Chikyu and mission-specific platforms), if accessible.

## Validation

Score the model against two kinds of reference, so it is not judged only on agreement with human labels.

* **Expert labels.**
  Visual core descriptions, and published tephra and ice-rafted debris layer lists for selected sites.
  Report agreement and calibration (reliability diagrams and Brier score), not accuracy alone.
* **Physical measurements.**
  Ash layers commonly show as magnetic susceptibility peaks, and lithology changes show in natural gamma radiation
  and color reflectance (to verify per layer type).
  Test whether the model's probabilities track these measurements in sections the model did not see labeled.

Hold out whole expeditions, not core sections, when estimating skill, because neighboring sections from one hole
are not independent.

## First Test (One To Two Days)

1. Pick one well-described IODP expedition with known ash layers and high-quality line-scan images.
2. Fix the rendering in advance (image resolution, section length per request, color handling) and the question
   wording, and record both.
3. Ask, per interval, whether an ash layer is present, its approximate thickness class, and the dominant lithology.
4. Score agreement with the visual core description and with magnetic susceptibility peaks.
5. Decide go or no-go on whether calibration and agreement are good enough to scale to the archive.

## Risks

* **Calibration in this domain.**
  Google's calibration claims come from general benchmarks, not core imagery.
* **Imaging changes over time.**
  Film photographs, digital photographs, and line scans differ in color and resolution, so a shift in layer
  frequency could come from a change of imaging rather than geology.
  Every catalog needs a check that results do not jump at a change of imaging system or expedition era.
* **Inconsistent reference labels.**
  Visual core descriptions vary by team and era, which is part of the motivation but also limits them as ground
  truth.
* **Rendering and question wording.**
  Both can change the answers, so fix them before scoring and report any change.
* **Access and cost.**
  The Decisions API needs a Google API key and sends imagery to an external service.
  The study lead decides on both before any call is made.
* **Vendor model.**
  The model is new and closed; pin the model version and record it with every result.

## Possible Extensions

* Onshore core repositories (for instance the USGS Core Research Center and national geological survey
  collections; to verify) for lithology, fracture density, and alteration logging.
* Outcrop photograph archives, for the same event-layer questions on land.
* Comparison against a CNN trained on a subset of expert labels, to show what a training-free model gains or loses.

## Sources

* [Gemini Decisions API announcement (Google blog)](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/)
* [Alzubaidi et al.: automated lithology classification from drill core images using CNNs](https://www.researchgate.net/publication/346732584_Automated_lithology_classification_from_drill_core_images_using_convolutional_neural_networks)
* [Fu et al. 2022, PLOS ONE: deep learning based lithology classification of drill core images](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9249224/)
* [Automatic lithology classification of whole core images (Natural Resources Research, 2025)](https://link.springer.com/article/10.1007/s11053-025-10543-5)
* [Automated classification of drill core photographs (Computers & Geosciences, 2026)](https://www.sciencedirect.com/science/article/pii/S0098300426000531)
* [IODP data report: high-resolution imaging of South Atlantic Transect hard-rock cores](https://www.researchgate.net/publication/380320350_Data_report_high-resolution_digital_imaging_of_whole-round_hard_rocks_collected_during_IODP_Expeditions_390C_395E_390_and_393_South_Atlantic_Transect_using_a_DMT_CoreScan3)
