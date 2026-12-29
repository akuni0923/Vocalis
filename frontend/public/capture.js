class Capture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Int16Array(800);
    this.i = 0;
  }
  process(inputs) {
    const x = inputs[0]?.[0];
    if (x)
      for (const v of x) {
        this.block[this.i++] = Math.max(-1, Math.min(1, v)) * 32767;
        if (this.i === 800) {
          this.port.postMessage(this.block);
          this.i = 0;
        }
      }
    return true;
  }
}
registerProcessor("capture", Capture);
