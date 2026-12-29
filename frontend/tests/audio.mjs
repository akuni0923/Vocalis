import assert from "node:assert/strict";
import { Sound } from "../src/audio.ts";
const s = new Sound();
let finish;
let calls = 0;
s.ctx = {
  decodeAudioData: () => new Promise((res) => (finish = res)),
  createBufferSource: () => {
    calls++;
    throw Error();
  },
};
s.queue = [new ArrayBuffer(8), new ArrayBuffer(8)];
const task = s.play(
  () => calls++,
  () => calls++,
  () => calls++,
);
s.halt();
finish({});
await task;
assert.equal(s.queue.length, 0);
assert.equal(calls, 0);
assert.equal(s.playing, false);
console.log("Mid-decode halt cleared queue and prevented stale playback.");
