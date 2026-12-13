"use strict";

const byId = (id) => document.getElementById(id);

const AppApi = (() => {
  const CODE_KEY = "accessCode";
  const STORAGE_KEYS = [
    "dictationDraft",
    "documentState",
    "customTemplates",
    "grammarCorrection",
    "secondaryLanguage",
    "displayView",
    CODE_KEY,
  ];

  function getCode() {
    try { return localStorage.getItem(CODE_KEY) || ""; } catch { return ""; }
  }
  function setCode(value) {
    try {
      if (value) localStorage.setItem(CODE_KEY, value);
      else localStorage.removeItem(CODE_KEY);
    } catch { /* blocked */ }
  }
  function headers(extra = {}) {
    const code = getCode();
    return code ? { ...extra, "X-Access-Code": code } : extra;
  }
  function handleErrorCode(code) {
    if (code === "access_code_required") {
      setCode("");
      const panel = byId("access-code-panel");
      if (panel) {
        panel.hidden = false;
        byId("access-code-input")?.focus();
      }
    }
  }
  function clearBrowserData() {
    if (!window.confirm(I18n.plain("clearDataQuestion"))) return;
    try {
      for (const key of STORAGE_KEYS) localStorage.removeItem(key);
    } catch { /* blocked */ }
    window.location.reload();
  }
  return { getCode, setCode, headers, handleErrorCode, clearBrowserData };
})();

function showStatus(id, key, tone = "") {
  const element = byId(id);
  I18n.setText(element, key);
  element.className = tone;
}

function showCheck(id, ok, okKey, badKey) {
  showStatus(id, ok ? okKey : badKey, ok ? "good" : "bad");
}

async function refreshStatus() {
  const button = byId("refresh-button");
  button.disabled = true;
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    showStatus("status-server", "running", "good");
    showCheck("status-key", data.sarvam_key_set, "keySet", "keyNotSet");
    byId("key-notice").hidden = data.sarvam_key_set;
    const panel = byId("access-code-panel");
    if (panel) panel.hidden = !data.access_code_required || Boolean(AppApi.getCode());
    byId("status-button").dataset.state = data.sarvam_key_set ? "ok" : "warn";
    Dictation.setKeyAvailable(data.sarvam_key_set);
    Documents.setKeyAvailable(data.sarvam_key_set);
    FieldDictation.setKeyAvailable(data.sarvam_key_set);
  } catch (error) {
    console.error(error);
    byId("status-button").dataset.state = "bad";
    showStatus("status-server", "unreachable", "bad");
    showStatus("status-key", "unknown");
  } finally {
    button.disabled = false;
  }
}

async function start() {
  Settings.init();
  Guide.init();
  Printing.init();
  Documents.init();
  Dictation.init();
  Templates.init();
  if (typeof Typists !== "undefined") Typists.init();
  try {
    await I18n.init(byId("language-select"));
  } catch (error) {
    // English is in the page already, so the app stays usable.
    console.error(error);
  }
  if (typeof Typists !== "undefined") await Typists.refresh();
  const params = new URLSearchParams(window.location.search);
  const pickedTemplate = params.get("template");
  if (pickedTemplate) {
    Documents.selectTemplate?.(pickedTemplate);
    window.history.replaceState({}, "", "/");
  }
  if (params.get("create") === "1") {
    Templates.show();
    window.history.replaceState({}, "", "/");
  }
  for (const id of ["status-server", "status-key"]) {
    showStatus(id, "checking");
  }
  await refreshStatus();
}

byId("refresh-button").addEventListener("click", refreshStatus);
byId("clear-data-button")?.addEventListener("click", AppApi.clearBrowserData);
byId("access-code-panel")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = byId("access-code-input");
  const code = input.value.trim();
  if (!code) return;
  AppApi.setCode(code);
  input.value = "";
  byId("access-code-panel").hidden = true;
  await refreshStatus();
  document.dispatchEvent(new Event("language-changed"));
});
start();
