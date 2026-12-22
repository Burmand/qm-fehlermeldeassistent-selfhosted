// Record audio from the microphone with the MediaRecorder of the browser.
// Browsers only give access to the microphone on https or on localhost.

// The browser changes the sound for phone calls (echo, noise, volume). Whisper understands the
// original better: with these filters "Station 32" became "Station 2 und 30".
const MICROPHONE = { echoCancellation: false, noiseSuppression: false, autoGainControl: false };

export async function startRecording(): Promise<() => Promise<Blob>> {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw new Error("Spracheingabe geht nur über https oder auf localhost.");
  }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: MICROPHONE });
  const recorder = new MediaRecorder(stream);
  const chunks: Blob[] = [];
  recorder.addEventListener("dataavailable", (event) => chunks.push(event.data));
  recorder.start();

  // Calling the returned function stops the recording and gives back the audio
  return () =>
    new Promise((resolve) => {
      recorder.addEventListener("stop", () => {
        // Switch the microphone off again
        stream.getTracks().forEach((track) => track.stop());
        resolve(new Blob(chunks, { type: recorder.mimeType }));
      });
      recorder.stop();
    });
}
