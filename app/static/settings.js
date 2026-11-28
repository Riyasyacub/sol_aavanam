"use strict";

// User settings, kept in the browser. Grammar correction is on unless the user
// turns it off. Its changes are only used after the user reviews and accepts them.
const Settings = (() => {
  const STORAGE_KEY = "grammarCorrection";
  const $ = (id) => document.getElementById(id);
  let grammarOn = read();

  function read() {
    try { return localStorage.getItem(STORAGE_KEY) !== "off"; } catch { return true; }
  }

  function setGrammar(on) {
    grammarOn = on;
    try { localStorage.setItem(STORAGE_KEY, on ? "on" : "off"); } catch { /* blocked */ }
    render();
    document.dispatchEvent(new Event("settings-changed"));
  }

  function render() {
    $("grammar-toggle").checked = grammarOn;
  }

  // The system status panel at the top right.
  function showPanel(open) {
    $("status-panel").hidden = !open;
    $("status-button").setAttribute("aria-expanded", String(open));
  }

  function init() {
    $("status-button").addEventListener("click",
      () => showPanel($("status-panel").hidden));
    // The panel closes on Escape or a click anywhere else.
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") showPanel(false);
    });
    document.addEventListener("click", (event) => {
      const inside = event.target.closest?.("#status-panel, #status-button");
      if (!inside) showPanel(false);
    });
    $("grammar-toggle").addEventListener("change",
      (event) => setGrammar(event.target.checked));
    render();
  }

  return { init, grammarCorrection: () => grammarOn };
})();
