const API_BASE_URL = "http://127.0.0.1:8000";
const ANALYZE_ENDPOINT = `${API_BASE_URL}/analyze`;
const CONTEXT_MENU_ID = "domiq-investigate";

async function analyzeDomain(domain) {
  let response;
  try {
    response = await fetch(ANALYZE_ENDPOINT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ domain }),
    });
  } catch (error) {
    throw new Error(
      "DOMIQ backend is offline or unreachable. Start the local API at http://127.0.0.1:8000."
    );
  }

  let payload;
  try {
    payload = await response.json();
  } catch (error) {
    throw new Error(`DOMIQ returned an unreadable response (HTTP ${response.status}).`);
  }

  if (!response.ok) {
    const detail =
      typeof payload.detail === "string"
        ? payload.detail
        : Array.isArray(payload.detail)
          ? "Invalid domain input."
          : "DOMIQ could not analyze this domain.";
    throw new Error(detail);
  }

  return payload;
}

async function openResultWindow(domain) {
  await chrome.windows.create({
    url: chrome.runtime.getURL(`result/result.html?domain=${encodeURIComponent(domain)}`),
    type: "popup",
    width: 420,
    height: 600,
  });
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: CONTEXT_MENU_ID,
    title: "Investigate with DOMIQ",
    contexts: ["selection"],
  });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId !== CONTEXT_MENU_ID) {
    return;
  }
  const selectedText = (info.selectionText || "").trim();
  if (!selectedText) {
    return;
  }
  openResultWindow(selectedText).catch(() => {});
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || message.type !== "DOMIQ_ANALYZE") {
    return false;
  }

  const domain =
    typeof message.domain === "string" ? message.domain.trim() : "";
  if (!domain) {
    sendResponse({
      ok: false,
      error: "Enter a domain name.",
    });
    return true;
  }
  if (domain.length > 2048) {
    sendResponse({
      ok: false,
      error: "Domain input exceeds 2048 characters.",
    });
    return true;
  }

  analyzeDomain(domain)
    .then((result) => sendResponse({ ok: true, result }))
    .catch((error) => {
      sendResponse({
        ok: false,
        error: error instanceof Error ? error.message : "DOMIQ request failed.",
      });
    });
  return true;
});
