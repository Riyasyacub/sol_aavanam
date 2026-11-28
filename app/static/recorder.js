"use strict";

// Microphone capture. On stop, hands the whole recording to onRecording.
const Recorder = (() => {
  function failure(code, cause) {
    return Object.assign(new Error(code), { code, cause });
  }

  async function openMicrophone() {
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode) {
      throw failure("mic_unsupported");
    }
    try {
      return await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
    } catch (error) {
      if (error.name === "NotAllowedError") throw failure("mic_denied", error);
      if (error.name === "NotFoundError") throw failure("mic_missing", error);
      throw failure("mic_failed", error);
    }
  }

  async function start({ onRecording, onLevel, onEnded }) {
    const stream = await openMicrophone();
    const release = () => stream.getTracks().forEach((track) => track.stop());
    let context;
    try {
      context = new AudioContext();
      await context.audioWorklet.addModule("/static/pcm-worklet.js");
      const source = context.createMediaStreamSource(stream);
      const capture = new AudioWorkletNode(context, "pcm-capture");
      const mute = context.createGain();
      mute.gain.value = 0; // keeps the graph running without playback
      source.connect(capture).connect(mute).connect(context.destination);

      const recording = new Recording(context.sampleRate);
      let flushed = () => {};
      capture.port.onmessage = ({ data }) => {
        if (data === "flushed") flushed();
        else onLevel(recording.push(data));
      };
      stream.getAudioTracks()[0].addEventListener("ended", onEnded);
      await context.resume();

      return {
        async stop() {
          // Collect the last few samples still on the audio thread.
          await new Promise((resolve) => {
            flushed = resolve;
            capture.port.postMessage("flush");
            setTimeout(resolve, 500);
          });
          capture.port.onmessage = null;
          release();
          await context.close();
          const wav = recording.toWav();
          if (wav) onRecording(new Blob([wav], { type: "audio/wav" }));
        },
      };
    } catch (error) {
      release();
      await context?.close();
      throw failure("mic_failed", error);
    }
  }

  return { start };
})();
