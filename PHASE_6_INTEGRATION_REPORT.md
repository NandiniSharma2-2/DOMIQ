# DOMIQ Phase 6 End-to-End Integration Report

## Status

Phase 6 integration testing was performed across the real FastAPI backend and
the Manifest V3 extension source.

Backend startup, health, genuine model inference, repeated requests, invalid
input, empty input, and backend-offline behavior were verified.

The extension source, manifest, JavaScript syntax, and HTTP response handling
passed static/live compatibility checks.

Interactive browser UI testing could not be fully automated in this environment
because Chrome and Edge did not register the unpacked DOMIQ directory in their
headless test profiles. The remaining manual browser verification is listed
explicitly below.

## 1. Tests performed

| Test | Result |
|---|---|
| Backend startup | Passed |
| Health endpoint | Passed |
| Manual backend submission | Passed |
| Genuine Transformer inference | Passed |
| Correct API response handling | Passed |
| Classification display fields | Passed in source and live JSON |
| Invalid domain handling | Passed |
| Empty input handling | Passed |
| Backend unavailable handling | Passed |
| Repeated investigation stability | Passed |
| Extension manifest/static validation | Passed |
| JavaScript syntax | Passed |
| Chrome unpacked-extension launch | Manifest accepted by Chrome in earlier static launch; interactive registration not confirmed |

## 2. Backend startup

The FastAPI server started on:

`http://127.0.0.1:8000`

Startup log confirmed:

- Uvicorn process started
- Application startup completed
- Server bound to 127.0.0.1

## 3. Health endpoint

`GET /health` returned HTTP 200 with:

```json
{
  "api_status": "ok",
  "model_loading_status": "loaded",
  "model_name": "DOMIQ Character Transformer",
  "model_identifier": "DOMIQ Character Transformer epoch=10; checkpoint=best_model.pt"
}
```

## 4. Genuine model inference

### google.com

Repeated requests returned the same real model result:

- Submitted domain: `google.com`
- Normalized domain: `google.com`
- Classification: `LEGITIMATE_LIKE`
- DGA model score: `0.0021876737009733915`
- Operating threshold: `0.626`
- Hostname length: `10`
- Alphabetic characters: `9`
- Numeric characters: `0`
- Hyphen count: `0`
- Digit ratio: `0.0`
- Character diversity: `7`
- TLD: `com`

### example.com

The real backend returned:

- Submitted domain: `example.com`
- Normalized domain: `example.com`
- Classification: `LEGITIMATE_LIKE`
- DGA model score: `0.01213419996201992`
- Operating threshold: `0.626`
- Hostname length: `11`
- Alphabetic characters: `10`
- Numeric characters: `0`
- Hyphen count: `0`
- Digit ratio: `0.0`
- Character diversity: `9`
- TLD: `com`

The model was loaded from the existing epoch-10 checkpoint. No retraining or
mock successful response was used.

## 5. Manual extension submission

The popup source submits:

```json
{"domain":"user-entered domain"}
```

It reads and renders the actual fields:

- `normalized_domain`
- `classification`
- `dga_model_score`
- `operating_threshold`
- `explanation`
- `characteristics`
- `model_identifier`

Manual browser interaction could not be completed by automation because the
unpacked extension was not registered in the controlled Chrome/Edge profiles.
The exact manual verification required is described in Section 12.

## 6. Right-click selected-domain investigation

The background service worker registers:

`Investigate with DOMIQ`

The context-menu implementation:

- Reads `info.selectionText`
- Trims the selected text
- Opens `result/result.html`
- Sends the selected text through `DOMIQ_ANALYZE`
- Calls the same `/analyze` endpoint as the popup

The selected text is never executed or evaluated as code.

Automated headless browser registration was unable to confirm the menu visually.
Manual right-click verification is required.

## 7. Invalid domain handling

Real backend request:

```json
{"domain":"bad..example"}
```

Actual response:

- HTTP: **422**
- Detail: `Hostname cannot be converted to IDNA ASCII`

The extension maps HTTP 422 and Pydantic-style detail values into an error
message instead of displaying a successful result.

## 8. Empty input handling

Real backend request:

```json
{}
```

Actual HTTP status: **422**

The popup rejects a blank or whitespace-only string before sending the request
and displays `Enter a domain name.`.

A JSON request with `"domain": ""` also produces HTTP 422.

## 9. Backend unavailable handling

After stopping the backend, a request to:

`http://127.0.0.1:8000/health`

failed with:

`Unable to connect to the remote server`

The extension background source catches fetch failures and returns:

`DOMIQ backend is offline or unreachable. Start the local API at http://127.0.0.1:8000.`

## 10. Repeated investigation stability

Repeated real requests returned the same score for repeated inputs:

- `google.com` first: `0.0021876737009733915`
- `example.com`: `0.01213419996201992`
- `google.com` second: `0.0021876737009733915`

This confirms no stale score was observed in the direct backend sequence.

The popup/result UI sets loading or analysis status before each request and
replaces result content after each response. It does not append stale prior
results.

## 11. Browser console and service-worker testing

Static JavaScript syntax checks passed for:

- `extension/background.js`
- `extension/popup/popup.js`
- `extension/result/result.js`

The backend and five extension static tests passed.

Browser-console and service-worker console capture could not be completed by
automation because Chrome and Edge did not register the unpacked DOMIQ directory
in the controlled headless profiles.

No browser console error was introduced or observed in the backend or source
tests, but this remains manual verification.

## 12. Bugs discovered and fixes

### Bug 1: test string typo

Initial popup source contained a typo:

`getElementByElementId`

It was corrected to:

`getElementById`

### Bug 2: static test overly literal

An initial static test expected the full `/analyze` URL in source even though
the source used a base URL plus `/analyze`.

The test was corrected to check both the base URL and `/analyze` route.

### Bug 3: manifest permissions

Initial permission design included `storage` but did not use it.

It was removed. The final manifest permissions are only `contextMenus`.

### Bug 4: browser automation profile registration

Chrome/Edge headless profiles did not register DOMIQ, even with
`--load-extension`. This prevented CDP popup testing.

No project source bug was confirmed. This is documented as an environment/
interactive-browser limitation.

## 13. Manual browser verification required

Install the unpacked extension using Chrome or Edge:

1. Start the backend:

```powershell
python -m backend.src.api.main
```

2. Open `chrome://extensions` or `edge://extensions`.
3. Enable Developer mode.
4. Click **Load unpacked**.
5. Select `C:\DOMIQ\extension`.
6. Confirm DOMIQ appears and is enabled.

Verify:

1. Open the popup and submit `google.com`.
2. Confirm the response is `LEGITIMATE_LIKE`, with model score and characteristics.
3. Submit `bad..example` and confirm an error state.
4. Submit an empty field and confirm an empty-input message.
5. Stop the backend and submit a domain; confirm the offline message.
6. Restart the backend and submit repeated domains.
7. Select text on a normal webpage, right-click, and select
   **Investigate with DOMIQ**.
8. Confirm the result window displays the selected domain and real API response.
9. Open the extension service-worker console and confirm no uncaught errors.
10. Open the popup/result browser console and confirm no uncaught errors.

## 14. Screenshots

No screenshots are available because the controlled browser instances did not
register the unpacked extension and no interactive browser session was available
for the final screenshot capture.

## 15. Remaining limitations

- Interactive Chrome/Edge unpacked loading requires manual verification.
- The context-menu click was not automated in this environment.
- Browser popup console and service-worker console were not interactively
  captured.
- The extension was not deployed or published.
- No visual redesign was performed.
- The model score remains uncalibrated.
- A DGA-like result does not prove malicious activity.

## 16. Exact instructions for running DOMIQ

Start the backend:

```powershell
python -m backend.src.api.main
```

Load the extension in Chrome:

1. Open `chrome://extensions`
2. Enable Developer mode
3. Load unpacked from `C:\DOMIQ\extension`

Load the extension in Edge:

1. Open `edge://extensions`
2. Enable Developer mode
3. Load unpacked from `C:\DOMIQ\extension`

Test:

- Health: `http://127.0.0.1:8000/health`
- API docs: `http://127.0.0.1:8000/docs`
- Manual popup: click the DOMIQ extension toolbar action
- Context menu: select domain text, right-click, and choose
  **Investigate with DOMIQ**
