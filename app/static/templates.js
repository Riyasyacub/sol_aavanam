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
  }

  return { init, show, close };
})();
