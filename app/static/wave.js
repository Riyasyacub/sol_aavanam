"use strict";

// A live sound wave, so the speaker can see that the microphone hears them.
const Wave = (() => {
  const BARS = 36;
  let bars = [];
  let levels = [];

  function draw() {
    bars.forEach((bar, i) => {
      bar.style.transform = `scaleY(${Math.max(0.08, levels[i])})`;
    });
  }

  function reset() {
    levels = new Array(BARS).fill(0);
    draw();
  }

  // `level` is the loudness of the latest slice of audio, from 0 to about 1.
  function push(level) {
    levels.push(Math.min(1, Math.sqrt(Math.max(0, level)) * 2.4));
    levels.shift();
    draw();
  }

  function init(container) {
    bars = Array.from({ length: BARS }, () => document.createElement("i"));
    container.replaceChildren(...bars);
    reset();
  }

  return { init, push, reset };
})();
