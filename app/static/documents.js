"use strict";

// The document: its type is chosen on step 1, before dictating. Confirming the
// text creates it, and step 2 is for filling gaps and correcting.
const Documents = (() => {
  const STATE_KEY = "documentState";
  const VOICE_TYPES = ["name", "text", "long"];
  const $ = (id) => document.getElementById(id);
  const cache = new Map();

  let state = load(); // { choice, doc }
  let keyAvailable = false;
  let busy = false;
  let errorCode = null;
  let listLanguage = null; // language the list of formats is showing
  let builtFor = null; // the document currently on screen
  let wasConfirmed = null; // tells a fresh confirmation from a page reload

  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(STATE_KEY));
      if (saved && typeof saved === "object") return saved;
    } catch { /* nothing saved */ }
    return { choice: null, doc: null };
  }
  function save() {
    try { localStorage.setItem(STATE_KEY, JSON.stringify(state)); } catch { /* blocked */ }
  }

  async function request(url, options) {
    const response = await fetch(url, options);
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const code = typeof body.error === "string" ? body.error : "service_unavailable";
      throw Object.assign(new Error(code), { code });
    }
    return body;
  }

  async function cached(url) {
    if (!cache.has(url)) cache.set(url, await request(url));
    return cache.get(url);
  }
  const loadTemplate = (id, language) => cached(`/api/documents/${id}?language=${language}`);

  function element(tag, properties = {}, ...children) {
    const node = Object.assign(document.createElement(tag), properties);
    node.append(...children);
    return node;
  }
  function translated(tag, key, className) {
    const node = element(tag, { className: className ?? "" });
    I18n.setText(node, key);
    return node;
  }

  // `language` is the one whose names are shown: the regional screen language.
  async function showChoices(language) {
    const wanted = `${language}/${I18n.screenCode()}`;
    if (listLanguage === wanted) return;
    listLanguage = wanted;
    try {
      const list = await cached(`/api/documents?language=${language}`);
      if (listLanguage !== wanted) return;
      $("document-choices").replaceChildren(...list.map((item) => {
        const input = element("input", {
          type: "radio", name: "document", value: item.id,
          checked: state.choice === item.id,
        });
        input.addEventListener("change", () => {
          state.choice = item.id;
          errorCode = null;
          save();
          update();
          document.dispatchEvent(new Event("choice-changed"));
        });
        return element("label", { className: `choice choice-${item.id}` }, input,
          element("span", { lang: I18n.screenCode() },
            I18n.showingRegional() ? item.localName : item.name));
      }));
    } catch (error) {
      console.error(error);
      listLanguage = null; // try again on the next update
      errorCode = "network";
      showMessage();
    }
  }

  async function create() {
    const draft = Dictation.getDraft();
    const type = state.choice;
    if (state.doc?.edited && !window.confirm(I18n.plain("replaceQuestion"))) return;
    busy = true;
    errorCode = null;
    update();
    try {
      await loadTemplate(type, draft.language);
      const result = await request(`/api/documents/${type}/extract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ language: draft.language, transcript: draft.text }),
      });
      const now = Dictation.getDraft();
      // Ignore the answer if the text changed while we were waiting.
      if (now.confirmed && now.text === draft.text) {
        state.doc = {
          id: Date.now(), type, language: draft.language, sourceText: draft.text,
          values: result.values, check: result.check, clauses: {}, edited: false,
        };
        save();
      }
    } catch (error) {
      console.error(error);
      errorCode = error.code || "network";
    }
    busy = false;
    update();
  }

  function showMessage() {
    const key = busy ? "creatingDocument" : errorCode && `err_${errorCode}`;
    const node = $("document-status");
    node.hidden = !key;
    node.classList.toggle("bad-text", !busy && Boolean(errorCode));
    if (key) I18n.setText(node, key);
  }

  // Redraws the preview and the notes that depend on the values.
  function refreshPreview(template) {
    const doc = state.doc;
    const pieces = DocRender.render(template, doc.values, doc.clauses);
    let clauseNumber = 0;
    $("preview").lang = doc.language;
    $("preview").dataset.type = doc.type;
    const boxes = pieces.map((piece) => {
      const box = element("div", { className: `doc-${piece.kind}` });
      if (piece.heading) box.append(element("h4", {}, piece.heading));
      for (const parts of piece.lines) {
        const line = element("p");
        if (piece.kind === "clauses") line.append(`${++clauseNumber}. `);
        line.append(...parts.map((p) =>
          p.blank ? element("mark", {}, p.text) : document.createTextNode(p.text)));
        box.append(line);
      }
      return box;
    });
    // Party and witness signatures go in one group, so printing keeps them together.
    const first = pieces.findIndex((piece) => piece.kind === "signature");
    if (first >= 0) {
      let end = first;
      while (pieces[end]?.kind === "signature") end++;
      const group = element("div", { className: "doc-signing" }, ...boxes.slice(first, end));
      boxes.splice(first, end - first, group);
    }
    $("preview").replaceChildren(...boxes);

    const values = DocRender.withComputed(template, doc.values);
    let missing = 0;
    for (const field of template.fields) {
      const input = $(`field-${field.key}`);
      if (field.computed) input.value = values[field.key];
      const empty = !String(values[field.key] ?? "").trim();
      input.closest(".field").classList.toggle("missing", field.required && empty);
      if (field.required && empty) missing++;
    }
    $("missing-note").hidden = missing === 0;
    $("missing-count").textContent = missing;
    $("deposit-warning").hidden = !DocRender.depositTooHigh(template, values);
  }

  function buildField(template, field) {
    const doc = state.doc;
    const input = element(field.type === "long" ? "textarea" : "input", {
      id: `field-${field.key}`, value: doc.values[field.key] ?? "",
      readOnly: Boolean(field.computed), lang: doc.language,
    });
    if (field.type === "long") input.rows = 2;
    if (field.type === "date") input.placeholder = "DD-MM-YYYY";
    const label = element("label", { htmlFor: input.id });
    const wrapper = element("div", { className: "field" }, label, input);
    // Numbers and amounts can be typed on any keyboard.
    if (VOICE_TYPES.includes(field.type) && !field.computed) {
      FieldDictation.attach(input, { language: () => doc.language, label: field.label });
    }
    let note = null;
    if (doc.check.includes(field.key)) {
      note = translated("p", "checkValue", "check-note");
      wrapper.append(note);
      wrapper.classList.add("check");
    }
    if (field.computed) wrapper.append(translated("p", "computedValue", "hint"));
    input.addEventListener("input", () => {
      doc.values[field.key] = input.value;
      doc.edited = true;
      doc.check = doc.check.filter((key) => key !== field.key);
      wrapper.classList.remove("check");
      note?.remove();
      save();
      refreshPreview(template);
    });
    return wrapper;
  }

  function buildClauseOption(template, [key, description]) {
    const doc = state.doc;
    const box = element("input", { type: "checkbox", checked: Boolean(doc.clauses[key]) });
    box.addEventListener("change", () => {
      doc.clauses[key] = box.checked;
      doc.edited = true;
      save();
      refreshPreview(template);
    });
    const text = element("span", {}, description);
    I18n.setText(text, `clause_${key}`);
    return element("label", { className: "clause-option" }, box, text);
  }

  // Names the document and its boxes in the screen language. In the regional
  // view that may differ from the language the document is written in.
  async function relabel(doc) {
    const regional = I18n.showingRegional();
    try {
      const template = await loadTemplate(
        doc.type, regional ? I18n.current().code : doc.language);
      if (state.doc !== doc || regional !== I18n.showingRegional()) return;
      $("document-name").textContent = regional
        ? template.text[`${doc.type}.title`] : template.name;
      for (const field of template.fields) {
        const label = document.querySelector(`label[for="field-${field.key}"]`);
        if (!label) continue;
        const words = regional ? field.localLabel : field.label;
        label.textContent = `${words}${field.required ? " *" : ""}`;
        label.lang = I18n.screenCode();
      }
    } catch (error) {
      console.error(error);
    }
  }

  // Built once per document, so typing never loses the cursor.
  async function showDocument() {
    const doc = state.doc;
    if (builtFor === doc.id) return;
    builtFor = doc.id;
    try {
      const template = await loadTemplate(doc.type, doc.language);
      if (builtFor !== doc.id || state.doc !== doc) return;
      // Empty optional boxes are tucked away so the list stays short.
      const main = (field) => field.required || Boolean(doc.values[field.key]) ||
        doc.check.includes(field.key);
      const extra = template.fields.filter((field) => !main(field));
      $("document-fields").replaceChildren(
        ...template.fields.filter(main).map((field) => buildField(template, field)));
      $("optional-field-list").replaceChildren(
        ...extra.map((field) => buildField(template, field)));
      $("optional-fields").hidden = extra.length === 0;
      $("optional-fields").open = false;
      const options = Object.entries(template.optionalClauses);
      $("clause-options").hidden = options.length === 0;
      $("clause-list").replaceChildren(
        ...options.map((option) => buildClauseOption(template, option)));
      $("legal-warning").hidden = !template.legal;
      refreshPreview(template);
      FieldDictation.refresh(); // the new boxes are on the page now
      await relabel(doc);
    } catch (error) {
      console.error(error);
      builtFor = null;
      errorCode = "network";
      showMessage();
    }
  }

  // True when the document on file was made from this text and chosen type.
  const upToDate = (draft) =>
    state.doc?.type === state.choice && state.doc.language === draft.language &&
    state.doc.sourceText === draft.text;

  function onConfirmed() {
    const draft = Dictation.getDraft();
    // An unchanged document is kept, along with any edits made to it. If it
    // has edits and needs remaking, create() asks first.
    if (draft.confirmed && state.choice && keyAvailable && !busy && !upToDate(draft)) {
      create();
    }
  }

  function update() {
    const draft = Dictation.getDraft();
    if (!draft.text.trim() && state.doc) { // the user started over
      state.doc = null;
      errorCode = null;
      save();
    }
    $("document-card").hidden = !draft.confirmed;
    if (!I18n.current()) return;

    // The choices are on step 1, so they are drawn before anything is confirmed.
    showChoices(I18n.current().code);
    for (const input of $("document-choices").querySelectorAll("input")) {
      input.disabled = busy;
    }

    // Create the document as soon as the text is confirmed. Wait a moment so
    // that step 2 is on screen first.
    if (wasConfirmed === false && draft.confirmed) setTimeout(onConfirmed, 0);
    wasConfirmed = draft.confirmed;
    if (!draft.confirmed) return;

    showMessage();
    const doc = state.doc?.language === draft.language ? state.doc : null;
    const outdated = Boolean(doc) && !upToDate(draft);
    // Needed only if creating failed, or the user kept an older document.
    $("document-chooser").hidden = busy || (Boolean(doc) && !outdated);
    $("create-button").disabled =
      !state.choice || !keyAvailable || FieldDictation.isBusy();
    $("document-result").hidden = !doc || busy;
    $("document-title").hidden = Boolean(doc) && !busy; // the document's name replaces it
    $("stale-note").hidden = !outdated;
    if (doc) showDocument().then(() => relabel(doc));
  }

  // The chosen type, or null while none is chosen.
  const chosen = () => state.choice;

  function init() {
    $("create-button").addEventListener("click", create);
    document.addEventListener("draft-changed", update);
    document.addEventListener("language-changed", update);
    document.addEventListener("voice-changed", update);
    update();
  }

  function setKeyAvailable(available) {
    keyAvailable = available;
    update();
  }

  return { init, setKeyAvailable, chosen };
})();
