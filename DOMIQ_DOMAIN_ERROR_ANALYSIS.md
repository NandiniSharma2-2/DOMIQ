# DOMIQ Domain Analysis: `xerjowu3erq932.com`

## Summary

- The normalized domain `xerjowu3erq932.com` was not found in the available train, validation, test, or holdout CSVs. Its dataset ground truth is therefore **unknown**.
- Direct CPU inference with the existing Transformer returned a DGA model score of `0.4600782692`, matching the browser's rounded `0.460078` and the API response.
- The configured threshold is `0.626`; since `0.4600782692 < 0.626`, `LEGITIMATE_LIKE` is the correct output for the current model and threshold.
- This is not evidence that the domain is benign or malicious. A DGA-like model output is not proof of maliciousness, and an absent dataset label does not establish ground truth.
- No model, threshold, checkpoint, or dataset was changed.

## Dataset lookup and ground truth

Searched the available project data under `backend/data/` for the exact normalized string. The available split files are:

- `backend/data/processed/train.csv`
- `backend/data/processed/validation.csv`
- `backend/data/processed/test.csv`
- `backend/data/processed/holdout.csv`

No exact match was found in the processed data files. The domain was also not found in the existing representative evaluation error artifacts. Because it does not appear in the available labeled splits, there is no project dataset label or split to report. Its ground truth is **unknown**; the model prediction cannot substitute for a label.

## Direct inference and API comparison

The existing checkpoint was loaded on CPU through `TransformerPredictor` and the FastAPI application lifespan. `/health` reported the model loaded as `DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt`. The direct model call and `/analyze` route used the same loaded model and tokenizer.

| Field | Observed value |
|---|---|
| Submitted domain | `xerjowu3erq932.com` |
| Normalized domain | `xerjowu3erq932.com` |
| Raw logits `[legit, dga]` | `[0.1535668373, -0.0064607803]` |
| Legit class score (class 0) | `0.5399217606` |
| DGA class score (class 1) | `0.4600782692` |
| Operating threshold | `0.626` |
| Direct model classification | `LEGITIMATE_LIKE` |
| API HTTP status | `200` |
| API classification / score | `LEGITIMATE_LIKE` / `0.4600782692` |
| Direct inference/API match | Yes |
| Browser-reported score match | Yes, to six decimal places |

The prediction follows the configured class mapping `legit=0, dga=1` and rule `DGA_LIKE` when the class-1 score is at least the threshold. This domain is also below the conventional `0.500` threshold, so lowering only from `0.626` to `0.500` would not change its predicted class.

## Tokenization and character representation

The tokenizer normalized this already lowercase ASCII hostname without changing it. It represents the sequence as `[CLS]`, one ID per character, then `[SEP]`. Vocabulary IDs use `[PAD]=0`, `[UNK]=1`, `[CLS]=2`, `[SEP]=3`; characters follow `abcdefghijklmnopqrstuvwxyz0123456789.-`.

| Position | Token |
|---:|---|
| 0 | `[CLS]` |
| 1–18 | `x e r j o w u 3 e r q 9 3 2 . c o m` |
| 19 | `[SEP]` |

Token IDs:

```text
[2, 27, 8, 21, 13, 18, 26, 24, 33, 8, 21, 20, 39, 33, 32, 40, 6, 18, 16, 3]
```

Observed descriptive characteristics:

- Hostname length: 18
- Alphabetic characters: 13
- Numeric characters: 4
- Hyphens: 0
- Digit ratio: `4/18 = 0.222222`
- Character diversity: 14
- TLD: `com`

These are descriptive string properties, not threat-intelligence findings. The model's numerical result is consistent with the browser and API; it does not expose a rule-based explanation of which character patterns caused the score.

## Comparison with recorded false negatives

The Phase 3E representative-error artifacts contain examples from the previously evaluated test and holdout sets. Their listed Transformer false negatives were DGA-labeled by those datasets but scored below the Phase 3E decision boundary. Examples include:

| Previously recorded split | Example | Recorded DGA score |
|---|---|---:|
| Test | `field-trade-tackle.com` | 0.001394 |
| Test | `faavun.co.kr` | 0.002519 |
| Test | `animashocabrogati.com` | 0.003508 |
| Holdout | `list-drink-jacket.com` | 0.001534 |
| Holdout | `aaekosriri.com` | 0.001593 |
| Holdout | `broloitshikkdrrqi.com` | 0.003554 |

The score for `xerjowu3erq932.com` (`0.460078`) is much closer to the decision boundary than these listed examples, but it remains below both `0.500` and the selected `0.626` threshold. These representative examples are not a complete distribution, and their dataset labels do not establish this unseen domain's ground truth. Since this domain has no available label, it cannot be called a false negative.

The representative errors were read from existing artifacts; test and holdout were not reopened for scoring or reevaluation.

## Validation threshold trade-off

Phase 3F selected the Transformer threshold `0.626` using validation data only: maximize validation macro F1 while maintaining validation false-positive rate at or below 10%. The saved validation sweep reports:

| Transformer threshold | Validation accuracy | DGA recall | Macro F1 | False positives | False-positive rate | False negatives | False-negative rate |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.460 | 0.935133 | 0.948933 | 0.935121 | 590 | 7.8667% | 383 | 5.1067% |
| 0.500 | 0.936400 | 0.944800 | 0.936396 | 540 | 7.2000% | 414 | 5.5200% |
| 0.626 (selected) | 0.938333 | 0.933200 | 0.938332 | 424 | 5.6533% | 501 | 6.6800% |

On the validation set, lowering from `0.626` to `0.460` would reduce false negatives by 118 and raise DGA recall by about 1.57 percentage points, but increase false positives by 166 and false-positive rate by about 2.21 percentage points. At `0.460`, this domain's `0.460078` score would be just above the threshold and would classify as `DGA_LIKE`; at `0.461`, it would remain `LEGITIMATE_LIKE`. This illustrates the threshold boundary, not a basis for changing it.

The selected `0.626` threshold favors the best validation macro F1 under its stated false-positive-rate constraint. A lower threshold trades additional legitimate-domain alerts for fewer DGA misses; a higher threshold reduces false alarms but may miss more DGA-labeled samples. Threshold results are validation development results, not proof of real-world operating performance. No threshold makes the score a calibrated probability.

## Possible explanations

The observable evidence supports only these limited explanations:

1. The model gives this input a near-boundary score, but the selected threshold is higher, so the legitimate-like side wins.
2. The character-level model may not score every digit-containing or unfamiliar string as DGA-like; it learned statistical patterns from its training data rather than a deterministic “random-looking domain” rule.
3. There is no labeled example for this exact domain in the available splits to determine whether this output is a model error.

The available evidence does **not** establish whether the domain is malicious, benign, registered, active, or generated by a DGA.

## Recommended next step

Keep the checkpoint and threshold unchanged. If a reliable ground-truth assessment is available through the user's approved investigation process, record it separately with its source and confidence; do not infer a label from the model output or from the appearance of the string. If many independently labeled cases show unacceptable misses, request a separately approved threshold study using validation/development data and assess false-positive impact before any operating-point change. Do not treat this single unlabeled sample as justification to tune the threshold or add a heuristic.

## Scope and integrity

- No retraining or threshold selection was performed.
- No model weights, checkpoint, vocabulary, config, or dataset was modified.
- No new test or holdout evaluation was run.
- One domain was run through direct CPU inference and the in-process FastAPI `/analyze` route.
