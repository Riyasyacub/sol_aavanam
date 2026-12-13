"use strict";

// A microphone button on a text box, for people without a regional keyboard.
//
// Short boxes: speech replaces the text, or only the selected part.
// Large boxes: speech goes in at the cursor, or replaces the selected part.
const FieldDictation = (() => {
  const MAX_SECONDS = 2 * 60;
  // Drawn icons look the same on every computer, unlike emoji.
  const svg = (shapes) =>
    `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">${shapes}</svg>`;
  const MIC_ICON = svg(
    '<rect x="9" y="3" width="6" height="12" rx="3"/>' +
    '<path d="M5 11a7 7 0 0 0 14 0M12 18v3M8 21h8"/>');
  const STOP_ICON = svg('<rect class="solid" x="7" y="7" width="10" height="10" rx="1.5"/>');
  const controls = new Set();
  let active = null; // the one control that is using the microphone
  let keyAvailable = false;

  function needsModelFormat(fieldType, spoken) {
    const clean = String(spoken ?? "").trim();
    if (!clean) return false;
    if (fieldType === "date") return !/^\d{2}-\d{2}-\d{4}$/.test(clean);
    if (fieldType === "amount") return !/^\d+$/.test(clean);
    if (fieldType === "number") return !/^[0-9A-Za-z/-]+$/.test(clean);
    return false;
  }

  // Returns the new text and where the cursor should end up.
  function insertText(value, spoken, start, end, singleLine) {
    let words = spoken.trim();
    // A short box holds a name or a place, so drop the closing full stop.
    if (singleLine) words = words.replace(/[.।]+$/, "").trim();
    if (!words) return null;
    if (singleLine && start === end) return { value: words, cursor: words.length };
    const before = value.slice(0, start);
    const after = value.slice(end);
    const lead = before && !/\s$/.test(before) ? " " : "";
    const tail = after && !/^[\s.,;:!?।]/.test(after) ? " " : "";
    return {
      value: before + lead + words + tail + after,
      cursor: (before + lead + words).length,
    };
  }

  const isBusy = () => active !== null;
  const announce = () => document.dispatchEvent(new Event("voice-changed"));

  function showNote(control, key) {
    control.note.hidden = !key;
    if (key) I18n.setText(control.note, key);
  }

  function refresh() {
    for (const control of controls) {
      const { button, target } = control;
      // Forget boxes that were removed. New ones are not on the page yet.
      if (target.isConnected) control.shown = true;
      else if (control.shown && control !== active) {
        controls.delete(control);
        continue;
      }
      button.title = I18n.plain("dictateField");
      const mine = control === active;
      const listening = mine && control.phase === "recording";
      // A locked box (confirmed text) cannot be dictated into.
      const locked = !mine && target.readOnly;
      button.disabled = mine
        ? !listening
        : Boolean(active) || !keyAvailable || locked || Dictation.isBusy();
      const icon = listening ? "stop" : "mic";
      if (button.dataset.icon !== icon) {
        button.innerHTML = listening ? STOP_ICON : MIC_ICON; // fixed strings
        button.dataset.icon = icon;
      }
      button.classList.toggle("recording", listening);
      button.setAttribute("aria-pressed", String(listening));
    }
  }

  function finish(control, noteKey) {
    clearTimeout(control.timer);
    control.target.readOnly = false;
    control.recorder = null;
    control.phase = "idle";
    active = null;
    showNote(control, noteKey);
    announce();
    refresh();
  }

  async function start(control) {
    const { target } = control;
    active = control;
    control.phase = "starting";
    control.selection = [
      target.selectionStart ?? target.value.length,
      target.selectionEnd ?? target.value.length,
    ];
    control.recording = null;
    target.readOnly = true; // no typing while the words are on their way
    showNote(control, "micStarting");
    announce();
    refresh();
    try {
      control.recorder = await Recorder.start({
        onRecording: (blob) => { control.recording = blob; },
        onLevel: () => {},
        onEnded: () => stop(control),
      });
    } catch (error) {
      console.error(error.cause ?? error);
      finish(control, `err_${error.code || "mic_failed"}`);
      return;
    }
    control.phase = "recording";
    control.timer = setTimeout(() => stop(control), MAX_SECONDS * 1000);
    showNote(control, "fieldListening");
    refresh();
  }

  async function stop(control) {
    if (control !== active || control.phase !== "recording") return;
    control.phase = "transcribing";
    clearTimeout(control.timer);
    showNote(control, "transcribing");
    refresh();
    try {
      await control.recorder.stop();
      if (!control.recording) return finish(control, "noSpeech");
      const blob = control.recording;
      let spoken = await Dictation.transcribe({ blob, language: control.language() });
      if (spoken && control.normalize) {
        spoken = await control.normalize(spoken);
      }
      const { target } = control;
      const [from, to] = control.selection;
      const result = insertText(
        target.value, spoken, from, to, target.tagName === "INPUT");
      if (!result) return finish(control, "noSpeech");
      finish(control, null);
      target.value = result.value;
      target.focus();
      target.setSelectionRange(result.cursor, result.cursor);
      // Lets the screen save the change as if it had been typed.
      target.dispatchEvent(new Event("input", { bubbles: true }));
      control.onDictated?.(result.value);
    } catch (error) {
      console.error(error);
      finish(control, `err_${error.code || "network"}`);
    }
  }

  // Wraps a text box with its button. `language` says what will be spoken.
  function attach(target, { language, label, onDictated, normalize }) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "mic-button";
    button.setAttribute("aria-label", `Dictate: ${label}`);
    const note = document.createElement("p");
    note.className = "hint mic-note";
    note.setAttribute("role", "status");
    note.hidden = true;

    const row = document.createElement("div");
    row.className = "mic-row";
    target.replaceWith(row);
    row.append(target, button);
    row.after(note);

    const control = { target, button, note, language, onDictated, normalize, phase: "idle" };
    controls.add(control);
    button.addEventListener("click", () => {
      if (control === active) stop(control);
      else if (!active) start(control);
    });
    refresh();
  }

  function setKeyAvailable(available) {
    keyAvailable = available;
    refresh();
  }

  if (typeof document !== "undefined") {
    document.addEventListener("draft-changed", refresh);
    document.addEventListener("language-changed", refresh);
  }
  if (typeof window !== "undefined") {
    // Audio that is still being turned into text is lost if the page closes.
    window.addEventListener("beforeunload", (event) => {
      if (active) event.preventDefault();
    });
  }

  return { attach, refresh, isBusy, setKeyAvailable, insertText, needsModelFormat };
})();

if (typeof module !== "undefined") module.exports = FieldDictation;
