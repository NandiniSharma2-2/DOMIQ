# DOMIQ Inference Bug Investigation

## Conclusion

The reported behavior was **not reproducible in the current workspace**. The API loaded the configured Transformer checkpoint, generated different logits and DGA model scores for the six requested inputs, and classified three of them as `DGA_LIKE`. All six direct predictions matched the FastAPI `/analyze` response exactly. The inspected extension scripts render the returned `classification` field directly; they do not map predictions to `LEGITIMATE_LIKE`.

No root cause for the user's browser observation is confirmed by this read-only investigation. The evidence points to checking which backend process and unpacked extension copy are actually running (for example, an old process or extension instance), but that is a hypothesis, not a finding. These diagnostic inputs are not verified malicious-domain labels, and a DGA-like result does not prove maliciousness.

## Scope and method

- Loaded `backend/models/transformer/best_model.pt` through the application's existing `TransformerPredictor` and `load_model` implementation on CPU.
- Entered the six supplied strings individually through the tokenizer and the actual FastAPI `/analyze` route using FastAPI `TestClient` with the app lifespan enabled.
- Independently captured token IDs, raw logits, softmax class scores, threshold decision, and API response for each input.
- Did not access training, validation, test, or holdout datasets; retrain; modify model files; or change the threshold.
- `TestClient` exercises the application route in-process. This investigation did not exercise the extension in a live browser.

## Model and artifact verification

The API predictor resolves its default model directory to `C:\DOMIQ\backend\models\transformer`. `/health` reported `model_loading_status: loaded` and model identifier `DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt`.

The existing loader reads the tokenizer from `vocab.json`, constructs `CharacterDomainTransformer` from `model_config.json`, checks that both config and checkpoint use `legit=0, dga=1`, and loads the state dictionary from `best_model.pt` with CPU mapping. The loaded configuration is vocab size 42, max length 256, embedding dimension 128, four encoder layers, four attention heads, and two output classes. Checkpoint metadata reported best epoch 10.

| Artifact | SHA-256 |
|---|---|
| `backend/models/transformer/best_model.pt` | `06316181A7B73D715E6B59692DC70ED964D0E1B3FBAFF7E7473A057E6A1C887F` |
| `backend/models/transformer/vocab.json` | `225C3E16DBE04E75CA4FBD2F98D4EFCB9AC8CDA9CF91AEE0D47BB19E0E66AD31` |
| `backend/models/transformer/model_config.json` | `59DD500FB9A7BD362D17D31A25622EE4D57E5BB2AD21DBA4695302B8539ECBA1` |

These are observed artifact identifiers, not a comparison against an independently supplied expected hash.

## Direct inference and API results

The vocabulary IDs are `[PAD]=0`, `[UNK]=1`, `[CLS]=2`, `[SEP]=3`; characters then follow `abcdefghijklmnopqrstuvwxyz0123456789.-`. The score columns below are softmax model scores for class 0 (`legit`) and class 1 (`dga`), not calibrated probabilities. The decision rule is `DGA_LIKE` when class-1 score `>= 0.626`; otherwise it is `LEGITIMATE_LIKE`.

| Input | Normalized | Token IDs (`[CLS]`, characters, `[SEP]`) | Raw logits `[legit, dga]` | Legit score | DGA score | Threshold | Direct prediction | API prediction | Match |
|---|---|---|---|---:|---:|---:|---|---|---|
| `google.com` | `google.com` | `[2,10,18,18,10,15,8,40,6,18,16,3]` | `[3.02987766, -3.09284854]` | 0.9978122711 | 0.0021876737 | 0.626 | `LEGITIMATE_LIKE` | `LEGITIMATE_LIKE` | Yes |
| `example.com` | `example.com` | `[2,8,27,4,16,19,15,8,40,6,18,16,3]` | `[2.35542583, -2.04409313]` | 0.9878658652 | 0.0121342000 | 0.626 | `LEGITIMATE_LIKE` | `LEGITIMATE_LIKE` | Yes |
| `wikipedia.org` | `wikipedia.org` | `[2,26,12,14,12,19,8,7,12,4,40,18,21,10,3]` | `[2.61555028, -2.49066377]` | 0.9939775467 | 0.0060224887 | 0.626 | `LEGITIMATE_LIKE` | `LEGITIMATE_LIKE` | Yes |
| `asdfghjklqwerty.com` | `asdfghjklqwerty.com` | `[2,4,22,7,9,10,11,13,14,15,20,26,8,21,23,28,40,6,18,16,3]` | `[-3.26481271, 3.45313668]` | 0.0012075549 | 0.9987924099 | 0.626 | `DGA_LIKE` | `DGA_LIKE` | Yes |
| `xj7q9m2k8v4p.com` | `xj7q9m2k8v4p.com` | `[2,27,13,37,20,39,16,32,14,38,25,34,19,40,6,18,16,3]` | `[-3.88991332, 4.11604452]` | 0.0003333589 | 0.9996666908 | 0.626 | `DGA_LIKE` | `DGA_LIKE` | Yes |
| `k8z3q7m2x9w1.net` | `k8z3q7m2x9w1.net` | `[2,14,38,29,33,20,37,16,32,27,39,26,31,40,17,8,23,3]` | `[-3.90669250, 4.13474274]` | 0.0003217431 | 0.9996782541 | 0.626 | `DGA_LIKE` | `DGA_LIKE` | Yes |

All six API requests returned HTTP 200. For each, the API score equaled the directly computed class-1 score, the normalized domain matched, the threshold was `0.626`, and the API classification matched the threshold comparison.

## Findings by investigation item

1. **Checkpoint loading — correct in the inspected code.** `TransformerPredictor` defaults to the Transformer model directory, and `load_model` reads `best_model.pt` there. The app lifespan loaded it successfully in the in-process probe; health identified epoch 10 and that checkpoint filename.
2. **Tokenization — behaving as intended for these inputs.** Each domain normalized to lowercase ASCII unchanged and encoded as `[CLS] + one token per hostname character + [SEP]`. The differing strings produced different token sequences.
3. **Input-dependent logits/scores — confirmed.** The six logit pairs and scores differ. Three requested inputs score below threshold and three score above it.
4. **Class mapping — correct.** Config and checkpoint both declare `legit=0, dga=1`; model forward documents logits in that order. The API uses softmax index 1 as the DGA score.
5. **Threshold — correct in the inspected implementation.** `predictor.analyze` compares `score >= self.threshold`; the loaded threshold and each API response were `0.626`.
6. **Response schema and extension rendering — no conversion bug found.** `AnalyzeResponse` constrains the response classification to `LEGITIMATE_LIKE` or `DGA_LIKE`. The popup and result window render `result.classification` directly, while the service worker returns the JSON payload without changing the classification.
7. **Exceptions and fallback behavior — no legitimate fallback found.** Model load failures are exposed through health status and `/analyze` returns HTTP 503; tokenizer/input errors return HTTP 422. Extension fetch/HTTP errors are returned as errors. The context-menu handler does have an empty `.catch()` around result-window creation, which can hide a window-opening failure, but it does not produce or substitute a legitimate classification.

## Relevant files and functions

- `backend/src/api/predictor.py`
  - `TransformerPredictor.__init__`: selects the default checkpoint directory and threshold.
  - `TransformerPredictor.load`: loads the model and reports its checkpoint identifier.
  - `TransformerPredictor.analyze`: normalizes/tokenizes, computes logits and DGA score, applies the threshold, and builds the response.
- `backend/src/evaluation/evaluate_transformer.py`
  - `load_model`: loads `vocab.json`, configuration, and `best_model.pt`; validates class mapping and loads weights.
- `backend/src/embeddings/char_tokenizer.py`
  - `CharacterDomainTokenizer.normalize_hostname`, `encode_domain`, and `encode_batch`.
- `backend/src/embeddings/char_transformer.py`
  - `CharacterDomainTransformer.forward`: emits logits ordered `legit=0`, `dga=1`.
- `backend/src/api/app.py`
  - `create_app`, lifespan, `/health`, and `/analyze`: startup load status, routing, and explicit error responses.
- `backend/src/api/schemas.py`
  - `AnalyzeResponse` and its `Classification` literal.
- `extension/background.js`
  - `analyzeDomain`: posts to the local API and returns its payload; request failures become errors.
  - `openResultWindow`: opens the result page for a selected string.
- `extension/popup/popup.js`
  - `renderResult`: displays the API classification without remapping.
- `extension/result/result.js`
  - `renderResult` and `analyzeFromQuery`: display the API classification without remapping.

## Tests and verification

- Real checkpoint/API inference probe: six inputs, all six direct/API comparisons matched.
- `python -m unittest backend.tests.test_api`: **12 tests passed**.
- `python -m unittest discover -s extension\tests -p test_extension.py`: **5 tests passed**.
- FastAPI emitted a Starlette deprecation warning about the current `httpx` integration; it did not fail the run and is unrelated to classification.
- Browser UI and extension service-worker runtime were not exercised in this investigation.

## Recommended next diagnostic step

No implementation correction is justified by the evidence, so do not change the model, threshold, or classification code. In the affected browser, verify the loaded unpacked extension points to the intended `C:\DOMIQ\extension` directory and reload it; verify the backend process is the intended workspace instance by checking `/health`; then inspect the extension's `/analyze` network response and compare its `classification`, `dga_model_score`, and `operating_threshold` with the visible result.

- If the HTTP response is `DGA_LIKE` but the UI says `LEGITIMATE_LIKE`, capture the exact loaded extension version and investigate that browser's runtime/display state.
- If the response itself says `LEGITIMATE_LIKE`, capture the response, health payload, and backend process/version. The current workspace's inference path returned `DGA_LIKE` for all three synthetic diagnostic strings above.

For verification after any approved correction, add or run tests that:

1. Assert class-1 score mapping, threshold behavior below/at/above `0.626`, and correct `LEGITIMATE_LIKE`/`DGA_LIKE` serialization.
2. Exercise `/analyze` with inputs that produce both outcomes and assert the response score and label agree.
3. In a real browser, submit a domain through both popup and context-menu flows and assert the displayed classification equals the exact API response; also inspect service-worker and page-console errors.
