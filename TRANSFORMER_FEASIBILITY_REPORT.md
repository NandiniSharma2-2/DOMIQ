# DOMIQ Transformer Feasibility Report

**Assessment date:** 2026-12-11  
**Scope:** Architecture and feasibility only. No model or dataset was downloaded, no training was started, and no existing project file was modified.

## 1. Current project and data

The workspace currently contains dataset inspection/preparation scripts, cleaned CSV splits, a character TF-IDF + logistic regression baseline, and preprocessing tests. It does not yet contain a transformer model, prediction service, or FastAPI backend.

The preparation configuration describes a cleaned primary dataset, a 70/15/15 stratified split, seed 42, and a separate deduplicated holdout. The saved files contain:

| Set | Records | Legitimate | DGA |
|---|---:|---:|---:|
| Train | 69,999 | 34,999 | 35,000 |
| Validation | 15,000 | 7,500 | 7,500 |
| Test | 15,000 | 7,500 | 7,500 |
| Independent holdout | 8,487 | 4,260 | 4,227 |

The TF-IDF baseline uses 3–5 character n-grams. Its saved evaluation reports 93.96% test accuracy, 93.96% test macro F1, and 98.46% test ROC-AUC; test confusion matrix in `legit, dga` order is `[[7124, 376], [530, 6970]]`. Its joblib artifact is approximately 4.0 MiB.

Measured normalized hostname lengths across the train, validation, test, and holdout files: median 16 characters, 90th percentile 24, 95th percentile 28, 99th percentile 34, maximum 64. The DNS hostname maximum is 253 ASCII characters, so runtime inference must still accommodate longer valid names than those observed in this dataset.

## 2. Transformer architecture comparison

### Option A — Compact character-level Transformer trained for this task

Represent each ASCII hostname character as a token and train a small encoder and classification head directly on the labeled domain corpus.

**Advantages**

- Character tokens directly preserve the distinguishing surface patterns of DGA strings.
- Dots, hyphens, digits, and label boundaries remain explicit rather than being split into arbitrary natural-language subwords.
- Small vocabulary, short sequences, and a compact model are compatible with CPU-only training.
- Straightforward to mask padding, produce domain embeddings, and train the DGA/legitimate classifier end-to-end.
- No downloaded pretrained weights are required.

**Limitations**

- It has no broad language pretraining; 100k labeled examples are modest for learning rich representations from scratch.
- It may learn dataset-specific patterns and struggle with unseen DGA families, new TLD distributions, or distribution shifts.
- A Transformer is not guaranteed to outperform the TF-IDF baseline on this data; controlled evaluation is necessary.

**Suitability:** Best fit for the first transformer experiment under the actual hardware constraints. Use conservative model size and early stopping.

### Option B — Pretrained byte-level or character-level encoder (e.g. ByT5 or CANINE)

Use a pretrained model that consumes bytes or characters, then fine-tune its encoder representation for binary classification.

**Advantages**

- Avoids dependence on whole-word/subword vocabulary coverage for novel strings.
- Naturally represents digits and punctuation and can handle unusual character combinations.
- Pretraining may provide useful low-level patterns before supervised DGA training.

**Limitations**

- A general-language pretraining corpus may not teach useful distinctions between generated and legitimate hostnames.
- Byte-/character-level encoders are typically much larger and more computationally demanding than the proposed compact model.
- ByT5 is an encoder-decoder model; using only its encoder for classification is feasible but adds complexity and leaves decoder capacity unused.
- Large checkpoints and fine-tuning optimizer states are impractical with the current low free memory and CPU-only PyTorch setup.
- Model files would need to be obtained later, with separate approval; none were downloaded for this assessment.

**Suitability:** Worth considering as a later comparison if the compact model is inadequate and suitable hardware/resources are available. Not recommended as the first implementation here.

### Option C — Pretrained natural-language subword encoder (e.g. BERT-family)

Tokenize each hostname with an ordinary pretrained language tokenizer and fine-tune a sequence classifier.

**Advantages**

- Mature tooling, pretrained checkpoints, and standard classification heads.
- Natural-language subword pretraining can transfer useful general representations in some tasks.

**Limitations**

- Natural-language tokenizers may fragment unusual domain strings inconsistently, combine common strings into large tokens, or map rare characters to unknown tokens.
- The data is not natural prose; the linguistic pretraining objective and vocabulary are mismatched to DGA character sequences.
- For these short hostnames, token-level semantics are unlikely to justify the extra dependency and checkpoint cost without evidence.

**Suitability:** Less appropriate than byte-/character-level input for the research question. Could serve only as an explicitly justified later comparison.

### Recommendation

Start with **Option A: a compact character-level Transformer encoder trained end-to-end for DGA versus legitimate classification**. This best preserves the domain-specific signal, avoids downloading weights, and is small enough to attempt on the available CPU. Keep the existing TF-IDF implementation and artifacts unchanged as the comparison baseline. Do not assume the Transformer will beat it.

## 3. Tokenization, embeddings, and classification

### Input preparation

1. Reuse the saved normalization policy for training and prediction: lowercase and trim, extract a hostname if a URL is supplied, remove a trailing dot and leading `www.`, and validate the resulting hostname. Keep this policy aligned with `preprocessing_config.json`.
2. Canonicalize internationalized names to their ASCII IDNA form before character tokenization, or reject unsupported forms consistently. This prevents a different byte/character representation at inference than during training.
3. Use a character vocabulary for `a-z`, `0-9`, `.`, and `-`, plus `[PAD]`, `[UNK]`, `[CLS]`, and `[SEP]`. Reject invalid hostname characters through hostname validation; `[UNK]` remains a defensive path rather than silently accepting malformed names.
4. Encode as `[CLS] + hostname characters + [SEP]`. Digits and hyphens each get their own tokens; `.` remains a token so subdomain/TLD boundaries are preserved.
5. Use a maximum encoded length of 256 (253 hostname characters plus two boundary tokens, with one position of spare capacity). Dynamically pad each batch to its longest encoded item. Current data has a maximum hostname length of 64, so it fits without truncation. Never silently truncate a longer valid runtime hostname; reject it explicitly if it exceeds the model limit.

### Encoder and pooling

Recommended initial configuration: learned character embeddings plus positional embeddings, a 4-layer Transformer encoder, hidden size 128, 4 attention heads, feed-forward size 512, and dropout around 0.1. Use a binary classification head over the resulting domain representation.

For an explicit pooled embedding, take the encoder's per-character hidden states and compute a masked mean over hostname character positions only:

`embedding = sum(hidden_state * character_mask) / max(sum(character_mask), 1)`

The mask is 1 for real hostname characters and 0 for padding and special tokens. This ensures padded positions do not affect the pooled representation; excluding `[CLS]` and `[SEP]` also keeps the pooled vector representative of the hostname characters. The pooled vector feeds a small classification head (for example, dropout plus a linear layer) producing two logits, `legit` and `dga`.

The model may also expose the `[CLS]` vector for an ablation, but the masked character mean should be the initial, explicitly padding-safe pooling strategy. Softmax scores should be reported as model scores, not guaranteed probabilities of maliciousness.

## 4. Actual system hardware and software

Inspected on the local Windows 11 machine:

| Resource | Observed |
|---|---|
| CPU | 13th Gen Intel Core i5-1335U |
| CPU cores | 10 physical / 12 logical |
| Installed RAM | 16,786,771,968 bytes (about 15.63 GiB) |
| Available RAM at inspection | about 1.4–1.8 GiB, varying between checks |
| Display adapter | Intel Iris Xe Graphics; Windows reports about 2 GiB adapter memory, which may be shared system memory rather than dedicated VRAM |
| NVIDIA tooling | `nvidia-smi` not found |
| PyTorch | 2.9.1+cpu; `torch.cuda.is_available()` is false |
| Transformers | 4.57.3 installed locally |
| Tokenizers | 0.22.1 installed locally |

There is an integrated Intel GPU, but the installed PyTorch build exposes no GPU accelerator. Therefore the proposed training should be planned and estimated as CPU-only; the reported adapter-memory figure is not usable PyTorch VRAM. The low currently available system memory is a practical constraint. Close memory-heavy applications and recheck free RAM before training; avoid paging.

## 5. Resource estimates and starting configuration

These are engineering estimates, not measured benchmark results. They assume the compact 4-layer, 128-hidden-size character encoder above, 70k training examples, dynamic batch padding, and CPU execution.

| Resource | Initial estimate |
|---|---|
| Sequence length | Up to 256 tokens; data observed max is 66 including boundary tokens |
| Batch size | Start at 16; try 32 only after a short memory/runtime smoke check |
| Model parameters | Approximately 0.8–1.0 million, depending on implementation details |
| FP32 model weights | Approximately 3–4 MiB |
| Checkpoint with optimizer state | Usually tens of MiB for this model; exact size depends on saved state |
| Training process RAM | Roughly 1.5–3 GiB beyond normal OS/app use, including Python/PyTorch, batches, activations, and optimizer; measure on the first run |
| GPU memory | Not applicable to current PyTorch runtime |
| CPU duration | Rough estimate 10–60 minutes per epoch; 5–15 epochs with early stopping could take roughly 1–15 hours including validation. Actual throughput must be measured before committing to a full run. |

The broad runtime range reflects CPU kernel efficiency, thread configuration, dynamic padding, and the 256-token upper limit. It is not a promise. Begin only with a one-epoch smoke run and resource measurement after approval. If free memory remains near 1.5 GiB, training may page or fail; use a smaller batch or arrange more free RAM before running.

The pretrained byte/character alternatives are substantially larger: weights alone for commonly used small pretrained models can range from hundreds of MiB to over 1 GiB, with fine-tuning requiring additional optimizer and activation memory. That does not fit the current no-download, low-free-memory conditions as a sensible first experiment.

## 6. Experimental design

1. **Freeze the comparison protocol.** Use the exact saved 69,999 / 15,000 / 15,000 primary split and seed 42 for the Transformer. Do not repartition to improve results.
2. **Select using validation only.** Choose model configuration, early stopping epoch, and any operating threshold using validation data. The test set and external holdout must not guide hyperparameter choices.
3. **Match final fitting.** For the final reported primary test result, follow the baseline convention: select settings on train/validation, refit the chosen configuration on train plus validation, then evaluate once on the untouched test set. Preserve a validation-selected checkpoint if needed for development, clearly distinguishing it from the final refit.
4. **Keep the external holdout separate.** Evaluate it after decisions are fixed. It is an additional holdout from the supplied data, not evidence of performance on all real-world domains.
5. **Compare like-for-like.** Report TF-IDF and Transformer metrics on the same test and holdout records, using identical label order and normalization, and include model version/configuration and random seeds.
6. **Report required metrics.** Accuracy, per-class precision/recall, macro precision/recall, macro F1, ROC-AUC from continuous DGA scores, and confusion matrix with explicit `legit, dga` order.
7. **Inspect false positives.** Report false-positive count and legitimate false-positive rate (`FP / all legitimate`) on test and holdout. Examine false-positive examples for recurring TLD, length, digit, or character-pattern effects. Choose an operating threshold from validation only if prioritizing fewer false positives; then report the resulting recall trade-off and all metrics at that threshold.
8. **Avoid overclaiming.** The approximately balanced samples do not establish deployment precision at the much lower real-world prevalence of DGA domains. A DGA-like prediction is a classification signal only: it does not prove that the domain resolves, is live, or is malicious.

The current evaluation split is random and domain-disjoint, but there are no DGA-family or time labels in the inspected artifacts. A random split may place related generator patterns in train and test. If family/time metadata becomes available, add a separate family- or time-disjoint generalization experiment without replacing the agreed primary split.

## 7. Implementation roadmap

The following are proposed files; none are created or modified by this assessment:

1. `backend/src/embeddings/char_tokenizer.py` — deterministic character vocabulary, encoding, special tokens, IDNA handling, dynamic padding, and attention masks.
2. `backend/src/embeddings/char_transformer.py` — compact encoder, masked mean pooling, classifier head, configuration and model version.
3. `backend/src/training/train_transformer.py` — seeded CPU training, batch-size/thread controls, validation-based early stopping, checkpointing, and clear resource logging.
4. `backend/src/evaluation/evaluate_transformer.py` — fixed split loading, baseline-compatible metrics, confusion matrices, false-positive analysis, and separate holdout evaluation.
5. `backend/tests/test_char_tokenizer.py` and `backend/tests/test_transformer.py` — character/punctuation handling, padding-mask invariance, sequence boundary behavior, and deterministic output checks.
6. `backend/models/transformer/` — configuration, vocabulary, checkpoint, and evaluation artifacts, kept separate from `backend/models/baseline_tfidf/`.
7. Later, `backend/src/detection/predictor.py` — a model-loading abstraction that loads the selected model once, normalizes/validates input, returns label plus calibrated/qualified score, and exposes model metadata. Keep it independent of the API layer.
8. Later, `backend/src/api/` — FastAPI request/response models, health/model-info/analyze routes, bounded bulk requests, and explicit unavailable-model/error responses.

For eventual backend integration, the predictor should consume the same tokenizer/config saved with the checkpoint, use `eval()` and inference mode, and return a clear `legit-like`, `DGA-like`, or threshold-based `inconclusive` result. The API should not load a model per request or train during startup. The browser extension is out of scope for this phase.

## 8. Risks and limitations

- **Current memory pressure:** Only about 1.4–1.8 GiB was free during inspection; CPU training may page or fail until memory is freed.
- **Unverified runtime estimate:** No transformer benchmark has been run; estimates must be replaced with observed throughput in a smoke run after approval.
- **Limited training corpus:** The cleaned primary corpus has 99,999 examples, no DGA-family metadata, and balanced labels. This may limit generalization and operational threshold selection.
- **Dataset shift and prevalence:** Balanced test metrics cannot be directly interpreted as real-world precision; prevalence changes false-alarm rates.
- **Pretraining mismatch:** Pretrained language models may have weak relevance to random domain strings and consume significantly more memory.
- **IDNA and policy parity:** Data cleaning currently validates IDNA but retains the normalized source string; implementation must make the chosen ASCII canonicalization policy explicit and apply it identically at train and inference time.
- **Scores need calibration:** A classifier's softmax output is not automatically a calibrated probability. Calibration and threshold choice require validation-only methods and must be documented.
- **Classification is not verification:** The system predicts resemblance to labeled DGA examples; it cannot establish domain ownership, resolution, liveness, or malicious intent.
- **Environment reproducibility:** Python 3.13.3 and locally installed package versions were observed, but current `backend/requirements.txt` pins only pandas, scikit-learn, and joblib. A later implementation should pin compatible PyTorch and tokenizer dependencies after deciding whether an external Transformers dependency is needed.

## Recommendation: what to build next

After approval, implement the compact character tokenizer and a small supervised Transformer encoder with attention-mask-aware mean pooling, then run only a one-epoch CPU feasibility smoke test. Confirm peak RAM and examples/second before a full run. Preserve the existing TF-IDF baseline and agreed splits; proceed to full training only if the measured resource use is acceptable.
