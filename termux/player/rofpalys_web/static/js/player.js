/* Rofpalys Web - the player: queue, two audio decks (gapless / crossfade), EQ + analyser (WebAudio), Media Session, sleep timer, presence
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Public: RW.player.{playList, playId, playAt, toggle, play, pause, next, prev, seek, seekBy, setVolume, toggleMute, toggleShuffle, cycleRepeat, addNext, addEnd, removeAt,
   moveQueue, clearUpcoming, setSleep, sleepLeft, song, upNext, now, duration, spectrum, EQ_FREQS, EQ_PRESETS}
   Events (RW.on): player:track(song) player:state(playing) player:time({t,dur}) player:queue player:buffering(bool) player:mode */
(function () {
  'use strict';
  const RW = window.RW, lib = RW.lib, P = RW.profile;

  const EQ_FREQS = [31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
  const EQ_PRESETS = {
    flat: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0], bass: [6, 5, 4, 2, 0, 0, 0, 0, 0, 0], treble: [0, 0, 0, 0, 0, 1, 3, 5, 6, 6], vocal: [-2, -2, -1, 1, 3, 4, 3, 1, 0, -1],
    rock: [5, 4, 2, -1, -2, -1, 2, 4, 5, 5], pop: [-1, 1, 3, 4, 3, 0, -1, -1, 1, 2], electronic: [5, 4, 1, 0, -2, 2, 1, 2, 4, 5], acoustic: [4, 3, 2, 1, 2, 1, 2, 3, 3, 2],
  };

  const pl = RW.player = {
    queue: [], orig: [], index: -1, playing: false, buffering: false, ctx: { name: '', href: '' },
    volume: 0.85, muted: false, shuffle: false, repeat: 'off', sleepEnd: 0, sleepTrack: false, graph: null, analyser: null, EQ_FREQS, EQ_PRESETS,
  };

  /* ---------------------------------------------------------------- decks */
  function Deck(n) {
    this.n = n; this.el = new Audio(); this.el.preload = 'auto'; this.el.setAttribute('playsinline', ''); this.id = null; this.progressive = false; this.gain = null; this.retries = 0; this.counted = false;
  }
  Deck.prototype.load = function (id, startAt) {
    const s = lib.song(id); if (!s) return;
    const q = P.setting('quality') || 'orig';
    const slow = !s.native || q !== 'orig';
    this.id = id; this.counted = false; this.retries = this.retries || 0;
    this.progressive = slow && !RW.isIOS;
    this.url = RW.streamUrl(id, q, slow && RW.isIOS);
    this.el.src = this.url;
    this.startAt = startAt || 0;
    const el = this.el;
    if (this.seekFn) { el.removeEventListener('loadedmetadata', this.seekFn); this.seekFn = null; }     // a start position that was never reached must not jump into the NEXT song
    if (startAt) { const f = () => { this.seekFn = null; try { el.currentTime = startAt; } catch (e) { /* not seekable yet */ } }; this.seekFn = f; el.addEventListener('loadedmetadata', f, { once: true }); }
    this.el.load();
    if (pl.applyRate) pl.applyRate();
  };
  Deck.prototype.clear = function () { if (this.seekFn) { this.el.removeEventListener('loadedmetadata', this.seekFn); this.seekFn = null; } try { this.el.pause(); } catch (e) { /* */ } this.id = null; this.el.removeAttribute('src'); try { this.el.load(); } catch (e) { /* */ } };
  const decks = [new Deck(0), new Deck(1)];
  let active = decks[0], standby = decks[1];

  /* ---------------------------------------------------------------- WebAudio: deck gains -> 10-band EQ -> master -> analyser -> speakers */
  function ensureGraph() {
    if (pl.graph || pl.graphFailed) return pl.graph;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { pl.graphFailed = true; return null; }
    try {
      const ctx = new AC({ latencyHint: 'playback' });
      const g = { ctx, eq: [], master: ctx.createGain() };
      decks.forEach(d => { d.node = ctx.createMediaElementSource(d.el); d.gain = ctx.createGain(); d.node.connect(d.gain); d.el.volume = 1; });
      const mix = ctx.createGain(); decks.forEach(d => d.gain.connect(mix));
      let prev = mix;
      EQ_FREQS.forEach((f, i) => {
        const b = ctx.createBiquadFilter(); b.type = i === 0 ? 'lowshelf' : i === 9 ? 'highshelf' : 'peaking'; b.frequency.value = f; b.Q.value = 1.1; b.gain.value = 0;
        prev.connect(b); prev = b; g.eq.push(b);
      });
      const an = ctx.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = 0.78;
      if (RW.fx) {                                                      // Sound Studio: tone, reverb, 8D, voices ... between the equaliser and the master volume
        g.fx = RW.fx.rig(ctx); prev.connect(g.fx.input); g.fx.output.connect(g.master);
        g.fx.update(RW.fx.get()); g.fx.load();
      } else prev.connect(g.master);
      g.master.connect(an); an.connect(ctx.destination);
      pl.graph = g; pl.analyser = an;
      applyEq(); applyVolume();
      return g;
    } catch (e) { console.warn('[RW] WebAudio off', e); pl.graphFailed = true; pl.graph = null; return null; }
  }
  function wantsGraph() { return !RW.isIOS || P.setting('eqon') || P.setting('crossfade') > 0 || (RW.fx && RW.fx.active()); }
  function applyEq() {
    const g = pl.graph; if (!g) return;
    const bands = P.setting('eq') || [], on = P.setting('eqon');
    g.eq.forEach((b, i) => { b.gain.setTargetAtTime(on ? (+bands[i] || 0) : 0, g.ctx.currentTime, 0.03); });
  }
  /** Sound Studio speed: playbackRate of both decks; preservesPitch = false is the tape / slowed / nightcore sound (the pitch follows the speed) */
  function applyRate() {
    if (!RW.fx) return;
    const c = RW.fx.get(), r = RW.fx.rate(c), pp = RW.fx.keepsPitch(c);
    decks.forEach(d => { const el = d.el; try { el.defaultPlaybackRate = r; el.preservesPitch = pp; el.webkitPreservesPitch = pp; el.mozPreservesPitch = pp; el.playbackRate = r; } catch (e) { /* */ } });
    if (pl.graph && pl.graph.fx) pl.graph.fx.update(c);
    pl.rate = r;
  }
  pl.rate = 1; pl.applyRate = applyRate;
  let fadeMul = 1;
  function applyVolume() {
    const v = (pl.muted ? 0 : Math.pow(pl.volume, 1.6)) * fadeMul;
    if (pl.graph) pl.graph.master.gain.setTargetAtTime(v, pl.graph.ctx.currentTime, 0.02);
    else decks.forEach(d => { d.el.volume = RW.clamp(v, 0, 1); });
  }
  /** fills `out` (Uint8Array) with the spectrum; without WebAudio (iOS / failed) it makes a believable moving one so the visualizer still dances. */
  const fake = { t: 0 };
  pl.spectrum = function (out) {
    if (pl.analyser && pl.playing && pl.graph.ctx.state === 'running') { pl.analyser.getByteFrequencyData(out); return true; }
    const t = performance.now() / 1000, n = out.length;
    for (let i = 0; i < n; i++) {
      const k = i / n, base = pl.playing ? 1 : 0.0;
      out[i] = RW.clamp(base * (120 * Math.pow(1 - k, 1.4) * (0.55 + 0.45 * Math.sin(t * 3.1 + i * 0.37)) * (0.7 + 0.3 * Math.sin(t * 1.3))) + 8, 0, 255);
    }
    return false;
  };
  pl.level = function () { const a = new Uint8Array(32); pl.spectrum(a); let s = 0; for (let i = 0; i < 12; i++) s += a[i]; return s / 12 / 255; };

  /* ---------------------------------------------------------------- reading the state */
  pl.song = () => lib.song(pl.queue[pl.index]) || null;
  pl.upNext = () => lib.pick(pl.queue.slice(pl.index + 1));
  pl.now = () => { try { return active.el.currentTime || 0; } catch (e) { return 0; } };
  pl.duration = () => { const s = pl.song(); const d = active.el.duration; return (s && s.dur) || (isFinite(d) ? d : 0); };
  function nextIndex() {
    if (!pl.queue.length) return -1;
    if (pl.repeat === 'one') return pl.index;
    if (pl.index + 1 < pl.queue.length) return pl.index + 1;
    return pl.repeat === 'all' ? 0 : -1;
  }

  /* ---------------------------------------------------------------- starting tracks */
  const markPlayed = () => { const id = active.id; if (id && !active.counted) { active.counted = true; P.played(id); } };
  function swap() { const t = active; active = standby; standby = t; }

  function startTrack(index, o) {
    o = o || {};
    if (index < 0 || index >= pl.queue.length) return false;
    const id = pl.queue[index], s = lib.song(id);
    if (!s) { pl.queue.splice(index, 1); pl.orig = pl.orig.filter(x => x !== id); return startTrack(Math.min(index, pl.queue.length - 1), o); }
    if (wantsGraph()) ensureGraph();
    pl.index = index;
    cancelFade();
    if (standby.id === id && standby.el.readyState >= 2 && !o.reload) { active.el.pause(); swap(); standby.clear(); }
    else { standby.clear(); if (active.id !== id || o.reload) { active.load(id, o.at); } else if (!o.keep) { try { active.el.currentTime = 0; } catch (e) { /* */ } } }
    if (pl.graph) { active.gain.gain.cancelScheduledValues(0); active.gain.gain.value = 1; standby.gain.gain.cancelScheduledValues(0); standby.gain.gain.value = 0; }
    active.retries = 0;
    RW.emit('player:track', s);
    setMeta(s);
    persist();
    if (o.autoplay !== false) doPlay();
    else { setPlaying(false); }
    RW.emit('player:queue');
    presenceSoon();
    return true;
  }
  function doPlay() {
    if (pl.graph && pl.graph.ctx.state === 'suspended') pl.graph.ctx.resume().catch(() => { });
    const p = active.el.play();
    if (p && p.catch) p.catch(err => {
      if (err && err.name === 'AbortError') return;                 // another load started: fine
      if (err && err.name === 'NotAllowedError') { setPlaying(false); RW.ui.toast(RW.t('player.tap'), 'play'); return; }
      console.warn('[RW] play', err);
    });
  }
  function setPlaying(on) { if (pl.playing !== on) { pl.playing = on; if (!on) { try { P.flushListen(); } catch (e) { /* */ } } RW.emit('player:state', on); if ('mediaSession' in navigator) navigator.mediaSession.playbackState = on ? 'playing' : 'paused'; } }
  function setBuffering(b) { if (pl.buffering !== b) { pl.buffering = b; RW.emit('player:buffering', b); } }

  /** play these song ids, starting at `start` (index into ids). ctx = {name, href} (what the user is listening to: playlist / album ...) */
  pl.playList = function (ids, start, ctx) {
    ids = (ids || []).filter(i => lib.song(i));
    if (!ids.length) return;
    start = RW.clamp(start || 0, 0, ids.length - 1);
    pl.orig = ids.slice();
    pl.ctx = ctx || { name: '', href: '' };
    if (pl.shuffle) {
      const first = ids[start], rest = lib.shuffle(ids.filter((x, i) => i !== start));
      pl.queue = [first].concat(rest); start = 0;
    } else pl.queue = ids.slice();
    startTrack(start);
  };
  pl.playId = (id, ctx) => pl.playList([id], 0, ctx);
  pl.playAt = i => startTrack(i);
  pl.play = () => { if (pl.index < 0) { pl.toggle(); return; } if (!active.id) { startTrack(pl.index); return; } if (wantsGraph()) ensureGraph(); doPlay(); };
  pl.pause = () => { active.el.pause(); };
  pl.toggle = function () {
    if (!pl.queue.length) { if (lib.songs.length) { pl.shuffle = true; RW.emit('player:mode'); pl.playList(lib.ids(lib.songs), Math.floor(Math.random() * lib.songs.length), { name: RW.t('nav.songs'), href: '#/songs' }); } return; }
    if (active.el.paused) pl.play(); else pl.pause();
  };
  pl.next = function (auto) {
    if (sleepTrackHit(auto)) return;
    let n = nextIndex();
    if (n < 0 && pl.queue.length) {
      if (P.setting('autoplay') !== false && pl.autoFill()) n = pl.index + 1;
      else { if (auto) { active.el.pause(); try { active.el.currentTime = 0; } catch (e) { /* */ } setPlaying(false); } return; }
    }
    if (pl.repeat === 'one' && !auto) n = pl.index + 1 < pl.queue.length ? pl.index + 1 : 0;
    if (n >= 0) startTrack(n, { autoplay: true, keep: pl.repeat === 'one' && auto, reload: pl.repeat === 'one' && auto });
  };
  pl.prev = function () {
    if (pl.now() > 3 || pl.index <= 0) { pl.seek(0); if (active.el.paused) pl.play(); return; }
    startTrack(pl.index - 1);
  };
  /** the queue ran out: add songs that fit (same artist first, then anything new) - like "autoplay" in the big apps */
  pl.autoFill = function () {
    const s = pl.song(); if (!s || !lib.songs.length) return false;
    const have = new Set(pl.queue.slice(-50));
    const same = lib.shuffle(lib.songs.filter(x => !have.has(x.id) && ((s.artists[0] && x.artists.includes(s.artists[0])) || (s.genre && x.genre === s.genre))));
    const rest = lib.shuffle(lib.songs.filter(x => !have.has(x.id)));
    const add = Array.from(new Set(same.slice(0, 6).concat(rest.slice(0, 10)))).slice(0, 10).map(x => x.id);
    if (!add.length) return false;
    pl.queue.push(...add); pl.orig.push(...add);
    RW.emit('player:queue');
    RW.ui.toast(RW.t('player.autoplay'), 'sparkles');
    return true;
  };

  /* ---------------------------------------------------------------- seeking */
  const seekable = (el, t) => { const r = el.seekable; for (let i = 0; i < r.length; i++) if (t >= r.start(i) - 0.1 && t <= r.end(i) + 0.1) return true; return false; };
  pl.seek = function (t) {
    const dur = pl.duration();
    t = RW.clamp(t, 0, dur ? Math.max(0, dur - 0.05) : 1e9);
    if (active.progressive && !seekable(active.el, t)) { seekSlow(t); return; }
    try { active.el.currentTime = t; } catch (e) { seekSlow(t); return; }
    RW.emit('player:time', { t, dur });
  };
  pl.seekBy = d => pl.seek(pl.now() + d);
  /** a song that is still being converted can only be seeked up to what is there; wait for the finished file (Range) and jump into it */
  async function seekSlow(t) {
    const d = active, id = d.id, q = P.setting('quality') || 'orig'; const kbps = { low: 96, normal: 160, high: 256, orig: 256 }[q] || 256;
    const was = !d.el.paused;
    setBuffering(true);
    const stop = Date.now() + 120000;
    while (Date.now() < stop && active === d && d.id === id) {
      let st = null; try { st = await RW.api.get('/api/convert/' + id + '?q=' + (q === 'orig' ? 'high' : q)); } catch (e) { /* retry */ }
      if (st && st.state === 'done') break;
      await RW.sleep(600);
    }
    if (active !== d || d.id !== id) return;
    d.progressive = false;
    d.load(id, t);
    if (was) { d.el.addEventListener('canplay', () => doPlay(), { once: true }); }
    void kbps;
  }

  /* ---------------------------------------------------------------- volume / modes */
  pl.setVolume = function (v) { pl.volume = RW.clamp(v, 0, 1); if (v > 0) pl.muted = false; applyVolume(); P.set('volume', pl.volume, true); RW.emit('player:mode'); };
  pl.toggleMute = function () { pl.muted = !pl.muted; applyVolume(); RW.emit('player:mode'); };
  pl.toggleShuffle = function () {
    pl.shuffle = !pl.shuffle;
    const cur = pl.queue[pl.index];
    if (pl.shuffle) { const rest = lib.shuffle(pl.queue.filter((x, i) => i !== pl.index)); pl.queue = pl.index >= 0 ? [cur].concat(rest) : rest; pl.index = pl.index >= 0 ? 0 : -1; }
    else { const set = new Set(pl.queue), upcoming = new Set(pl.queue.slice(pl.index + 1)); pl.queue = pl.orig.filter(x => set.has(x)); pl.queue.push(...Array.from(upcoming).filter(x => !pl.queue.includes(x))); pl.index = Math.max(-1, pl.queue.indexOf(cur)); }
    P.set('shuffle', pl.shuffle, true);
    RW.emit('player:mode'); RW.emit('player:queue'); persist();
  };
  pl.cycleRepeat = function () { pl.repeat = pl.repeat === 'off' ? 'all' : pl.repeat === 'all' ? 'one' : 'off'; P.set('repeat', pl.repeat, true); RW.emit('player:mode'); };

  /* ---------------------------------------------------------------- queue editing */
  pl.addNext = function (ids) {
    ids = (Array.isArray(ids) ? ids : [ids]).filter(i => lib.song(i));
    if (!ids.length) return;
    if (!pl.queue.length) { pl.playList(ids, 0); return; }
    pl.queue.splice(pl.index + 1, 0, ...ids); pl.orig.push(...ids);
    RW.emit('player:queue'); persist(); RW.ui.toast(RW.t('queue.next_added'), 'queue');
  };
  pl.addEnd = function (ids) {
    ids = (Array.isArray(ids) ? ids : [ids]).filter(i => lib.song(i));
    if (!ids.length) return;
    if (!pl.queue.length) { pl.playList(ids, 0); return; }
    pl.queue.push(...ids); pl.orig.push(...ids);
    RW.emit('player:queue'); persist(); RW.ui.toast(RW.t('queue.added'), 'queue');
  };
  pl.removeAt = function (i) {
    if (i < 0 || i >= pl.queue.length) return;
    if (i === pl.index) { pl.queue.splice(i, 1); if (pl.queue.length) startTrack(Math.min(i, pl.queue.length - 1)); else { active.clear(); pl.index = -1; setPlaying(false); RW.emit('player:track', null); } }
    else { pl.queue.splice(i, 1); if (i < pl.index) pl.index--; }
    RW.emit('player:queue'); persist();
  };
  pl.moveQueue = function (from, to) {
    if (from === to || from < 0 || to < 0 || from >= pl.queue.length || to >= pl.queue.length) return;
    const cur = pl.queue[pl.index];
    pl.queue.splice(to, 0, pl.queue.splice(from, 1)[0]);
    pl.index = pl.queue.indexOf(cur);
    RW.emit('player:queue'); persist();
  };
  pl.clearUpcoming = function () { pl.queue = pl.queue.slice(0, pl.index + 1); pl.orig = pl.orig.filter(x => pl.queue.includes(x)); RW.emit('player:queue'); persist(); };

  /* ---------------------------------------------------------------- sleep timer */
  pl.setSleep = function (minutes) {
    pl.sleepTrack = false; pl.sleepEnd = 0;
    if (minutes === 'track') pl.sleepTrack = true;
    else if (minutes) pl.sleepEnd = Date.now() + minutes * 60000;
    fadeMul = 1; applyVolume();
    RW.emit('player:sleep');
    if (minutes) RW.ui.toast(minutes === 'track' ? RW.t('sleep.track') : RW.t('sleep.set', { n: minutes }), 'moon');
  };
  pl.sleepLeft = () => (pl.sleepEnd ? Math.max(0, Math.round((pl.sleepEnd - Date.now()) / 1000)) : 0);
  function sleepTrackHit(auto) { if (pl.sleepTrack && auto) { pl.sleepTrack = false; setPlaying(false); RW.emit('player:sleep'); RW.ui.toast(RW.t('sleep.done'), 'moon'); active.el.pause(); const n = nextIndex(); if (n >= 0) { pl.index = n; RW.emit('player:track', pl.song()); active.clear(); active.load(pl.queue[n]); setMeta(pl.song()); } return true; } return false; }
  setInterval(() => {
    if (!pl.sleepEnd) return;
    const left = pl.sleepEnd - Date.now();
    if (left <= 0) { pl.sleepEnd = 0; active.el.pause(); fadeMul = 1; applyVolume(); RW.emit('player:sleep'); RW.ui.toast(RW.t('sleep.done'), 'moon'); }
    else if (left < 12000) { fadeMul = left / 12000; applyVolume(); }
  }, 500);

  /* ---------------------------------------------------------------- crossfade + preload + stats (100 ms while playing) */
  let fading = null;
  function cancelFade() { if (!fading) return; fading = null; if (pl.graph) { decks.forEach(d => d.gain.gain.cancelScheduledValues(0)); } }
  function preloadNext() {
    const n = nextIndex(); if (n < 0) return;
    const id = pl.queue[n], s = lib.song(id);
    if (!s || standby.id === id) return;
    if (!(s.native && (P.setting('quality') || 'orig') === 'orig')) return;    // a song that must be converted is only loaded when it plays (a stream that nobody reads would time out)
    standby.load(id);
  }
  /* listening time: real (wall-clock) seconds while sound is playing, reported to the profile in batches */
  let lastTick = performance.now();
  setInterval(() => {
    const now = performance.now(), dt = (now - lastTick) / 1000; lastTick = now;
    if (pl.playing && !active.el.paused && !pl.buffering && dt > 0 && dt < 5) P.listened(dt);
  }, 1000);
  window.addEventListener('pagehide', () => { try { P.flushListen(); } catch (e) { /* */ } });
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') { try { P.flushListen(); } catch (e) { /* */ } } });
  setInterval(() => {
    if (!pl.playing || active.el.paused) return;
    const t = pl.now(), dur = pl.duration(), s = pl.song();
    if (!s) return;
    if (!active.counted && (t > 25 || (dur && t > dur * 0.5))) markPlayed();
    if (dur && dur - t < 25 && standby.id == null) preloadNext();
    const xf = +P.setting('crossfade') || 0;
    if (xf > 0 && pl.graph && !fading && dur && dur - t <= xf + 0.15 && dur > xf * 2.5 && pl.repeat !== 'one' && !pl.sleepTrack) {
      const n = nextIndex();
      if (n >= 0) startCrossfade(n, xf);
    }
  }, 120);
  function startCrossfade(n, xf) {
    const id = pl.queue[n], s = lib.song(id); if (!s) return;
    if (standby.id !== id) { standby.load(id); }
    const g = pl.graph, now = g.ctx.currentTime, out = active, inn = standby;
    fading = { out, inn };
    out.gain.gain.cancelScheduledValues(now); out.gain.gain.setValueAtTime(1, now); out.gain.gain.linearRampToValueAtTime(0, now + xf);
    inn.gain.gain.cancelScheduledValues(now); inn.gain.gain.setValueAtTime(0, now); inn.gain.gain.linearRampToValueAtTime(1, now + xf);
    inn.el.play().catch(() => { });
    markPlayed();
    pl.index = n; swap();
    RW.emit('player:track', s); setMeta(s); persist(); RW.emit('player:queue'); presenceSoon();
    setTimeout(() => { if (fading && fading.out === out) { out.el.pause(); out.clear(); fading = null; } }, xf * 1000 + 250);
  }

  /* ---------------------------------------------------------------- element events */
  decks.forEach(d => {
    const el = d.el, mine = () => d === active;
    el.addEventListener('play', () => { if (mine()) { setPlaying(true); presenceSoon(); } });
    el.addEventListener('pause', () => { if (mine() && !el.ended) { setPlaying(false); presenceSoon(); } });
    el.addEventListener('playing', () => { if (mine()) { setBuffering(false); setPlaying(true); } });
    el.addEventListener('waiting', () => { if (mine() && !el.paused) setBuffering(true); });
    el.addEventListener('canplay', () => { if (mine()) setBuffering(false); });
    el.addEventListener('loadedmetadata', () => { if (pl.applyRate) pl.applyRate(); });
    el.addEventListener('timeupdate', () => { if (mine()) { RW.emit('player:time', { t: el.currentTime, dur: pl.duration() }); posState(); } });
    el.addEventListener('ended', () => {
      if (!mine()) return;
      const dur = pl.duration();
      if (d.progressive && dur && el.currentTime < dur - 4) { seekSlow(el.currentTime); return; }   // the live stream was cut (a long pause): continue in the finished file
      markPlayed();
      pl.next(true);
    });
    el.addEventListener('error', () => {
      if (!mine() || !d.id || !el.getAttribute('src')) return;
      const s = lib.song(d.id), at = el.currentTime || 0;
      if (d.retries < 2) { d.retries++; setTimeout(() => { if (mine()) { d.load(d.id, at); if (pl.playing) doPlay(); } }, 800 * d.retries); return; }
      if (s && s.native && (P.setting('quality') || 'orig') === 'orig' && !d.fell) {                 // this browser cannot decode the file: let the phone convert it
        d.fell = true; RW.ui.toast(RW.t('player.converting'), 'refresh');
        const url = RW.streamUrl(d.id, 'high', RW.isIOS); d.progressive = !RW.isIOS; el.src = url; el.load(); doPlay(); return;
      }
      d.fell = false;
      RW.ui.toast(RW.t('player.error', { title: s ? s.title : '' }), 'info', 4000);
      setBuffering(false);
      setTimeout(() => { if (mine()) pl.next(true); }, 1200);
    });
  });

  /* ---------------------------------------------------------------- Media Session (lock screen, headphones, notification) */
  function setMeta(s) {
    if (!('mediaSession' in navigator) || !s) return;
    try {
      navigator.mediaSession.metadata = new MediaMetadata({ title: s.title, artist: s.artist || '', album: s.album || '', artwork: [96, 256, 640].map(z => ({ src: RW.coverUrl(s.id, z), sizes: z + 'x' + z, type: 'image/jpeg' })) });
    } catch (e) { /* old browser */ }
  }
  let lastPos = 0;
  function posState() {
    if (!('mediaSession' in navigator) || !navigator.mediaSession.setPositionState) return;
    const now = Date.now(); if (now - lastPos < 1000) return; lastPos = now;
    const dur = pl.duration(); if (!dur) return;
    try { navigator.mediaSession.setPositionState({ duration: dur, position: RW.clamp(pl.now(), 0, dur), playbackRate: pl.rate || 1 }); } catch (e) { /* */ }
  }
  if ('mediaSession' in navigator) {
    const on = (a, f) => { try { navigator.mediaSession.setActionHandler(a, f); } catch (e) { /* unsupported action */ } };
    on('play', () => pl.play()); on('pause', () => pl.pause()); on('previoustrack', () => pl.prev()); on('nexttrack', () => pl.next());
    on('seekto', e => { if (e.seekTime != null) pl.seek(e.seekTime); });
    on('seekbackward', e => pl.seekBy(-(e.seekOffset || 10))); on('seekforward', e => pl.seekBy(e.seekOffset || 10));
    on('stop', () => { pl.pause(); pl.seek(0); });
  }

  /* ---------------------------------------------------------------- remember the queue (profile on the phone) + tell the phone what is playing */
  const persist = RW.debounce(() => {
    if (!P.loaded) return;
    const s = pl.song();
    if (s) P.set('last', s.id, true);
    P.set('queue', pl.queue.slice(Math.max(0, pl.index - 5), Math.max(0, pl.index - 5) + 200).filter(x => /^[0-9a-f]{12}$/.test(x)), true);
  }, 2500);
  function presence() { const s = pl.song(); if (!RW.state.user) return; RW.api.post('/api/presence', { sid: s ? s.id : '', playing: pl.playing, pos: Math.round(pl.now()) }).catch(() => { }); }
  const presenceSoon = RW.debounce(presence, 1200);
  setInterval(() => { if (RW.state.user && !document.hidden || pl.playing) presence(); }, 10000);

  /** after login: bring back the last queue (paused) so the page opens where you stopped */
  pl.restore = function () {
    pl.volume = +P.setting('volume'); if (!(pl.volume >= 0 && pl.volume <= 1)) pl.volume = 0.85;
    pl.shuffle = !!P.setting('shuffle'); pl.repeat = P.setting('repeat') || 'off';
    applyVolume(); RW.emit('player:mode');
    const q = (P.data.settings.queue || []).filter(i => lib.song(i)); const last = P.data.settings.last;
    if (q.length) { pl.queue = q; pl.orig = q.slice(); pl.index = Math.max(0, q.indexOf(last)); const s = pl.song(); if (s) { RW.emit('player:track', s); setMeta(s); } RW.emit('player:queue'); }
  };
  RW.on('setting:fx', () => { if (RW.fx && RW.fx.active() && !pl.graph && !pl.graphFailed && (pl.playing || pl.index >= 0)) ensureGraph(); applyRate(); });
  RW.on('setting:eq', applyEq); RW.on('setting:eqon', () => { if (P.setting('eqon') && !pl.graph) ensureGraph(); applyEq(); });
  RW.on('setting:crossfade', v => { if (v > 0 && !pl.graph) ensureGraph(); });
  RW.on('setting:quality', () => { if (pl.song() && active.id) { const at = pl.now(), was = pl.playing; active.load(active.id, at); if (was) doPlay(); } });
  RW.on('auth:lost', () => { pl.pause(); });
  addEventListener('pagehide', () => { try { persist.flush(); } catch (e) { /* */ } });
})();
