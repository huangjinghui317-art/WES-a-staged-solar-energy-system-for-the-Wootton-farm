# Data provenance and interpretation

## Four distinct evidence types

| Type | Examples | Interpretation |
|---|---|---|
| Published measurements | Raptor Maps crop pixels and source labels | Real infrared imagery from upstream, not captured at Wootton |
| Derived experiment results | Predictions, Grad-CAM, confusion and deletion tests | Outputs on specified held-out samples |
| Inherited design aggregates | A2 monthly load/PV, tariffs and equipment allowances | Earlier appraisal inputs/results with a historical or assumed basis |
| Illustrative design assets | Blender landscape, service routes and synthetic horizon | Editable concept geometry, not a measured site/thermal survey |

## Infrared data

Upstream: https://github.com/RaptorMaps/InfraredSolarModules

The experiment used the official repository snapshot at commit
`88e2d1febbcefe401c17ec80b8973f36a02a1653`. The repository ZIP used during the
original run has SHA-256
`ccdff9f15eeb843fa1b7e616bfcfbf27d3d0e1693ddec3c22f610e1a87c5027b`.
Inside it, `2020-02-14_InfraredSolarModules.zip` is 15,495,990 bytes and has SHA-256
`b82c706bc719b045ac4f8930570d81767a8a170d0998ca3e09283b585db05b5e`.

The downloader fetches that nested archive directly from the pinned commit and
checks the same content hash before replacing the local file. No API token is
needed. The archive contains images and `module_metadata.json`; source classes
are read from that metadata, not inferred from filenames.

The upstream README class-count table and the pinned metadata differ slightly.
The metadata and 20,000 prepared records govern this release; `data/classes.csv`
was generated from the pinned metadata. Source IDs are sorted numerically before
grouping/splitting. The run used the official archive, not a mirror
(`metrics.json: mirror=false`).

Released records preserve IDs for every displayed example and test prediction.
dHash grouping and split logic are in `cv/experiment.py`. Grad-CAM arrays are
per-image class explanations, not temperatures or pixel-level annotations.

## Energy and economic data

A3 uses the team's A2 report and embedded chart workbooks of
`WES_Group2_Presentation(7).pptx`. Public exports preserve aggregate values and
units. The original report, slide deck and course files are not redistributed.

The A2 household trace came from the course-distributed `Project: Consumption
Data` workbook, `House load!A2:Y366`, covering July 2010–June 2011. A2 reports
8,760 hourly observations and 9,199.989 kWh annual household electricity. A3 uses
this aggregate with end-use/COP allocations and shed schedules. Raw household
records are not included.

The A2 weather basis was Sydney IWEC, WMO 947670,
`AUS_NSW.Sydney.947670_IWEC`, from the EnergyPlus archive, with original ASHRAE
weather-data rights. Source: https://energyplus.net/weather . The weather file
is excluded. Public annual reproduction does not read an IWEC file or recreate
hourly dispatch; it reconciles the available annual/ten-year aggregates.

Tariffs, delivery times, reserve settings, equipment footprints, degradation and
capital allowances are project scenarios. Their provenance remains visible in
the Inputs sheet and export. The 0.78 kg CO₂e/kWh factor is a course convention;
0.30 in year ten is a sensitivity assumption, not a current official forecast.

## Paper evidence and independent implementation

Corley et al.'s CVPR Workshops 2025 paper motivates site-scale inspection. Its
Figure 5 images appeared as external explanatory evidence in the coursework.
They are not WES field captures or CNN test samples and are excluded here.
Use the official link and cite the authors under applicable terms when reusing
that material. The WES CNN is trained on Raptor Maps crops, independently of
Corley's system and dataset. Grad-CAM and other method references are credited.

## Traceability

`data/sources.json` is the machine-readable source register.
`energy/formulas.json` maps worksheet formulas by coordinate. CSVs carry saved
values; the XLSX retains editable formulas. `SHA256SUMS` records exact public
file contents. The standard-library release check reconciles energy outputs and
recomputes key CV metrics from predictions rather than trusting a rendered chart.
