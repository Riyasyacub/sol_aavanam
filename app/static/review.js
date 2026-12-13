"use strict";

// The grammar correction step between "Confirm text" and the confirmed text.
// The user's own words are replaced only if they choose the corrected version.
const Review = (() => {
  const $ = (id) => document.getElementById(id);
  let state = null; // null | { status, original, corrected, rejected, error }
  let request = 0;
  let finishWith = () => {};

  const isOpen = () => state !== null;
  const announce = () => {
    render();
    document.dispatchEvent(new Event("voice-changed"));
  };

  function close() {
    request++; // an answer still on its way is ignored
    state = null;
    announce();
  }

  function accept(text) {
    const { original } = state;
    close();
    finishWith(text, original);
  }

  async function start(text, language) {
    const mine = ++request;
    state = { status: "working", original: text, language };
    announce();
    try {
      const headers = typeof AppApi !== "undefined"
        ? AppApi.headers({ "Content-Type": "application/json" })
        : { "Content-Type": "application/json" };
      const response = await fetch("/api/correct", {
        method: "POST",
        headers,
        body: JSON.stringify({ language, text }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        const code = typeof body.error === "string" ? body.error : "service_unavailable";
        if (typeof AppApi !== "undefined") AppApi.handleErrorCode(code);
        throw Object.assign(new Error(code), { code });
      }
      if (mine !== request) return;
      const changed = diffWords(text, body.text).some((part) => part.type !== "same");
      state = {
        status: changed ? "ready" : "unchanged", original: text, language,
        corrected: body.text, rejected: body.rejected,
      };
    } catch (error) {
      if (mine !== request) return;
      console.error(error);
      state = { status: "failed", original: text, language, error: error.code || "network" };
    }
    announce();
  }

  function render() {
    $("correction-review").hidden = !state;
    if (!state) return;
    const { status } = state;
    const message = {
      working: "correcting",
      ready: "reviewTitle",
      unchanged: "noChanges",
      failed: `err_${state.error}`,
    }[status];
    I18n.setText($("review-message"), message);
    $("review-rejected").hidden = !state.rejected;

    const changes = $("review-changes");
    changes.hidden = status !== "ready";
    if (status === "ready") {
      changes.lang = state.language;
      const tags = { removed: "del", added: "ins", same: "span" };
      changes.replaceChildren(
        ...diffWords(state.original, state.corrected).flatMap((part) => {
          const node = document.createElement(tags[part.type]);
          node.textContent = part.text;
          return [node, " "];
        }));
    }
    $("use-corrected-button").hidden = status !== "ready";
    $("keep-original-button").hidden = status === "working";
    $("retry-correction-button").hidden = status !== "failed";
  }

  function init(onFinish) {
    finishWith = onFinish;
    $("use-corrected-button").addEventListener("click", () => accept(state.corrected));
    $("keep-original-button").addEventListener("click", () => accept(state.original));
    $("retry-correction-button").addEventListener("click",
      () => start(state.original, state.language));
    $("cancel-review-button").addEventListener("click", close);
  }

  return { init, start, close, isOpen };
})();
