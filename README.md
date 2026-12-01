# WES — A Staged Solar Energy System for the Wootton Farm

**An editable farm-energy concept, an auditable three-option appraisal, and a reproducible photovoltaic thermal-inspection experiment.**

WES connects a 6 kWp rooftop solar design to the actual services a farm needs: household electricity, hot water, pumping and two outbuildings. It compares efficiency plus grid supply, efficiency plus solar, and efficiency plus solar with storage. Computer vision supports the maintenance layer by screening infrared module crops and showing the image regions that influence each prediction.

**中文简介：** 本仓库开放项目的四套 Blender 模型、参数化建模脚本、光伏红外缺陷分类与 Grad-CAM 实验、能源与经济评价公式、计算工作簿、预测结果及数据来源。推荐方案为 **方案 2 / B：能效改造 + 6 kWp 光伏，预留储能接口**。模型和能源结果属于设计阶段的概念与情景分析；红外实验使用公开数据集的实拍组件图像。

![Procedural WES farm scene](docs/figures/site-overview.png)

*Procedural Blender scene: residence, twelve PV modules, two sheds, water services and an accessible equipment yard. Geometry and landscape communicate the proposed design; they are not a cadastral survey.*

## Contents

- [What is released](#what-is-released)
- [Quick start](#quick-start)
- [System and three design options](#system-and-three-design-options)
- [Blender models and drawings](#blender-models-and-drawings)
- [Computer vision: purpose, method and results](#computer-vision-purpose-method-and-results)
- [Energy, economics and sustainability](#energy-economics-and-sustainability)
- [Data sources and provenance](#data-sources-and-provenance)
- [Repository map](#repository-map)
- [Reproduction and verification](#reproduction-and-verification)
- [Licensing](#licensing)
- [Team and citation](#team-and-citation)

## Interactive inspection workbench

[`apps/pv-inspector/`](apps/pv-inspector/) contains the Blender-inspired browser application: upload images, draw component regions, split a grid, run batch classification, compare Grad-CAM/edge views and export JSON/CSV/PNG. Its original CNN weights run directly in a Web Worker; user images stay in browser memory. No backend or API key is required. The classifier accepts grayscale infrared component crops; visible-light/color inputs remain preview-only.

```bash
python3 -m http.server 4173 --bind 127.0.0.1 --directory apps/pv-inspector/dist
node apps/pv-inspector/tests/inference.test.mjs
```

Then open `http://127.0.0.1:4173`. Six real held-out examples are included, with the upstream licence. The JavaScript port matches the original probabilities and Grad-CAM maps to within 1e-6 on these examples. See [the workbench guide](apps/pv-inspector/README.md) for controls, input limits, formulas and reproduction.

## What is released

| Component | Included material | Entry point |
|---|---|---|
| Editable 3D models | Four `.blend` files; procedural geometry, materials, landscape and cameras | [`blender/`](blender/) |
| Technical drawings | Shared-geometry orthographic views, service plan, side elevation and local details | [`blender/scripts/draw_model.py`](blender/scripts/draw_model.py) |
| Thermal CV | Training, inference, Grad-CAM, logistic baseline and deletion diagnostics | [`cv/`](cv/) |
| Trained weights | Released 17,129-parameter CNN checkpoint | [`cv/ir_model.pt`](cv/ir_model.pt) |
| Experiment evidence | 3,301 test predictions, confusion metrics, examples and ablation ledgers | [`cv/metrics.json`](cv/metrics.json) |
| Energy appraisal | Formula-bearing workbook, explicit JSON inputs, CSV tables and Python reproduction | [`energy/`](energy/) |
| Methods and provenance | Equations, source links, download hashes, licence boundaries and references | [`docs/`](docs/), [`data/sources.json`](data/sources.json) |

The public package focuses on reusable research and design assets. Lecture slides, assessment briefs, the original course-distributed household trace, licensed IWEC weather files, third-party paper PDFs/figures and presentation portraits are not bundled. Their relevant provenance is recorded in the source documentation.

## Quick start

### 1. Get the project

```bash
git clone https://github.com/huangjinghui317-art/WES-a-staged-solar-energy-system-for-the-Wootton-farm.git
cd WES-a-staged-solar-energy-system-for-the-Wootton-farm
```

### 2. Open a Blender model

Open [`blender/WES_A3A_Farm_Scene.blend`](blender/WES_A3A_Farm_Scene.blend) in Blender. The release was checked with **Blender 5.1.2**. Press **Numpad 0** to enter the active camera; choose one of the three capture cameras for a new view. All scene assets are procedural; no external texture pack is needed.

For a black-and-white technical assembly, open `WES_A3A_Detailed_Concept.blend`. See [the Blender guide](blender/README.md) for all models, cameras, collections and rebuild commands.

### 3. Reproduce the energy comparison without installing packages

```bash
python3 energy/reproduce.py
python3 scripts/check_release.py
```

The first command writes annual balances, three-option summaries and nine suboption scores to `energy/generated/`. It checks its lifecycle-cost and climate results against the released workbook values. The second checks the published experiment ledgers, formulas and file hashes.

### 4. Generate figures or run the CV model

Use a Python 3.11–3.13 virtual environment. PyTorch is separate from Blender's Python interpreter.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Regenerate original result and energy figures from the released ledgers.
python cv/plots.py energy/Group2_WES_A3A_Calculations.xlsx generated/figures
python cv/plates_v5.py energy/Group2_WES_A3A_Calculations.xlsx generated/figures
python blender/scripts/draw_model.py generated/drawings

# Download the exact upstream dataset archive, with SHA-256 verification.
python data/download_infrared.py

# Retrain and then run the fixed-model diagnostics.
python cv/experiment.py
python cv/extra_analysis.py

# Predict a rectified single-module thermal crop; export a Grad-CAM array.
python cv/infer.py path/to/module.jpg --heatmap generated/module_cam.npy
```

Retraining overwrites the experiment outputs in `cv/`. Keep a clean clone or copy the released results before experimenting. Hardware and library versions can affect training; the released prediction ledgers are the exact basis of the reported numbers.

## System and three design options

WES first reduces the common service demand, then compares supply systems over the same ten-year boundary. The concept uses twelve 500 W modules, two six-module strings, a 4.8 kW AC stage, scheduled heat-pump water heating and provision for later storage. Module IDs **A01–A06 / B01–B06** connect the model, inspection record and maintenance decision.

| Design | Physical scope | Design role |
|---|---|---|
| **1 / A — Grid + efficiency** | Common connection, distribution and efficiency measures | Lower initial investment; reference case |
| **2 / B — Solar + efficiency** | A plus 6 kWp PV and local scheduling/controls | Base recommendation: retain direct daytime solar value |
| **3 / C — Solar + battery** | B plus 5 kWh storage and an essential-load interface | Additional import reduction and reserved outage service |

![Shared-geometry technical assembly](docs/figures/model_iso.png)

The site layout keeps electrical access, water services and a possible storage location legible. The staged design supports a later battery decision using measured essential loads and outage needs rather than installing storage solely to improve an annual energy total.

## Blender models and drawings

| File | What it contains |
|---|---|
| [`WES_A3A_Farm_Scene.blend`](blender/WES_A3A_Farm_Scene.blend) | Detailed rural scene: buildings, module cell patterns, rails, cabinets, tanks, pipes, vegetation, procedural materials and three perspective cameras |
| [`WES_A3A_Detailed_Concept.blend`](blender/WES_A3A_Detailed_Concept.blend) | Engineering concept with named device collections, service routes and four orthographic cameras |
| [`WES_Roof_Detail.blend`](blender/WES_Roof_Detail.blend) | Roof/PV assembly and an exploded mounting cutaway |
| [`WES_Eight_Time_Scenes.blend`](blender/WES_Eight_Time_Scenes.blend) | Eight matched solar-time scenarios, synthetic horizon and hemispherical survey camera |

The shared [`geometry.py`](blender/scripts/geometry.py) defines building envelopes, PV modules and route vertices in metres. Both the Blender engineering scene and vector drawings use this source, making changes traceable between 3D and 2D outputs.

The eight time scenes illustrate changing sun direction and visibility on an idealised equinox at latitude 32.32° S. Their times are **local apparent solar time**, not NSW clock time. Brightness is illustrative, and the obstruction horizon is synthetic. These visual scenarios are separate from the infrared classifier's training data and from the A2 annual weather/energy model.

## Computer vision: purpose, method and results

### What vision does for the energy system

The CV module answers a maintenance question: **which inspected PV modules deserve closer review, and what thermal pattern supports the flag?** It classifies rectified infrared crops, produces a screening score and visualises class evidence. A flagged crop can be joined to a module ID and checked against repeat images, operating conditions and string readings before maintenance.

This makes the maintenance layer relevant to energy: persistent hotspots, bypass-diode patterns or offline modules can indicate lost generation or a need for investigation. Recoverable energy is valued differently when it replaces imports or would otherwise be exported. The project connects screening to this service decision; it does not treat a heatmap as a measured energy-loss estimate.

### Research foundation and actual implementation

- **Corley et al., CVPR Workshops 2025 (PBVS)** motivates airborne infrared inspection, georeferencing and module-level health monitoring. [Official paper](https://openaccess.thecvf.com/content/CVPR2025W/PBVS/papers/Corley_Aerial_Infrared_Health_Monitoring_of_Solar_Photovoltaic_Farms_at_Scale_CVPRW_2025_paper.pdf).
- **Raptor Maps InfraredSolarModules** supplies the actual real-world thermal crops used here. [Dataset and licence](https://github.com/RaptorMaps/InfraredSolarModules).
- **Selvaraju et al., ICCV 2017** supplies the Grad-CAM explanation method. [Official paper](https://openaccess.thecvf.com/content_ICCV_2017/html/Selvaraju_Grad-CAM_Visual_Explanations_ICCV_2017_paper.html).

The released classifier is an independent compact baseline. It is not Corley's original implementation, a reproduction on Corley's site-scale dataset, or a claim of state-of-the-art performance. In this repository, classification and explanation are implemented; full-image detection, pixel segmentation and thermal radiometry are future extensions.

### Architecture and evaluation protocol

1. Convert to grayscale and portrait orientation: **1 × 40 × 24** tensor; retain source module IDs.
2. Construct 64-bit horizontal dHash groups from 9 × 8 thumbnails. Use six `StratifiedGroupKFold` folds with seed 25; folds 0/1 are test/validation and the remaining four are training.
3. Train `Conv-BN-ReLU` blocks with channels **1 → 12 → 24 → 24 → 40**, pooling after the first and third convolutions. The final feature map is **40 × 10 × 6**.
4. Concatenate global mean and max pooling; apply dropout 0.10 and an 80 → 5 linear head.
5. Use AdamW for 16 epochs, batch 192, weighted cross-entropy and a cosine learning-rate schedule. Select the checkpoint by validation macro-F1 and the screen threshold by validation balanced accuracy.
6. Evaluate once on the held-out ledger and compare with pooled-pixel logistic regression. Check Grad-CAM with equal-area high/low-evidence deletion controls.

| Split / model detail | Released value |
|---|---:|
| Dataset records / shared-hash groups | 20,000 / 16,638 |
| Training / validation / test crops | 13,631 / 3,068 / 3,301 |
| Groups | Nominal; Hot cell; Diode; Offline; Other |
| Parameters / selected epoch | 17,129 / 16 |
| Screening rule | `1 − p(Nominal) ≥ 0.58` |

Exact dHash grouping limits identical-signature sharing across splits. It is not site-level separation or exhaustive near-duplicate detection. The public module crops do not supply the independent site identities needed for a site-held-out deployment claim.

### Released results

| Metric | Compact CNN | Pooled-pixel logistic baseline |
|---|---:|---:|
| Five-group accuracy | **80.34%** | 58.98% |
| Macro-F1 | **0.7292** | 0.3778 |
| Binary anomaly ROC-AUC | **0.9570** | 0.7441 |
| Binary average precision | **0.9595** | 0.7691 |
| Binary Brier score ↓ | **0.0779** | 0.2052 |

At the validation-selected threshold, the CNN gives **TP 1,396; FN 210; FP 116; TN 1,579**: sensitivity **86.92%**, specificity **93.16%**, and **1,512 / 3,301 = 45.80%** of crops flagged for review. This flag rate describes the benchmark, not the expected prevalence at the Wootton farm.

![Real infrared crops and Grad-CAM overlays](docs/figures/evidence_overlays.png)

*Representative held-out examples retain sample IDs and include a missed anomaly. The upper image evidence comes from public real infrared crops; model maps are interpolated visual explanations, not extra spatial measurements.*

![Eight class-evidence maps](docs/figures/attention_grid.png)

*Eight normalised positive Grad-CAM maps, a–h. A dark-blue–cyan–yellow–red scale shows increasing relative class evidence; each map is independently normalised. The colour is not temperature and the map boundary is not a segmentation mask. Example IDs and labels are documented in [`docs/cv-methods.md`](docs/cv-methods.md).*

## Energy, economics and sustainability

The original spreadsheet remains editable. [`energy/formulas.json`](energy/formulas.json) also exposes every formula cell by worksheet and coordinate, while [`energy/tables/`](energy/tables/) contains readable cached-value exports. [`energy/inputs.json`](energy/inputs.json) supplies the explicit inputs for the standard-library reproduction script.

| Indicator | A: grid | B: solar | C: solar + battery |
|---|---:|---:|---:|
| Initial capital, AUD | 19,500 | 27,000 | 34,000 |
| Year-one imports, MWh | 10.057 | 6.013 | 4.953 |
| Ten-year present cost, AUD | 50,833 | **46,503** | 52,059 |
| Screening climate impact, t CO₂e | 79.44 | 54.29 | **47.24** |
| Initial reserved backup at 0.3 kW, h | 0 | 0 | **3.16** |
| Indicative delivery, weeks | **4** | 6 | 8 |

Common efficient service demand is **10.057 MWh/year**; base PV yield is **8.251 MWh/year**. Base tariffs are planning inputs of AUD 0.35/kWh import and 0.05/kWh export, with AUD 438/year supply and a 5% real discount rate. These are the appraisal assumptions, not live quotations.

Each family has three procurement cases: base capital, +10% capital and +15% capital. The six-criterion screen uses weights **cost 0.35, climate 0.20, capital 0.10, imports 0.10, delivery 0.15, reserve 0.10**. Case **2.1 / B-base** ranks first with a score of **0.723**. These are explicit quotation-risk sensitivities with unchanged equipment scope; they are not nine independently tested technologies. The best score supports the project recommendation under the stated weights.

Sustainability is treated across several connected decisions:

- **Climate:** compare common service boundaries; show both the fixed 0.78 kg CO₂e/kWh grid convention and the scenario declining to 0.30 in year ten.
- **Economics:** retain connection, efficiency, controls, purchases, export credits and O&M; compare discounted lifecycle cost and downside sensitivities.
- **Materials:** retain access for repair, replaceable equipment and a later recovery/take-back route.
- **Water and people:** preserve pumping and hot-water service, manual override, maintainable clearances and a commissioning/handover record.
- **Staging:** install solar first where the base appraisal supports it; reconsider storage against measured essential loads and an explicit outage requirement.

Equations for annual reconstruction, cost, carbon, reserve, thermal/pump sizing, weighted scoring, screening and Grad-CAM are collected in [`docs/formulas.md`](docs/formulas.md). The annual reconstruction preserves the available A2 aggregate results; it is not a new 8,760-hour dispatch run. Climate totals are a screening inventory with grouped equipment allowances, not a complete certified LCA.

## Data sources and provenance

| Source | Used for | Availability in this release |
|---|---|---|
| [Raptor Maps InfraredSolarModules](https://github.com/RaptorMaps/InfraredSolarModules) | Real infrared module crops and 12 original labels | Pinned download script; selected attributed crops/maps and derived results; upstream MIT notice retained |
| [Corley et al., CVPRW 2025](https://openaccess.thecvf.com/content/CVPR2025W/PBVS/papers/Corley_Aerial_Infrared_Health_Monitoring_of_Solar_Photovoltaic_Farms_at_Scale_CVPRW_2025_paper.pdf) | Site-scale inspection research and design motivation | Official source link and citation; paper images/PDF excluded |
| A2 project report / embedded chart workbooks | Monthly load, PV, imports/exports, capital and appraisal basis | Derived aggregates and attribution; original course materials excluded |
| Course-distributed household workbook, Jul 2010–Jun 2011 | Historical household baseline used in A2 | Aggregate 9,199.989 kWh/year retained; raw household trace excluded |
| [EnergyPlus Sydney IWEC, WMO 947670](https://energyplus.net/weather) | Historical weather basis used in A2 | Station/source recorded; licensed weather file excluded |
| [PVWatts technical manual](https://www.nrel.gov/docs/fy14osti/62641.pdf) | Background PV-yield method | Citation only; this release does not implement the full PVWatts engine |
| [NLR Solar Position Algorithm reference](https://midcdmz.nlr.gov/spa/) | Solar-position background | Reference only; eight-scene code uses its own simplified equinox geometry |
| [IEA PVPS Task 12](https://iea-pvps.org/research-tasks/pv-sustainability/) | PV lifecycle framing | Source link; equipment values remain labelled project allowances |

The exact Raptor Maps upstream snapshot is commit `88e2d1febbcefe401c17ec80b8973f36a02a1653`. The nested dataset archive SHA-256 is `b82c706bc719b045ac4f8930570d81767a8a170d0998ca3e09283b585db05b5e` (15,495,990 bytes). Counts in [`data/classes.csv`](data/classes.csv) come from that archive's metadata, which governs this experiment.

See [`docs/data-provenance.md`](docs/data-provenance.md) and [`data/sources.json`](data/sources.json) for machine-readable provenance, exact uses and redistribution boundaries. Numerical benchmark results, design assumptions, illustrative geometry and literature evidence are identified separately.

## Repository map

```text
blender/                 Four editable scenes and screenshot/rebuild guide
  scripts/               Parametric geometry, scene builders, drawings, camera checks
cv/                      Training, inference, explanation, ledgers and released weights
energy/                  Formula-bearing workbook, explicit inputs, formulas and CSVs
data/                    Pinned dataset downloader, class counts and source register
docs/                    Formula derivations, CV methods, provenance and original figures
licenses/                Original-asset licence and upstream Raptor Maps notice
scripts/                 Release consistency and integrity checks
.github/workflows/       Lightweight public-release verification
```

## Reproduction and verification

The release separates three useful levels of reproduction:

1. **Inspect and reconcile:** open the `.blend` files/workbook and run `scripts/check_release.py`. This requires only Python's standard library and uses the exact published ledgers.
2. **Regenerate:** rerun drawings and plots from released parameters/results, or run the checkpoint on compatible thermal crops.
3. **Retrain:** fetch the hash-verified official dataset and rerun the 16-epoch protocol. Record new dependency versions and keep new results distinct from the release benchmark.

[`docs/reproducibility.md`](docs/reproducibility.md) records commands, output files, coordinate conventions and what each check establishes. File integrity is recorded in [`SHA256SUMS`](SHA256SUMS). The repository's CI verifies the energy reconstruction and test-ledger consistency without downloading data or training a model.

## Licensing

- **Original code:** [MIT](LICENSE), including Blender builders, drawing scripts, energy reproduction and CV implementation.
- **Original Blender scenes, technical figures, documentation and project-authored aggregate tables:** [CC BY 4.0](licenses/ASSETS-CC-BY-4.0.md).
- **Raptor Maps data/crops and their redistributed portions:** upstream [MIT notice](licenses/RaptorMaps-MIT.txt), retained alongside the derived experiments. Trained WES weights are released under MIT; this does not change upstream data ownership.
- **Third-party papers, standards, course documents and weather data:** remain under their respective owners' terms. A link or citation does not relicense those works.

[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) defines these boundaries. No personal portraits, student ID numbers, credentials or course handouts are included in the public research package.

## Team and citation

**Group 2:** 黄京辉 (Jinghui Huang / Hugo), 谭皓 (Peter), 侯云腾 (Hussain), 钱畅阳 (Tommy), 张浩天 (Alan).

The project develops the A2 appraisal into an A3 design and maintenance concept. When reusing this release, cite the repository, preserve the applicable notices, and also cite the original dataset and methods where used. A machine-readable project citation is provided in [`CITATION.cff`](CITATION.cff), with literature entries in [`docs/references.bib`](docs/references.bib).

```bibtex
@software{wes_group2_2026,
  author = {{WES Group 2}},
  title = {WES: A Staged Solar Energy System for the Wootton Farm},
  year = {2026},
  url = {https://github.com/huangjinghui317-art/WES-a-staged-solar-energy-system-for-the-Wootton-farm}
}
```

Contributions that preserve reproducibility are welcome: improved site-held-out evaluation, local thermal acquisition and module registration, a measured hourly energy model, better uncertainty analysis, and maintainable scene geometry. Include the data provenance, changed assumptions and verification command in a pull request.
