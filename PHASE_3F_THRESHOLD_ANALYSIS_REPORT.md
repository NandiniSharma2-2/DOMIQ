# DOMIQ Phase 3F Threshold and Operating-Point Analysis

## Status

Validation-only threshold analysis completed. Test and holdout datasets were not
opened or evaluated for this analysis. Neither model was retrained and neither
checkpoint was modified.

The threshold sweep used 1,001 thresholds from 0.000 through 1.000 in steps of
0.001.

## 1. Validation inputs

- Dataset: `backend/data/processed/validation.csv`
- Sample count: 15,000
- Legitimate: 7,500
- DGA: 7,500
- Label order: `legit = 0`, `dga = 1`

For ROC-AUC and thresholding, the models used continuous DGA scores:

- TF-IDF + Logistic Regression: `predict_proba[:, 1]`
- Transformer: softmax DGA probability

These scores are model outputs, not calibrated probabilities.

The baseline and Transformer were both loaded from their existing checkpoints.
The Transformer checkpoint is from epoch 10. The TF-IDF pipeline is the existing
baseline with selected C = 10.0.

## 2. Selection method

The recommended operating point for each model is the validation threshold that:

1. Maximizes validation macro F1.
2. Is restricted to a validation false-positive rate of at most 10%.

The 10% false-positive limit is an operating safeguard for a security analyst:
it prevents threshold selection from favoring an extremely aggressive detector
that labels too many legitimate domains as DGA-like.

The threshold was not selected using test or holdout results.

## 3. TF-IDF + Logistic Regression

Validation ROC-AUC: **0.9993438044444444**

### Selected operating point

Recommended threshold: **0.513**

| Metric | Value |
|---|---:|
| Accuracy | 0.9905333333333334 |
| DGA precision | 0.9931635388739947 |
| DGA recall | 0.9878666666666667 |
| Macro F1 | 0.9905332660143361 |
| False-positive rate | 0.006800 |
| False-negative rate | 0.012133 |
| False positives | 51 |
| False negatives | 91 |

Confusion matrix:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 7449 | 51 |
| True DGA | 91 | 7409 |

### Default 0.500 comparison

| Metric | Threshold 0.500 |
|---|---:|
| Accuracy | 0.9900666666666667 |
| DGA precision | 0.991574160759663 |
| DGA recall | 0.9885333333333334 |
| Macro F1 | 0.9900666433122414 |
| False-positive rate | 0.008400 |
| False-negative rate | 0.011466 |
| False positives | 63 |
| False negatives | 86 |

Threshold 0.513 improves macro F1 and reduces the false-positive count from 63
to 51, at the cost of five additional false negatives. It is only slightly above
the conventional 0.500 threshold and is a small, low-risk operating adjustment.

## 4. Transformer

Validation ROC-AUC: **0.9838288355555557**

### Selected operating point

Recommended threshold: **0.626**

| Metric | Value |
|---|---:|
| Accuracy | 0.9383333333333334 |
| DGA precision | 0.9428802371009026 |
| DGA recall | 0.933200 |
| Macro F1 | 0.9383317083053269 |
| False-positive rate | 0.056533 |
| False-negative rate | 0.066800 |
| False positives | 424 |
| False negatives | 501 |

Confusion matrix:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 7076 | 424 |
| True DGA | 501 | 6999 |

### Default 0.500 comparison

| Metric | Threshold 0.500 |
|---|---:|
| Accuracy | 0.936400 |
| DGA precision | 0.9291896144767899 |
| DGA recall | 0.944800 |
| Macro F1 | 0.9363955120673315 |
| False-positive rate | 0.072000 |
| False-negative rate | 0.055200 |
| False positives | 540 |
| False negatives | 414 |

Raising the Transformer threshold from 0.500 to 0.626 reduces false positives
from 540 to 424 and the false-positive rate from 7.2% to 5.6533%. It also
reduces DGA recall from 94.48% to 93.32% and increases false negatives by 87.
The operating-point selection favors macro F1 and fewer legitimate-domain false
alarms, at the cost of slightly weaker DGA recall.

## 5. Operating-point comparison

| Metric | TF-IDF at 0.513 | Transformer at 0.626 |
|---|---:|---:|
| Accuracy | 0.990533 | 0.938333 |
| DGA precision | 0.993164 | 0.942880 |
| DGA recall | 0.987867 | 0.933200 |
| Macro F1 | 0.990533 | 0.938332 |
| False-positive rate | 0.006800 | 0.056533 |
| False-negative rate | 0.012133 | 0.066800 |
| False positives | 51 | 424 |
| False negatives | 91 | 501 |

The TF-IDF baseline is the stronger validation operating point under the
selected rule:

- It has higher macro F1 by 5.2201 percentage points (0.990533 versus
  0.938332).
- It has a 373 lower false-positive count.
- It has 410 fewer false negatives.
- It has a lower false-positive rate.
- It has a lower false-negative rate.

The difference should not be interpreted as proof of deployed superiority.
The existing baseline was fitted with training plus validation before final
baseline artifact creation, while the validation threshold sweep is performed
on that existing artifact. The validation result is therefore useful for
threshold planning but can be optimistic for baseline performance.

## 6. Precision-recall and ROC curves

The generated plot is:

- `backend/models/phase3f_precision_recall_roc.png`

The curves show:

- The TF-IDF curve dominates the Transformer over most of the validation
  precision-recall range and has the higher validation ROC-AUC.
- Transformer performance remains strong but retains a higher false-positive
  burden at comparable or lower recall.

## 7. Practical interpretation for a security analyst

At the recommended baseline threshold of 0.513, the TF-IDF system is a strong
candidate for a high-signal suspicion queue: it identifies 98.7867% of
validation DGA samples while false-positiving only 0.68% of legitimate
domains.

At the recommended Transformer threshold of 0.626, the Transformer identifies
93.32% of validation DGA samples while false-positiving 5.6533% of legitimate
domains. It is therefore more aggressive than the baseline in operational terms,
but less aggressive than its default 0.500 threshold.

For analyst workflows, the trade-offs are:

- Lower threshold: more suspicious domains are surfaced, but more legitimate
  domains enter the queue.
- Higher threshold: fewer analyst false alarms are generated, but more
  DGA-like domains may be missed.
- A false positive can consume analyst time and trigger unnecessary follow-up.
- A false negative can allow a potentially suspicious domain to receive no
  additional scrutiny.

The 0.626 Transformer threshold is reasonable if review capacity can tolerate
a 5.65% legitimate false-alarm rate and the goal is to improve DGA recall.
The 0.513 baseline threshold is preferable if the objective is an overall
balanced, low-false-alarm operating point.

No threshold makes the score a probability of malicious intent. A DGA-like
prediction is only a classification signal and does not prove malicious activity,
resolution, liveness, ownership, or harm.

## 8. Machine-readable outputs

The following files were created under `backend/models/`:

- `phase3f_threshold_results.json`
- `phase3f_threshold_sweep.csv`
- `phase3f_precision_recall_roc.png`

`phase3f_threshold_results.json` contains:

- Validation sample and class counts
- Selected threshold and metrics for both models
- All 1,001 threshold-sweep points
- Precision-recall curve coordinates
- ROC curve coordinates
- Validation ROC-AUC

`phase3f_threshold_sweep.csv` contains one row per model per threshold.

## 9. Integrity statement

- Validation CSV was used for threshold selection.
- Test CSV was not used.
- Holdout CSV was not used.
- No test or holdout evaluation was performed.
- Neither model was retrained.
- Neither checkpoint was modified.
- Datasets, labels, split indices and preprocessing were not modified.
- Existing Phase 3E result files remain unchanged.
- No API or browser-extension work was performed.
