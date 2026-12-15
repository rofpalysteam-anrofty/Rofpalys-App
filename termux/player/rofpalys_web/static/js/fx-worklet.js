/* Rofpalys Web - Sound Studio: the pitch shifter (voice characters, pitch +-12 semitones). Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   One file, two homes: the browser loads it as an AudioWorklet module (registerProcessor) and also as a normal script (window.RWPitchCore) for the ScriptProcessor fallback
   that is used when the page is not a secure context (plain http on the LAN has no AudioWorklet).
   Method: two read heads on a ring buffer, their delay sweeps linearly (so the read speed is `ratio`), and a Hann window fades each head out before it wraps; the two heads are half
   a period apart, so the windows add up to 1. Simple and cheap (a phone can do it for stereo): not studio grade, it is meant for effects. */
(function (root) {
  'use strict';
  class PitchCore {
    constructor(sampleRate, seconds) {
      this.N = 1 << 16; this.mask = this.N - 1;
      this.D = Math.max(256, Math.round((seconds || 0.075) * (sampleRate || 44100)));        // sweep length (samples): ~75 ms
      this.bl = new Float32Array(this.N); this.br = new Float32Array(this.N);
      this.w = 0; this.ph = 0;
    }
    /** reads n samples from inL/inR, writes outL/outR (arrays may be the same objects). ratio = 2^(semitones/12) */
    process(inL, inR, outL, outR, n, ratio) {
      const N = this.N, mask = this.mask, D = this.D, bl = this.bl, br = this.br, up = ratio >= 1, inc = Math.abs(1 - ratio) / D;
      let w = this.w, ph = this.ph;
      for (let i = 0; i < n; i++) {
        bl[w] = inL[i]; br[w] = inR ? inR[i] : inL[i];
        const p2 = ph >= 0.5 ? ph - 0.5 : ph + 0.5;
        const d1 = (up ? 1 - ph : ph) * D + 2, d2 = (up ? 1 - p2 : p2) * D + 2;
        const s1 = Math.sin(Math.PI * ph), s2 = Math.sin(Math.PI * p2), g1 = s1 * s1, g2 = s2 * s2;
        const r1 = w - d1 + N, r2 = w - d2 + N, i1 = Math.floor(r1), i2 = Math.floor(r2), f1 = r1 - i1, f2 = r2 - i2;
        const a1 = i1 & mask, b1 = (i1 + 1) & mask, a2 = i2 & mask, b2 = (i2 + 1) & mask;
        outL[i] = (bl[a1] * (1 - f1) + bl[b1] * f1) * g1 + (bl[a2] * (1 - f2) + bl[b2] * f2) * g2;
        if (outR) outR[i] = (br[a1] * (1 - f1) + br[b1] * f1) * g1 + (br[a2] * (1 - f2) + br[b2] * f2) * g2;
        w = (w + 1) & mask; ph += inc; if (ph >= 1) ph -= 1;
      }
      this.w = w; this.ph = ph;
    }
  }
  if (typeof registerProcessor === 'function' && typeof AudioWorkletProcessor === 'function') {
    registerProcessor('rofpalys-pitch', class extends AudioWorkletProcessor {
      static get parameterDescriptors() { return [{ name: 'ratio', defaultValue: 1, minValue: 0.25, maxValue: 4, automationRate: 'k-rate' }]; }
      constructor() { super(); this.core = new PitchCore(sampleRate, 0.075); }
      process(inputs, outputs, params) {
        const out = outputs[0], inp = inputs[0];
        if (!out || !out.length) return true;
        const n = out[0].length;
        if (!inp || !inp.length) { for (let c = 0; c < out.length; c++) out[c].fill(0); return true; }
        const L = inp[0], R = inp[1] || inp[0], r = params.ratio[0];
        if (out.length > 1) this.core.process(L, R, out[0], out[1], n, r); else this.core.process(L, R, out[0], null, n, r);
        return true;
      }
    });
  }
  if (root && typeof root === 'object') root.RWPitchCore = PitchCore;
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : null));
