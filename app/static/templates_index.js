"use strict";

// Standalone Template Index page (/templates): search, filter, sort, and launch a template.
const TemplatesIndex = (() => {
  const CUSTOM_KEY = "customTemplates";
  const STATE_KEY = "documentState";
  const $ = (id) => document.getElementById(id);

  let allItems = [];
  let filter = "all";
  let query = "";
  let sortBy = "popular";

  function el(tag, props = {}, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  }

  function loadLocalCustom() {
    try {
      const saved = JSON.parse(localStorage.getItem(CUSTOM_KEY));
      return Array.isArray(saved) ? saved : [];
    } catch { return []; }
  }

  function builtinFields(id) {
    const g = typeof Guide !== "undefined" ? Guide.GUIDES?.[id] : null;
    if (!g) return [];
    return g.groups.flatMap(([, items]) => items.map(([name]) => name.replace(/([A-Z])/g, " $1").toLowerCase()));
  }

  function selectTemplateAndGo(item) {
    try {
      const prev = JSON.parse(localStorage.getItem(STATE_KEY) || "{}");
      const sameChat = prev?.chat?.type === item.id;
      const next = {
        choice: item.id,
        doc: sameChat ? prev.doc : null,
        chat: sameChat ? prev.chat : null,
        step2: false,
      };
      localStorage.setItem(STATE_KEY, JSON.stringify(next));
    } catch { /* ignore */ }
    window.location.href = `/?template=${encodeURIComponent(item.id)}`;
  }

  async function fetchAll() {
    const lang = I18n.current()?.code || "ta";
    const headers = typeof AppApi !== "undefined" ? AppApi.headers() : {};
    const [builtin, dbCustom] = await Promise.all([
      fetch(`/api/documents?language=${lang}`, { headers }).then((r) => (r.ok ? r.json() : [])),
      fetch(`/api/custom-templates?language=${lang}`, { headers }).then((r) => (r.ok ? r.json() : [])),
    ]);

    const seen = new Set();
    const mappedDb = (Array.isArray(dbCustom) ? dbCustom : []).map((tpl) => {
      seen.add(tpl.id);
      const isPublic = tpl.visibility === "public";
      return {
        id: tpl.id,
        kind: isPublic ? "community" : "mine",
        isOwner: Boolean(tpl.is_owner),
        isPublic,
        name: tpl.name,
        localName: tpl.name,
        author: tpl.shop_name || tpl.author_username || "",
        usesCount: tpl.uses_count || 0,
        updatedAt: tpl.updated_at || 0,
        fieldLabels: (tpl.fields || []).map((f) => f.localLabel || f.label || f.key),
      };
    });

    const mappedLocal = loadLocalCustom()
      .filter((tpl) => tpl.language === lang && !seen.has(tpl.id))
      .map((tpl) => ({
        id: tpl.id,
        kind: "mine",
        isOwner: true,
        isPublic: false,
        localOnly: true,
        name: tpl.name,
        localName: tpl.name,
        author: "",
        usesCount: 0,
        updatedAt: 0,
        fieldLabels: (tpl.fields || []).map((f) => f.localLabel || f.label || f.key),
      }));

    const mappedBuiltin = (Array.isArray(builtin) ? builtin : []).map((item) => ({
      id: item.id,
      kind: "official",
      isOwner: false,
      isPublic: true,
      name: item.name,
      localName: item.localName,
      author: "",
      usesCount: item.uses_count || 0,
      updatedAt: 0,
      fieldLabels: builtinFields(item.id),
    }));

    allItems = [...mappedBuiltin, ...mappedDb, ...mappedLocal];
    render();
  }

  function render() {
    const regional = I18n.showingRegional();
    const q = query.trim().toLowerCase();

    let visible = allItems.filter((item) => {
      if (filter === "official" && item.kind !== "official") return false;
      if (filter === "community" && !item.isPublic) return false;
      if (filter === "mine" && !item.isOwner) return false;
      if (!q) return true;
      const title = `${item.name} ${item.localName} ${item.author} ${item.fieldLabels.join(" ")}`.toLowerCase();
      return title.includes(q);
    });

    visible = [...visible].sort((a, b) => {
      if (sortBy === "az") {
        const na = (regional ? a.localName : a.name).toLowerCase();
        const nb = (regional ? b.localName : b.name).toLowerCase();
        return na.localeCompare(nb);
      }
      if (sortBy === "newest") {
        if (a.kind === "official" && b.kind !== "official") return 1;
        if (b.kind === "official" && a.kind !== "official") return -1;
        return (b.updatedAt || 0) - (a.updatedAt || 0);
      }
      // popular: sort highest uses across built-in and community templates; official precedes on ties
      const diff = (b.usesCount || 0) - (a.usesCount || 0);
      if (diff !== 0) return diff;
      if (a.kind === "official" && b.kind !== "official") return -1;
      if (b.kind === "official" && a.kind !== "official") return 1;
      return 0;
    });

    const summary = $("dir-summary");
    if (summary) {
      summary.textContent = (I18n.plain("directoryCount") || "{count} templates")
        .replace("{count}", String(visible.length));
    }
    const empty = $("dir-empty");
    if (empty) empty.hidden = visible.length > 0;

    const grid = $("dir-grid");
    if (!grid) return;

    grid.replaceChildren(...visible.map((item) => {
      const title = regional ? item.localName : item.name;
      let badgeText;
      let badgeClass = "dir-badge";
      if (item.kind === "official") {
        badgeText = I18n.plain("filterOfficial") || "Official";
        badgeClass += " is-official";
      } else if (item.isPublic) {
        const prefix = I18n.plain("filterCommunity") || "Community";
        badgeText = item.author ? `${prefix} · ${item.author}` : prefix;
        badgeClass += " is-public";
      } else if (item.localOnly) {
        badgeText = I18n.plain("savedInBrowser") || "Saved in browser";
      } else {
        badgeText = I18n.plain("visibilityPrivate") || "Private";
      }

      const chips = item.fieldLabels.slice(0, 4).map((f) => el("span", { className: "dir-field-chip" }, f));
      if (item.fieldLabels.length > 4) {
        chips.push(el("span", { className: "dir-field-chip more" }, `+${item.fieldLabels.length - 4}`));
      }

      const useBtn = el("button", { type: "button", className: "primary dir-use-btn" });
      I18n.setText(useBtn, "useThisTemplate");
      useBtn.addEventListener("click", () => selectTemplateAndGo(item));

      const footerNodes = [];
      if (item.kind === "official" || item.isPublic) {
        const usesWord = I18n.plain("typistUsesWord") || "uses";
        footerNodes.push(el("span", { className: "hint" }, `${item.usesCount} ${usesWord}`));
      } else {
        footerNodes.push(el("span", { className: "hint" }, `${item.fieldLabels.length} ${I18n.plain("fieldsWord") || "fields"}`));
      }
      footerNodes.push(useBtn);

      return el("article", { className: "dir-card" },
        el("div", { className: "dir-card-head" },
          el("span", { className: badgeClass }, badgeText)),
        el("h3", { lang: I18n.screenCode() }, title),
        el("div", { className: "dir-fields-preview" }, ...chips),
        el("div", { className: "dir-card-foot" }, ...footerNodes));
    }));
  }

  async function init() {
    if (typeof Typists !== "undefined") Typists.init();

    $("dir-search")?.addEventListener("input", (e) => {
      query = e.target.value;
      render();
    });
    $("dir-sort")?.addEventListener("change", (e) => {
      sortBy = e.target.value;
      render();
    });
    for (const btn of document.querySelectorAll(".filter-chip")) {
      btn.addEventListener("click", () => {
        filter = btn.dataset.filter || "all";
        for (const other of document.querySelectorAll(".filter-chip")) {
          other.classList.toggle("is-active", other === btn);
        }
        render();
      });
    }

    document.addEventListener("language-changed", fetchAll);
    document.addEventListener("typist-changed", fetchAll);

    try {
      await I18n.init($("language-select"));
    } catch (err) {
      console.error(err);
    }
    if (typeof Typists !== "undefined") await Typists.refresh();
    await fetchAll();
  }

  return { init };
})();

TemplatesIndex.init();
