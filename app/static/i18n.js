"use strict";

// Screen text in one language at a time: English, or the chosen regional
// language. The regional choice also sets the language the user speaks, so
// switching the screen to English does not change dictation or documents.
// To add a language: create i18n/<code>.json and list it in i18n/languages.json.
const I18n = (() => {
  const LANGUAGE_KEY = "secondaryLanguage";
  const VIEW_KEY = "displayView"; // "en" or "regional"
  const dictionaries = {};
  let english = {};
  let regional = {};
  let regionalCode = "";
  let view = readSaved(VIEW_KEY) === "regional" ? "regional" : "en";
  let latestRequest = 0;
  let languages = [];
  let picker = null;

  async function loadJson(path) {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return response.json();
  }

  async function loadDictionary(code) {
    dictionaries[code] ??= await loadJson(`/static/i18n/${code}.json`);
    return dictionaries[code];
  }

  // The browser may block storage; the switches must still work without it.
  function readSaved(key) {
    try { return localStorage.getItem(key); } catch { return null; }
  }
  function save(key, value) {
    try { localStorage.setItem(key, value); } catch { /* not remembered */ }
  }

  const showingRegional = () => view === "regional" && regionalCode !== "";
  // The language of the words now on screen.
  const screenCode = () => (showingRegional() ? regionalCode : "en");

  function plain(key) {
    return (showingRegional() ? regional[key] : undefined) ?? english[key];
  }

  // A language's name, written the way the current screen language expects.
  const nameOf = (item) => (showingRegional() ? item.nativeName : item.name);

  function fill(element) {
    const text = plain(element.dataset.i18n);
    // Until the words load, the English written in the page stays.
    if (text !== undefined) element.textContent = text;
    element.lang = screenCode();
  }

  // For text that changes at runtime.
  function setText(element, key) {
    const span = document.createElement("span");
    span.dataset.i18n = key;
    fill(span);
    element.replaceChildren(span);
  }

  // Redraws every piece of text, then lets other screens catch up.
  function apply() {
    document.querySelectorAll("[data-i18n]").forEach(fill);
    document.documentElement.lang = screenCode();
    document.title = plain("appName") ?? "Sol Aavanam";
    for (const option of picker?.options ?? []) {
      option.textContent = nameOf(language(option.value));
    }
    const choices = { "view-en": "en", "view-regional": "regional" };
    for (const [id, value] of Object.entries(choices)) {
      document.getElementById(id)?.setAttribute("aria-pressed", String(view === value));
    }
    // This button names the regional language in its own script.
    const button = document.getElementById("view-regional");
    if (button) button.textContent = current()?.nativeName ?? "…";
    document.dispatchEvent(new Event("language-changed"));
  }

  function setView(next) {
    view = next;
    save(VIEW_KEY, next);
    apply();
  }

  async function select(code) {
    const request = ++latestRequest;
    const dictionary = await loadDictionary(code);
    if (request !== latestRequest) return false; // a newer choice won
    regional = dictionary;
    regionalCode = code;
    apply();
    return true;
  }

  async function init(select_) {
    picker = select_;
    document.getElementById("view-en").addEventListener("click", () => setView("en"));
    document.getElementById("view-regional")
      .addEventListener("click", () => setView("regional"));

    const [manifest, englishStrings] = await Promise.all([
      loadJson("/static/i18n/languages.json"),
      loadDictionary("en"),
    ]);
    english = englishStrings;

    languages = manifest.languages;
    for (const item of languages) picker.add(new Option(item.name, item.code));
    const codes = languages.map((item) => item.code);
    const saved = readSaved(LANGUAGE_KEY);
    const initial = codes.includes(saved) ? saved : manifest.default;

    picker.addEventListener("change", async () => {
      try {
        if (await select(picker.value)) save(LANGUAGE_KEY, picker.value);
      } catch (error) {
        console.error(error);
        picker.value = regionalCode; // keep showing the language that works
      }
    });

    picker.value = initial;
    picker.disabled = false;
    await select(initial);
  }

  const language = (code) => languages.find((item) => item.code === code);
  const current = () => language(regionalCode);

  return {
    init, setText, language, current, nameOf, screenCode, showingRegional,
    // For places that only take plain text, such as browser dialogs.
    plain: (key) => plain(key) ?? key,
  };
})();
