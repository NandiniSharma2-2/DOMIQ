# DOMIQ Phase 2 Report

## Implemented

- Shared domain normalization and strict hostname validation.
- Character-level TF-IDF feature extraction with 3-5 character n-grams.
- Balanced logistic-regression classifier.
- Validation selection across three `C` values.
- Final test and independent holdout evaluation.
- Reusable baseline model artifact and evaluation JSON.

## Validation selection

| C | Accuracy | Macro F1 | Macro precision | Macro recall | ROC-AUC |
|---:|---:|---:|---:|---:|---:|
| 0.1 | 0.8476 | 0.847531 | 0.848226 | 0.847600 | 0.926066 |
| 1.0 | 0.913533 | 0.913528 | 0.913634 | 0.913534 | 0.971745 |
| 10.0 | 0.938000 | 0.937998 | 0.938045 | 0.938000 | 0.983090 |

The selected regularization value is `C=10.0`, based on validation macro F1.

## Final test result

- Accuracy: 0.939600
- Macro precision: 0.939785
- Macro recall: 0.939600
- Macro F1: 0.939594
- ROC-AUC: 0.984608
- False positives: 376 legitimate domains classified as DGA-like.
- False negatives: 530 DGA domains classified as legitimate-like.

Confusion matrix, row/column order `legit`, `dga`:

```text
[[7124, 376],
 [530, 6970]]
```

## Independent holdout result

- Accuracy: 0.941676
- Macro precision: 0.941774
- Macro recall: 0.941648
- Macro F1: 0.941669
- ROC-AUC: 0.986008
- False positives: 219 legitimate domains classified as DGA-like.
- False negatives: 276 DGA domains classified as legitimate-like.

Confusion matrix, row/column order `legit`, `dga`:

```text
[[4041, 219],
 [276, 3951]]
```

## Files created or modified

- [Normalization module](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/src/preprocessing/normalize.py)
- [Baseline training script](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/src/training/train_tfidf_baseline.py)
- [Preprocessing tests](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/tests/test_preprocessing.py)
- [Python requirements](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/requirements.txt)
- [Baseline model](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/models/baseline_tfidf/tfidf_logistic.joblib)
- [Baseline evaluation](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/backend/models/baseline_tfidf/evaluation.json)
- [Git ignore](/C:/Users/aryaj/OneDrive/Projectss/DOMIQ/.gitignore)

## Commands

```powershell
python -m unittest backend.tests.test_preprocessing -v
python backend/src/training/train_tfidf_baseline.py
```

## Test result

The three preprocessing unit tests pass.

## Status

Phase 2 is complete. The baseline is a comparison model and not a replacement for the
planned transformer-based classifier.
