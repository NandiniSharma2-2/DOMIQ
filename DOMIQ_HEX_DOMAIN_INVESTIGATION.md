# DOMIQ Hex-Like Domain Investigation

## Summary

The supplied domain, `d8f3a91c7e2b.com`, is classified `LEGITIMATE_LIKE` by the existing Transformer at the unchanged threshold of `0.626`. Direct CPU inference returned a DGA model score of `0.0389468595`; the FastAPI `/analyze` response returned the same score and class. The exact normalized domain was not found in the available train, validation, test, or holdout split files, so its dataset ground truth is unknown.

The score is a model output, not a calibrated probability. `LEGITIMATE_LIKE` does not guarantee safety, and the domain's hex-like appearance is not evidence that it is malicious or a false negative.

## Direct Transformer and API results

The existing predictor loaded `backend/models/transformer/best_model.pt` on CPU. `/health` reported `DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt` as loaded.

| Output | Observed value |
|---|---|
| Submitted domain | `d8f3a91c7e2b.com` |
| Exact normalized domain | `d8f3a91c7e2b.com` |
| Raw logits `[legit, dga]` | `[1.6785228252, -1.5273085833]` |
| Legit class score (class 0) | `0.9610531330` |
| Direct Transformer DGA score (class 1) | `0.0389468595` |
| API DGA score | `0.0389468595` |
| Operating threshold | `0.626` |
| Direct prediction | `LEGITIMATE_LIKE` |
| API HTTP status and prediction | `200`, `LEGITIMATE_LIKE` |
| Direct score/API score match | Yes |

Class order is `legit=0, dga=1`, and the classifier returns `DGA_LIKE` only when the class-1 score is at least `0.626`. The measured score is below that threshold.

## Tokenization and character-level input

The tokenizer preserved the domain as lowercase ASCII. Its character vocabulary maps `[PAD]=0`, `[UNK]=1`, `[CLS]=2`, `[SEP]=3`, followed by `abcdefghijklmnopqrstuvwxyz0123456789.-`.

Character sequence, between the special tokens:

```text
d 8 f 3 a 9 1 c 7 e 2 b . c o m
```

Token IDs:

```text
[2, 7, 38, 9, 33, 4, 39, 31, 6, 37, 8, 32, 5, 40, 6, 18, 16, 3]
```

Descriptive characteristics: hostname length 16; 9 alphabetic characters; 6 numeric characters; 0 hyphens; digit ratio `0.375`; character diversity 15; TLD `com`. These describe the string only and do not provide threat intelligence.

## Dataset lookup

Searched the project data under `backend/data/` for the exact normalized domain. No match was found in the available split files:

- `backend/data/processed/train.csv`
- `backend/data/processed/validation.csv`
- `backend/data/processed/test.csv`
- `backend/data/processed/holdout.csv`

The domain therefore has no label or split assignment in these files. **Its ground truth is unknown.** This investigation did not train, tune, or evaluate against any dataset; the dataset check was an exact-string lookup only.

## Comparison with recorded Transformer false negatives

The existing `phase3e_representative_errors.json` contains 20 representative Transformer false negatives each for test and holdout. Those recorded examples have DGA labels in their source evaluation sets, but this domain does not.

| Representative set | Representative score range | Digit-bearing examples | Hyphen-bearing examples |
|---|---:|---:|---:|
| Test false negatives (20 examples) | 0.001394–0.006795 | 0 | 4 |
| Holdout false negatives (20 examples) | 0.001534–0.013067 | 0 | 2 |

Examples include `field-trade-tackle.com` (test, score `0.001394`), `aaekosriri.com` (holdout, `0.001593`), and `tonelikelihood.com` (holdout, `0.008413`). The target is more digit-rich than those listed examples and its score (`0.038947`) is higher than their representative score ranges, but it is still below the current decision threshold.

Thus, it shares the operational outcome “below threshold” with those false negatives, but its character pattern does not closely match the listed examples: none of the 40 listed representatives contains digits. These are representative examples, not the complete error distribution. Since the target has no ground-truth label, it cannot be identified as a false negative based on resemblance or model score.

The representative artifact was read as existing evidence; test and holdout were not reopened for scoring or reevaluation.

## Extension score display

The current popup and result-page renderers both read the API's `dga_model_score` field and format it with `.toFixed(6)`. Given the matching API response, the extension's code path should display **`0.038947`**, rounded to six decimal places, alongside the API classification.

This is a source-level confirmation of the display path, not a live Chrome/Edge extension interaction test. The browser pages available during this investigation are local-file previews without the extension `chrome.runtime` context, so actual extension rendering was not independently exercised.

## Integrity and scope

- No retraining, threshold change, model-weight change, or dataset modification was performed.
- The direct inference and in-process FastAPI route used the existing model pipeline on CPU.
- The checkpoint, vocabulary, and model configuration hashes were checked and match the values recorded in the prior investigation:
  - `best_model.pt`: `06316181A7B73D715E6B59692DC70ED964D0E1B3FBAFF7E7473A057E6A1C887F`
  - `vocab.json`: `225C3E16DBE04E75CA4FBD2F98D4EFCB9AC8CDA9CF91AEE0D47BB19E0E66AD31`
  - `model_config.json`: `59DD500FB9A7BD362D17D31A25622EE4D57E5BB2AD21DBA4695302B8539ECBA1`
