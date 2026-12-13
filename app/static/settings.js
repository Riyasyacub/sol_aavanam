"use strict";

// The system status panel at the top right.
const Settings = (() => {
  const $ = (id) => document.getElementById(id);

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
  }

  return { init };
})();
