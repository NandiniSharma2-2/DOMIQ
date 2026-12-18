# DOMIQ Phase 3G Validation Integrity and Baseline Performance Audit

## Status

Read-only audit complete. No test or holdout evaluation was rerun. No training,
checkpoint modification, threshold modification, dataset modification, split
modification, preprocessing modification, or baseline modification was
performed.

## Executive finding

The primary apparent validation-test gap is not explained by exact-domain
overlap or duplicate/conflict leakage. Train, validation, and test contain
disjoint exact normalized domains, no duplicate normalized domains, and no
cross-split label conflicts.

The Phase 3F TF-IDF validation result of approximately **99.01% accuracy**,
however, is not an independent estimate for the saved final TF-IDF pipeline.
The saved final pipeline is fitted on **train + validation**, and the Phase 3F
threshold sweep then chooses a threshold using validation predictions from that
same pipeline.

This creates a key validation-integrity issue:

- The validation result at threshold 0.513 is evaluated on validation rows that
  were already used to fit the saved pipeline.
- It is not a clean out-of-sample validation estimate for the saved pipeline.
- It is also threshold-optimized on validation, while test was not used.
- The large gap from approximately 99.01% validation accuracy to 93.96% test
  accuracy is therefore larger than a fair independent train-validation-test
  comparison would justify.

The baseline's train-only C=10 validation result remains close to test:

- Train-only C=10 validation accuracy: **0.9380**
- Train-only C=10 validation ROC-AUC: **0.9830895111111111**
- Saved pipeline test accuracy: **0.9396**
- Saved pipeline test ROC-AUC: **0.9846079822222223**

This close agreement indicates no obvious raw split-separation failure.

## 1. TF-IDF fitting procedure

The baseline script establishes two fitting stages:

### Candidate-selection stage

For each candidate C:

```text
model.fit(train_x, train_y)
```

Then validation is used only to predict scores and select C by validation macro
F1.

Therefore, the candidate C=10 validation performance is from a train-only-fitted
model, and validation labels are not used in parameter fitting in this stage.

For C=10, the existing artifact reports:

- Validation accuracy: **0.9380**
- Validation macro F1: **0.9379984083502517**
- Validation ROC-AUC: **0.9830895111111111**

### Final checkpoint stage

After C=10 is selected, the script creates the saved final pipeline and fits:

```text
combined_x = train_x + validation_x
combined_y = train_y + validation_y
final_model.fit(combined_x, combined_y)
```

The saved artifact `backend/models/baseline_tfidf/tfidf_logistic.joblib` therefore
contains a pipeline fitted on train plus validation, not exclusively training.

Finding:

- Training-only candidate pipelines do not fit validation.
- The saved final pipeline is fitted on train and validation.
- Validation is used again for Phase 3F threshold selection after this final
  pipeline is loaded.

## 2. Validation fitting and leakage

There is no evidence of exact-record leakage in the split contents:

- Train-validation overlap: **0**
- Train-test overlap: **0**
- Validation-test overlap: **0**
- Train/validation/test exact normalized-domain counts match the prepared rows:
  - Train: 69,999
  - Validation: 15,000
  - Test: 15,000

However, validation is not independent for the saved final model:

- Validation rows contribute to the final TF-IDF vocabulary and logistic-regression
  fitting because the final pipeline is fitted on train+validation.
- Validation rows then contribute to threshold selection.
- Validation is therefore both fitting data and selection data for the final
  checkpoint/operating-point pair.

This is selection leakage or target leakage in the strict evaluation sense,
even though it is not exact duplicate-row leakage.

## 3. Train, validation, and test split separation

The saved split-index artifact confirms:

- Train indices: 69,999
- Validation indices: 15,000
- Test indices: 15,000
- Union: 99,999
- Pairwise index overlap:
  - Train-validation: 0
  - Train-test: 0
  - Validation-test: 0

This covers all 99,999 cleaned primary records exactly once.

The prepared CSV exact normalized-domain sets have the same pairwise overlap
result: 0 in all three pairs.

Finding: raw split separation is intact.

## 4. Exact and normalized-domain overlap

Exact normalized domains are disjoint:

| Split pair | Overlap |
|---|---:|
| Train-validation | 0 |
| Train-test | 0 |
| Validation-test | 0 |

Each split also contains 0 duplicate normalized domains and 0 conflicting exact
labels.

Finding: there is no exact overlap or normalized-domain duplication leakage.

## 5. Duplicate and conflicting-label patterns

Within each split:

| Split | Duplicate normalized domains | Conflicting exact domains |
|---|---:|---:|
| Train | 0 | 0 |
| Validation | 0 | 0 |
| Test | 0 | 0 |

The cross-split exact-domain check found 0 normalized domains with conflicting
labels across splits.

Finding: duplicate or contradictory-label leakage is not present.

## 6. Domain-length distributions

### Overall split distributions

| Split | Minimum | Mean | Median | P90 | P95 | Maximum |
|---|---:|---:|---:|---:|---:|---:|
| Train | 6 | 16.808 | 16.0 | 24.0 | 28.0 | 53 |
| Validation | 6 | 16.914 | 16.0 | 24.0 | 28.0 | 64 |
| Test | 6 | 16.776 | 16.0 | 24.0 | 24.0 | 46 |

The test P95 in the measured distribution is 24.0, which differs slightly from
the audit's train and validation P95 of 28.0.

### Class-specific mean lengths

| Split | DGA mean | Legitimate mean |
|---|---:|---:|
| Train | 18.443 | 15.172 |
| Validation | 18.562 | 15.267 |
| Test | 18.440 | 15.112 |

The class length patterns are very close across splits:

- DGA means differ by at most 0.122 characters.
- Legitimate means differ by at most 0.155 characters.
- Median lengths are 18 for DGA and 14 for legitimate in all three splits.

Finding: overall and class-specific length distributions are stable. Length
differences do not explain a 5-point validation-test accuracy gap.

## 7. Character and n-gram characteristics

Top character frequencies are consistent:

| Character feature | Train | Validation | Test |
|---|---:|---:|---:|
| `o` | 0.081414 | 0.081344 | 0.082226 |
| `e` | 0.070555 | 0.071033 | 0.070936 |
| `.` | 0.067525 | 0.067111 | 0.067320 |
| `c` | 0.062879 | 0.062748 | 0.062178 |

The top 3-grams are also consistent:

| Trigram | Train | Validation | Test |
|---|---:|---:|---:|
| `.co` | 0.028247 | 0.027996 | 0.028076 |
| `com` | 0.027108 | 0.026889 | 0.027063 |
| `net` | 0.007143 | 0.007189 | 0.006986 |
| `org` | 0.004175 | 0.004233 | 0.004471 |

Character trigram Jaccard overlap:

| Pair | Jaccard similarity |
|---|---:|
| Train-validation | 0.632926 |
| Train-test | 0.623378 |
| Validation-test | 0.659749 |

The observed Jensen-Shannon divergence values were:

| Pair | Approximate divergence |
|---|---:|
| Train-validation | 0.029692 |
| Train-test | 0.030140 |
| Validation-test | 0.043874 |

These are small relative to the complete distribution and indicate no severe
sample-family shift.

Class character ratios are similar across splits:

| Split/class | DGA digit | Legitimate digit | DGA hyphen | Legitimate hyphen |
|---|---:|---:|---:|---:|
| Train | 0.036151 | 0.011043 | 0.001143 | 0.009689 |
| Validation | 0.036849 | 0.010315 | 0.001099 | 0.010166 |
| Test | 0.034425 | 0.011647 | 0.001157 | 0.009900 |

Finding: character and n-gram distributions are broadly stable.

## 8. Validation versus test pattern differences

No exact-domain overlap is present, but random split members naturally differ.
The aggregate distributions remain close.

Top-level-domain patterns are also close:

- Validation and test both have about 50.4-50.9% `.com` legitimate domains.
- DGA `.com` prevalence is 33.7867% in validation and 33.3333% in test.
- Major DGA TLD frequencies are similar in validation and test.
- Length and character ratios are close.

Finding: there is no strong evidence of a severe validation-versus-test
distribution shift. The difference is much more likely to be produced by the
saved baseline fitting and threshold-selection procedure than by a major pattern
change.

## 9. Preprocessing and label-code parity

The baseline loading/evaluation code and Transformer evaluation code use:

- Label order: `legit = 0`, `dga = 1`
- Confusion-matrix labels: `["legit", "dga"]`
- Prepared `normalized_domain` values

The baseline loads `normalized_domain` directly and maps labels to 0/1.
Validation and test use identical `load_split()` behavior in the baseline script.
The machine-readable baseline artifact confirms the same positive/negative
classes and label convention.

No Phase 3E test or holdout result suggests a preprocessing mismatch in the
separate model evaluation artifact.

Finding: validation and test use identical label/preprocessing conventions.

## 10. Data-leakage assessment

### No raw split leakage

No exact-domain overlap, duplicate record, or label conflict explains the
validation result.

### No preprocessing leakage

The preprocessing and label mappings are consistent.

### Validation reuse and threshold optimization

The saved baseline pipeline was:

1. C-selected using validation on train-only candidate models.
2. Refit on train plus validation.
3. Threshold-evaluated on validation in Phase 3F.

This makes the Phase 3F 99.01% value an **optimistic validation operating-point
estimate**, not a clean held-out estimate for the saved final checkpoint.

The baseline train-only C=10 validation metrics are much closer to test:

| Metric | Train-only validation C=10 | Saved pipeline test |
|---|---:|---:|
| Accuracy | 0.9380 | 0.9396 |
| ROC-AUC | 0.9830895111111111 | 0.9846079822222223 |

### Transformer comparison

The Transformer validation and test metrics are much closer because the
Transformer was trained only on train and evaluated on validation before test.
The saved Transformer was not refit on validation.

This prevents validation reuse of the saved Transformer checkpoint in the same
way as the saved final baseline pipeline.

## 11. Trustworthiness of validation results

The train-only C=10 validation result is trustworthy as a held-out model-selection
estimate for the C-selection stage.

The Phase 3F threshold result at 99.01% is not trustworthy as an independent
estimate for the final saved baseline checkpoint:

- It uses validation rows in the saved pipeline's fit.
- It is threshold-selected using validation.
- It is a deliberately optimized operating point with a 10% false-positive
  constraint.

The test metric of 93.96% is not a rerun of threshold 0.513. It is the existing
saved-pipeline test result at the pipeline's default 0.5 decision threshold.
The audit therefore should not describe the 99.01% and 93.96% numbers as directly
comparable operating points.

## 12. Threshold selection defensibility

The Phase 3F threshold-selection rule remains conceptually defensible:

- Thresholds were selected only from validation.
- The process did not use test or holdout.
- It explicitly constrained false-positive rate.

However, for the saved final baseline, the exact threshold 0.513 is not fully
defensible as independent validation-selected:

- The threshold was chosen after fitting the pipeline on validation.
- Validation therefore does not provide an independent held-out estimate.

A strictly defensible baseline procedure would require validation to be held out
from final fitting and threshold selection. Because no retraining or test
evaluation is authorized in this audit, the existing threshold is preserved but
should be labeled as optimistic and not validated independently.

## 13. Preferred model

The TF-IDF baseline should remain the preferred candidate under the existing
balanced test protocol.

Evidence:

- Test accuracy:
  - Baseline: 0.9396
  - Transformer: 0.9348
- Test macro F1:
  - Baseline: 0.939593632900435
  - Transformer: 0.9347944810048723
- Test ROC-AUC:
  - Baseline: 0.9846079822222223
  - Transformer: 0.9843794666666669
- Test false positives:
  - Baseline: 376
  - Transformer: 558
- Test false negatives:
  - Baseline: 530
  - Transformer: 420

The baseline has a small overall accuracy advantage and a meaningful
false-positive advantage. The Transformer has better DGA recall and fewer false
negatives.

The preferred decision should remain conditional:

- Prefer TF-IDF for balanced macro performance and fewer legitimate false alarms.
- Consider Transformer only if missed DGA-labeled domains are materially more
  costly than additional false alarms.
- Do not use the 99.01% validation threshold estimate as an isolated proof of
  baseline superiority.

## 14. Integrity statement

- No holdout evaluation was rerun.
- Test and holdout outputs already present in project artifacts were not modified.
- No model was retrained.
- No checkpoint was modified.
- No threshold was changed.
- No dataset, label, split-index, or preprocessing file was changed.
- Existing Phase 3E and Phase 3F artifacts were preserved.
