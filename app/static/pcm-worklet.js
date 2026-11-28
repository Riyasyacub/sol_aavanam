"use strict";

// Runs on the audio thread: hands raw microphone samples to the page.
class PcmCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.buffer = new Float32Array(2048);
    this.filled = 0;
    this.port.onmessage = () => {
      this.send();
      this.port.postMessage("flushed");
    };
  }

  send() {
    if (this.filled > 0) {
      this.port.postMessage(this.buffer.slice(0, this.filled));
      this.filled = 0;
    }
  }

  process(inputs) {
    for (const sample of inputs[0]?.[0] ?? []) {
      this.buffer[this.filled++] = sample;
      if (this.filled === this.buffer.length) this.send();
    }
    return true;
  }
}

registerProcessor("pcm-capture", PcmCapture);
