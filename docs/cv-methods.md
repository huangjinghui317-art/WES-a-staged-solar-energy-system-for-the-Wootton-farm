# Thermal photovoltaic inspection experiment

## Scope and labels

The released task is **single-module crop classification and review screening**. Image coordinates are available within a rectified crop; site coordinates, new image detection boxes, calibrated temperatures and pixel-level defect masks are not predicted. Grad-CAM provides class evidence, not a segmentation ground truth.

The 12 source labels are mapped as follows:

| Output group | Source labels |
|---|---|
| Nominal | No-Anomaly |
| Hot cell | Cell, Cell-Multi, Hot-Spot, Hot-Spot-Multi |
| Diode | Diode, Diode-Multi |
| Offline | Offline-Module |
| Other | Cracking, Shadowing, Soiling, Vegetation |

Grouping makes a compact design-stage experiment; it does not erase the original label. `held_out_predictions.csv` retains both source label and expected output group. Source class counts are extracted from the pinned archive into `data/classes.csv`.

## Input and split

Images are grayscale 8-bit module crops. A 40×24 landscape image is rotated into a 24×40 portrait image. Array shape during training is N×1×40×24. Divide by 255, then standardise using the training subset only:

- mean: 0.6190041303634644
- standard deviation: 0.15427644550800323

For grouping, resize each image to 9×8 by bilinear interpolation and compare adjacent horizontal values. Pack the resulting 8×8 Boolean differences into a 64-bit dHash. This exact fingerprint, not a distance-threshold cluster, is the group key.

Six shuffled `StratifiedGroupKFold` partitions use seed 25. Test uses fold 0, validation uses fold 1 and training uses all remaining indices. All 20,000 records are allocated once; no shared dHash group crosses the split. The split is 13,631 / 3,068 / 3,301 with 16,638 groups. Identical dHash grouping is a useful control but does not establish exhaustive deduplication, unseen-site generalisation or geographical independence.

## Model

| Layer | Output, C×H×W | Detail |
|---|---|---|
| Input | 1×40×24 | Standardised grayscale |
| Conv / BN / ReLU / MaxPool | 12×20×12 | 3×3, padding 1; 2×2 pooling |
| Conv / BN / ReLU | 24×20×12 | 3×3, padding 1 |
| Conv / BN / ReLU / MaxPool | 24×10×6 | 3×3, padding 1; 2×2 pooling |
| Conv / BN / ReLU | 40×10×6 | 3×3, padding 1 |
| Global mean + maximum | 80 | Concatenate two 40-channel summaries |
| Dropout / linear | 5 | Dropout 0.10; softmax at prediction time |

The model has 17,129 trainable parameters. AdamW uses learning rate 0.002, weight decay 0.001 and a cosine schedule across 16 epochs ending at 0.00035. Batch size is 192. Loss weights are `sqrt(N_train/(5*n_class))`. No data augmentation is applied. Validation macro-F1 selects the checkpoint; epoch 16 was selected in the archived run.

The baseline mean-pools the raw unit-range image with a 4×4 kernel, flattens 60 values, standardises features and fits multinomial logistic regression (`C=1`, `max_iter=700`, seed 25). It uses the same split.

## Screening and metrics

Anomaly score is `1 - softmax(logits)[Nominal]`. Validation balanced accuracy selects a threshold from 0.05 to 0.95 in steps of 0.01. Ties favour proximity to 0.5. The selected threshold is 0.58. Test results are evaluated at that fixed threshold.

Five-group accuracy, macro-F1, balanced accuracy, confusion matrix and class reports are in `cv/metrics.json`. Binary ROC-AUC uses every abnormal source group as positive. `cv/extra_metrics.json` adds average precision and Brier score. The test confusion counts are TN=1579, FP=116, FN=210, TP=1396. A screening flag means review, not confirmed root cause.

## Grad-CAM and deletion controls

Class maps use the gradient of the predicted class logit with respect to the final 40×10×6 activation. Average the gradient spatially per channel, multiply activations by these channel weights, sum, apply ReLU, and bilinearly interpolate to 40×24. Divide by the map maximum for display. The heat colour therefore describes relative positive evidence for that class, not temperature or an absolute cross-image probability.

The alternative binary screen map targets `logsumexp(z[1:]) - z[0]`. It can differ from the class map because it asks why the crop is abnormal rather than why a particular class wins.

Deletion operates on the **native 10×6 feature-map ranking**. Mask the top or bottom 10%, 20% or 30% of ranked cells, expand the mask by nearest-neighbour sampling to 40×24, and replace covered pixels by the crop median in normalised input units. Record the drop in the original predicted-class softmax probability. This is a fixed-model intervention diagnostic; the classifier is not retrained on masked images.

The raw ledger includes every held-out sample, including non-positive maps. The displayed group summary uses correctly predicted crops with positive maps. At 20% deletion, median paired high-minus-low probability drops are 0.124 (Hot cell), 0.901 (Diode), 0.055 (Offline), 0.156 (Other) and −0.019 (Nominal). Reporting the negative nominal result preserves the interpretation of this control.

## Figure traceability

`examples.json` contains six selected held-out examples: five correct predictions near median predicted confidence within requested source types, plus one missed cell anomaly. `screen_cases.json` contains boundary cases with class/screen maps. `plates_v5.py` selects these eight heatmaps:

| Panel | Dataset sample ID | Record source |
|---|---|---|
| a | 17136 | examples.json |
| b | 5176 | examples.json |
| c | 1700 | examples.json |
| d | 218 | examples.json |
| e | 2908 | examples.json |
| f | 4937 | examples.json |
| g | 13100 | screen_cases.json, class_cam |
| h | 201 | screen_cases.json, class_cam |

The arrays preserve exact IDs, source labels, predictions and scores. Plotting may rotate the portrait crop back to landscape, interpolate the map and contrast-stretch the raw image for readability; those operations do not add measured pixels. All included source-crop portions retain the upstream Raptor Maps MIT notice.

## Using the system on the farm

Maintain a register joining module ID, time, image path, inspection conditions, score, review decision and follow-up reading. Use repeat captures and electrical evidence to distinguish transient conditions from persistent faults. Camera registration and quadrilateral rectification are described as design concepts in the technical figures; they are not implemented as a trained detector in this release. Local acquisition and an independent labelled evaluation are the next step before operational use.
