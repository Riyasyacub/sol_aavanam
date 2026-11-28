"use strict";

// Sends recordings one at a time so the text stays in spoken order.
// A failed recording stays at the front until the user retries or discards it.
class TranscriptionQueue {
  constructor({ send, onText, onChange }) {
    Object.assign(this, { send, onText, onChange });
    this.items = [];
    this.error = null;
    this.busy = false;
    this.generation = 0;
  }

  get size() { return this.items.length; }

  add(item) {
    this.items.push(item);
    this.onChange();
    this.run();
  }

  async run() {
    if (this.busy || this.error || !this.items.length) return;
    this.busy = true;
    const generation = this.generation;
    try {
      const text = await this.send(this.items[0]);
      if (generation !== this.generation) return; // cleared while waiting
      this.items.shift();
      this.onText(text);
    } catch (error) {
      if (generation !== this.generation) return;
      this.error = error.code || "network";
    } finally {
      if (generation === this.generation) {
        this.busy = false;
        this.onChange();
        this.run();
      }
    }
  }

  retry() {
    this.error = null;
    this.onChange();
    this.run();
  }

  discard() {
    this.items.shift();
    this.retry();
  }

  clear() {
    this.generation++;
    this.items = [];
    this.error = null;
    this.busy = false;
    this.onChange();
  }
}

if (typeof module !== "undefined") module.exports = { TranscriptionQueue };
