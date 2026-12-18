# DOMIQ Transformer CPU Smoke-Test Report

## Status: completed one-epoch CPU smoke test

The authorized smoke-test run completed exactly one training epoch. The
immediate pre-training gate passed at **3.801 GiB**. The process ran on CPU
only, used seed **42** and batch size **16**, and used only `train.csv` and
`validation.csv`. The run did not access test or holdout data.

## 1. Hardware and environment

| Resource | Latest pre-check result |
|---|---|
| Operating system | Windows 11 |
| Python | 3.13.3 |
| CPU | 13th Gen Intel Core i5-1335U |
| CPU cores | 10 physical / 12 logical |
| Installed RAM | 15.63 GiB |
| Available RAM at immediate pre-check | **3.801 GiB** |
| Available RAM after training initialization | **3.685 GiB** |
| Available RAM after process exit | **4.098 GiB** |
| Peak process RSS during training | **429.621 MiB** |
| Training CPU utilization sample | **32.9%** |
| Pre-check process RSS | 191.3 MiB (pre-check only) |
| PyTorch | 2.9.1+cpu |
| CUDA availability | False |
| Training device | CPU |
| Workspace volume free space | 18.14 GiB |

PyTorch is the CPU-only build; no CUDA dependency or CUDA device is used.

## 2. Pre-training memory availability

The required minimum is 3 GiB. The immediate observation of 3.801 GiB passed
the gate, and the observed training-initialization value was 3.685 GiB. The
in-run guard remained above both the 3 GiB threshold and the 1.5 GiB critical
threshold throughout the completed epoch.

## 3. Intended model configuration

The smoke-test model configuration was serialized and the best checkpoint was
saved under the isolated smoke-test directory. The settings were:

| Setting | Authorized value |
|---|---:|
| Encoder layers | 4 |
| Hidden / embedding dimension | 128 |
| Attention heads | 4 |
| Feed-forward dimension | 512 |
| Dropout | 0.1 |
| Maximum sequence length | 256 |
| Batch size | 16 |
| Epochs | Exactly 1 |
| Device | CPU |
| Random seed | 42 |

The existing trainer defaults to 15 epochs, so a future run must explicitly
pass `--epochs 1 --batch-size 16 --seed 42`. No settings were changed.

## 4. Dataset safety

The pre-check confirmed that prepared data paths exist without reading their
contents. The training code references only `train.csv` and `validation.csv`;
test and holdout are not loaded by the training entry point.

The existing dataset, split index, and preprocessing configuration were not
regenerated or modified. The run did not open test.csv or holdout.csv, and no
test or holdout evaluation occurred.

## 5. Training and validation results

The observed training and validation results were:

- Training duration: **271.708 seconds**
- Training loss: **0.334234**
- Validation loss: **0.259319**
- Validation accuracy: **0.8936**
- Validation macro F1: **0.893585**
- Peak process RSS: **429.621 MiB**
- CPU utilization sample: **32.9%**
- Training examples processed: **69,999**
- Available RAM at initialization: **3.685 GiB**
- Available RAM at completion: **4.098 GiB**

## 6. Artifacts and protected files

- Created under `backend/models/transformer_smoke_test/`: `model_config.json`,
  `vocab.json`, `training_log.csv`, `smoke_test_summary.json`, and
  `best_model.pt`.
- TF-IDF model/evaluation, preprocessing configuration, split indices, and
  prepared datasets were not modified.

## 7. Recommendation

No full training or final test/holdout evaluation was performed. The
Transformer remains limited to this one-epoch CPU smoke-test result pending
approval.

This report contains no model-performance claim; no model training or
evaluation took place.
