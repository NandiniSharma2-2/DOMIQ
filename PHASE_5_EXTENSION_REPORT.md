# DOMIQ Phase 5 Browser Extension Report

## Status

The Chrome/Edge Manifest V3 extension is implemented in `extension/`.

It provides:

- An `Investigate with DOMIQ` right-click context-menu entry.
- A popup for manual domain analysis.
- A separate result window for right-click investigations.
- Loading, success, backend-offline, invalid-input, and HTTP-error states.
- Existing backend response rendering and domain characteristics.
- A clear disclaimer that DGA-like classification does not prove maliciousness.

No visual redesign was performed.

## 1. Files created

- `extension/manifest.json`
- `extension/background.js`
- `extension/popup/popup.html`
- `extension/popup/popup.css`
- `extension/popup/popup.js`
- `extension/result/result.html`
- `extension/result/result.css`
- `extension/result/result.js`
- `extension/tests/test_extension.py`
- `PHASE_5_EXTENSION_REPORT.md`

## 2. Architecture

### Manifest V3

The manifest uses:

- Manifest version 3
- A background service worker
- The `contextMenus` permission
- Host permission only for `http://127.0.0.1:8000/*`
- No browsing-history, scripting, tabs, downloads, or remote-content permissions

No storage, external scripts, remote code, or external API host is used.

### Background service worker

`extension/background.js`:

1. Registers the `Investigate with DOMIQ` context-menu item.
2. Receives selected webpage text from `chrome.contextMenus.onClicked`.
3. Opens a compact extension result window.
4. Sends `POST http://127.0.0.1:8000/analyze` with:

```json
{"domain":"selected text"}
```

5. Returns structured success or error responses to popup/result pages.

The selected text is sent only as JSON input. It is never executed or evaluated.

### Popup

The popup accepts manual domain or URL input and sends it to the background
service worker using `chrome.runtime.sendMessage`.

The result section displays:

- Classification
- Normalized domain
- DGA model score
- Operating threshold
- Explanation
- Hostname characteristics
- DGA-like disclaimer

### Context-menu result window

Right-clicked selections open `result/result.html` with the selected text in an
encoded query parameter. The result page sends the value to the same background
worker and endpoint used by the popup.

## 3. Actual backend response handling

The extension consumes the existing `/analyze` schema:

- `submitted_domain`
- `normalized_domain`
- `classification`
- `dga_model_score`
- `operating_threshold`
- `explanation`
- `characteristics`
- `model_identifier`

`characteristics` is read as:

- `hostname_length`
- `alphabetic_characters`
- `numeric_characters`
- `hyphen_count`
- `digit_ratio`
- `character_diversity`
- `tld`

## 4. Model score and disclaimer

The extension labels `dga_model_score` as a model score and does not present it
as a calibrated probability.

The UI explicitly states that DGA-like classification does not prove that a
domain is malicious.

## 5. Error handling

Handled states include:

- Empty manual input
- Input longer than 2048 characters
- Invalid API response JSON
- HTTP 422 validation responses
- HTTP 503 model-unavailable responses
- Backend offline or unreachable
- Missing or malformed result fields

Backend-offline errors identify the local API address:

`http://127.0.0.1:8000`

## 6. Testing

Static extension tests:

```powershell
python -m unittest extension.tests.test_extension -v
```

Actual result:

- **5 tests passed**
- **0 failures**

JavaScript syntax checks:

```powershell
node --check extension\background.js
node --check extension\popup\popup.js
node --check extension\result\result.js
```

All three scripts passed syntax checking.

Live backend compatibility was verified with:

```powershell
curl.exe -s http://127.0.0.1:8000/health
```

and a valid JSON POST:

```powershell
$body=@{domain='example.com'}|ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/analyze' -ContentType 'application/json' -Body $body
```

The live response contained the expected fields and returned:

- `classification: LEGITIMATE_LIKE`
- `normalized_domain: example.com`
- `dga_model_score: 0.01213419996201992`
- `operating_threshold: 0.626`

Chrome headless unpacked-extension smoke launch completed with exit code 0.

An interactive context-menu appearance and webpage-selection click require
manual verification in the Chrome/Edge browser UI.

## 7. Installation in Chrome

1. Start the backend:

```powershell
python -m backend.src.api.main
```

2. Open `chrome://extensions`.
3. Enable **Developer mode**.
4. Select **Load unpacked**.
5. Select the `C:\DOMIQ\extension` directory.
6. Confirm DOMIQ is enabled.
7. Select a domain on a webpage.
8. Right-click and choose **Investigate with DOMIQ**.
9. Alternatively, click the DOMIQ toolbar action and enter a domain manually.

## 8. Installation in Microsoft Edge

1. Start the backend:

```powershell
python -m backend.src.api.main
```

2. Open `edge://extensions`.
3. Enable **Developer mode**.
4. Select **Load unpacked**.
5. Select the `C:\DOMIQ\extension` directory.
6. Confirm DOMIQ is enabled.
7. Use the right-click menu or extension popup.

## 9. Security and privacy

- API communication is restricted to `127.0.0.1:8000`.
- No browsing history is read.
- No browsing activity is monitored.
- No external network service is contacted.
- No selected text is executed.
- No remote scripts are used.
- No model or training artifact is modified.

## 10. Not included

Not included in Phase 5:

- Browser-extension visual redesign
- API or model changes
- Browser extension deployment
- Chrome Web Store or Edge Add-ons publication
- Authentication
- External threat intelligence
- DNS, WHOIS, VirusTotal, or reputation lookups
