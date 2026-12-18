# DOMIQ Phase 3E Final Model Evaluation Report

## Status

Final evaluation completed on the reserved test dataset and the additional
deduplicated holdout dataset. No retraining was performed. Test and holdout
were evaluated in separate passes. The Transformer and TF-IDF + Logistic
Regression baseline used the same samples and label mapping.

The additional holdout is described as a **deduplicated holdout**, not as an
independently collected external dataset.

## 1. Models and verification

### Locked Transformer

- Checkpoint: `backend/models/transformer/best_model.pt`
- Checkpoint best epoch: 10
- Validation macro F1 recorded in checkpoint: 0.9363955120673315
- Architecture: character-level, 4 encoder layers, 128 embedding dimension,
  4 attention heads, feed-forward dimension 512
- DGA score: softmax probability for class 1

### TF-IDF + Logistic Regression baseline

- Locked artifact: `backend/models/baseline_tfidf/tfidf_logistic.joblib`
- Existing selected C: 10.0
- DGA score: `predict_proba[:, 1]`

Both model configurations and checkpoint label mapping were verified as:

- `legit = 0`
- `dga = 1`

The label order used for every confusion matrix is `["legit", "dga"]`.

## 2. Reserved test dataset

Sample count: 15,000

| Metric | TF-IDF baseline | Transformer |
|---|---:|---:|
| Accuracy | 0.939600 | 0.934800 |
| Precision (DGA) | 0.948816 | 0.926944 |
| Recall (DGA) | 0.929333 | 0.944000 |
| Macro precision | 0.939785 | 0.934947 |
| Macro recall | 0.939600 | 0.934800 |
| Macro F1 | 0.939594 | 0.934794 |
| ROC-AUC | 0.984608 | 0.984379 |
| False-positive count | 376 | 558 |
| False-negative count | 530 | 420 |
| False-positive rate | 0.050133 | 0.074400 |
| False-negative rate | 0.070667 | 0.056000 |

### Confusion matrices

Rows are true labels and columns are predicted labels.

TF-IDF baseline:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 7124 | 376 |
| True DGA | 530 | 6970 |

Transformer:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 6942 | 558 |
| True DGA | 420 | 7080 |

The baseline has slightly higher accuracy, macro F1, precision, and ROC-AUC.
The Transformer has higher DGA recall and a lower false-negative rate.

## 3. Additional deduplicated holdout

Sample count: 8,487

| Metric | TF-IDF baseline | Transformer |
|---|---:|---:|
| Accuracy | 0.941676 | 0.933428 |
| Precision (DGA) | 0.947482 | 0.924826 |
| Recall (DGA) | 0.934705 | 0.942986 |
| Macro precision | 0.941774 | 0.933565 |
| Macro recall | 0.941649 | 0.933465 |
| Macro F1 | 0.941669 | 0.933425 |
| ROC-AUC | 0.986008 | 0.983080 |
| False-positive count | 219 | 324 |
| False-negative count | 276 | 241 |
| False-positive rate | 0.051408 | 0.076056 |
| False-negative rate | 0.065295 | 0.057014 |

### Confusion matrices

Rows are true labels and columns are predicted labels.

TF-IDF baseline:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 4041 | 219 |
| True DGA | 276 | 3951 |

Transformer:

|  | Predicted legit | Predicted DGA |
|---|---:|---:|
| True legit | 3936 | 324 |
| True DGA | 241 | 3986 |

The Transformer again reduces false negatives, while the baseline produces fewer
legitimate-domain false alarms and has the higher macro F1 and ROC-AUC.

## 4. Direct model comparison

### Reserved test

- Both models were correct: 13,333 samples.
- Both models were wrong: 217 samples.
- Transformer correct while baseline was wrong: 689 samples.
- Baseline correct while Transformer was wrong: 761 samples.

### Deduplicated holdout

- Both models were correct: 7,561 samples.
- Both models were wrong: 134 samples.
- Transformer correct while baseline was wrong: 361 samples.
- Baseline correct while Transformer was wrong: 431 samples.

The baseline has a modest overall accuracy advantage on both datasets. The
Transformer has a more recall-oriented error profile: fewer DGA misses, but
more legitimate-domain false positives.

## 5. Representative false positives

### Reserved test

TF-IDF baseline, representative legitimate domains classified as DGA:

- `cnlx.la`
- `wishwishwish.net`
- `eslemnur.net`
- `cekuj.to`
- `fnr.lu`

Transformer, representative legitimate domains classified as DGA:

- `lulujjs.info`
- `ff5bd8d9f8df.com`
- `clubvwgolf.com`
- `zakonbiz.ru`
- `oakviewmedicalassociates.com`

### Deduplicated holdout

TF-IDF baseline:

- `gdson.net`
- `pnl.info`
- `qiseshequ.info`
- `jacekamdajedem.info`
- `atgj.net`

Transformer:

- `efpia.eu`
- `manao.eu`
- `helpz.eu`
- `fomojomo.ru`
- `kupivsem.ru`

Legitimate false positives include short, unfamiliar, or characteristically
DGA-like names. This is evidence of statistical resemblance, not evidence that
these domains are malicious or even currently resolvable.

## 6. Representative false negatives

### Reserved test

TF-IDF baseline, representative DGA-labeled domains classified as legit:

- `di7s1q7cx6n0.com`
- `havs1yb81ens.com`
- `zxflya.com.br`
- `will-framing.com`
- `toolkitheadphones.org`

Transformer:

- `field-trade-tackle.com`
- `faavun.co.kr`
- `sermonecanoergo.com`
- `brushlay-string.com`
- `animashocabrogati.com`

### Deduplicated holdout

TF-IDF baseline:

- `woodenmason.com`
- `scottishdownloaded.net`
- `cmwfs.fr`
- `validity-estonia.com`
- `vegas-meta.com`

Transformer:

- `list-drink-jacket.com`
- `aaekosriri.com`
- `woodenmason.com`
- `contraforindulg.com`
- `broloitshikkdrrqi.com`

Several misses resemble ordinary words or contain recognizable text, making
them harder to distinguish from legitimate domains. The false negatives can
matter operationally because DGA-like domains may pass as legitimate.

## 7. Practical implications

- On these two balanced, random datasets, the TF-IDF baseline is slightly
  stronger in overall accuracy and macro F1.
- The Transformer is more conservative against missing DGA-labeled examples:
  on test, it has 420 false negatives versus 530 for the baseline; on holdout,
  241 versus 276.
- That recall advantage comes with more false positives: test 558 versus 376,
  and holdout 324 versus 219.
- The small holdout results are consistent with test results. They do not
  establish performance on independently collected, real-world, or time-shifted
  traffic.
- False-positive rates near 5-8% on balanced samples would be a significant
  deployment concern depending on real-world domain prevalence and operational
  blocking policy.
- Softmax and logistic-regression scores are model scores, not calibrated
  probabilities.

No classification result proves that a domain is malicious, resolving, live,
owned by a threat actor, or part of an active DGA campaign.

## 8. Machine-readable outputs

Saved under `backend/models/transformer/`:

- `phase3e_evaluation.json`
- `phase3e_representative_errors.json`

Both outputs contain test and deduplicated-holdout results, confusion matrices,
counts and rates, representative errors, and model agreement statistics.

## 9. Integrity and scope

- Neither model was retrained.
- Neither checkpoint was modified.
- The test and holdout datasets were not modified.
- Split indices and preprocessing configuration were not modified.
- No hyperparameters were selected or tuned from these results.
- Test and holdout remained separate.
- No API or browser-extension development was performed.
