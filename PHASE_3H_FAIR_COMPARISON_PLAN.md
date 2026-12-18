# DOMIQ Phase 3H Fair Model Comparison Plan

## Status

Read-only planning only. No model training, test evaluation, holdout evaluation,
threshold change, checkpoint change, dataset change, or artifact replacement is
included in this plan.

## 1. Current experimental limitations

The existing experiments are not exactly methodologically equivalent.

### Existing TF-IDF baseline

The existing pipeline candidate selection used:

- Fit data: `backend/data/processed/train.csv`
- Selection data: `backend/data/processed/validation.csv`

The candidate C value was selected using validation macro F1. C = 10.0 was
chosen.

The existing saved baseline was then fitted again on:

- `train.csv`
- `validation.csv`

Its saved checkpoint is therefore fitted on 84,999 records:

- 69,999 training records
- 15,000 validation records

The final baseline checkpoint was subsequently used in:

- Phase 3E test evaluation
- Phase 3E deduplicated-holdout evaluation
- Phase 3F validation threshold analysis

Thus the saved baseline is influenced by validation in both fitting and
operating-threshold selection.

### Existing Transformer

The existing Transformer was trained on:

- `backend/data/processed/train.csv`

Validation was used for:

- Best-epoch checkpoint selection
- Validation macro-F1 monitoring
- Saving `best_model.pt`

The existing Transformer did not fit model weights on validation rows.

It was trained on 69,999 records and has 10 epochs of training history. Its
checkpoint is epoch 10.

The Transformer then participated in:

- Phase 3E test evaluation
- Phase 3E deduplicated-holdout evaluation

No test or holdout result was used to change the Transformer checkpoint.

## 2. Fair comparison protocol

The recommended fair protocol is a train-only experimental comparison.

Both experimental models must receive exactly the same fitting data:

- `backend/data/processed/train.csv`
- 69,999 records
- Existing label mapping: legit = 0, DGA = 1

Validation must be used only for:

- Hyperparameter or C selection
- Threshold selection
- Early stopping or checkpoint selection

Test and holdout must not be read or used in model selection.

### TF-IDF experimental model

Create a separate train-only baseline experimental pipeline:

1. Use character TF-IDF 3-5 grams.
2. Use sublinear TF.
3. Keep maximum features at 100,000.
4. Use balanced logistic regression.
5. Use candidate C values 0.1, 1.0, and 10.0.
6. Fit each candidate only on `train.csv`.
7. Evaluate candidates only on `validation.csv`.
8. Select C only by validation macro F1.
9. Preserve the selected train-only pipeline as a separate experiment.
10. Do not refit it on validation.

### Transformer experimental model

The existing Transformer can serve in the fair comparison without retraining.
It was fitted only on `train.csv`, while validation influenced checkpoint
selection. This is a valid comparison arm when both models are compared only
after model/threshold selection is frozen.

However, its current checkpoint must be interpreted as validation-selected:

- It is epoch 10.
- Validation macro F1 reached 0.9363955120673315.
- Validation was used for checkpoint choice.

This is equivalent to the train-only baseline protocol in fitting terms:

- Neither model is fitted on validation.
- Validation is used for checkpoint/hyperparameter selection.
- Test and holdout remain excluded.

## 3. Threshold protocol

Threshold selection must be frozen separately for each model using validation:

- For the TF-IDF train-only candidate, select C on validation.
- Select the train-only TF-IDF threshold on validation.
- Select the Transformer threshold on validation.
- Do not carry the Phase 3F thresholds forward automatically.
- Recreate thresholds because the Phase 3F thresholds were computed for the
  existing, train+validation TF-IDF pipeline.

The existing 0.513 and 0.626 thresholds belong to their existing Phase 3F
artifacts and must not be silently treated as thresholds for new train-only
models.

## 4. Existing Transformer without retraining

The existing Transformer is usable as-is for a fair train-only comparison:

- Preserve `backend/models/transformer/best_model.pt`.
- Preserve `backend/models/transformer/model_config.json`.
- Preserve `backend/models/transformer/vocab.json`.
- Preserve the existing full-training and Phase 3E/3F artifacts.

No retraining is needed to establish the Transformer arm. The only required
future work would be:

1. Define a validation-selected operating threshold.
2. Apply it to the existing locked checkpoint.
3. Run the final evaluation only after final protocol approval.

No training or test/holdout evaluation is authorized by this plan.

## 5. Separate train-only TF-IDF model

A train-only TF-IDF model must be created as a separate experimental artifact.
It must not replace or overwrite:

- `backend/models/baseline_tfidf/tfidf_logistic.joblib`
- `backend/models/baseline_tfidf/evaluation.json`

The separate directory recommended for the future approved phase is:

- `backend/models/baseline_tfidf_train_only/`

Expected artifacts:

- `tfidf_logistic.joblib`
- `evaluation.json`
- `validation_runs.json`
- `selected_threshold.json`
- `training_metadata.json`

These names are proposals only. No files should be created under this plan.

## 6. Test-set diagnostic limitation

The reserved test set has already been evaluated for both existing models.
It can be retained as a diagnostic comparison, but it is no longer completely
independent in a historical experiment-management sense.

Current test limitations:

- Test results have been viewed.
- Test behavior informed the narrative and prior model review.
- Test was not used for hyperparameter or threshold tuning in the original
  training runs, but it has now been inspected in Phase 3E.
- Repeated test use increases the risk of the test set becoming a
  de facto selection set.

The test set should not be used again for new threshold or C selection.

If a future approved fair comparison is run:

1. Freeze C and Transformer checkpoint.
2. Freeze each threshold using validation only.
3. Then run one test pass for both models.
4. Report existing diagnostic test results separately from the new locked
   fair-comparison result.

No test re-evaluation is authorized in this plan.

## 7. Holdout status

The additional deduplicated holdout has already been evaluated in Phase 3E.
It is:

- A separate deduplicated dataset from the cleaned primary data
- Disjoint from the cleaned primary dataset
- Not an independently collected external dataset
- Not currently available as a pristine final evaluation set

It must not be used for model/threshold selection.

No holdout re-evaluation is authorized in this plan.

## 8. Independent final evaluation availability

No genuinely independent final evaluation dataset remains among the existing
DOMIQ artifacts:

- `test.csv` has already been evaluated for both existing models.
- `holdout.csv` has already been evaluated for both existing models.
- Neither can be treated as untouched final evidence for a new comparison
  protocol.

Therefore, the strongest defensible short-term approach is:

- Use train-only validation for a frozen fair-comparison protocol.
- Treat existing test and deduplicated-holdout results as diagnostic historical
  evidence only.
- Obtain a genuinely independent, not previously evaluated dataset for any final
  production claim.

The held-out status of a future independent dataset must be verified:

- No overlap with train, validation, or test
- No duplicate or conflicting labels
- No preprocessing/data-source leakage
- No result-driven selection
- Separate test and holdout passes

## 9. Data leakage safeguards

Future approved execution must enforce:

1. Fit or train only on `train.csv`.
2. Use `validation.csv` only for C/checkpoint/threshold selection.
3. Never fit either model on validation.
4. Never tune using test or holdout.
5. Freeze the model and threshold before test evaluation.
6. Run test once for the final locked models.
7. Run deduplicated holdout only after test decisions are frozen.
8. Preserve raw metrics and checkpoints in separate directories.
9. Record exact training row counts and label mapping.
10. Store no test or holdout score in model-selection metadata.

## 10. Expected evaluation procedure

After approval:

1. Confirm the existing Transformer checkpoint and architecture.
2. Create the separate train-only TF-IDF experimental pipeline.
3. Select train-only TF-IDF C using validation macro F1.
4. Select thresholds for both models using validation only.
5. Lock the checkpoint, C, and thresholds.
6. Evaluate test once for both locked models.
7. Evaluate the deduplicated holdout once, independently, after test is frozen.
8. Write a separate fair-comparison report.

The final report must identify:

- Exact fitting data
- Validation-selection data
- Selected C and threshold
- Test metrics
- Deduplicated-holdout metrics
- Confusion matrices
- Error counts and rates
- Diagnostic comparison with previously viewed test/holdout artifacts

## 11. Exact files that would be created or modified

New directories and files proposed for a future approved fair-comparison phase:

- `backend/models/baseline_tfidf_train_only/`
- `backend/models/baseline_tfidf_train_only/tfidf_logistic.joblib`
- `backend/models/baseline_tfidf_train_only/evaluation.json`
- `backend/models/baseline_tfidf_train_only/validation_runs.json`
- `backend/models/baseline_tfidf_train_only/selected_threshold.json`
- `backend/models/baseline_tfidf_train_only/training_metadata.json`
- `PHASE_3H_FAIR_COMPARISON_REPORT.md`

Existing artifacts that must not be modified:

- `backend/models/transformer/best_model.pt`
- `backend/models/transformer/model_config.json`
- `backend/models/transformer/vocab.json`
- `backend/models/baseline_tfidf/tfidf_logistic.joblib`
- `backend/models/baseline_tfidf/evaluation.json`
- `backend/models/transformer/phase3e_evaluation.json`
- `backend/models/transformer/phase3e_representative_errors.json`
- `backend/models/phase3f_threshold_results.json`
- `backend/models/phase3f_threshold_sweep.csv`
- `backend/models/phase3f_precision_recall_roc.png`
- `backend/data/processed/train.csv`
- `backend/data/processed/validation.csv`
- `backend/data/processed/test.csv`
- `backend/data/processed/holdout.csv`
- `backend/models/split_indices.json`
- `backend/models/preprocessing_config.json`

This plan does not create or modify any of these files.
