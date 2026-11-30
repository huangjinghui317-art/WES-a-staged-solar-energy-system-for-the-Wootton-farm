# Reproducing and extending WES

Run commands from the repository root. Scripts resolve their inputs relative to
the script unless an output is supplied. Blender is a separate executable with
its own Python.

## Verify without machine-learning dependencies

```bash
python3 scripts/check_release.py
python3 energy/reproduce.py --output generated/energy
```

The check uses only the standard library. It verifies file hashes, parses Python
and JSON, checks 3,301 matching test IDs across all three ledgers, recomputes
accuracy/macro-F1/screening confusion counts and checks example traceability. It
also runs the aggregate energy calculation and reconciles lifecycle cost and
climate totals with workbook references. This establishes internal consistency;
it does not retrain a model or turn assumptions into measurements.

## Regenerate figures

Install `requirements.txt` in a virtual environment. Its ranges are a working
dependency specification, not a claim of a fully locked original training
environment. The archived ledgers are the fixed numerical reference.

```bash
python cv/plots.py energy/Group2_WES_A3A_Calculations.xlsx generated/figures
python cv/plates_v5.py energy/Group2_WES_A3A_Calculations.xlsx generated/figures
python blender/scripts/draw_model.py generated/drawings
```

These regenerate energy/CV plots, the eight-map plate, programme charts and
shared-geometry line drawings. Paper-figure extraction was removed from the
public plotting script. Plots read saved XLSX numeric caches: openpyxl does not
calculate formulas. Recalculate an edited book in Excel/LibreOffice, or revise
the JSON inputs/Python calculation as a clearly identified new scenario. The
Python reproduction intentionally asserts the released references; update those
only when intentionally revising the baseline.

## Train and diagnose

```bash
python data/download_infrared.py
python cv/experiment.py
python cv/extra_analysis.py
```

First preparation creates `cv/dataset.npz` from the verified archive. Later runs
reuse it; delete the cache when changing preparation or source data. Training
writes `ir_model.pt`, `metrics.json`, `held_out_predictions.csv` and `examples.json`.
Diagnostics write the baseline/deletion ledgers, `extra_metrics.json` and
`screen_cases.json`. They require identical source ordering/splits and assert ID
alignment. Retraining overwrites released outputs, so preserve a clean clone.

The code sets Torch seed 25, four CPU threads and one inter-op thread. Split and
baseline seeds are also 25. Training uses CPU and 16 epochs. Seed control helps
reproduce the protocol; OS/BLAS/PyTorch/scikit-learn builds may affect numerical
results. Record your environment when comparing a new run:

```bash
python -m pip freeze > generated/environment.txt
python cv/infer.py module.jpg --heatmap generated/module_cam.npy
```

Inference uses `weights_only=True` to load the checkpoint. Inputs must already
be rectified 24×40 or 40×24 single-module crops. The CLI does not locate modules
in a complete image or estimate temperature. Exported maps use portrait 40×24
array order. Apply the same rotation to the image/map for a landscape display.

## Blender

See `blender/README.md`. The engineering/farm scenes are checked with Blender
5.1.2. Coordinates are metres, +Z up, +Y north. Builders overwrite their specified
output; use a separate working copy to preserve manual edits. Assets are
procedural; named cameras and engineering collections remain editable.

## Extensions

Useful next steps are local consented inspection images with module IDs,
site-held-out evaluation, acquisition-quality records, module detection and
registration, current metering/weather for hourly dispatch, and supplier
quotes/EPDs. Keep new measurements, assumptions, predictions and literature
values in distinct labelled records with their sources/licences.
