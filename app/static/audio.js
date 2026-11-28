"use strict";

// Collects a whole recording and prepares it as one WAV file.
//
// Pauses matter: Sarvam tends to end a sentence at a long silence, even in the
// middle of one. So the recording is never cut into pieces, and every silence
// is shortened before it is sent.
const AUDIO_RULES = {
  maxPauseSeconds: 0.3, // longer silences are shortened to this
  minSilenceLevel: 0.004,
  silenceRatio: 0.1, // silence is quieter than this share of normal speech
  speechLevel: 0.004, // a recording that never gets this loud is not sent
};

function loudness(samples) {
  let sum = 0;
  for (const sample of samples) sum += sample * sample;
  return Math.sqrt(sum / samples.length);
}

class Recording {
  constructor(sampleRate, rules = AUDIO_RULES) {
    this.sampleRate = sampleRate;
    this.rules = rules;
    this.frames = [];
  }

  push(samples) {
    const level = loudness(samples);
    this.frames.push({ samples, level });
    return level;
  }

  // Judged against this speaker's own volume, using the louder frames.
  silenceThreshold() {
    const levels = this.frames.map((f) => f.level).sort((a, b) => a - b);
    const speech = levels[Math.floor(levels.length * 0.95)] ?? 0;
    return Math.max(this.rules.minSilenceLevel, speech * this.rules.silenceRatio);
  }

  // Keeps the start and end of each long silence, so soft word edges survive.
  withShortPauses() {
    const threshold = this.silenceThreshold();
    const kept = [];
    let quiet = [];
    const closePause = () => {
      const allowed = this.rules.maxPauseSeconds * this.sampleRate;
      const total = quiet.reduce((sum, f) => sum + f.samples.length, 0);
      if (total <= allowed) {
        kept.push(...quiet);
      } else {
        const count = Math.max(2, Math.floor(allowed / quiet[0].samples.length));
        const head = Math.ceil(count / 2);
        kept.push(...quiet.slice(0, head), ...quiet.slice(-(count - head)));
      }
      quiet = [];
    };
    for (const frame of this.frames) {
      if (frame.level < threshold) {
        quiet.push(frame);
      } else {
        closePause();
        kept.push(frame);
      }
    }
    closePause();
    return kept;
  }

  // The finished WAV file, or null when nothing was loud enough to be speech.
  toWav() {
    if (!this.frames.some((f) => f.level >= this.rules.speechLevel)) return null;
    const frames = this.withShortPauses();
    const joined = new Float32Array(
      frames.reduce((sum, f) => sum + f.samples.length, 0));
    let offset = 0;
    for (const frame of frames) {
      joined.set(frame.samples, offset);
      offset += frame.samples.length;
    }
    return encodeWav(joined, this.sampleRate);
  }
}

// 16-bit mono WAV, downsampled to 16 kHz by averaging neighbouring samples.
function encodeWav(samples, inputRate, targetRate = 16000) {
  const rate = Math.min(inputRate, targetRate);
  const ratio = inputRate / rate;
  const count = Math.floor(samples.length / ratio);
  const view = new DataView(new ArrayBuffer(44 + count * 2));
  const writeText = (at, text) => {
    for (let i = 0; i < text.length; i++) view.setUint8(at + i, text.charCodeAt(i));
  };

  writeText(0, "RIFF");
  view.setUint32(4, 36 + count * 2, true);
  writeText(8, "WAVEfmt ");
  view.setUint32(16, 16, true); // format block size
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true); // bytes per second
  view.setUint16(32, 2, true); // bytes per sample
  view.setUint16(34, 16, true); // bits per sample
  writeText(36, "data");
  view.setUint32(40, count * 2, true);

  for (let i = 0; i < count; i++) {
    const from = Math.floor(i * ratio);
    const to = Math.max(from + 1, Math.floor((i + 1) * ratio));
    let sum = 0;
    for (let j = from; j < to; j++) sum += samples[j];
    const value = Math.max(-1, Math.min(1, sum / (to - from)));
    view.setInt16(44 + i * 2, value * 0x7fff, true);
  }
  return view.buffer;
}

if (typeof module !== "undefined") module.exports = { Recording, encodeWav };
