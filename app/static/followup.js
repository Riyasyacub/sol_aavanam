"use strict";

// Follow-up questions after initial extraction: asks one question at a time,
// lets the user speak, type or skip, and shows what was understood.
const FollowUp = (() => {
  const $ = (id) => document.getElementById(id);

  function questionKey(question) {
    if (!question) return null;
    if (question.fields?.length === 1) return `ask_${question.fields[0]}`;
    return `ask_${question.id}`;
  }

  function understoodItems(question, prevValues, nextValues) {
    if (!question) return [];
    const items = [];
    for (const key of question.fields ?? []) {
      const value = String(nextValues?.[key] ?? "").trim();
      if (value) items.push({ key, value, computed: false });
    }
    if (!question.fields?.includes("end_date") && !prevValues?.end_date && nextValues?.end_date) {
      items.push({ key: "end_date", value: nextValues.end_date, computed: true });
    }
    return items;
  }

  function mergeValues(baseValues, baseCheck, nextValues, nextCheck) {
    const check = [...(baseCheck ?? [])];
    for (const key of nextCheck ?? []) {
      if (!check.includes(key)) check.push(key);
    }
    return {
      values: { ...(baseValues ?? {}), ...(nextValues ?? {}) },
      check,
    };
  }

  function matchesDraft(session, choice, draft) {
    return Boolean(
      session &&
      draft?.confirmed &&
      session.type === choice &&
      session.language === draft.language &&
      session.sourceText === draft.text,
    );
  }

  function requiredProgress(fields, values) {
    const required = (fields ?? []).filter((f) => f.required);
    const filled = required.filter(
      (f) => String(values?.[f.key] ?? "").trim() !== "",
    ).length;
    return {
      filled,
      total: required.length,
      missing: required.length - filled,
    };
  }

  function missingAskableFields(fields, values) {
    return (fields ?? [])
      .filter((f) => !f.computed && String(values?.[f.key] ?? "").trim() === "")
      .map((f) => f.key);
  }

  function calculateEndDate(startDate, termMonths) {
    const match = String(startDate ?? "").trim().match(/^(\d{2})-(\d{2})-(\d{4})$/);
    const monthsText = String(termMonths ?? "").trim();
    if (!match || !/^\d+$/.test(monthsText)) return null;
    const months = Number(monthsText);
    if (months < 1 || months > 1200) return null;
    const day = Number(match[1]);
    const month = Number(match[2]);
    const year = Number(match[3]);
    const check = new Date(Date.UTC(year, month - 1, day));
    if (
      check.getUTCFullYear() !== year ||
      check.getUTCMonth() !== month - 1 ||
      check.getUTCDate() !== day
    ) {
      return null;
    }

    const totalMonths = month - 1 + months;
    const endYear = year + Math.floor(totalMonths / 12);
    const endMonth = (totalMonths % 12) + 1;
    const daysInMonth = new Date(Date.UTC(endYear, endMonth, 0)).getUTCDate();
    const targetDay = Math.min(day, daysInMonth);
    const end = new Date(Date.UTC(endYear, endMonth - 1, targetDay - 1));
    const dd = String(end.getUTCDate()).padStart(2, "0");
    const mm = String(end.getUTCMonth() + 1).padStart(2, "0");
    return `${dd}-${mm}-${end.getUTCFullYear()}`;
  }

  function applyTurnExtraction(template, currentValues, currentCheck, extractedValues, extractedCheck) {
    const prev = currentValues ?? {};
    const merged = mergeValues(prev, currentCheck, extractedValues, extractedCheck);
    const values = { ...merged.values };
    const check = [...merged.check];

    let calculatedEndDate = false;
    if (template?.id === "rental" && !String(values.end_date ?? "").trim()) {
      const end = calculateEndDate(values.start_date, values.term_months);
      if (end) {
        values.end_date = end;
        if (!check.includes("end_date")) check.push("end_date");
        calculatedEndDate = true;
      }
    }

    const added = [];
    for (const field of template?.fields ?? []) {
      const key = field.key;
      const before = String(prev[key] ?? "").trim();
      const after = String(values[key] ?? "").trim();
      if (!before && after) {
        added.push({
          key,
          value: after,
          computed: key === "end_date" && calculatedEndDate,
        });
      }
    }
    return { values, check, added };
  }

  function chatPhase({ choice, confirmed, reviewing, starting, session, errorCode }) {
    if (!choice) return "choose_template";
    if (reviewing) return "review";
    if (!confirmed) return "speak";
    if (starting) return "extracting";
    if (session?.question) return "followup";
    if (session?.awaitingContinue) return "done";
    if (errorCode) return "error";
    return "document";
  }

  let fieldLabels = {};
  let templateFields = [];

  function element(tag, properties = {}, ...children) {
    const node = Object.assign(document.createElement(tag), properties);
    node.append(...children);
    return node;
  }

  function labelFor(key) {
    return fieldLabels[key] ?? key;
  }

  function botSender() {
    return element("span", { className: "chat-sender" },
      element("span", { className: "avatar-mini", "aria-hidden": "true" }, "S"),
      document.createTextNode(` ${I18n.plain("appName")}`));
  }

  function renderTurn(turn, values) {
    const userNode = element("div", { className: "chat-row user" },
      element("span", { className: "chat-sender" }, I18n.plain("chatYou")),
      element("div", { className: "chat-msg user" },
        element("p", { className: "chat-bubble-text" }, turn.text)));

    let replyBubble;
    if (turn.added.length > 0) {
      const list = element("ul", { className: "followup-understood" });
      for (const item of turn.added) {
        const suffix = item.computed ? ` (${I18n.plain("followupCalculated")})` : "";
        list.append(element("li", {},
          element("strong", {}, `${labelFor(item.key)}: `),
          document.createTextNode(`${item.value}${suffix}`)));
      }
      replyBubble = element("div", { className: "chat-msg bot is-understood" }, list);
    } else {
      replyBubble = element("div", { className: "chat-msg bot" },
        element("p", { className: "hint" }, I18n.plain("chatNoNewFields")));
    }

    const { filled, total, missing } = requiredProgress(templateFields, values);
    const statusText = missing === 0
      ? I18n.plain("followupAllFilled")
      : I18n.plain("chatTurnProgress")
        .replace("{filled}", filled)
        .replace("{total}", total);

    const botNode = element("div", { className: "chat-row bot" },
      botSender(),
      replyBubble,
      element("p", { className: "chat-turn-hint" }, statusText));

    return element("div", { className: "followup-turn" }, userNode, botNode);
  }

  function scrollChatToBottom() {
    const thread = $("chat-messages");
    if (thread) thread.scrollTop = thread.scrollHeight;
  }

  function renderChat({ chat, busy, errorCode, labels, fields }) {
    if (labels) fieldLabels = labels;
    if (fields) templateFields = fields;

    const history = $("followup-history");
    const card = $("followup-card");
    const loading = $("followup-loading");
    const errBox = $("followup-start-error");
    if (!card || !history) return;

    const turns = chat?.turns ?? [];
    card.hidden = turns.length === 0 && !busy && !errorCode;
    if (loading) loading.hidden = !busy;
    if (errBox) {
      errBox.hidden = !errorCode;
      if (errorCode) I18n.setText($("followup-start-error-text"), `err_${errorCode}`);
    }
    const chatWrap = $("followup-chat");
    if (chatWrap) chatWrap.hidden = turns.length === 0;
    history.replaceChildren(...turns.map((turn) => renderTurn(turn, chat.values)));
    scrollChatToBottom();
  }

  return {
    questionKey,
    understoodItems,
    mergeValues,
    matchesDraft,
    requiredProgress,
    chatPhase,
    missingAskableFields,
    calculateEndDate,
    applyTurnExtraction,
    renderChat,
  };
})();

if (typeof module !== "undefined") module.exports = FollowUp;
