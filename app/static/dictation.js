"use strict";

// Step 1: speak, correct the words and confirm. Confirming leads to the document.
const Dictation = (() => {
  const DRAFT_KEY = "dictationDraft";
  const MAX_RECORDING_SECONDS = 10 * 60; // protects API credits
  const $ = (id) => document.getElementById(id);

  let draft = loadDraft();
  let keyAvailable = false;
  let phase = "idle"; // idle | starting | recording | stopping
  let recorder = null;
  let timer = null;
  let seconds = 0;
  let notice = null; // message key shown under the record button
  let heardText = false;
  let checkForSilence = false;
  let shownStep = null;

  function emptyDraft() {
    return { language: null, text: "", confirmed: false };
  }
  function loadDraft() {
    try {
      const saved = JSON.parse(localStorage.getItem(DRAFT_KEY));
      if (typeof saved?.text === "string") return saved;
    } catch { /* no saved draft */ }
    return emptyDraft();
  }
  function saveDraft() {
    try { localStorage.setItem(DRAFT_KEY, JSON.stringify(draft)); } catch { /* blocked */ }
  }

  async function sendRecording({ blob, language }) {
    const form = new FormData();
    form.append("file", blob, "speech.wav");
    form.append("language", language);
    const response = await fetch("/api/transcribe", { method: "POST", body: form });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const code = typeof body.error === "string" ? body.error : "service_unavailable";
      throw Object.assign(new Error(code), { code });
    }
    return body.text;
  }

  function appendText(text) {
    if (!text) return;
    heardText = true;
    delete draft.beforeCorrection;
    draft.text = draft.text.trim() ? `${draft.text.trimEnd()} ${text}` : text;
    saveDraft();
    $("transcript").value = draft.text;
    $("transcript").scrollTop = $("transcript").scrollHeight;
  }

  const queue = new TranscriptionQueue({
    send: sendRecording,
    onText: appendText,
    onChange: () => render(),
  });

  async function startRecording() {
    phase = "starting";
    notice = null;
    heardText = false;
    checkForSilence = false;
    if (!draft.text.trim()) draft.language = I18n.current().code;
    const language = draft.language;
    render();
    try {
      recorder = await Recorder.start({
        onRecording: (blob) => queue.add({ blob, language }),
        onLevel: (level) => Wave.push(level),
        onEnded: () => stopRecording(),
      });
    } catch (error) {
      console.error(error.cause ?? error);
      phase = "idle";
      notice = `err_${error.code || "mic_failed"}`;
      render();
      return;
    }
    phase = "recording";
    seconds = 0;
    timer = setInterval(() => {
      seconds++;
      renderTimer();
      if (seconds >= MAX_RECORDING_SECONDS) stopRecording("maxReached");
    }, 1000);
    render();
  }

  async function stopRecording(reason = null) {
    if (phase !== "recording") return;
    phase = "stopping";
    clearInterval(timer);
    render();
    try {
      await recorder.stop();
    } catch (error) {
      console.error(error);
    }
    recorder = null;
    phase = "idle";
    Wave.reset();
    notice = reason;
    checkForSilence = !reason;
    render();
  }

  // Updates a message only when it changes, so screen readers are not repeated.
  function message(element, key) {
    element.hidden = !key;
    if (key && element.dataset.key !== key) I18n.setText(element, key);
    element.dataset.key = key ?? "";
  }

  function renderTimer() {
    const minutes = Math.floor(seconds / 60);
    $("timer").textContent = `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
  }

  function currentNotice(mismatch) {
    if (phase === "starting") return "micStarting";
    if (phase === "recording") return "recording";
    if (phase === "stopping" || (queue.size && !queue.error)) return "transcribing";
    if (mismatch) return "languageMismatch";
    if (!keyAvailable) return "keyNeeded";
    if (checkForSilence && !heardText && !queue.size) return "noSpeech";
    return notice;
  }

  function showStep(step) {
    document.querySelector("main").dataset.step = step;
    for (const item of $("stepper").children) {
      const number = Number(item.dataset.for);
      item.classList.toggle("done", number < step);
      if (number === step) item.setAttribute("aria-current", "step");
      else item.removeAttribute("aria-current");
    }
    // A new step starts at the top of the page.
    if (shownStep !== null && shownStep !== step) window.scrollTo?.(0, 0);
    shownStep = step;
  }

  function backToText() {
    draft.confirmed = false;
    notice = null;
    checkForSilence = false;
    saveDraft();
    render();
  }

  function render() {
    const selected = I18n.current();
    const idle = phase === "idle";
    const fieldBusy = FieldDictation.isBusy(); // a text box has the microphone
    const reviewing = Review.isOpen(); // checking a grammar correction
    const working = !idle || queue.size > 0;
    const hasText = draft.text.trim() !== "";
    const mismatch = Boolean(hasText && selected && draft.language !== selected.code);
    const spoken = I18n.language(hasText ? draft.language : selected?.code);
    const step = draft.confirmed ? 2 : 1; // 1 speak and check, 2 document
    showStep(step);
    $("dictation-card").hidden = draft.confirmed;

    $("speaking-language").textContent = spoken ? I18n.nameOf(spoken) : "—";

    const record = $("record-button");
    const recording = phase === "recording";
    const label = recording ? "stop" : "record";
    if (record.dataset.key !== label) I18n.setText(record, label);
    record.dataset.key = label;
    record.classList.toggle("recording", recording);
    record.classList.toggle("has-words", hasText);
    record.disabled = !recording && !(idle && selected && keyAvailable &&
      !draft.confirmed && !mismatch && !queue.error && !fieldBusy && !reviewing);

    $("meter-row").hidden = !recording;
    if (recording) renderTimer();
    message($("dictation-status"), currentNotice(mismatch));

    $("queue-error").hidden = !queue.error;
    message($("queue-error-text"), queue.error && `err_${queue.error}`);

    const transcript = $("transcript");
    if (transcript.value !== draft.text) transcript.value = draft.text;
    // Typing waits while words are still on their way.
    transcript.readOnly = draft.confirmed || working || fieldBusy || reviewing;
    transcript.placeholder = selected ? I18n.plain("transcriptPlaceholder") : "";
    transcript.lang = spoken?.code ?? "";
    // While corrections are reviewed, they replace the text and its buttons.
    $("transcript-block").hidden = reviewing;
    $("grammar-option").hidden = reviewing;
    $("step-actions").hidden = reviewing;

    // The document type is needed before confirming, because confirming creates it.
    const noType = !Documents.chosen();
    $("confirm-button").disabled = working || fieldBusy || !hasText || noType;
    $("choose-type-note").hidden = !noType || !hasText || reviewing;
    $("type-picker").hidden = reviewing;
    // The label says what pressing the button will do.
    message($("confirm-button"),
      Settings.grammarCorrection() ? "confirmGrammar" : "confirm");
    $("edit-button").disabled = fieldBusy;
    // Offered after a correction was accepted, until the text is edited again.
    const canRestore = Boolean(draft.beforeCorrection) && !draft.confirmed;
    $("restore-button").hidden = !canRestore;
    $("restore-button").disabled = working || fieldBusy || reviewing;
    $("reset-button").hidden = reviewing || (!hasText && !queue.size);
    $("reset-button").disabled = !idle || fieldBusy;
    // Changing language mid-dictation would mix two languages.
    if (selected) $("language-select").disabled = working || fieldBusy || reviewing;
    document.dispatchEvent(new Event("draft-changed"));
  }

  // Locks the text, using the corrected version if the user chose it.
  function confirmText(text = draft.text, original = draft.text) {
    if (text !== original) draft.beforeCorrection = original;
    draft.text = text;
    draft.confirmed = true;
    saveDraft();
    render();
  }

  function init() {
    Wave.init($("wave"));
    $("record-button").addEventListener("click", () => {
      if (phase === "recording") stopRecording();
      else if (phase === "idle") startRecording();
    });
    $("transcript").addEventListener("input", (event) => {
      // Text typed into an empty box belongs to the language selected now.
      if (!draft.text.trim()) draft.language = I18n.current()?.code ?? null;
      draft.text = event.target.value;
      delete draft.beforeCorrection; // restoring would now lose this edit
      saveDraft();
      render();
    });
    $("confirm-button").addEventListener("click", () => {
      // Never skip silently: without a key the review says so and offers
      // to confirm the user's own text.
      if (Settings.grammarCorrection()) {
        Review.start(draft.text, draft.language);
      } else {
        confirmText();
      }
    });
    $("restore-button").addEventListener("click", () => {
      draft.text = draft.beforeCorrection;
      delete draft.beforeCorrection;
      saveDraft();
      render();
    });
    Review.init(confirmText);
    document.addEventListener("settings-changed", () => {
      if (!Settings.grammarCorrection()) Review.close();
      render();
    });
    $("edit-button").addEventListener("click", backToText);
    $("reset-button").addEventListener("click", () => {
      if (!window.confirm(I18n.plain("startOverQuestion"))) return;
      queue.clear();
      Review.close();
      draft = emptyDraft();
      notice = null;
      checkForSilence = false;
      saveDraft();
      render();
    });
    $("retry-button").addEventListener("click", () => queue.retry());
    $("discard-button").addEventListener("click", () => queue.discard());
    document.addEventListener("language-changed", render);
    document.addEventListener("voice-changed", render);
    document.addEventListener("choice-changed", render);
    FieldDictation.attach($("transcript"), {
      language: () => (draft.text.trim() ? draft.language : I18n.current()?.code),
      label: "transcript",
    });
    // Audio that is not transcribed yet is lost if the page closes.
    window.addEventListener("beforeunload", (event) => {
      if (phase !== "idle" || queue.size) event.preventDefault();
    });
    render();
  }

  function setKeyAvailable(available) {
    keyAvailable = available;
    render();
  }

  const getDraft = () => ({ ...draft });
  const isBusy = () => phase !== "idle" || queue.size > 0;

  return { init, setKeyAvailable, getDraft, isBusy, transcribe: sendRecording };
})();
