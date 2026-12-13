"use strict";

// Paste an existing document sample to detect blanks and save a private custom template.
const Templates = (() => {
  const $ = (id) => document.getElementById(id);

  let open = false;
  let busy = false;
  let errorCode = null;
  let draft = null; // { template, repeated }

  function el(tag, props = {}, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  }

  function renderReview() {
    const template = draft?.template;
    if (!template) return;

    $("template-name-input").value = template.name;
    $("template-repeat-warning").hidden = !(draft.repeated?.length > 0);

    const fieldsNode = $("template-fields-review");
    fieldsNode.replaceChildren(...template.fields.map((field) => {
      const labelInput = el("input", {
        type: "text",
        value: field.label,
        maxLength: 100,
      });
      labelInput.addEventListener("input", () => {
        field.label = labelInput.value;
        field.localLabel = labelInput.value;
        field.hint = labelInput.value;
      });
      return el("div", { className: "template-field-row" },
        el("code", {}, `{${field.key}}`),
        el("span", { className: "template-type-pill" }, field.type),
        labelInput);
    }));

    const paraNode = $("template-paragraphs");
    const pBlocks = template.blocks.filter((b) => b.type === "p");
    paraNode.replaceChildren(...pBlocks.map((block) => {
      const box = el("textarea", {
        rows: 3,
        value: template.text[block.text] ?? "",
        lang: template.language,
        spellcheck: false,
      });
      box.addEventListener("input", () => {
        template.text[block.text] = box.value;
      });
      return box;
    }));

    const signedIn = typeof Typists !== "undefined" && Boolean(Typists.current());
    const visRow = $("template-visibility-row");
    const visGuest = $("template-visibility-guest");
    if (visRow) visRow.hidden = !signedIn;
    if (visGuest) visGuest.hidden = signedIn;
  }

  function render() {
    const card = $("template-builder");
    if (!card) return;
    card.hidden = !open;
    if (!open) return;

    const pasteStep = $("template-step-paste");
    const reviewStep = $("template-step-review");
    const reviewing = Boolean(draft?.template);
    pasteStep.hidden = reviewing;
    reviewStep.hidden = !reviewing;

    const errNode = $("template-error");
    errNode.hidden = !errorCode;
    if (errorCode) I18n.setText(errNode, `err_${errorCode}`);

    $("template-detect").disabled = busy || !$("template-paste").value.trim();
    $("template-cancel").disabled = busy;
    $("template-paste").readOnly = busy;
    $("template-loading").hidden = !busy;
    if (reviewing) renderReview();
  }

  async function detect() {
    const text = $("template-paste").value.trim();
    const language = I18n.current()?.code || "ta";
    if (!text || busy) return;
    busy = true;
    errorCode = null;
    render();
    try {
      const headers = typeof AppApi !== "undefined"
        ? AppApi.headers({ "Content-Type": "application/json" })
        : { "Content-Type": "application/json" };
      const response = await fetch("/api/templates/draft", {
        method: "POST",
        headers,
        body: JSON.stringify({ language, text }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        const code = typeof body.error === "string" ? body.error : "template_draft_failed";
        if (typeof AppApi !== "undefined") AppApi.handleErrorCode(code);
        throw Object.assign(new Error(code), { code });
      }
      draft = body;
    } catch (error) {
      console.error(error);
      errorCode = error.code || "network";
    }
    busy = false;
    render();
  }

  async function save() {
    if (!draft?.template || busy) return;
    const name = $("template-name-input").value.trim();
    if (!name) return;
    const template = draft.template;
    template.name = name;
    template.text[`${template.id}.title`] = name;

    const signedIn = typeof Typists !== "undefined" && Boolean(Typists.current());
    if (signedIn) {
      const pub = $("template-vis-public")?.checked;
      const visibility = pub ? "public" : "private";
      busy = true;
      errorCode = null;
      render();
      try {
        const saved = await Typists.saveToDb(template, visibility);
        busy = false;
        close();
        Documents.selectTemplate(saved.id, saved.language);
        return;
      } catch (error) {
        console.error(error);
        busy = false;
        errorCode = error.code || "invalid_template";
        render();
        return;
      }
    }
    Documents.saveCustomTemplate(template);
    close();
  }

  function show() {
    open = true;
    errorCode = null;
    draft = null;
    $("template-paste").value = "";
    render();
    $("template-paste").focus();
  }

  function close() {
    open = false;
    busy = false;
    errorCode = null;
    draft = null;
    render();
  }

  // ---- LLM Voice Template Finder ("Not sure which template?") ----
  let finderOpen = false;
  let finderBusy = false;
  let finderError = null;
  let recommendation = null; // { recommended, alternatives, reason }

  function localSummariesFor(language) {
    try {
      const saved = JSON.parse(localStorage.getItem("customTemplates") || "[]");
      if (!Array.isArray(saved)) return [];
      return saved
        .filter((t) => t.language === language)
        .slice(0, 10)
        .map((t) => ({
          id: t.id,
          name: t.name,
          fields: (t.fields || []).slice(0, 8).map((f) => f.label || f.key),
        }));
    } catch { return []; }
  }

  function renderFinder() {
    const panel = $("help-choose-panel");
    const btn = $("help-choose-btn");
    if (!panel || !btn) return;
    panel.hidden = !finderOpen;
    btn.setAttribute("aria-expanded", finderOpen ? "true" : "false");
    $("help-choose-again")?.setAttribute("aria-expanded", finderOpen ? "true" : "false");
    if (!finderOpen) return;

    const input = $("help-choose-input");
    $("help-choose-find").disabled = finderBusy || !input.value.trim();
    $("help-choose-close").disabled = finderBusy;
    $("help-choose-loading").hidden = !finderBusy;

    const errNode = $("help-choose-error");
    errNode.hidden = !finderError;
    if (finderError) I18n.setText(errNode, `err_${finderError}`);

    const matchCard = $("help-choose-match");
    const noneBox = $("help-choose-none");
    const rec = recommendation?.recommended;

    if (!recommendation) {
      matchCard.hidden = true;
      noneBox.hidden = true;
      return;
    }

    if (!rec) {
      matchCard.hidden = true;
      noneBox.hidden = false;
      noneBox.textContent = recommendation.reason || I18n.plain("helpChooseNoMatch");
      return;
    }

    noneBox.hidden = true;
    matchCard.hidden = false;
    const regional = I18n.showingRegional();
    $("help-match-name").textContent = regional ? (rec.localName || rec.name) : rec.name;
    $("help-match-reason").textContent = recommendation.reason || "";

    const originBadge = $("help-match-origin");
    if (rec.origin === "community") {
      const prefix = I18n.plain("filterCommunity") || "Community";
      originBadge.textContent = rec.shop_name ? `${prefix} · ${rec.shop_name}` : prefix;
      originBadge.className = "dir-badge is-public";
    } else if (rec.origin === "official") {
      I18n.setText(originBadge, "filterOfficial");
      originBadge.className = "dir-badge is-official";
    } else {
      I18n.setText(originBadge, "visibilityPrivate");
      originBadge.className = "dir-badge";
    }

    const altsBox = $("help-match-alts");
    const alts = recommendation.alternatives || [];
    altsBox.hidden = alts.length === 0;
    altsBox.replaceChildren(
      ...alts.map((alt) => {
        const chip = el("button", { type: "button", className: "secondary help-alt-chip" },
          regional ? (alt.localName || alt.name) : alt.name);
        chip.addEventListener("click", () => pickRecommended(alt.id));
        return chip;
      }));
  }

  function pickRecommended(id) {
    if (Documents.wouldDiscardAnswers(id) &&
        !window.confirm(I18n.plain("startOverQuestion"))) return;
    const language = I18n.current()?.code || "ta";
    finderOpen = false;
    recommendation = null;
    finderError = null;
    renderFinder();
    Documents.selectTemplate(id, language);
  }

  async function findMatch(overrideText) {
    const input = $("help-choose-input");
    const query = String(overrideText ?? input.value).trim();
    const language = I18n.current()?.code || "ta";
    if (!query || finderBusy) return;

    finderBusy = true;
    finderError = null;
    recommendation = null;
    renderFinder();
    try {
      const headers = typeof AppApi !== "undefined"
        ? AppApi.headers({ "Content-Type": "application/json" })
        : { "Content-Type": "application/json" };
      const res = await fetch("/api/templates/recommend", {
        method: "POST",
        headers,
        body: JSON.stringify({
          language,
          query,
          screen_language: I18n.screenCode(),
          local_summaries: localSummariesFor(language),
        }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        const code = typeof body.error === "string" ? body.error : "service_unavailable";
        if (typeof AppApi !== "undefined") AppApi.handleErrorCode(code);
        throw Object.assign(new Error(code), { code });
      }
      recommendation = body;
    } catch (error) {
      console.error(error);
      finderError = error.code || "network";
    } finally {
      finderBusy = false;
      renderFinder();
    }
  }

  function initFinder() {
    const input = $("help-choose-input");
    if (!input) return;
    if (typeof FieldDictation !== "undefined") {
      FieldDictation.attach(input, {
        language: () => I18n.current()?.code || "ta",
        label: "What document do you need?",
        onDictated: (spoken) => findMatch(spoken),
      });
    }
    const toggle = () => {
      finderOpen = !finderOpen;
      finderError = null;
      renderFinder();
      if (finderOpen) {
        if (typeof FieldDictation !== "undefined") FieldDictation.refresh();
        input.focus();
      }
    };
    // One button sits under the choices, the other in the chosen template's banner.
    $("help-choose-btn")?.addEventListener("click", toggle);
    $("help-choose-again")?.addEventListener("click", toggle);
    $("help-choose-close")?.addEventListener("click", () => {
      finderOpen = false;
      finderError = null;
      renderFinder();
    });
    input.addEventListener("input", renderFinder);
    $("help-choose-find")?.addEventListener("click", () => findMatch());
    $("help-choose-use")?.addEventListener("click", () => {
      if (recommendation?.recommended?.id) pickRecommended(recommendation.recommended.id);
    });
    renderFinder();
  }

  function init() {
    $("add-template-button")?.addEventListener("click", show);
    $("template-cancel")?.addEventListener("click", close);
    $("template-paste")?.addEventListener("input", render);
    $("template-detect")?.addEventListener("click", detect);
    $("template-back-paste")?.addEventListener("click", () => {
      draft = null;
      errorCode = null;
      render();
    });
    $("template-save")?.addEventListener("click", save);
    document.addEventListener("typist-changed", render);
    render();
    initFinder();
  }

  return { init, show, close };
})();
