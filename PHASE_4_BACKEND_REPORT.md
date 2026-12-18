# DOMIQ Phase 4 Backend Report

## Status

The local FastAPI inference backend is implemented and tested. The backend loads
the locked character Transformer once at application startup and exposes health
and domain-analysis endpoints on loopback.

No model was retrained or changed. No dataset, training pipeline, architecture,
checkpoint, Phase 3E result, or Phase 3F threshold artifact was modified.

## 1. Backend architecture

The implementation adds:

- `backend/src/api/app.py` - FastAPI application factory, lifespan startup,
  health route, and analyze route.
- `backend/src/api/predictor.py` - one-time Transformer loading, existing
  tokenizer integration, deterministic CPU inference, threshold classification,
  and domain characteristics.
- `backend/src/api/schemas.py` - Pydantic request and response models.
- `backend/src/api/main.py` - local Uvicorn entry point.
- `backend/src/api/__init__.py` - API package marker.
- `backend/tests/test_api.py` - mocked endpoint tests and real-model smoke tests.

Existing implementation is reused for:

- `backend/src/embeddings/char_tokenizer.py`
- `backend/src/embeddings/char_transformer.py`
- `backend/src/evaluation/evaluate_transformer.py`
- `backend/src/preprocessing/normalize.py`

## 2. Model integration

The backend loads:

- `backend/models/transformer/best_model.pt`
- `backend/models/transformer/model_config.json`
- `backend/models/transformer/vocab.json`

The model is reconstructed using the existing `load_model()` implementation.
It is moved to CPU and set to evaluation mode once during FastAPI lifespan
startup. Subsequent requests reuse the loaded model.

Model identifier:

- `DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt`

Initial operating threshold:

- `0.626`

The returned value named `dga_model_score` is a DGA softmax model score. It is
not described or stored as a calibrated probability.

## 3. Endpoints

### GET /health

Example response:

```json
{
  "api_status": "ok",
  "model_loading_status": "loaded",
  "model_name": "DOMIQ Character Transformer",
  "model_identifier": "DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt"
}
```

Possible model loading statuses are:

- `loaded`
- `not_loaded`
- `load_failed`

### POST /analyze

Request:

```json
{
  "domain": "google.com"
}
```

Successful response structure:

```json
{
  "submitted_domain": "google.com",
  "normalized_domain": "google.com",
  "classification": "LEGITIMATE_LIKE",
  "dga_model_score": 0.0021876737009733915,
  "operating_threshold": 0.626,
  "explanation": "The character Transformer assigned this domain a legitimate-like model score below the operating threshold.",
  "characteristics": {
    "hostname_length": 10,
    "alphabetic_characters": 9,
    "numeric_characters": 0,
    "hyphen_count": 0,
    "digit_ratio": 0.0,
    "character_diversity": 7,
    "tld": "com"
  },
  "model_identifier": "DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt"
}
```

The classification is based on `dga_model_score >= 0.626`.

`LEGITIMATE_LIKE` and `DGA_LIKE` describe model prediction only. They do not
prove maliciousness, DNS resolution, registration, reputation, or active harm.

## 4. Input validation and normalization

The API uses `CharacterDomainTokenizer.normalize_hostname`, which:

- Trims input.
- Lowercases input.
- Extracts hostnames from URLs.
- Removes trailing dots.
- Removes a leading `www.`.
- Removes existing whitespace only through the legacy normalization helper.
- Rejects internal whitespace at the tokenizer boundary.
- Converts valid names to lowercase IDNA ASCII.
- Enforces the existing hostname validator.
- Rejects unsupported characters and over-length encoded names.

Arbitrary URLs are not accepted without hostname extraction. URL authority
whitespace is rejected. Plain internal whitespace is rejected.

Request limits:

- Minimum Pydantic string length: 1
- Maximum submitted string length: 2048
- Existing hostname validation and encoded-length limit: 256 tokens

Invalid input returns HTTP 422. Model loading failures return HTTP 503.

## 5. Domain characteristics

The response includes:

- Total normalized hostname length
- Alphabetic character count
- Numeric character count
- Hyphen count
- Numeric-character ratio
- Character diversity as the count of unique characters
- Top-level domain

These values describe the submitted string. They are not threat intelligence or
evidence of malicious behavior.

## 6. Security considerations

- Default binding is `127.0.0.1`.
- No public network exposure is configured.
- CORS middleware was not added.
- Authentication, deployment, DNS, WHOIS, reputation, and external integrations
  were not implemented.
- Request domains are not written to application logs by the implementation.
- Model loading is isolated from requests.
- CPU inference is deterministic in evaluation mode.

## 7. Testing

The complete backend test command is:

```powershell
python -m unittest backend.tests.test_preprocessing backend.tests.test_char_tokenizer backend.tests.test_transformer backend.tests.test_api -v
```

Actual result:

- **37 tests run**
- **37 tests passed**
- **0 failures**

API test coverage includes:

- Real checkpoint loading
- Real model loading once
- Health endpoint
- Valid domain analysis
- URL normalization
- Invalid hostnames
- Empty input
- Whitespace input
- Excessively long input
- Response schema
- Threshold classification
- Mocked model inference
- Real checkpoint inference smoke test

There is one non-failing deprecation warning:

- Starlette TestClient is deprecated in favor of `httpx2`.

## 8. Live server verification

The server was started locally with:

```powershell
python -m backend.src.api.main
```

It listened on `http://127.0.0.1:8000`.

Health probe:

- HTTP status: **200**
- Model loading status: **loaded**

Real analyze smoke probe:

- Submitted domain: `google.com`
- Normalized domain: `google.com`
- Classification: `LEGITIMATE_LIKE`
- DGA model score: `0.0021876737009733915`
- Threshold: `0.626`
- Hostname length: `10`
- TLD: `com`

The server was stopped after verification.

## 9. Starting the backend

From the workspace root:

```powershell
python -m backend.src.api.main
```

Alternative ASGI command:

```powershell
python -m uvicorn backend.src.api.app:app --host 127.0.0.1 --port 8000
```

Open:

- Health: `http://127.0.0.1:8000/health`
- API docs: `http://127.0.0.1:8000/docs`

## 10. Files created and modified

Created:

- `backend/src/api/__init__.py`
- `backend/src/api/schemas.py`
- `backend/src/api/predictor.py`
- `backend/src/api/app.py`
- `backend/src/api/main.py`
- `backend/tests/test_api.py`
- `PHASE_4_BACKEND_REPORT.md`

Modified:

- `backend/requirements.txt`

Preserved:

- Transformer architecture and checkpoint
- Existing tokenizer and preprocessing
- Training pipeline
- Datasets and split indices
- TF-IDF baseline
- Phase 3E and Phase 3F artifacts

## 11. Unresolved issues

- `httpx2` migration is not installed; the existing TestClient emits a deprecation
  warning.
- No authentication or TLS is implemented; the API is intentionally loopback-only
  for this local phase.
- The model score remains uncalibrated and must not be interpreted as probability
  of malicious activity.
