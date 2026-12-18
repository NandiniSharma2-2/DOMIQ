# DOMIQ Phase 3H Fair-Comparison Report

## Status

Phase 3H completed successfully. A separate TF-IDF + Logistic Regression model
was trained only on `backend/data/processed/train.csv`; the existing Transformer
checkpoint was not retrained or modified.

This is a validation development comparison, not an independent final
evaluation. Validation was used for C selection and threshold selection.

## 1. Pre-flight

- Available RAM before loading datasets: **3.980 GiB**
- Training rows: **69,999**
- Validation rows: **15,000**
- Existing TF-IDF, Transformer, split, and preprocessing artifacts were preserved.
- Test and holdout files were not read by the Phase 3H experiment.

## 2. Train-only TF-IDF training

The new pipeline uses the existing approach:

- Character TF-IDF
- 3-5 character n-grams
- Sublinear TF
- Maximum 100,000 features
- Logistic Regression
- Balanced class weights
- Seed 42
- C candidates: 0.1, 1.0, 10.0

The pipeline was fitted only on `train.csv`. It was not refitted on validation.
The selected model was saved separately under:

- `backend/models/baseline_tfidf_train_only/tfidf_logistic.joblib`

## 3. Candidate C selection

Candidates were evaluated on validation only.

| C | Accuracy | DGA precision | DGA recall | Macro F1 | ROC-AUC | False positives | False negatives |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.1 | 0.847600 | 0.862991 | 0.826400 | 0.847531 | 0.926066 | 984 | 1,302 |
| 1.0 | 0.913533 | 0.920087 | 0.905733 | 0.913528 | 0.971745 | 590 | 707 |
| 10.0 | 0.938000 | 0.942484 | 0.932933 | 0.937998 | 0.983090 | 427 | 503 |

Selected C: **10.0**

Selection metric: **validation macro F1**

C=10.0 has the highest validation accuracy and macro F1 among the tested
candidates and was selected without test or holdout evaluation.

## 4. Train-only TF-IDF default threshold

Threshold: **0.500**

| Metric | Value |
|---|---:|
| Accuracy | 0.938000 |
| DGA precision | 0.9424838362068966 |
| DGA recall | 0.9329333333333333 |
| Macro precision | 0.9380449804054547 |
| Macro recall | 0.938000 |
| Macro F1 | 0.9379984083502517 |
| ROC-AUC | 0.9830895111111111 |
| False positives | 427 |
| False-positive rate | 0.056933333333333336 |
| False negatives | 503 |
| False-negative rate | 0.06706666666666666 |

Confusion matrix:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 7,073 | 427 |
| True DGA | 503 | 6,997 |

## 5. Train-only TF-IDF selected threshold

Validation-selected threshold: **0.465**

The threshold was selected by maximum validation macro F1 while applying the
Phase 3H 10% false-positive safeguard.

| Metric | Value |
|---|---:|
| Accuracy | 0.9382666666666667 |
| DGA precision | 0.936404673393521 |
| DGA recall | 0.940400 |
| Macro precision | 0.9382746452130968 |
| Macro recall | 0.9382666666666667 |
| Macro F1 | 0.9382663857101288 |
| ROC-AUC | 0.9830895111111111 |
| False positives | 479 |
| False-positive rate | 0.06386666666666667 |
| False negatives | 447 |
| False-negative rate | 0.059600 |

Confusion matrix:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 7,021 | 479 |
| True DGA | 447 | 7,053 |

Compared with threshold 0.500:

- Accuracy improved from 0.938000 to 0.938267.
- Macro F1 improved from 0.937998 to 0.938266.
- DGA recall improved from 0.932933 to 0.940400.
- False negatives decreased from 503 to 447.
- False positives increased from 427 to 479.
- False-positive rate increased from 0.056933 to 0.063867.
- False-negative rate decreased from 0.067067 to 0.059600.

## 6. Existing Transformer at validation-selected threshold

Existing Transformer checkpoint:

- `backend/models/transformer/best_model.pt`
- No retraining occurred.
- Existing validation-selected threshold: **0.626**

| Metric | Value |
|---|---:|
| Accuracy | 0.9383333333333334 |
| DGA precision | 0.9428802371009026 |
| DGA recall | 0.933200 |
| Macro precision | 0.938379540485254 |
| Macro recall | 0.9383333333333334 |
| Macro F1 | 0.9383317083053269 |
| ROC-AUC | 0.9838288355555557 |
| False positives | 424 |
| False-positive rate | 0.05653333333333333 |
| False negatives | 501 |
| False-negative rate | 0.066800 |

Confusion matrix:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 7,076 | 424 |
| True DGA | 501 | 6,999 |

The Transformer threshold 0.626 was reused from the prior validation-only
Phase 3F development analysis. It was not changed during Phase 3H.

## 7. Comparison at selected thresholds

| Metric | Train-only TF-IDF at 0.465 | Transformer at 0.626 |
|---|---:|---:|
| Accuracy | 0.9382666666666667 | 0.9383333333333334 |
| DGA precision | 0.936404673393521 | 0.9428802371009026 |
| DGA recall | 0.940400 | 0.933200 |
| Macro precision | 0.9382746452130968 | 0.938379540485254 |
| Macro recall | 0.9382666666666667 | 0.9383333333333334 |
| Macro F1 | 0.9382663857101288 | 0.9383317083053269 |
| ROC-AUC | 0.9830895111111111 | 0.9838288355555557 |
| False positives | 479 | 424 |
| False-positive rate | 0.06386666666666667 | 0.05653333333333333 |
| False negatives | 447 | 501 |
| False-negative rate | 0.059600 | 0.066800 |

The models are nearly identical in accuracy and macro F1:

- Transformer accuracy is higher by 0.0000666667.
- Transformer macro F1 is higher by 0.0000653226.
- Train-only TF-IDF DGA recall is higher by 0.007200.
- Train-only TF-IDF has 54 fewer false negatives.
- Transformer has 55 fewer false positives.
- Transformer false-positive rate is lower by 0.0073333333.
- Transformer false-negative rate is higher by 0.007200.

The result is operationally balanced: the train-only TF-IDF model favors
catching DGA-labeled examples, while the Transformer favors reducing legitimate
false alarms.

## 8. Development-limit disclosure

These metrics are validation development results.

Validation was used for:

- TF-IDF C selection
- Train-only TF-IDF threshold selection
- Existing Transformer checkpoint selection
- Existing Transformer threshold selection

The results are not independent final evaluation metrics. They must not be
presented as independent test or holdout performance.

The scores are model outputs, not calibrated probabilities.

## 9. Resource usage

- Runtime: **631.557364 seconds**
- Available RAM before process: **3.955502 GiB**
- Peak process RSS: **494.062500 MiB**
- Process RSS at end: **494.062500 MiB**
- Available RAM at end: **2.139015 GiB**
- CPU utilization sample at start: **17.4%**
- CPU utilization sample at end: **20.9%**

## 10. Machine-readable outputs

Created under `backend/models/baseline_tfidf_train_only/`:

- `tfidf_logistic.joblib`
- `training_metadata.json`
- `validation_runs.json`
- `selected_threshold.json`
- `validation_comparison.json`
- `threshold_sweep.csv`

These artifacts are separate from the existing baseline.

## 11. Integrity and preservation statement

The Phase 3H experiment:

- Used only `train.csv` to fit the new TF-IDF model.
- Used `validation.csv` only for C and threshold development.
- Did not read `test.csv`.
- Did not read `holdout.csv`.
- Did not train the Transformer.
- Did not modify existing Transformer checkpoints or configuration.
- Did not modify the existing TF-IDF baseline.
- Did not modify datasets or split indices.
- Did not modify preprocessing configuration.
- Did not alter Phase 3E or Phase 3F artifacts.
- Did not tune on test or holdout results.
- Did not build API or browser-extension code.
