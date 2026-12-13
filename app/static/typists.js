"use strict";

// Typist authentication, My Templates workspace, and public-use credit counter.
const Typists = (() => {
  const $ = (id) => document.getElementById(id);

  let typist = null; // { id, username, shop_name, credits } | null
  let myTemplates = [];
  let modalOpen = false;
  let mode = "login"; // login | register
  let busy = false;
  let errorCode = null;

  function el(tag, props = {}, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  }

  function authHeaders(extra = {}) {
    return typeof AppApi !== "undefined" ? AppApi.headers(extra) : extra;
  }

  function updateButton() {
    const btn = $("typist-auth-button");
    const label = $("typist-auth-label");
    if (!btn || !label) return;
    if (typist) {
      const creditUnit = I18n.plain("typistCreditsShort") || "credits";
      label.textContent = `${typist.shop_name} · ${typist.credits} ${creditUnit}`;
      btn.classList.add("is-signed-in");
    } else {
      I18n.setText(label, "typistSignIn");
      btn.classList.remove("is-signed-in");
    }
    btn.setAttribute("aria-expanded", modalOpen ? "true" : "false");
  }

  function renderWorkspace() {
    const box = $("typist-workspace");
    if (!box || !typist) return;
    $("typist-shop-title").textContent = typist.shop_name;
    $("typist-username-tag").textContent = `@${typist.username}`;
    $("typist-credits-value").textContent = String(typist.credits ?? 0);
    const totalUses = myTemplates.reduce((sum, t) => sum + (t.uses_count || 0), 0);
    $("typist-uses-value").textContent = String(totalUses);

    const list = $("typist-template-list");
    const empty = $("typist-templates-empty");
    if (empty) empty.hidden = myTemplates.length > 0;
    if (!list) return;

    list.replaceChildren(...myTemplates.map((tpl) => {
      const isPublic = tpl.visibility === "public";
      const visBtn = el("button", {
        type: "button",
        className: `secondary vis-toggle ${isPublic ? "is-public" : ""}`,
        disabled: busy,
      });
      I18n.setText(visBtn, isPublic ? "visibilityPublic" : "visibilityPrivate");
      visBtn.addEventListener("click", async () => {
        await setVisibility(tpl.id, isPublic ? "private" : "public");
      });

      const useBtn = el("button", { type: "button", className: "secondary", disabled: busy });
      I18n.setText(useBtn, "typistUseTemplate");
      useBtn.addEventListener("click", () => {
        close();
        if (typeof Documents !== "undefined") {
          Documents.selectTemplate?.(tpl.id, tpl.language);
        } else {
          window.location.href = `/?template=${encodeURIComponent(tpl.id)}`;
        }
      });

      const delBtn = el("button", { type: "button", className: "link goal-delete", disabled: busy });
      I18n.setText(delBtn, "deleteTemplate");
      delBtn.addEventListener("click", async () => {
        if (!window.confirm(I18n.plain("deleteTemplateQuestion"))) return;
        await deleteFromDb(tpl.id);
      });

      const usesLabel = I18n.plain("typistUsesWord") || "uses";
      const metaText = `${String(tpl.language || "").toUpperCase()} · ${tpl.uses_count || 0} ${usesLabel}`;
      return el("div", { className: "typist-tpl-row" },
        el("div", { className: "typist-tpl-info" },
          el("strong", {}, tpl.name),
          el("span", { className: "hint" }, metaText)),
        el("div", { className: "typist-tpl-actions" }, visBtn, useBtn, delBtn));
    }));
  }

  function render() {
    updateButton();
    const modal = $("typist-modal");
    if (!modal) return;
    modal.hidden = !modalOpen;
    if (!modalOpen) return;

    const loggedIn = Boolean(typist);
    $("typist-auth-view").hidden = loggedIn;
    $("typist-workspace").hidden = !loggedIn;

    const err = $("typist-error");
    if (err) {
      err.hidden = !errorCode;
      if (errorCode) I18n.setText(err, `err_${errorCode}`);
    }

    if (loggedIn) {
      renderWorkspace();
      return;
    }

    const isReg = mode === "register";
    $("typist-tab-login")?.classList.toggle("is-active", !isReg);
    $("typist-tab-register")?.classList.toggle("is-active", isReg);
    $("typist-shop-field").hidden = !isReg;
    $("typist-shop-input").required = isReg;
    I18n.setText($("typist-submit-btn"), isReg ? "typistCreateAccount" : "typistSignIn");
    $("typist-submit-btn").disabled = busy;
  }

  async function refresh() {
    try {
      const res = await fetch("/api/typists/me", { headers: authHeaders() });
      if (!res.ok) return;
      const body = await res.json();
      typist = body.typist ?? null;
      myTemplates = Array.isArray(body.templates) ? body.templates : [];
    } catch (err) {
      console.error(err);
    }
    render();
    document.dispatchEvent(new Event("typist-changed"));
  }

  async function submitAuth(event) {
    event.preventDefault();
    if (busy) return;
    const username = $("typist-username-input").value.trim();
    const shopName = $("typist-shop-input").value.trim();
    const password = $("typist-password-input").value;

    busy = true;
    errorCode = null;
    render();
    try {
      const endpoint = mode === "register" ? "/api/typists/register" : "/api/typists/login";
      const payload = mode === "register"
        ? { username, shop_name: shopName, password }
        : { username, password };
      const res = await fetch(endpoint, {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(payload),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        errorCode = typeof body.error === "string" ? body.error : "bad_credentials";
      } else {
        typist = body.typist ?? null;
        myTemplates = Array.isArray(body.templates) ? body.templates : [];
        $("typist-password-input").value = "";
        document.dispatchEvent(new Event("language-changed"));
        document.dispatchEvent(new Event("typist-changed"));
      }
    } catch (err) {
      console.error(err);
      errorCode = "network";
    } finally {
      busy = false;
      render();
    }
  }

  async function logout() {
    busy = true;
    render();
    try {
      await fetch("/api/typists/logout", { method: "POST", headers: authHeaders() });
      typist = null;
      myTemplates = [];
      close();
      document.dispatchEvent(new Event("language-changed"));
      document.dispatchEvent(new Event("typist-changed"));
    } catch (err) {
      console.error(err);
    } finally {
      busy = false;
      render();
    }
  }

  async function saveToDb(template, visibility = "private") {
    const res = await fetch("/api/custom-templates", {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ template, visibility }),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      const code = typeof body.error === "string" ? body.error : "invalid_template";
      throw Object.assign(new Error(code), { code });
    }
    await refresh();
    document.dispatchEvent(new Event("language-changed"));
    return body;
  }

  async function setVisibility(id, visibility) {
    busy = true;
    errorCode = null;
    render();
    try {
      const res = await fetch(`/api/custom-templates/${encodeURIComponent(id)}`, {
        method: "PATCH",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ visibility }),
      });
      if (res.ok) {
        await refresh();
        document.dispatchEvent(new Event("language-changed"));
      }
    } catch (err) {
      console.error(err);
    } finally {
      busy = false;
      render();
    }
  }

  async function deleteFromDb(id) {
    busy = true;
    errorCode = null;
    render();
    try {
      const res = await fetch(`/api/custom-templates/${encodeURIComponent(id)}`, {
        method: "DELETE",
        headers: authHeaders(),
      });
      if (res.ok) {
        await refresh();
        document.dispatchEvent(new Event("language-changed"));
        return true;
      }
    } catch (err) {
      console.error(err);
    } finally {
      busy = false;
      render();
    }
    return false;
  }

  function open() {
    modalOpen = true;
    errorCode = null;
    render();
  }

  function close() {
    modalOpen = false;
    errorCode = null;
    render();
  }

  function init() {
    $("typist-auth-button")?.addEventListener("click", () => (modalOpen ? close() : open()));
    $("typist-modal-close")?.addEventListener("click", close);
    $("typist-tab-login")?.addEventListener("click", () => { mode = "login"; errorCode = null; render(); });
    $("typist-tab-register")?.addEventListener("click", () => { mode = "register"; errorCode = null; render(); });
    $("typist-auth-form")?.addEventListener("submit", submitAuth);
    $("typist-logout-btn")?.addEventListener("click", logout);
    $("typist-new-template-btn")?.addEventListener("click", () => {
      close();
      if (typeof Templates !== "undefined") Templates.show();
    });
    document.addEventListener("language-changed", updateButton);
    render();
  }

  const current = () => typist;

  return { init, refresh, current, open, close, saveToDb, setVisibility, deleteFromDb };
})();
