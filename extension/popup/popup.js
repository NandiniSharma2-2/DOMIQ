const form = document.getElementById("analysis-form");
const domainInput = document.getElementById("domain");
const submitButton = document.getElementById("submit-button");
const statusElement = document.getElementById("status");
const retryButton = document.getElementById("retry-button");
const resultElement = document.getElementById("result");

let lastSubmittedDomain = "";

function setLoading(isLoading) {
  submitButton.disabled = isLoading;
  submitButton.querySelector("span:last-child").textContent = isLoading
    ? "Tracing..."
    : "Investigate";
  if (isLoading) {
    statusElement.textContent = "Tracing domain patterns...";
    statusElement.className = "status loading";
    retryButton.hidden = true;
  }
}

function createTextElement(tagName, className, text) {
  const element = document.createElement(tagName);
  element.className = className;
  element.textContent = text;
  return element;
}

function createMetric(label, value, valueClass = "") {
  const metric = document.createElement("div");
  metric.className = "metric";
  metric.append(
    createTextElement("span", "metric-label", label),
    createTextElement("span", `metric-value ${valueClass}`.trim(), value)
  );
  return metric;
}

function renderResult(result) {
  const characteristics = result.characteristics;
  const isDga = result.classification === "DGA_LIKE";
  resultElement.replaceChildren();
  resultElement.className = `result-card ${isDga ? "dga-like" : "legitimate-like"}`;

  const heading = document.createElement("div");
  heading.className = "result-topline";
  const headingText = document.createElement("div");
  headingText.append(
    createTextElement("p", "result-label", "MODEL CLASSIFICATION"),
    createTextElement("p", "classification", result.classification)
  );
  heading.append(
    headingText,
    createTextElement("span", "signal-mark", isDga ? "!" : "+")
  );

  const metrics = document.createElement("div");
  metrics.className = "metric-grid";
  metrics.append(
    createMetric("DGA MODEL SCORE", result.dga_model_score.toFixed(6), "score-value"),
    createMetric("OPERATING THRESHOLD", String(result.operating_threshold))
  );

  const normalized = document.createElement("p");
  normalized.className = "normalized-domain";
  normalized.append(
    createTextElement("strong", "", "NORMALIZED  "),
    document.createTextNode(result.normalized_domain)
  );

  const characteristicsTitle = createTextElement(
    "p",
    "characteristics-title",
    "CHARACTERISTICS"
  );
  const characterGrid = document.createElement("dl");
  characterGrid.className = "character-grid";
  const characterValues = [
    ["LENGTH", characteristics.hostname_length],
    ["LETTERS", characteristics.alphabetic_characters],
    ["DIGITS", characteristics.numeric_characters],
    ["HYPHENS", characteristics.hyphen_count],
    ["DIGIT RATIO", characteristics.digit_ratio.toFixed(4)],
    ["DIVERSITY", characteristics.character_diversity],
    ["TLD", characteristics.tld || "(none)"],
  ];
  for (const [label, value] of characterValues) {
    const item = document.createElement("div");
    item.append(
      createTextElement("dt", "", label),
      createTextElement("dd", "", String(value))
    );
    characterGrid.append(item);
  }

  resultElement.append(
    heading,
    metrics,
    normalized,
    characteristicsTitle,
    characterGrid,
    createTextElement("p", "explanation", result.explanation),
    createTextElement(
      "p",
      "disclaimer",
      "DGA-like does not prove a domain is malicious. Legitimate-like does not guarantee safety."
    )
  );
  resultElement.hidden = false;
}

async function runAnalysis(domain) {
  resultElement.hidden = true;
  setLoading(true);
  try {
    const response = await chrome.runtime.sendMessage({
      type: "DOMIQ_ANALYZE",
      domain,
    });
    if (!response || !response.ok) {
      throw new Error(response?.error || "DOMIQ request failed.");
    }
    statusElement.textContent = "Analysis complete.";
    statusElement.className = "status";
    retryButton.hidden = true;
    renderResult(response.result);
  } catch (error) {
    statusElement.textContent =
      error instanceof Error ? error.message : "DOMIQ request failed.";
    statusElement.className = "status error";
    retryButton.hidden = !lastSubmittedDomain;
  } finally {
    setLoading(false);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const domain = domainInput.value.trim();
  resultElement.hidden = true;

  if (!domain) {
    lastSubmittedDomain = "";
    statusElement.textContent = "Enter a domain name to begin.";
    statusElement.className = "status error";
    retryButton.hidden = true;
    return;
  }
  if (domain.length > 2048) {
    lastSubmittedDomain = "";
    statusElement.textContent = "Domain input exceeds 2048 characters.";
    statusElement.className = "status error";
    retryButton.hidden = true;
    return;
  }

  lastSubmittedDomain = domain;
  await runAnalysis(domain);
});

retryButton.addEventListener("click", () => {
  if (lastSubmittedDomain) {
    runAnalysis(lastSubmittedDomain);
  }
});
