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
  let typingOpen = false;
  let longTimer = null;
  let transcribingLong = false;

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
    const headers = typeof AppApi !== "undefined" ? AppApi.headers() : {};
    const response = await fetch("/api/transcribe", { method: "POST", body: form, headers });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const code = typeof body.error === "string" ? body.error : "service_unavailable";
      if (typeof AppApi !== "undefined") AppApi.handleErrorCode(code);
      throw Object.assign(new Error(code), { code });
    }
    return body.text;
  }

  function submitDraft() {
    if (!draft.text.trim() || !Documents.chosen()) return;
    if (Settings.grammarCorrection()) {
      Review.start(draft.text, draft.language || I18n.current()?.code);
    } else {
      confirmText(draft.text);
    }
  }

  function appendText(text) {
    if (!text) return;
    heardText = true;
    delete draft.beforeCorrection;
    draft.text = draft.text.trim() ? `${draft.text.trimEnd()} ${text}` : text;
    saveDraft();
    $("transcript").value = draft.text;
    $("transcript").scrollTop = $("transcript").scrollHeight;
    if (!typingOpen && phase === "idle" && queue.size === 0) {
      setTimeout(submitDraft, 0);
    }
  }

  function syncTranscriptionProgress() {
    const waiting = phase === "stopping" || (queue.size > 0 && !queue.error);
    if (waiting && !longTimer) {
      longTimer = setTimeout(() => {
        transcribingLong = true;
        render();
      }, 8000);
    } else if (!waiting) {
      clearTimeout(longTimer);
      longTimer = null;
      transcribingLong = false;
    }
  }

  const queue = new TranscriptionQueue({
    send: sendRecording,
    onText: appendText,
    onChange: () => {
      syncTranscriptionProgress();
      render();
    },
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
    syncTranscriptionProgress();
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
    syncTranscriptionProgress();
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
    if (phase === "stopping" || (queue.size && !queue.error)) {
      return transcribingLong ? "transcribingLong" : "transcribing";
    }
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
    Documents.backToChat();
    notice = null;
    checkForSilence = false;
    render();
  }

  function syncDocumentControls() {
    const selected = I18n.current();
    const idle = phase === "idle";
    const fieldBusy = FieldDictation.isBusy(); // a text box has the microphone
    const reviewing = Review.isOpen(); // checking a grammar correction
    const extracting = Documents.isExtracting();
    const working = !idle || queue.size > 0 || extracting;
    const hasText = draft.text.trim() !== "";
    const hasTurns = Documents.hasChatTurns();
    const mismatch = Boolean(hasText && selected && draft.language !== selected.code);
    const noType = !Documents.chosen();
    const step = Documents.isStep2Ready() ? 2 : 1; // 1 chat, 2 document
    showStep(step);
    $("dictation-card").hidden = step === 2;
    const workspace = $("chat-workspace");
    if (workspace) workspace.hidden = step === 2;

    const record = $("record-button");
    const recording = phase === "recording";
    record.classList.toggle("has-words", hasTurns);
    record.disabled = !recording && !(idle && selected && keyAvailable && !noType &&
      !extracting && !mismatch && !queue.error && !fieldBusy && !reviewing && !typingOpen);

    $("chat-speak-msg").hidden = noType && !hasTurns;
    $("initial-composer").hidden = reviewing || noType;
    $("type-instead-button").hidden = recording || working || reviewing || typingOpen;
    $("open-doc-button").hidden = recording || working || reviewing || typingOpen || !hasTurns;
    $("open-doc-button").disabled = extracting || fieldBusy;
    $("grammar-option").hidden = reviewing || hasTurns;
    $("confirm-button").disabled = working || fieldBusy || !hasText || noType;
    $("reset-button").hidden = reviewing || (!hasText && !hasTurns && !queue.size && noType);
    $("reset-button").disabled = !idle || fieldBusy || extracting;
    if (selected) $("language-select").disabled = working || fieldBusy || reviewing || hasTurns;
  }

  function render() {
    const selected = I18n.current();
    const idle = phase === "idle";
    const fieldBusy = FieldDictation.isBusy(); // a text box has the microphone
    const reviewing = Review.isOpen(); // checking a grammar correction
    const extracting = Documents.isExtracting();
    const working = !idle || queue.size > 0 || extracting;
    const hasText = draft.text.trim() !== "";
    const mismatch = Boolean(hasText && selected && draft.language !== selected.code);
    const spoken = I18n.language(hasText ? draft.language : selected?.code);
    const noType = !Documents.chosen();

    $("speaking-language").textContent = spoken ? I18n.nameOf(spoken) : "—";

    const record = $("record-button");
    const recording = phase === "recording";
    const label = recording ? "stop" : "record";
    if (record.dataset.key !== label) I18n.setText(record, label);
    record.dataset.key = label;
    record.classList.toggle("recording", recording);

    const composer = $("chat-composer");
    if (composer) {
      composer.hidden = reviewing || noType;
      composer.classList.toggle("is-recording", recording);
    }

    $("meter-row").hidden = !recording;
    if (recording) renderTimer();
    message($("dictation-status"), currentNotice(mismatch));

    $("queue-error").hidden = !queue.error;
    message($("queue-error-text"), queue.error && `err_${queue.error}`);

    const transcript = $("transcript");
    if (transcript.value !== draft.text) transcript.value = draft.text;
    // Typing waits while words are still on their way.
    transcript.readOnly = working || fieldBusy || reviewing;
    transcript.placeholder = selected ? I18n.plain("transcriptPlaceholder") : "";
    transcript.lang = spoken?.code ?? "";

    $("transcript-block").hidden = reviewing || !typingOpen;
    $("step-actions").hidden = reviewing;

    // The document type is needed before confirming, because confirming creates it.
    $("choose-type-note").hidden = !noType || !hasText || reviewing;
    // The label says what pressing the button will do.
    message($("confirm-button"),
      Settings.grammarCorrection() ? "confirmGrammar" : "followupSend");
    $("edit-button").disabled = fieldBusy;
    // Offered after a correction was accepted, until the text is edited again.
    const canRestore = Boolean(draft.beforeCorrection);
    $("restore-button").hidden = !canRestore;
    $("restore-button").disabled = working || fieldBusy || reviewing;
    syncDocumentControls();
    document.dispatchEvent(new Event("draft-changed"));
  }

  // Sends the spoken or typed turn to extraction and clears the composer buffer.
  function confirmText(text = draft.text) {
    const lang = draft.language || I18n.current()?.code;
    draft.text = "";
    delete draft.beforeCorrection;
    typingOpen = false;
    saveDraft();
    render();
    Documents.submitChatTurn(text, lang);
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
    $("confirm-button").addEventListener("click", submitDraft);
    $("type-instead-button").addEventListener("click", () => {
      typingOpen = true;
      render();
      $("transcript").focus();
    });
    $("cancel-type-button").addEventListener("click", () => {
      typingOpen = false;
      render();
    });
    $("open-doc-button").addEventListener("click", () => Documents.openDocument());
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
      typingOpen = false;
      notice = null;
      checkForSilence = false;
      saveDraft();
      Documents.resetChat();
      render();
    });
    $("retry-button").addEventListener("click", () => queue.retry());
    $("discard-button").addEventListener("click", () => queue.discard());
    document.addEventListener("language-changed", render);
    document.addEventListener("voice-changed", render);
    document.addEventListener("choice-changed", render);
    document.addEventListener("document-step-changed", syncDocumentControls);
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

  return { init, setKeyAvailable, getDraft, isBusy, backToText, transcribe: sendRecording };
})();
