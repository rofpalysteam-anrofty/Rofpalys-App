/* Rofpalys Web - Sound Studio engine: presets, tone, speed / pitch, reverb, stereo width, 8D, lo-fi, night mode and voice characters (Web Audio)
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Public: RW.fx.{PRESETS, VOICES, ROOMS, DEFAULTS, PRESET_VALUES, VOICE_DEF, get, set, preset, voice, reset, toggle, active, rate, keepsPitch, pitchRatio, rig, glyph}
   The settings are one object (profile setting "fx", so they follow the account to every device); the player puts `RW.fx.rig(ctx)` between the equaliser and the master gain
   and sets `playbackRate` / `preservesPitch` of its audio elements from `rate()` / `keepsPitch()`.  Chain (only the stages that are needed are connected):
   tone(gain, sub, bass, mid, treble) -> lo-fi -> pitch -> voice -> 8D -> width -> reverb -> limiter. */
(function () {
  'use strict';
  const RW = window.RW, P = RW.profile;

  const PRESETS = ['normal', 'bass', 'superbass', 'vocal', 'slowed', 'slowed_reverb', 'super_slowed', 'ultra_slowed', 'treble', 'lofi', 'nightcore', '8d', 'cinema', 'club', 'acoustic'];
  const VOICES = ['none', 'alien', 'robot', 'man', 'woman', 'child', 'monster', 'ghost', 'radio', 'megaphone', 'underwater', 'echo'];
  const ROOMS = ['light', 'room', 'hall', 'cave'];
  const LIMITS = { bass: [-12, 15], mid: [-12, 12], treble: [-12, 12], gain: [-12, 12], speed: [0.5, 2], pitch: [-12, 12], width: [0, 200], reverb: [0, 100] };
  const DEFAULTS = { on: true, preset: 'normal', voice: 'none', bass: 0, mid: 0, treble: 0, gain: 0, speed: 1, tape: false, pitch: 0, width: 100, reverb: 0, room: 'hall', eight_d: false, lofi: false, night: false };
  const EFFECT_KEYS = ['bass', 'mid', 'treble', 'gain', 'speed', 'tape', 'pitch', 'width', 'reverb', 'room', 'eight_d', 'lofi', 'night'];     // what a preset replaces (the voice is a separate choice)
  const PRESET_VALUES = {
    normal: {},
    bass: { bass: 8, gain: -1 },
    superbass: { bass: 14, treble: 1, gain: -2 },
    vocal: { bass: -3, mid: 5, treble: 2 },
    slowed: { speed: 0.85, tape: true },
    slowed_reverb: { speed: 0.85, tape: true, reverb: 55, room: 'hall' },
    super_slowed: { speed: 0.7, tape: true, reverb: 55, room: 'hall', bass: 3 },
    ultra_slowed: { speed: 0.55, tape: true, reverb: 70, room: 'cave', bass: 4 },
    treble: { treble: 8, mid: 1 },
    lofi: { lofi: true, reverb: 15, room: 'room', bass: 2, treble: -2 },
    nightcore: { speed: 1.28, tape: true, treble: 2 },
    '8d': { eight_d: true, reverb: 30, room: 'room' },
    cinema: { bass: 5, mid: -1, treble: 2, width: 170, reverb: 28, room: 'hall' },
    club: { bass: 7, mid: 1, treble: 3, width: 130, gain: -2 },
    acoustic: { bass: 2, mid: 2, treble: 4, reverb: 15, room: 'room', width: 110 },
  };
  /** pitch ratio of a character (the rest of its sound is built in `voiceGraph`) */
  const VOICE_DEF = { none: { ratio: 1 }, alien: { ratio: 1.32 }, robot: { ratio: 1 }, man: { ratio: 0.82 }, woman: { ratio: 1.2 }, child: { ratio: 1.5 }, monster: { ratio: 0.6 }, ghost: { ratio: 0.88 },
    radio: { ratio: 1 }, megaphone: { ratio: 1 }, underwater: { ratio: 1 }, echo: { ratio: 1 } };

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const dB = x => Math.pow(10, x / 20);
  const round2 = v => Math.round(v * 100) / 100;

  /** the settings (always complete and inside the limits) */
  function normalize(o) {
    const c = Object.assign({}, DEFAULTS, o && typeof o === 'object' ? o : {});
    Object.keys(LIMITS).forEach(k => { const v = +c[k]; c[k] = isFinite(v) ? round2(clamp(v, LIMITS[k][0], LIMITS[k][1])) : DEFAULTS[k]; });
    ['on', 'tape', 'eight_d', 'lofi', 'night'].forEach(k => { c[k] = !!c[k]; });
    if (!PRESETS.includes(c.preset) && c.preset !== 'custom') c.preset = 'custom';
    if (!VOICES.includes(c.voice)) c.voice = 'none';
    if (!ROOMS.includes(c.room)) c.room = 'hall';
    return c;
  }
  const fx = RW.fx = { PRESETS, VOICES, ROOMS, DEFAULTS, PRESET_VALUES, VOICE_DEF, LIMITS, normalize };
  fx.get = () => normalize(P.setting('fx'));
  fx.set = function (patch, quiet) { const c = normalize(Object.assign(fx.get(), patch)); P.set('fx', c, quiet); return c; };
  fx.preset = function (name) {
    const v = Object.assign({}, DEFAULTS, PRESET_VALUES[name] || {}), patch = { preset: name, on: true };
    EFFECT_KEYS.forEach(k => { patch[k] = v[k]; });
    return fx.set(patch);
  };
  fx.voice = name => fx.set({ voice: VOICES.includes(name) ? name : 'none', on: true });
  fx.reset = () => fx.set(Object.assign({}, DEFAULTS, { on: true, voice: 'none' }));
  fx.toggle = on => fx.set({ on: on === undefined ? !fx.get().on : !!on });
  /** pitch ratio that the shifter must apply (voice character x semitones) */
  fx.pitchRatio = c => { c = c || fx.get(); return c.on ? Math.pow(2, c.pitch / 12) * VOICE_DEF[c.voice].ratio : 1; };
  fx.rate = c => { c = c || fx.get(); return c.on ? c.speed : 1; };
  fx.keepsPitch = c => { c = c || fx.get(); return !(c.on && c.tape); };
  /** is anything switched on? (used to decide whether the audio graph is needed) */
  fx.active = function (c) {
    c = c || fx.get(); if (!c.on) return false;
    return !!(c.bass || c.mid || c.treble || c.gain || c.speed !== 1 || c.pitch || c.width !== 100 || c.reverb || c.eight_d || c.lofi || c.night || c.voice !== 'none');
  };
  /** 7 bar heights (0..1) that picture the tone of a preset */
  fx.glyph = function (name) {
    const v = Object.assign({}, DEFAULTS, PRESET_VALUES[name] || {}), out = [];
    for (let i = 0; i < 7; i++) {
      const k = i / 6, low = Math.max(0, 1 - k * 2.2), high = Math.max(0, k * 2.2 - 1.2), mid = Math.exp(-Math.pow((k - 0.5) / 0.22, 2));
      let h = 0.42 + (v.bass * low + v.mid * mid + v.treble * high) / 22;
      if (v.eight_d) h += (i % 2 ? 0.14 : -0.1);
      if (v.lofi) h = 0.28 + (i === 2 || i === 3 ? 0.18 : 0) - high * 0.15;
      if (v.speed < 0.95) h = 0.3 + low * 0.22 + (1 - k) * 0.1; else if (v.speed > 1.05) h = 0.3 + k * 0.3 + mid * 0.1;
      if (v.reverb > 40 && v.speed < 0.95) h += 0.08 * Math.sin(i * 1.7);
      out.push(clamp(h, 0.14, 1));
    }
    return out;
  };

  /* ================================================================ the audio rig */
  const irCache = {};
  const ROOM_DEF = { light: { sec: 0.55, pre: 0.008, decay: 3.2 }, room: { sec: 1.2, pre: 0.014, decay: 3.0 }, hall: { sec: 2.6, pre: 0.026, decay: 2.8 }, cave: { sec: 4.2, pre: 0.045, decay: 2.2 } };
  /** impulse response of a room: decorrelated noise with an exponential decay that gets darker with time (made once per sample rate and room) */
  function impulse(ctx, room) {
    const key = ctx.sampleRate + room; if (irCache[key]) return irCache[key];
    const d = ROOM_DEF[room], sr = ctx.sampleRate, len = Math.floor(d.sec * sr), pre = Math.floor(d.pre * sr), buf = ctx.createBuffer(2, len, sr);
    let seed = 1234567 + room.length * 77;
    const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296 * 2 - 1; };
    for (let c = 0; c < 2; c++) {
      const a = buf.getChannelData(c); let y = 0;
      for (let i = pre; i < len; i++) {
        const t = (i - pre) / (len - pre), env = Math.pow(1 - t, d.decay) * Math.min(1, (i - pre) / (sr * 0.004));
        const k = 0.85 - 0.7 * Math.pow(t, 0.6);                  // low-pass: the tail gets darker
        y += (rnd() - y) * k; a[i] = y * env;
      }
    }
    return (irCache[key] = buf);
  }
  function noiseBuffer(ctx) {                                       // vinyl hiss + crackle for the lo-fi stage (2 s, looped)
    const sr = ctx.sampleRate, buf = ctx.createBuffer(1, sr * 2, sr), a = buf.getChannelData(0); let seed = 99991, y = 0;
    const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
    for (let i = 0; i < a.length; i++) { y += ((rnd() * 2 - 1) - y) * 0.35; a[i] = y * 0.5; if (rnd() < 0.00045) a[i] += (rnd() * 2 - 1) * 1.6; }
    return buf;
  }
  const curveCache = {};
  function crushCurve(bits) {
    if (curveCache['c' + bits]) return curveCache['c' + bits];
    const n = 1025, c = new Float32Array(n), steps = Math.pow(2, bits - 1);
    for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1; c[i] = Math.round(x * steps) / steps; }
    return (curveCache['c' + bits] = c);
  }
  function driveCurve(amount) {
    const key = 'd' + amount; if (curveCache[key]) return curveCache[key];
    const n = 1025, c = new Float32Array(n), k = amount, m = Math.sqrt(k);              // soft clipper; the level stays near the original (small signals are only a little louder)
    for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1; c[i] = Math.tanh(x * k) / m; }
    return (curveCache[key] = c);
  }
  const cos = (ctx, type, f, extra) => { const n = ctx.createBiquadFilter(); n.type = type; n.frequency.value = f; if (extra) Object.keys(extra).forEach(k => { n[k].value = extra[k]; }); return n; };
  const gainNode = (ctx, v) => { const g = ctx.createGain(); g.gain.value = v === undefined ? 1 : v; return g; };
  const osc = (ctx, f, type) => { const o = ctx.createOscillator(); o.type = type || 'sine'; o.frequency.value = f; o.start(); return o; };

  /** a feedback echo: dry + (delay with feedback) * wet */
  function echo(ctx, time, fb, wet, keep) {
    const i = gainNode(ctx), o = gainNode(ctx), d = ctx.createDelay(1), f = gainNode(ctx, fb), w = gainNode(ctx, wet);
    i.connect(o); i.connect(d); d.delayTime.value = time; d.connect(f); f.connect(d); d.connect(w); w.connect(o);
    return { in: i, out: o, nodes: [i, o, d, f, w] };
  }
  /** vibrato: a short delay whose time is moved by a slow oscillator */
  function vibrato(ctx, rate, depth) {
    const d = ctx.createDelay(0.1), l = osc(ctx, rate), lg = gainNode(ctx, depth); d.delayTime.value = 0.02; l.connect(lg); lg.connect(d.delayTime);
    return { in: d, out: d, nodes: [d, lg], oscs: [l] };
  }
  /** tremolo: the volume moves up and down */
  function tremolo(ctx, rate, depth) {
    const g = gainNode(ctx, 1 - depth / 2), l = osc(ctx, rate), lg = gainNode(ctx, depth / 2); l.connect(lg); lg.connect(g.gain);
    return { in: g, out: g, nodes: [g, lg], oscs: [l] };
  }
  /** ring modulator: the sound is multiplied with a sine (robot) */
  function ring(ctx, f) {
    const g = gainNode(ctx, 0), l = osc(ctx, f); l.connect(g.gain);
    return { in: g, out: g, nodes: [g], oscs: [l] };
  }
  const serial = parts => { for (let i = 0; i < parts.length - 1; i++) parts[i].out.connect(parts[i + 1].in); return { in: parts[0].in, out: parts[parts.length - 1].out }; };
  const wrap = n => ({ in: n, out: n, nodes: [n] });

  /** the sound of a voice character (without its pitch: that is the shifter) -> { in, out, nodes, oscs } */
  function voiceGraph(ctx, name) {
    const parts = [], all = { nodes: [], oscs: [] };
    const add = p => { parts.push(p); (p.nodes || []).forEach(n => all.nodes.push(n)); (p.oscs || []).forEach(o => all.oscs.push(o)); return p; };
    switch (name) {
      case 'robot': {
        const i = gainNode(ctx), o = gainNode(ctx), r = ring(ctx, 55), dry = gainNode(ctx, 0.3), comb = echo(ctx, 0.0065, 0.55, 0.7);
        i.connect(r.in); r.out.connect(comb.in); comb.out.connect(o); i.connect(dry); dry.connect(o);
        all.nodes.push(i, o, dry, ...r.nodes, ...comb.nodes); all.oscs.push(...r.oscs); all.in = i; all.out = o; return all;
      }
      case 'alien': {
        const i = gainNode(ctx), o = gainNode(ctx), v = vibrato(ctx, 6.5, 0.0028), r = ring(ctx, 320), rm = gainNode(ctx, 0.28), dry = gainNode(ctx, 0.85), pk = cos(ctx, 'peaking', 2400, { Q: 1.2, gain: 6 }), e = echo(ctx, 0.055, 0.35, 0.3);
        i.connect(v.in); v.out.connect(pk); pk.connect(dry); dry.connect(e.in); i.connect(r.in); r.out.connect(rm); rm.connect(e.in); e.out.connect(o);
        all.nodes.push(i, o, rm, dry, pk, ...v.nodes, ...r.nodes, ...e.nodes); all.oscs.push(...v.oscs, ...r.oscs); all.in = i; all.out = o; return all;
      }
      case 'man': add(wrap(cos(ctx, 'peaking', 160, { Q: 1, gain: 3 }))); add(wrap(cos(ctx, 'highshelf', 4000, { gain: -3 }))); break;
      case 'woman': add(wrap(cos(ctx, 'peaking', 3000, { Q: 1, gain: 3 }))); add(wrap(cos(ctx, 'lowshelf', 150, { gain: -4 }))); break;
      case 'child': add(wrap(cos(ctx, 'highpass', 220))); add(wrap(cos(ctx, 'peaking', 4500, { Q: 1, gain: 4 }))); break;
      case 'monster': { add(wrap(cos(ctx, 'lowshelf', 90, { gain: 6 }))); const sh = ctx.createWaveShaper(); sh.curve = driveCurve(2.2); add(wrap(sh)); add(echo(ctx, 0.035, 0.45, 0.4)); break; }
      case 'ghost': add(tremolo(ctx, 4, 0.5)); add(echo(ctx, 0.09, 0.55, 0.45)); add(wrap(cos(ctx, 'lowpass', 6000))); break;
      case 'radio': { add(wrap(cos(ctx, 'highpass', 400))); add(wrap(cos(ctx, 'lowpass', 3200))); const sh = ctx.createWaveShaper(); sh.curve = driveCurve(3); add(wrap(sh)); break; }
      case 'megaphone': { add(wrap(cos(ctx, 'highpass', 500))); add(wrap(cos(ctx, 'lowpass', 3500))); const sh = ctx.createWaveShaper(); sh.curve = driveCurve(5); add(wrap(sh)); add(echo(ctx, 0.012, 0.5, 0.4)); break; }
      case 'underwater': add(wrap(cos(ctx, 'lowpass', 700))); add(vibrato(ctx, 4, 0.003)); add(echo(ctx, 0.07, 0.35, 0.3)); add(wrap(gainNode(ctx, 1.8))); break;
      case 'echo': add(echo(ctx, 0.32, 0.42, 0.5)); break;
      default: add(wrap(gainNode(ctx)));
    }
    const s = serial(parts); all.in = s.in; all.out = s.out; return all;
  }

  /** the stages: each is { in, out, set(cfg), stop() } */
  const STAGES = {
    tone(ctx) {
      const pre = gainNode(ctx), sub = cos(ctx, 'peaking', 55, { Q: 1 }), low = cos(ctx, 'lowshelf', 150), mid = cos(ctx, 'peaking', 1800, { Q: 0.8 }), high = cos(ctx, 'highshelf', 4500);
      pre.connect(sub); sub.connect(low); low.connect(mid); mid.connect(high);
      return { in: pre, out: high, nodes: [pre, sub, low, mid, high], set(c) {
        const t = ctx.currentTime, tc = 0.03, pos = Math.max;
        low.gain.setTargetAtTime(c.bass, t, tc); sub.gain.setTargetAtTime(pos(0, c.bass) * 0.45, t, tc); mid.gain.setTargetAtTime(c.mid, t, tc); high.gain.setTargetAtTime(c.treble, t, tc);
        pre.gain.setTargetAtTime(dB(c.gain - 0.25 * pos(0, c.bass) - 0.12 * pos(0, c.treble) - 0.15 * pos(0, c.mid)), t, tc);     // headroom: boosts must not clip
      } };
    },
    lofi(ctx) {
      const i = gainNode(ctx), o = gainNode(ctx), hp = cos(ctx, 'highpass', 180), lp = cos(ctx, 'lowpass', 4200), dl = ctx.createDelay(0.05), sh = ctx.createWaveShaper(), l = osc(ctx, 0.6), lg = gainNode(ctx, 0.0011);
      dl.delayTime.value = 0.004; l.connect(lg); lg.connect(dl.delayTime); sh.curve = crushCurve(8);
      const nz = ctx.createBufferSource(), ng = gainNode(ctx, 0.016); nz.buffer = noiseBuffer(ctx); nz.loop = true; nz.start(); nz.connect(ng); ng.connect(o);
      i.connect(hp); hp.connect(lp); lp.connect(dl); dl.connect(sh); sh.connect(o);
      return { in: i, out: o, nodes: [i, o, hp, lp, dl, sh, lg, ng], oscs: [l, nz], set() { } };
    },
    pitch(ctx, rig) {
      let node = null, core = null, i = gainNode(ctx), o = gainNode(ctx);
      if (rig.state === 'worklet') {
        node = new AudioWorkletNode(ctx, 'rofpalys-pitch', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [2], channelCount: 2, channelCountMode: 'explicit', channelInterpretation: 'speakers' });
        i.connect(node); node.connect(o);
      } else if (window.RWPitchCore && ctx.createScriptProcessor) {                           // not a secure context: no AudioWorklet, the old node does the same job
        core = new window.RWPitchCore(ctx.sampleRate, 0.075); node = ctx.createScriptProcessor(2048, 2, 2);
        node.onaudioprocess = e => { const b = e.inputBuffer, ob = e.outputBuffer; core.process(b.getChannelData(0), b.numberOfChannels > 1 ? b.getChannelData(1) : null, ob.getChannelData(0), ob.getChannelData(1), b.length, st.ratio); };
        i.connect(node); node.connect(o);
      } else { i.connect(o); }
      const st = { in: i, out: o, ratio: 1, nodes: [i, o, node], set(c) {
        st.ratio = fx.pitchRatio(c) || 1;
        if (node && node.parameters) node.parameters.get('ratio').setTargetAtTime(st.ratio, ctx.currentTime, 0.02);
      }, stop() { if (node) node.onaudioprocess = null; } };
      return st;
    },
    voice(ctx) {
      const i = gainNode(ctx), o = gainNode(ctx); let cur = null, name = '';
      const st = { in: i, out: o, nodes: [i, o], set(c) {
        if (c.voice === name) return; name = c.voice;
        if (cur) { try { i.disconnect(); } catch (e) { /* */ } cur.oscs.forEach(x => { try { x.stop(); } catch (e) { /* */ } }); cur.nodes.forEach(n => { try { n.disconnect(); } catch (e) { /* */ } }); }
        cur = voiceGraph(ctx, name); i.connect(cur.in); cur.out.connect(o);
      }, stop() { if (cur) { cur.oscs.forEach(x => { try { x.stop(); } catch (e) { /* */ } }); } } };
      return st;
    },
    d8(ctx) {
      let pn;
      try { pn = ctx.createPanner(); pn.panningModel = 'HRTF'; pn.distanceModel = 'linear'; pn.rolloffFactor = 0; pn.refDistance = 1; } catch (e) { pn = null; }
      const o = gainNode(ctx, 1.6), R = 4;
      if (pn && pn.positionX) {                                     // the sound circles the head: x = R sin, z = R cos (one turn in 8 s)
        const sx = ctx.createOscillator(), sz = ctx.createOscillator(), gx = gainNode(ctx, R), gz = gainNode(ctx, R);
        sx.setPeriodicWave(ctx.createPeriodicWave(new Float32Array([0, 0]), new Float32Array([0, 1])));
        sz.setPeriodicWave(ctx.createPeriodicWave(new Float32Array([0, 1]), new Float32Array([0, 0])));
        sx.frequency.value = sz.frequency.value = 0.125; pn.positionX.value = 0; pn.positionZ.value = 0; pn.positionY.value = 0;
        sx.connect(gx); gx.connect(pn.positionX); sz.connect(gz); gz.connect(pn.positionZ); sx.start(); sz.start(); pn.connect(o);
        return { in: pn, out: o, nodes: [pn, o, gx, gz], oscs: [sx, sz], set() { } };
      }
      const sp = ctx.createStereoPanner ? ctx.createStereoPanner() : null, l = osc(ctx, 0.125);        // old browsers: a plain left-right sweep
      if (!sp) { const g = gainNode(ctx); g.connect(o); return { in: g, out: o, nodes: [g, o], oscs: [l], set() { } }; }
      l.connect(sp.pan); sp.connect(o);
      return { in: sp, out: o, nodes: [sp, o], oscs: [l], set() { } };
    },
    width(ctx) {
      const i = gainNode(ctx), sp = ctx.createChannelSplitter(2), mg = ctx.createChannelMerger(2), ll = gainNode(ctx), rl = gainNode(ctx), rr = gainNode(ctx), lr = gainNode(ctx);
      i.channelCount = 2; i.channelCountMode = 'explicit'; i.connect(sp);
      sp.connect(ll, 0); sp.connect(lr, 0); sp.connect(rl, 1); sp.connect(rr, 1);
      ll.connect(mg, 0, 0); rl.connect(mg, 0, 0); rr.connect(mg, 0, 1); lr.connect(mg, 0, 1);
      return { in: i, out: mg, nodes: [i, sp, mg, ll, rl, rr, lr], set(c) {
        const w = c.width / 100, a = (1 + w) / 2, b = (1 - w) / 2, t = ctx.currentTime;
        ll.gain.setTargetAtTime(a, t, 0.03); rr.gain.setTargetAtTime(a, t, 0.03); rl.gain.setTargetAtTime(b, t, 0.03); lr.gain.setTargetAtTime(b, t, 0.03);
      } };
    },
    reverb(ctx) {
      const i = gainNode(ctx), o = gainNode(ctx), dry = gainNode(ctx), wet = gainNode(ctx, 0), cv = ctx.createConvolver(); let room = '';
      i.connect(dry); dry.connect(o); i.connect(cv); cv.connect(wet); wet.connect(o);
      return { in: i, out: o, nodes: [i, o, dry, wet, cv], set(c) {
        if (c.room !== room) { room = c.room; cv.normalize = true; cv.buffer = impulse(ctx, room); }
        const m = c.reverb / 100, t = ctx.currentTime;
        wet.gain.setTargetAtTime(m * 0.95, t, 0.04); dry.gain.setTargetAtTime(1 - m * 0.38, t, 0.04);
      } };
    },
    dyn(ctx) {
      const cp = ctx.createDynamicsCompressor(), mk = gainNode(ctx);
      cp.connect(mk);
      return { in: cp, out: mk, nodes: [cp, mk], set(c) {
        const t = ctx.currentTime;
        if (c.night) { cp.threshold.setTargetAtTime(-36, t, 0.05); cp.knee.value = 20; cp.ratio.value = 6; cp.attack.value = 0.01; cp.release.value = 0.25; mk.gain.setTargetAtTime(dB(5), t, 0.05); }
        else { cp.threshold.setTargetAtTime(-2, t, 0.05); cp.knee.value = 0; cp.ratio.value = 20; cp.attack.value = 0.002; cp.release.value = 0.08; mk.gain.setTargetAtTime(1, t, 0.05); }
      } };
    },
  };
  const ORDER = ['tone', 'lofi', 'pitch', 'voice', 'd8', 'width', 'reverb', 'dyn'];

  /** the rig: `rig.input` -> chosen stages -> `rig.output`. update(cfg) connects / disconnects stages and sets their numbers */
  fx.rig = function (ctx) {
    const input = gainNode(ctx), output = gainNode(ctx), gate = gainNode(ctx);
    gate.connect(output); input.connect(gate);
    const rig = { input, output, ctx, stages: {}, chain: [], state: 'idle', cfg: null, ready: null };       // state: idle | pending | worklet | fallback
    function wanted(c) {
      if (!c.on) return [];
      const w = [];
      if (c.bass || c.mid || c.treble || c.gain) w.push('tone');
      if (c.lofi) w.push('lofi');
      if (Math.abs(fx.pitchRatio(c) - 1) > 0.001 && (rig.state === 'worklet' || rig.state === 'fallback')) w.push('pitch');
      if (c.voice !== 'none') w.push('voice');
      if (c.eight_d) w.push('d8');
      if (c.width !== 100) w.push('width');
      if (c.reverb > 0) w.push('reverb');
      if (w.length || c.night) w.push('dyn');
      return ORDER.filter(n => w.includes(n));
    }
    function wire(list) {
      try { input.disconnect(); } catch (e) { /* */ }
      rig.chain.forEach(n => { const s = rig.stages[n]; if (s) { try { s.out.disconnect(); } catch (e) { /* */ } } });
      let prev = input;
      list.forEach(n => { prev.connect(rig.stages[n].in); prev = rig.stages[n].out; });
      prev.connect(gate);
      const dropped = rig.chain.filter(n => !list.includes(n));
      rig.chain = list;
      dropped.forEach(n => { const s = rig.stages[n]; delete rig.stages[n]; if (s) { if (s.stop) s.stop(); setTimeout(() => { (s.oscs || []).forEach(x => { try { x.stop(); } catch (e) { /* */ } }); (s.nodes || []).forEach(x => { try { x.disconnect(); } catch (e) { /* */ } }); }, 200); } });
    }
    rig.update = function (c) {
      c = normalize(c || fx.get()); rig.cfg = c;
      const list = wanted(c);
      list.forEach(n => { if (!rig.stages[n]) rig.stages[n] = STAGES[n](ctx, rig); });
      list.forEach(n => rig.stages[n].set(c));
      if (list.join() !== rig.chain.join()) {
        if (!rig.chain.length && !list.length) return;
        const t = ctx.currentTime;                                        // a short dip hides the click of re-wiring
        gate.gain.cancelScheduledValues(t); gate.gain.setTargetAtTime(0, t, 0.006);
        setTimeout(() => { wire(list); const t2 = ctx.currentTime; gate.gain.cancelScheduledValues(t2); gate.gain.setTargetAtTime(1, t2, 0.012); }, 28);
      }
    };
    /** the pitch shifter module (AudioWorklet needs a secure context; without it the ScriptProcessor fallback is used) */
    rig.load = function () {
      if (rig.ready) return rig.ready;
      if (ctx.audioWorklet && ctx.audioWorklet.addModule && window.AudioWorkletNode) {
        rig.state = 'pending';
        rig.ready = ctx.audioWorklet.addModule('/js/fx-worklet.js').then(() => { rig.state = 'worklet'; rig.update(rig.cfg); }).catch(() => { rig.state = 'fallback'; rig.update(rig.cfg); });
      } else { rig.state = 'fallback'; rig.ready = Promise.resolve(); rig.update(rig.cfg); }
      return rig.ready;
    };
    rig.stop = function () { rig.chain.forEach(n => { const s = rig.stages[n]; if (s && s.stop) s.stop(); }); };
    return rig;
  };
})();
