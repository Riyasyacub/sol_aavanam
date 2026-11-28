"use strict";

const byId = (id) => document.getElementById(id);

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
  try {
    await I18n.init(byId("language-select"));
  } catch (error) {
    // English is in the page already, so the app stays usable.
    console.error(error);
  }
  for (const id of ["status-server", "status-key"]) {
    showStatus(id, "checking");
  }
  await refreshStatus();
}

byId("refresh-button").addEventListener("click", refreshStatus);
start();
