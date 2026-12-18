# DOMIQ Phase 3D Full Transformer Training Plan

## Status

Read-only preparation complete. No training, test evaluation, holdout evaluation,
dataset modification, split modification, preprocessing modification, or TF-IDF
baseline modification is proposed by this document.

## 1. Phase 3C findings

The Phase 3C smoke report records a successful one-epoch CPU run.

| Item | Observed value |
|---|---:|
| Seed | 42 |
| Batch size | 16 |
| Epoch count | 1 |
| Training examples | 69,999 |
| Training duration | 271.708 seconds |
| Peak process RSS | 429.621 MiB |
| CPU utilization sample | 32.9% |
| Training loss | 0.334234 |
| Validation loss | 0.259319 |
| Validation accuracy | 0.8936 |
| Validation macro F1 | 0.893585 |
| Initial available RAM | 3.685 GiB |
| Final available RAM | 4.098 GiB |

The smoke-run summary, training log, model configuration, and best checkpoint
are all under `backend/models/transformer_smoke_test/`.

## 2. Checkpoint and architecture verification

The saved checkpoint metadata reports:

- `best_epoch`: 1
- `best_validation_macro_f1`: 0.8935846761933719
- `label_to_id`: `{"legit": 0, "dga": 1}`
- 52 tensors in `model_state_dict`

The saved model configuration matches the approved architecture:

| Setting | Value |
|---|---:|
| Vocab size | 42 |
| Maximum length | 256 |
| Embedding dimension | 128 |
| Encoder layers | 4 |
| Attention heads | 4 |
| Feed-forward dimension | 512 |
| Dropout | 0.1 |
| Output classes | 2 |
| Pooling | Masked mean over hostname character positions |
| Optimizer | AdamW |
| Learning rate | 0.0003 |
| Weight decay | 0.01 |

The checkpoint is consistent with the approved compact character-level
Transformer and contains no test or holdout-evaluation results.

## 3. Training script audit

The existing `train_transformer.py` defaults are:

- Seed: 42
- Batch size: 16
- CPU threads: 4
- Epoch limit: 15
- Patience: 3
- Learning rate: 0.0003

The script uses a seeded shuffled training loader and a deterministic,
non-shuffled validation loader. It computes validation accuracy and macro F1,
saves a checkpoint whenever validation macro F1 strictly improves, and resets
the epochs-without-improvement counter on every improvement.

The early-stopping stop condition is:

- Continue if validation macro F1 improves.
- Otherwise increment the non-improvement counter.
- Stop when the counter reaches the configured patience.

This implementation is suitable for Phase 3D as-is. It must be launched with
explicit CPU-only, batch-size, epoch-limit, patience, seed, and output-directory
arguments.

## 4. Dataset and integrity confirmation

The training entry point constructs datasets only for:

- `backend/data/processed/train.csv`
- `backend/data/processed/validation.csv`

It does not construct or evaluate `test.csv` or `holdout.csv`. The separate
evaluation module contains test and holdout paths, but it is not invoked by the
training entry point.

Observed prepared split sizes are:

- Train: 69,999 rows
- Validation: 15,000 rows
- Test: 15,000 rows
- Holdout: 8,487 rows

The TF-IDF baseline model and evaluation, split indices, preprocessing
configuration, and prepared datasets must remain unchanged. Test and holdout
files must not be opened during training.

## 5. Full-training duration estimate

This is an estimate, not a measured guarantee.

Using the observed Phase 3C duration of 271.708 seconds as the per-epoch
baseline:

| Configuration | Estimated runtime |
|---|---:|
| 1 epoch | 4.528 minutes |
| 3 epochs | 13.585 minutes |
| 5 epochs | 22.642 minutes |
| 10 epochs | 45.285 minutes |
| 15 epochs | 67.927 minutes |

The estimate assumes the same host load, CPU scheduling, memory pressure,
dynamic padding, 4 CPU threads, and 15,000-example validation pass. Runtime
may vary. No measured epoch throughput is more reliable for a wall-clock
forecast than this observed epoch result.

## 6. Proposed full-training configuration

Recommended configuration:

| Setting | Proposed value |
|---|---:|
| Device | CPU only |
| Seed | 42 |
| Batch size | 16 |
| CPU threads | 4 |
| Epoch limit | 10 |
| Early-stopping patience | 3 |
| Learning rate | 0.0003 |
| Weight decay | 0.01 |
| Optimizer | AdamW |
| Output directory | `backend/models/transformer/` |

Rationale:

- Ten epochs provide enough room for continued improvement beyond the strong
  one-epoch result while limiting a worst-case run to about 45 minutes.
- Three epochs of patience is a reasonable compromise: the 1.5 GiB critical
  guard and resource cost make a larger patience window unnecessarily costly.
- The one-epoch result should not be assumed to be the convergence peak.
- A 15-epoch default is not appropriate for an explicit full-training proposal;
  the user-approved limit should be used.

## 7. Resource safeguards

Before launching Phase 3D, the operator must:

1. Perform an immediate available-RAM check.
2. Stop if available RAM is below 3 GiB.
3. Confirm PyTorch reports no CUDA execution and run only on the CPU device.
4. Keep the trainer's in-batch stop guard enabled.
5. Stop immediately if available RAM reaches 1.5 GiB or lower.
6. Stop if available RAM falls below 3 GiB during training rather than forcing
   the run to continue.
7. Preserve the Phase 3C directory and artifacts.

The full-run artifacts must be written only to
`backend/models/transformer/`, not to the smoke-test directory.

## 8. Final checkpoint-selection procedure

The checkpoint-selection metric is validation macro F1.

For each epoch:

1. Train on `train.csv`.
2. Evaluate on `validation.csv`.
3. Record training loss, validation loss, accuracy, macro F1, ROC-AUC, RSS, and
   elapsed time.
4. If validation macro F1 is strictly greater than the saved best, save
   `best_model.pt` and update the best epoch and best validation macro F1.
5. If validation macro F1 ties the saved best, retain the earlier checkpoint;
   do not use validation loss or any other metric as a checkpoint-selection
   tie-breaker.
6. When the patience limit is reached, stop and preserve the last
   `best_model.pt`.

The selected checkpoint must correspond to the frozen architecture and label
mapping:

- Legitimate = 0
- DGA = 1

The Phase 3C checkpoint is a smoke-test artifact and must not be used as the
initial full-training checkpoint. Full training starts from a fresh seeded
initialization.

## 9. Test and holdout evaluation timing

Test and holdout evaluation must occur only after all Phase 3D training decisions
are fixed:

1. The epoch limit and patience are frozen.
2. The selected validation checkpoint is identified.
3. No further hyperparameter or checkpoint selection uses test or holdout.
4. The separate evaluation entry point loads the selected checkpoint.
5. Test and holdout are evaluated independently in separate passes.
6. Both final results are written outside or independently of the training
   artifacts as approved evaluation outputs.

The test set must be evaluated before the holdout set in the final evaluation
workflow, but neither should guide or alter checkpoint selection.

## 10. Expected outputs

The Phase 3D proposal is for the following separate outputs:

- `backend/models/transformer/model_config.json`
- `backend/models/transformer/vocab.json`
- `backend/models/transformer/training_log.csv`
- `backend/models/transformer/training_summary.json`
- `backend/models/transformer/best_model.pt`

The existing Phase 3C artifacts remain untouched under
`backend/models/transformer_smoke_test/`.

After approval, test and holdout evaluation would additionally produce
separate model metrics, but that evaluation is not part of this read-only plan
and must not begin in preparation.
