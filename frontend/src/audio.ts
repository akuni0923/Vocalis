export class Sound {
  ctx?: AudioContext;
  mic?: AudioContext;
  stream?: MediaStream;
  muted = false;
  busy = false;
  stopped = false;
  done = false;
  playing = false;
  level = { current: 0 };
  chunks: Int16Array[] = [];
  silence = 0;
  started = false;
  queue: ArrayBuffer[] = [];
  source?: AudioBufferSourceNode;
  generation = 0;
  unlock() {
    this.ctx ??= new AudioContext();
    return this.ctx.resume();
  }
  async listen(send: (a: Int16Array) => void, speech: (a: boolean) => void) {
    await this.unlock();
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });
    this.stream = stream;
    this.mic = new AudioContext({ sampleRate: 16000 });
    await this.mic.resume();
    await this.mic.audioWorklet.addModule("/capture.js");
    const node = new AudioWorkletNode(this.mic, "capture");
    this.mic
      .createMediaStreamSource(stream)
      .connect(node)
      .connect(this.mic.destination);
    node.port.onmessage = ({ data: x }: { data: Int16Array }) => {
      if (this.busy || this.muted || !this.stream) return;
      let sum = 0;
      for (const v of x) sum += (v / 32768) ** 2;
      const rms = Math.sqrt(sum / x.length);
      this.level.current = rms;
      this.chunks.push(x);
      if (rms > 0.018) {
        this.silence = 0;
        if (!this.started) {
          this.started = true;
          speech(true);
        }
      } else this.silence++;
      if (!this.started) {
        if (this.chunks.length > 6) this.chunks.shift();
        return;
      }
      if (this.silence >= 15 || this.chunks.length >= 590) {
        const pcm = new Int16Array(this.chunks.length * 800);
        this.chunks.forEach((part, i) => pcm.set(part, i * 800));
        this.clear();
        speech(false);
        send(pcm);
      }
    };
  }
  clear() {
    this.chunks = [];
    this.started = false;
    this.silence = 0;
    this.level.current = 0;
  }
  closeMic() {
    this.stream?.getTracks().forEach((t) => t.stop());
    this.stream = undefined;
    this.mic?.close();
    this.mic = undefined;
    this.clear();
    this.muted = false;
  }
  halt() {
    this.generation++;
    this.stopped = true;
    this.queue = [];
    this.source?.stop();
    this.source = undefined;
    this.playing = false;
    this.level.current = 0;
  }
  async play(start: () => void, end: () => void, fail: () => void) {
    if (this.playing || !this.queue.length || this.stopped) return;
    this.playing = true;
    const gen = this.generation;
    const ctx = this.ctx!;
    try {
      const buffer = await ctx.decodeAudioData(this.queue.shift()!);
      if (gen !== this.generation) return;
      const source = (this.source = ctx.createBufferSource());
      source.buffer = buffer;
      const meter = ctx.createAnalyser();
      source.connect(meter).connect(ctx.destination);
      const wave = new Float32Array(256);
      const measure = () => {
        if (this.source !== source) return;
        meter.getFloatTimeDomainData(wave);
        this.level.current = Math.max(...wave);
        requestAnimationFrame(measure);
      };
      source.onended = () => {
        if (gen !== this.generation) return;
        this.source = undefined;
        this.playing = false;
        this.level.current = 0;
        if (this.queue.length) this.play(start, end, fail);
        else if (this.done) end();
      };
      source.start();
      measure();
      start();
    } catch {
      if (gen === this.generation) {
        this.halt();
        fail();
      }
    }
  }
}
