"use strict";

// Print / Save as PDF, using the browser's print window. The print styles in
// styles.css leave only the document itself on the page.
const Printing = (() => {
  const $ = (id) => document.getElementById(id);
  let screenTitle = null;

  // Things worth a second look before the document goes on paper.
  function concerns() {
    const found = [];
    const blank = Number($("missing-count").textContent);
    if (!$("missing-note").hidden && blank > 0) found.push(["printBlanks", blank]);
    const unchecked = document.querySelectorAll("#document-result .field.check").length;
    if (unchecked > 0) found.push(["printChecks", unchecked]);
    if (!$("stale-note").hidden) found.push(["printStale", null]);
    return found;
  }

  function print() {
    const found = concerns();
    if (found.length) {
      const lines = found.map(([key, count]) =>
        count === null ? I18n.plain(key) : `${I18n.plain(key)}: ${count}`);
      const question = `${lines.join("\n")}\n\n${I18n.plain("printAnyway")}`;
      if (!window.confirm(question)) return;
    }
    window.print();
  }

  function init() {
    $("print-button").addEventListener("click", print);
    // The browser suggests the page title as the PDF's file name.
    window.addEventListener("beforeprint", () => {
      const type = document.querySelector("#preview").dataset.type;
      if ($("document-card").hidden || !type) return;
      screenTitle = document.title;
      document.title = `sol-aavanam-${type}`;
    });
    window.addEventListener("afterprint", () => {
      if (screenTitle !== null) document.title = screenTitle;
      screenTitle = null;
    });
  }

  return { init };
})();
