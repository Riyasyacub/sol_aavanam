"use strict";

// The document: its type is chosen on step 1, before dictating. Confirming the
// text creates it, and step 2 is for filling gaps and correcting.
const Documents = (() => {
  const STATE_KEY = "documentState";
  const CUSTOM_KEY = "customTemplates";
  const VOICE_TYPES = ["name", "text", "long", "number", "amount", "date"];
  const $ = (id) => document.getElementById(id);
  const cache = new Map();

  let state = load(); // { choice, doc, chat, step2 }
  let keyAvailable = false;
  let busy = false;
  let errorCode = null;
  let lastFailedTurn = null;
  let listLanguage = null; // language the list of formats is showing
  let currentList = []; // documents in the current screen language
  const dbTemplates = new Map(); // id -> custom template fetched from DB
  let builtFor = null; // the document currently on screen
  let lastRendered = null; // { title, language, pieces } for Word export & Read Aloud

  function loadCustomTemplates() {
    try {
      const saved = JSON.parse(localStorage.getItem(CUSTOM_KEY));
      return Array.isArray(saved) ? saved : [];
    } catch { return []; }
  }
  function saveCustomTemplates(list) {
    try { localStorage.setItem(CUSTOM_KEY, JSON.stringify(list)); } catch { /* blocked */ }
  }
  function getCustomTemplate(id) {
    return dbTemplates.get(id) ?? loadCustomTemplates().find((item) => item.id === id) ?? null;
  }

  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(STATE_KEY));
      if (saved && typeof saved === "object") {
        return { choice: null, doc: null, chat: null, step2: false, ...saved };
      }
    } catch { /* nothing saved */ }
    return { choice: null, doc: null, chat: null, step2: false };
  }
  function save() {
    try { localStorage.setItem(STATE_KEY, JSON.stringify(state)); } catch { /* blocked */ }
  }

  async function request(url, options = {}) {
    const headers = typeof AppApi !== "undefined"
      ? AppApi.headers(options.headers)
      : options.headers;
    const response = await fetch(url, { ...options, headers });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const code = typeof body.error === "string" ? body.error : "service_unavailable";
      if (typeof AppApi !== "undefined") AppApi.handleErrorCode(code);
      throw Object.assign(new Error(code), { code });
    }
    return body;
  }

  async function cached(url) {
    if (!cache.has(url)) cache.set(url, await request(url));
    return cache.get(url);
  }
  async function loadTemplate(id, language) {
    if (id.startsWith("custom_")) {
      const localOrCached = getCustomTemplate(id);
      if (localOrCached) return localOrCached;
      try {
        const fetched = await request(`/api/documents/${id}?language=${language}`);
        if (fetched?.id) {
          dbTemplates.set(fetched.id, fetched);
          return fetched;
        }
      } catch { /* fall through */ }
      throw Object.assign(new Error("unknown_document"), { code: "unknown_document" });
    }
    return cached(`/api/documents/${id}?language=${language}`);
  }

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
      const [builtin, dbCustom] = await Promise.all([
        request(`/api/documents?language=${language}`),
        request(`/api/custom-templates?language=${language}`).catch(() => []),
      ]);
      if (listLanguage !== wanted) return;
      dbTemplates.clear();
      const dbItems = (Array.isArray(dbCustom) ? dbCustom : []).map((tpl) => {
        dbTemplates.set(tpl.id, tpl);
        return {
          id: tpl.id,
          name: tpl.name,
          localName: tpl.name,
          custom: true,
          source: "db",
          visibility: tpl.visibility,
          shopName: tpl.shop_name,
          usesCount: tpl.uses_count || 0,
          isOwner: Boolean(tpl.is_owner),
        };
      });
      const localCustom = loadCustomTemplates()
        .filter((tpl) => tpl.language === language && !dbTemplates.has(tpl.id))
        .map((tpl) => ({ id: tpl.id, name: tpl.name, localName: tpl.name, custom: true, usesCount: 0, isOwner: true }));
      const builtinItems = (Array.isArray(builtin) ? builtin : []).map((item) => ({
        ...item,
        usesCount: item.uses_count || 0,
      }));
      const allCustom = [...dbItems, ...localCustom];
      currentList = [...builtinItems, ...allCustom];

      // Show only the top 5 most-used templates as quick suggestions on the first page.
      const list = [...currentList]
        .sort((a, b) => (b.usesCount || 0) - (a.usesCount || 0))
        .slice(0, 5);

      const countBadge = $("browse-templates-count");
      if (countBadge) {
        countBadge.hidden = currentList.length === 0;
        countBadge.textContent = `(${currentList.length})`;
      }

      // Refresh guide if a saved custom choice wasn't hydrated before showChoices resolved.
      if (state.choice?.startsWith("custom_")) document.dispatchEvent(new Event("choice-changed"));
      updateGoalBanner();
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
        const kindClass = item.custom ? "choice-custom" : `choice-${item.id}`;
        const labelText = I18n.showingRegional() ? item.localName : item.name;
        const nodes = [input, element("span", { lang: I18n.screenCode() }, labelText)];
        if (item.source === "db") {
          const badge = item.visibility === "public"
            ? `${I18n.plain("visibilityPublic") || "Public"}${item.isOwner ? "" : ` · ${item.shopName}`}`
            : (I18n.plain("visibilityPrivate") || "Private");
          nodes.push(element("span", { className: `choice-badge ${item.visibility === "public" ? "is-public" : ""}` }, badge));
        }
        return element("label", { className: `choice ${kindClass}` }, ...nodes);
      }));
    } catch (error) {
      console.error(error);
      listLanguage = null; // try again on the next update
      errorCode = "network";
      showMessage();
    }
  }

  async function updateGoalBanner() {
    const banner = $("chat-goal-banner");
    const nameNode = $("chat-goal-name");
    if (!banner || !nameNode) return;
    const item = currentList.find((doc) => doc.id === state.choice);
    banner.hidden = !item;
    if (!item) {
      Guide.markFilled({});
      return;
    }
    nameNode.lang = I18n.screenCode();
    nameNode.textContent = I18n.showingRegional() ? item.localName : item.name;
    const delBtn = $("delete-template-button");
    if (delBtn) delBtn.hidden = !item.custom || !item.isOwner || hasChatTurns();

    const activeValues = state.chat?.type === item.id
      ? state.chat.values
      : (state.doc?.type === item.id ? state.doc.values : {});
    Guide.markFilled(activeValues);

    const countNode = $("chat-goal-count");
    const fillNode = $("chat-goal-fill");
    if (!countNode || !fillNode) return;
    try {
      const template = await loadTemplate(item.id, I18n.current()?.code || "ta");
      if (state.choice !== item.id) return;
      const { filled, total } = FollowUp.requiredProgress(template.fields, activeValues);
      countNode.textContent = I18n.plain("chatGoalCount")
        .replace("{filled}", filled)
        .replace("{total}", total);
      fillNode.style.width = total > 0 ? `${Math.round((filled / total) * 100)}%` : "0%";
    } catch (error) {
      console.error(error);
    }
  }

  function labelsFromTemplate(template) {
    const regional = I18n.showingRegional();
    return Object.fromEntries(
      template.fields.map((f) => [f.key, regional ? f.localLabel : f.label]));
  }

  async function syncChatView() {
    const type = state.choice;
    const chat = state.chat;
    if (!type && !chat) {
      FollowUp.renderChat({ chat: null, busy, errorCode });
      return;
    }
    const targetType = chat?.type ?? type;
    const lang = I18n.showingRegional()
      ? I18n.current().code
      : (chat?.language ?? I18n.current()?.code ?? "ta");
    try {
      const template = await loadTemplate(targetType, lang);
      FollowUp.renderChat({
        chat: state.chat,
        busy,
        errorCode,
        labels: labelsFromTemplate(template),
        fields: template.fields,
      });
    } catch (error) {
      console.error(error);
      FollowUp.renderChat({ chat: state.chat, busy, errorCode });
    }
  }

  async function submitChatTurn(text, language) {
    const clean = String(text ?? "").trim();
    const type = state.choice;
    if (!type || !clean || busy) return;

    busy = true;
    errorCode = null;
    lastFailedTurn = { text: clean, language };
    update();
    try {
      const template = await loadTemplate(type, language);
      const existing = state.chat?.type === type && state.chat.language === language
        ? state.chat
        : { type, language, sourceText: "", values: {}, check: [], sources: {}, turns: [] };

      const only = existing.turns.length > 0
        ? FollowUp.missingAskableFields(template.fields, existing.values)
        : null;

      let result = { values: {}, check: [], sources: {} };
      if (only === null || only.length > 0) {
        const body = { language, transcript: clean };
        if (only) body.only = only;
        if (type.startsWith("custom_") && template?.source !== "db") body.template = template;
        result = await request(`/api/documents/${type}/extract`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
      }

      const applied = FollowUp.applyTurnExtraction(
        template, existing.values, existing.check, result.values, result.check);

      state.chat = {
        type,
        language,
        clientDocId: existing.clientDocId ?? crypto.randomUUID?.() ?? String(Date.now()),
        sourceText: existing.sourceText ? `${existing.sourceText} ${clean}` : clean,
        values: applied.values,
        check: applied.check,
        sources: { ...(existing.sources ?? {}), ...(result.sources ?? {}) },
        turns: [...existing.turns, { text: clean, added: applied.added }],
      };
      lastFailedTurn = null;
      save();
    } catch (error) {
      console.error(error);
      errorCode = error.code || "network";
    }
    busy = false;
    update();
  }

  function openDocument() {
    if (!state.chat) return;
    const prev = state.doc?.type === state.chat.type &&
      state.doc?.language === state.chat.language
      ? state.doc
      : null;
    const values = prev?.edited
      ? { ...state.chat.values, ...prev.values }
      : { ...state.chat.values };
    // Preserve any newly extracted values that were blank in an earlier Step 2 visit.
    if (prev?.edited) {
      for (const [k, v] of Object.entries(state.chat.values)) {
        if (!String(prev.values[k] ?? "").trim() && String(v ?? "").trim()) {
          values[k] = v;
        }
      }
    }
    const clientDocId = prev?.clientDocId ?? state.chat.clientDocId ?? String(Date.now());
    state.doc = {
      id: Date.now(),
      clientDocId,
      type: state.chat.type,
      language: state.chat.language,
      sourceText: state.chat.sourceText,
      values,
      check: state.chat.check,
      sources: state.chat.sources ?? {},
      clauses: prev?.clauses ?? {},
      edited: prev?.edited ?? false,
    };
    state.step2 = true;
    errorCode = null;
    save();
    update();
    if (state.doc.type.startsWith("custom_") && dbTemplates.get(state.doc.type)?.visibility === "public") {
      request(`/api/custom-templates/${encodeURIComponent(state.doc.type)}/use`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ client_doc_id: clientDocId }),
      }).then((res) => {
        if (res?.awarded && typeof Typists !== "undefined") Typists.refresh();
      }).catch(() => { /* best effort */ });
    } else if (!state.doc.type.startsWith("custom_")) {
      request(`/api/documents/${encodeURIComponent(state.doc.type)}/use`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ client_doc_id: clientDocId }),
      }).catch(() => { /* best effort */ });
    }
  }

  function backToChat() {
    if (typeof ReadAloud !== "undefined") ReadAloud.stop();
    state.step2 = false;
    errorCode = null;
    save();
    update();
  }

  function resetChat() {
    if (typeof ReadAloud !== "undefined") ReadAloud.stop();
    state.chat = null;
    state.doc = null;
    state.step2 = false;
    errorCode = null;
    lastFailedTurn = null;
    save();
    update();
  }

  async function create() {
    const type = state.choice;
    if (!state.chat || !type) return;
    openDocument();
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
    lastRendered = {
      title: template.name || doc.type || "Document",
      language: doc.language,
      pieces,
    };
    if (typeof ReadAloud !== "undefined") ReadAloud.stop();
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
      const wordsNode = input.closest(".field").querySelector(".amount-words");
      if (wordsNode) {
        const words = DocRender.amountInWords(values[field.key]);
        wordsNode.hidden = !words;
        wordsNode.textContent = words ?? "";
      }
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
    if (VOICE_TYPES.includes(field.type) && !field.computed) {
      FieldDictation.attach(input, {
        language: () => doc.language,
        label: field.label,
        normalize: ["date", "amount", "number"].includes(field.type)
          ? async (spoken) => {
            if (!FieldDictation.needsModelFormat(field.type, spoken)) return spoken;
            try {
              const payload = {
                language: doc.language,
                transcript: spoken,
                only: [field.key],
              };
              if (doc.type.startsWith("custom_")) payload.template = template;
              const result = await request(`/api/documents/${doc.type}/extract`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
              });
              return result.values?.[field.key] || spoken;
            } catch (error) {
              console.error(error);
              return spoken;
            }
          }
          : undefined,
      });
    }
    if (field.type === "amount") {
      wrapper.append(element("p", { className: "hint amount-words", hidden: true }));
    }
    let note = null;
    if (doc.check.includes(field.key)) {
      note = translated("p", "checkValue", "check-note");
      wrapper.append(note);
      wrapper.classList.add("check");
    }
    let sourceNote = null;
    const sourceSentence = doc.sources?.[field.key];
    if (sourceSentence) {
      sourceNote = element("p", {
        className: "source-note",
        lang: doc.language,
        title: sourceSentence,
      },
      translated("span", "sourceLabel"),
      document.createTextNode(` “${sourceSentence}”`));
      wrapper.append(sourceNote);
    }
    if (field.computed) wrapper.append(translated("p", "computedValue", "hint"));
    input.addEventListener("input", () => {
      doc.values[field.key] = input.value;
      doc.edited = true;
      doc.check = doc.check.filter((key) => key !== field.key);
      if (doc.sources) delete doc.sources[field.key];
      wrapper.classList.remove("check");
      note?.remove();
      sourceNote?.remove();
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
      const community = $("community-warning");
      if (community) {
        const isCommunity = template.source === "db" && template.visibility === "public";
        community.hidden = !isCommunity;
        if (isCommunity) {
          $("community-author-name").textContent = template.shop_name || template.author_username || "";
        }
      }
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

  // Step 2 opens when the user clicks Open document.
  const isStep2Ready = () => Boolean(state.step2 && state.doc && state.doc.type === state.choice);
  const hasChatTurns = () => Boolean(state.chat?.turns?.length > 0);
  const isExtracting = () => busy;

  function update() {
    if (!I18n.current()) {
      $("document-card").hidden = true;
      return;
    }

    // The choices are on step 1, so they are drawn before anything is confirmed.
    showChoices(I18n.current().code);
    updateGoalBanner();
    const chooseRow = $("chat-choose-row");
    if (chooseRow) chooseRow.hidden = Boolean(state.choice);
    const locked = busy || hasChatTurns();
    for (const input of $("document-choices").querySelectorAll("input")) {
      input.disabled = locked;
    }

    const ready = isStep2Ready();
    $("document-card").hidden = !ready;
    syncChatView();

    document.dispatchEvent(new Event("document-step-changed"));
    if (!ready) return;

    showMessage();
    const doc = state.doc;
    $("document-chooser").hidden = true;
    $("document-result").hidden = !doc || busy;
    $("document-title").hidden = Boolean(doc) && !busy; // the document's name replaces it
    $("stale-note").hidden = true;
    if (doc) showDocument().then(() => relabel(doc));
  }

  function saveCustomTemplate(template) {
    const existing = loadCustomTemplates().filter((t) => t.id !== template.id);
    saveCustomTemplates([...existing, template]);
    state.choice = template.id;
    listLanguage = null;
    save();
    update();
    document.dispatchEvent(new Event("choice-changed"));
  }

  async function deleteCustomTemplate(id) {
    if (!id?.startsWith("custom_")) return;
    if (!window.confirm(I18n.plain("deleteTemplateQuestion"))) return;
    const dbEntry = dbTemplates.get(id);
    if (dbEntry?.is_owner && typeof Typists !== "undefined") {
      await Typists.deleteFromDb(id);
    } else {
      saveCustomTemplates(loadCustomTemplates().filter((t) => t.id !== id));
    }
    if (state.choice === id) state.choice = null;
    if (state.chat?.type === id) state.chat = null;
    if (state.doc?.type === id) {
      state.doc = null;
      state.step2 = false;
    }
    listLanguage = null;
    save();
    update();
    document.dispatchEvent(new Event("choice-changed"));
  }

  // Whether choosing `id` would throw away what was said for another template.
  const wouldDiscardAnswers = (id) => hasChatTurns() && state.chat.type !== id;

  function selectTemplate(id, language) {
    if (language && I18n.current()?.code !== language) {
      const picker = $("language-select");
      if (picker) {
        picker.value = language;
        picker.dispatchEvent(new Event("change"));
      }
    }
    if (state.chat?.type && state.chat.type !== id) {
      state.chat = null;
      state.doc = null;
      state.step2 = false;
    }
    state.choice = id;
    listLanguage = null;
    errorCode = null;
    save();
    update();
    document.dispatchEvent(new Event("choice-changed"));
  }

  // The chosen type, or null while none is chosen.
  const chosen = () => state.choice;

  async function exportWord() {
    if (!lastRendered) return;
    const btn = $("export-docx-button");
    if (btn) btn.disabled = true;
    errorCode = null;
    try {
      const headers = typeof AppApi !== "undefined"
        ? AppApi.headers({ "Content-Type": "application/json" })
        : { "Content-Type": "application/json" };
      const res = await fetch("/api/documents/export/docx", {
        method: "POST",
        headers,
        body: JSON.stringify({
          title: lastRendered.title,
          language: lastRendered.language,
          sections: lastRendered.pieces,
        }),
      });
      if (!res.ok) throw new Error("docx_export_failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const slug = String(lastRendered.title || "document")
        .toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-|-$/g, "");
      a.download = `${slug || "sol-aavanam-document"}.docx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error(error);
      errorCode = "network";
      showMessage();
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function toggleReadAloud() {
    if (!lastRendered || typeof ReadAloud === "undefined") return;
    const blankWord = I18n.plain("blankSpoken") || "blank";
    const spoken = DocRender.toSpeechText(lastRendered.pieces, blankWord);
    ReadAloud.toggle(lastRendered.language, spoken);
  }

  function init() {
    $("export-docx-button")?.addEventListener("click", exportWord);
    $("read-aloud-button")?.addEventListener("click", toggleReadAloud);
    $("missing-note")?.addEventListener("click", () => {
      const box = document.querySelector(".field.missing input, .field.missing textarea");
      if (box) {
        box.scrollIntoView({ behavior: "smooth", block: "center" });
        box.focus();
      }
    });
    $("delete-template-button")?.addEventListener("click", () => deleteCustomTemplate(state.choice));
    $("followup-retry")?.addEventListener("click", () => {
      if (lastFailedTurn) submitChatTurn(lastFailedTurn.text, lastFailedTurn.language);
    });
    $("followup-back")?.addEventListener("click", () => {
      errorCode = null;
      lastFailedTurn = null;
      update();
    });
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

  return {
    init,
    setKeyAvailable,
    chosen,
    isStep2Ready,
    hasChatTurns,
    isExtracting,
    submitChatTurn,
    openDocument,
    backToChat,
    resetChat,
    getCustomTemplate,
    saveCustomTemplate,
    deleteCustomTemplate,
    selectTemplate,
    wouldDiscardAnswers,
  };
})();
