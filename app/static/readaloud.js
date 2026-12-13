"use strict";

// Plays the filled document aloud using /api/speech/tts (Sarvam Bulbul).
const ReadAloud = (() => {
  const $ = (id) => document.getElementById(id);

  let state = "idle"; // idle | loading | playing
  let errorCode = null;
  let audio = null;
  let audioUrl = null;
  let stopRequested = false;
  let cached = null; // { key, blobs }

  function updateUi() {
    const btn = $("read-aloud-button");
    const status = $("read-aloud-status");
    if (!btn) return;
    const label = btn.querySelector("[data-i18n]");
    const key = state === "loading"
      ? "readAloudPreparing"
      : state === "playing"
        ? "readAloudStop"
        : "readAloud";
    if (label && typeof I18n !== "undefined") I18n.setText(label, key);
    btn.classList.toggle("is-playing", state === "playing");
    btn.setAttribute("aria-pressed", state === "playing" ? "true" : "false");

    if (status) {
      status.hidden = !errorCode;
      if (errorCode && typeof I18n !== "undefined") {
        I18n.setText(status, `err_${errorCode}`);
      }
    }
  }

  function releaseAudio() {
    if (audio) {
      audio.pause();
      audio.src = "";
      audio = null;
    }
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
      audioUrl = null;
    }
  }

  function stop() {
    stopRequested = true;
    releaseAudio();
    state = "idle";
    updateUi();
  }

  function base64ToWavBlob(encoded) {
    const raw = atob(encoded);
    const bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    return new Blob([bytes], { type: "audio/wav" });
  }

  function playOne(blob) {
    return new Promise((resolve, reject) => {
      releaseAudio();
      audioUrl = URL.createObjectURL(blob);
      audio = new Audio(audioUrl);
      audio.onended = () => {
        releaseAudio();
        resolve();
      };
      audio.onerror = () => {
        releaseAudio();
        reject(new Error("audio_playback_failed"));
      };
      const p = audio.play();
      if (p && typeof p.catch === "function") {
        p.catch((err) => {
          releaseAudio();
          reject(err);
        });
      }
    });
  }

  async function toggle(language, text) {
    if (state === "playing" || state === "loading") {
      stop();
      return;
    }
    const clean = String(text ?? "").trim();
    if (!clean) return;

    errorCode = null;
    stopRequested = false;
    state = "loading";
    updateUi();

    try {
      const cacheKey = `${language}:${clean}`;
      let blobs;
      if (cached && cached.key === cacheKey) {
        blobs = cached.blobs;
      } else {
        const headers = typeof AppApi !== "undefined"
          ? AppApi.headers({ "Content-Type": "application/json" })
          : { "Content-Type": "application/json" };
        const res = await fetch("/api/speech/tts", {
          method: "POST",
          headers,
          body: JSON.stringify({ language, text: clean }),
        });
        const body = await res.json().catch(() => ({}));
        if (!res.ok) {
          const code = typeof body.error === "string" ? body.error : "tts_failed";
          if (typeof AppApi !== "undefined") AppApi.handleErrorCode(code);
          throw Object.assign(new Error(code), { code });
        }
        blobs = (body.chunks || []).map(base64ToWavBlob);
        cached = { key: cacheKey, blobs };
      }

      if (stopRequested) return;
      state = "playing";
      updateUi();

      for (const blob of blobs) {
        if (stopRequested) break;
        await playOne(blob);
      }
    } catch (error) {
      if (!stopRequested) {
        console.error(error);
        errorCode = error.code || "tts_failed";
      }
    } finally {
      releaseAudio();
      state = "idle";
      updateUi();
    }
  }

  return { toggle, stop, updateUi };
})();
