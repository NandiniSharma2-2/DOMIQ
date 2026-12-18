# DOMIQ Phase 3D Convergence Audit

## Status

Read-only audit complete. No test or holdout file was loaded. No evaluation,
training, checkpoint modification, dataset modification, baseline modification,
or split/preprocessing modification was performed.

## 1. Training history

The completed history contains epochs 1 through 10.

| Epoch | Training loss | Validation loss | Validation accuracy | Validation macro F1 |
|---:|---:|---:|---:|---:|
| 1 | 0.334234 | 0.259319 | 0.893600 | 0.893585 |
| 2 | 0.259826 | 0.249664 | 0.889400 | 0.889161 |
| 3 | 0.229775 | 0.210126 | 0.915600 | 0.915598 |
| 4 | 0.213018 | 0.198083 | 0.920733 | 0.920731 |
| 5 | 0.199225 | 0.234042 | 0.897200 | 0.897018 |
| 6 | 0.186882 | 0.186413 | 0.926067 | 0.926067 |
| 7 | 0.177175 | 0.177838 | 0.930067 | 0.930062 |
| 8 | 0.171632 | 0.167601 | 0.932200 | 0.932199 |
| 9 | 0.165936 | 0.172832 | 0.930133 | 0.930123 |
| 10 | 0.159552 | 0.169338 | 0.936400 | 0.936396 |

## 2. Loss analysis

Training loss decreased continuously from 0.334234 to 0.159552 across all 10
epochs. This indicates stable optimization and continued reduction of training
error.

Validation loss decreased from 0.259319 at epoch 1 to 0.169338 at epoch 10,
with an isolated increase at epoch 5 and another small increase at epoch 9:

- Epoch 4 to epoch 5: 0.198083 to 0.234042
- Epoch 8 to epoch 9: 0.167601 to 0.172832

Both validation-loss increases were temporary. Epoch 6 recovered below epoch 5,
and epoch 10 recovered below epoch 9. The final validation-loss improvement is
directly consistent with the final validation macro-F1 improvement.

## 3. Validation accuracy and macro-F1 analysis

Validation accuracy and macro F1 generally improved after epoch 2:

- Epoch 1 to epoch 4: accuracy improved 0.893600 to 0.920733.
- Epoch 5 was a temporary regression to 0.897200 accuracy.
- Epoch 6 through epoch 8 improved to 0.932200 accuracy.
- Epoch 9 was slightly below epoch 8.
- Epoch 10 reached 0.936400 accuracy.

Validation macro F1 followed the same pattern:

- Epoch 1: 0.893585
- Epoch 5 regression: 0.897018
- Epoch 8: 0.932199
- Epoch 9: 0.930123
- Epoch 10: 0.936396

Epoch 10 improved over epoch 9 by:

- Accuracy: +0.006267
- Macro F1: +0.006272

Macro F1 and accuracy improved together at epoch 10, and epoch 10 is the
maximum observed value for both metrics.

## 4. Improvement at epoch 10

Validation performance was still improving at epoch 10. Epoch 10 set the new
best values for validation accuracy and validation macro F1. Validation loss
also improved at epoch 10 relative to epoch 9.

The run reached no validation plateau: it ended immediately after a
clear positive validation-metric step.

## 5. Overfitting and instability assessment

No strong overfitting signal is present in the completed 10-epoch history:

- Training loss falls continuously.
- Validation loss is lower at epoch 10 than at epoch 1.
- The final training/validation losses are close at 0.159552 and 0.169338.
- Validation macro F1 ends at a strong and improving 0.936396.

There is some instability, but no sustained deterioration:

- Epoch 5 had elevated validation loss and lower validation metrics.
- Epoch 9 had a temporary validation-loss and metric regression.
- Epoch 10 recovered and exceeded every earlier checkpoint.

The pattern is consistent with normal epoch-level variance rather than
progressive overfitting.

## 6. Checkpoint verification

The saved checkpoint metadata reports:

- `best_epoch`: 10
- `best_validation_macro_f1`: 0.9363955120673315
- `label_to_id`: `{"legit": 0, "dga": 1}`

The training log confirms that epoch 10 had the maximum validation macro F1,
and no later epoch exists. The checkpoint therefore corresponds to the best
validation macro-F1 checkpoint.

The checkpoint configuration matches the approved architecture:

- Character vocabulary: 42
- Maximum length: 256
- Embedding dimension: 128
- Encoder layers: 4
- Attention heads: 4
- Feed-forward dimension: 512
- Dropout: 0.1
- Output classes: 2
- Seed: 42
- Batch size: 16
- CPU threads: 4

## 7. Smoke-test and full-training configuration comparison

The Phase 3C smoke run and Phase 3D full run share:

- CPU-only execution
- Seed 42
- Batch size 16
- CPU thread count 4
- Learning rate 0.0003
- Weight decay 0.01
- AdamW optimizer
- 4-layer, 128-dimension Transformer architecture
- Training and validation datasets only

Their first epoch is effectively identical: both report training loss
0.33423413875110697 and validation macro F1 0.8935846761933719. The full run
continued to epoch 10 and improved the validation macro F1 to 0.9363955120673315.
No test or holdout dataset was used by either run.

## 8. Recommendation

The current checkpoint should be locked for final evaluation.

The model has converged sufficiently at epoch 10 for a validation-based
checkpoint selection: training loss is still declining, validation loss is
near the minimum, and epoch 10 set the highest validation accuracy and macro F1.

Additional training is not justified on the evidence currently available.
The checkpoint improved at the final epoch, but the request's remaining decision
must use validation data only; therefore:

- Do not extend the run based on speculation.
- Do not use test or holdout performance to justify another run.
- Preserve `backend/models/transformer/best_model.pt` as the selected checkpoint.
- Begin final test and holdout evaluation only after explicit approval.
