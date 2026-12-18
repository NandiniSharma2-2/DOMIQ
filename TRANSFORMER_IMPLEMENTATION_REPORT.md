# DOMIQ Transformer Implementation Report

## Status and scope

Phase 3B implementation and unit testing are complete. No training was run, no
smoke test was run, and no models or datasets were downloaded. The browser
extension and API remain out of scope.

## Files created

- `backend/src/embeddings/char_tokenizer.py` — deterministic character vocabulary,
  domain/URL normalization, IDNA conversion, validation, dynamic padding, and masks.
- `backend/src/embeddings/char_transformer.py` — configurable encoder, masked mean
  pooling, embedding extraction, and two-class classifier.
- `backend/src/data/domain_dataset.py` — lazy CSV row-offset dataset and tensor collator.
- `backend/src/training/train_transformer.py` — CPU-oriented train/validation pipeline,
  early stopping, checkpoint/config/vocabulary saving, metric and RSS logging.
- `backend/src/evaluation/evaluate_transformer.py` — separate test and holdout evaluation.
- `backend/tests/test_char_tokenizer.py` — tokenizer and normalization tests.
- `backend/tests/test_transformer.py` — model, attention-mask, pooling, and inference tests.

## Existing files modified

- `backend/requirements.txt` — added the installed PyTorch version (`torch==2.9.1`)
  and `psutil` for the required process-memory logging.

No existing normalization helper, preprocessing configuration, split, dataset, TF-IDF
code, baseline model, or baseline evaluation file was modified.

## Architecture

The implementation uses a Transformer trained from scratch, with defaults:

| Component | Setting |
|---|---|
| Character vocabulary | `a-z`, `0-9`, `.`, `-` |
| Special tokens | `[PAD]`, `[UNK]`, `[CLS]`, `[SEP]` |
| Vocabulary size | 42 tokens |
| Character/position embeddings | 128 dimensions |
| Transformer encoder | 4 layers, 4 attention heads |
| Feed-forward dimension | 512 |
| Dropout | 0.1 |
| Maximum encoded length | 256 |
| Class order | `legit=0`, `dga=1` |

Forward returns two logits. `extract_domain_embeddings` separately returns a
128-dimensional domain vector. There is no pretrained architecture or weight loading.

## Tokenization and normalization

The tokenizer reuses the existing `normalize_domain` and `is_valid_hostname` helpers.
It trims and lowercases, extracts a URL hostname, removes the trailing dot and leading
`www.`, then converts to lowercase ASCII with Python's built-in IDNA codec and validates
the result. Valid inputs encode as `[CLS] + hostname characters + [SEP]`. Batch padding
is dynamic; PAD appears only in batches.

Unknown characters map explicitly to `[UNK]` through the character mapping API, but
invalid hostnames are rejected before domain encoding, rather than silently converted
into a plausible domain. As a safeguard, internal whitespace in a raw hostname or URL
hostname is rejected even though the legacy normalizer removes whitespace. The prepared
source datasets contain no internal-whitespace rows, so this does not change the
existing experiment data. The existing normalization code and config were left intact.

The tokenizer enforces the configured length and will not silently truncate. A valid
253-character DNS hostname plus `[CLS]` and `[SEP]` fits within the 256-token limit.

## Attention mask and pooling

The model passes the inverse of `attention_mask` as the Transformer's key-padding mask;
PAD positions therefore cannot contribute as attention keys. The explicit `character_mask`
marks hostname characters only. Masked mean pooling excludes PAD, `[CLS]`, and `[SEP]`.
Tests cover both the encoder padding mask and that extra right-padding does not change a
domain embedding in evaluation mode.

## Training pipeline preparation

`train_transformer.py` exposes configurable seed, CPU thread count, batch size, learning
rate, epoch count, and patience. Its default batch size is 16. It uses CPU, cross-entropy,
AdamW, a seeded shuffled train loader, validation metrics, validation macro-F1 early
stopping, best-checkpoint saving, training-loss/validation logs, and process RSS logging.
The CSV dataset stores row offsets and fetches records on demand rather than retaining
full text columns. Training opens only `train.csv` and `validation.csv`; it does not load
test or holdout data.

When approved for a future phase, the entry point is:

```powershell
python -m backend.src.training.train_transformer
```

This command was **not run** in Phase 3B.

## Evaluation pipeline preparation

`evaluate_transformer.py` reports accuracy, DGA precision and recall, macro precision,
macro recall, macro F1, ROC-AUC from continuous DGA softmax scores, confusion matrix in
`legit, dga` order, false-positive count, and legitimate-domain false-positive rate.
Test and holdout are evaluated in separate passes and stored under separate keys. Scores
are explicitly described as model scores, not calibrated probabilities.

## Research and integrity checks

- The saved split index, preprocessing configuration, TF-IDF model, and TF-IDF evaluation
  hashes match their pre-implementation values.
- Prepared split sizes remain train 69,999, validation 15,000, test 15,000, and holdout
  8,487.
- Applying the tokenizer's IDNA ASCII canonicalization to all 108,486 prepared records
  changed zero domain strings.
- The IDNA audit found zero canonicalization-induced duplicate groups, zero conflicting
  label groups, and zero cross-split canonical overlaps.
- The existing primary and 10k source datasets contain zero internal-whitespace domain
  rows.
- Training and validation are the only datasets opened by the training pipeline.
- DGA-like classification is not described as proof that a domain is malicious, live,
  or resolving.

## Unit tests and import verification

Executed only the two newly created unit-test modules:

```powershell
python -m unittest backend.tests.test_char_tokenizer backend.tests.test_transformer -v
```

**Result: 22 tests passed.** The tests use small synthetic examples and do not load the
prepared dataset files.

Also imported the training and evaluation modules without invoking their guarded
`main()` functions. Both imports succeeded.

## Known limitations and unresolved issues

- No training or throughput benchmark has been performed; CPU time and peak RAM remain
  unverified. The machine had only about 1.4–1.8 GiB available memory at the last
  inspection. Recheck memory and obtain approval before any training run.
- The built-in Python IDNA codec is the explicit canonicalization implementation.
  Alternative IDNA standards/versions could produce different encodings and must not be
  introduced without a corresponding data audit.
- The legacy preprocessing helper removes all whitespace. The tokenizer rejects
  internal whitespace at input boundaries to avoid accepting malformed hostnames.
  Existing inspected datasets have no such rows, but future raw-data ingestion should
  retain this rule and report rejected inputs.
- Random domain splits do not establish generalization to unseen DGA families or time
  periods; the prepared metadata has no family/time labels.
- Softmax scores are uncalibrated model scores, and the balanced dataset does not
  establish deployment false-alarm rates at real-world class prevalence.
- No FastAPI prediction service or browser extension was implemented.

## Completion

The character-level Transformer, tokenizer, training/evaluation preparation, and focused
unit tests are implemented. The TF-IDF baseline and research objective remain unchanged.
No training, smoke testing, model downloads, API development, or extension development
occurred. Stop here pending explicit review and approval.
