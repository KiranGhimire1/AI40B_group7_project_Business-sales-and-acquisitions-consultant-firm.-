/* Runs beside the page and hands over the sound of the microphone in pieces of about a twentieth of a second. */
class Microphone extends AudioWorkletProcessor {
  constructor() {
    super();
    this.piece = new Float32Array(2048);
    this.at = 0;
  }

  process([input]) {
    if (!input.length) return true;
    for (const value of input[0]) {
      this.piece[this.at++] = value;
      if (this.at === this.piece.length) {
        this.port.postMessage(this.piece.slice());
        this.at = 0;
      }
    }
    return true;
  }
}
registerProcessor("microphone", Microphone);
