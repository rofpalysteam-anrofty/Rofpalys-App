/* Rofpalys Web - Settings page + the two small tools it shares with the player: ui.sleepMenu(anchor) and ui.eqPanel()
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   RW.views.settings(el, args, ctx)   args[0] may be a section: general | playback | eq | visual | lyrics | privacy | account | about
   RW.ui.sleepMenu(anchor)            sleep timer menu (off / 15 / 30 / 45 / 60 min / end of song)
   RW.ui.eqPanel() -> element         10-band equaliser: presets, on/off, draggable bands, live response curve */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, P = RW.profile, PL = RW.player;
  const T = (k, v) => RW.t(k, v);

  const THEMES = [
    { id: 'laut', name: 'Laut', bg: '#0b2a30', panel: '#143f47', acc: '#ffb32a', txt: '#eef3ec', dim: '#8db3b0' },
    { id: 'aurora', name: 'Aurora', bg: '#0b0d22', panel: '#232744', acc: '#8aa4ff', txt: '#f4f6ff', dim: '#a5adc6' },
    { id: 'modern', name: 'Modern', bg: '#0a0b0d', panel: '#1b1f25', acc: '#1fb67a', txt: '#f1f4f8', dim: '#8e99aa' },
    { id: 'classic', name: 'Classic', bg: '#0b0705', panel: '#261811', acc: '#a96f3a', txt: '#ead9bd', dim: '#8a7660' },
    { id: 'cyberpunk', name: 'Cyberpunk', bg: '#07040f', panel: '#1b1033', acc: '#ff2bd6', txt: '#e8f6ff', dim: '#9a88dc' },
  ];
  const QUALITIES = [['orig', 'settings.q_orig', 'settings.q_orig_d'], ['high', 'settings.q_high', 'settings.q_high_d'], ['normal', 'settings.q_normal', 'settings.q_normal_d'], ['low', 'settings.q_low', 'settings.q_low_d']];
  const VIS = ['bars', 'wave', 'ring', 'off'];
  const SVGNS = 'http://www.w3.org/2000/svg';

  /* ================================================================ small controls */
  /** on / off switch: sw(value, onChange) -> button */
  function sw(value, on, label) {
    const b = h('button', { type: 'button', class: 'switch', role: 'switch', 'aria-checked': String(!!value), 'aria-label': label || '' }, h('i'));
    b.addEventListener('click', () => { const v = b.getAttribute('aria-checked') !== 'true'; b.setAttribute('aria-checked', String(v)); on(v); });
    b.set = v => b.setAttribute('aria-checked', String(!!v));
    return b;
  }
  /** segmented control: seg([[value, label]], current, onChange) */
  function seg(opts, cur, on) {
    const box = h('div', { class: 'seg', role: 'radiogroup' });
    opts.forEach(([v, label]) => box.appendChild(h('button', { type: 'button', role: 'radio', class: 'seg-b' + (v === cur ? ' on' : ''), 'aria-checked': String(v === cur), text: label, data: { v: String(v) },
      on: { click: () => { RW.$$('.seg-b', box).forEach(x => { const m = x.dataset.v === String(v); x.classList.toggle('on', m); x.setAttribute('aria-checked', String(m)); }); on(v); } } })));
    return box;
  }
  function row(title, desc, control, cls) {
    return h('div', { class: 'set-row' + (cls ? ' ' + cls : '') }, h('div.set-l', h('b', { text: title }), desc ? h('span', { text: desc }) : null), control ? h('div.set-r', control) : null);
  }
  /** Android app only: may Rofpalys show its media card (lock screen, quick panel, "Output media")? That needs the notification permission. */
  function mediaControlsRow() {
    const A = window.RofpalysApp;
    if (!(RW.appenv && RW.appenv.inApp) || !A || typeof A.notifyAllowed !== 'function') return null;
    let on = false;
    try { on = !!A.notifyAllowed(); } catch (e) { return null; }
    const status = h('span', { class: 'set-state' + (on ? ' on' : ''), text: T(on ? 'settings.notif_on' : 'settings.notif_off') });
    const open = typeof A.openNotifySettings === 'function' && !on ? h('button', { type: 'button', class: 'btn pill', text: T('settings.notif_open'), on: { click: () => { try { A.openNotifySettings(); } catch (e) { /* old app */ } } } }) : null;
    return row(T('settings.notif'), T('settings.notif_d'), h('div.set-inline', status, open));
  }
  /** Android app only (the page asks the app; an older app has no such methods and the rows are simply not shown):
   *  1. may the app ignore battery saving, so that the music is not stopped in the background (Samsung, Xiaomi ...)?  2. the notes the app keeps when something went wrong. */
  function healthRows() {
    const A = window.RofpalysApp;
    if (!(RW.appenv && RW.appenv.inApp) || !A) return [];
    const rows = [];
    if (typeof A.batteryFree === 'function' && typeof A.batteryAsk === 'function') {
      let free = true; try { free = !!A.batteryFree(); } catch (e) { free = true; }
      const status = h('span', { class: 'set-state' + (free ? ' on' : ''), text: T(free ? 'settings.battery_on' : 'settings.battery_off') });
      const ask = h('button', { type: 'button', class: 'btn pill', text: T('settings.battery_ask'), hidden: free, on: { click: () => { try { A.batteryAsk(); } catch (e) { /* old app */ } } } });
      const again = () => { try { const f = !!A.batteryFree(); status.textContent = T(f ? 'settings.battery_on' : 'settings.battery_off'); status.classList.toggle('on', f); ask.hidden = f; } catch (e) { /* ignore */ } };
      document.addEventListener('visibilitychange', () => { if (!document.hidden) again(); });
      rows.push(row(T('settings.battery'), T('settings.battery_d'), h('div.set-inline', status, ask)));
    }
    if (typeof A.problems === 'function') {
      const pre = h('pre', { class: 'set-log', hidden: true });
      const text = () => { try { return String(A.problems() || '').trim(); } catch (e) { return ''; } };
      const show = h('button', { type: 'button', class: 'btn pill', text: T('settings.p_show'), on: { click: () => { const t = text(); pre.textContent = t || T('settings.p_none'); pre.hidden = !pre.hidden; } } });
      const copy = h('button', { type: 'button', class: 'btn pill', text: T('settings.p_copy'), on: { click: async () => {
        const t = text(); if (!t) { ui.toast(T('settings.p_none')); return; }
        try { await navigator.clipboard.writeText(t); ui.toast(T('settings.p_copied')); } catch (e) { pre.textContent = t; pre.hidden = false; }
      } } });
      const clear = h('button', { type: 'button', class: 'btn pill', text: T('settings.p_clear'), on: { click: () => { try { A.clearProblems(); } catch (e) { /* old app */ } pre.textContent = T('settings.p_none'); } } });
      rows.push(h('div', { class: 'set-row col' }, h('div.set-l', h('b', { text: T('settings.problems') }), h('span', { text: T('settings.problems_d') })), h('div.set-inline', show, copy, clear), pre));
    }
    return rows;
  }
  function card(...kids) { return h('div.set-card', kids.filter(Boolean)); }
  function section(id, icon, title, ...kids) {
    return h('section', { class: 'set-sec', id: 'set-' + id, data: { s: id } }, h('h2.set-h', h('span', { html: RW.icon(icon, 22) }), h('b', { text: title })), ...kids);
  }

  /* ================================================================ sleep timer menu */
  ui.sleepMenu = function (anchor) {
    const left = PL.sleepLeft(), active = left > 0 || PL.sleepTrack;
    const items = [];
    if (active) items.push({ label: T('sleep.cancel') + (left > 0 ? ' · ' + T('sleep.left', { n: Math.ceil(left / 60) }) : ''), icon: 'close', danger: true, on: () => PL.setSleep(0) }, '-');
    [15, 30, 45, 60].forEach(n => items.push({ label: T('sleep.min', { n }), icon: 'moon', on: () => PL.setSleep(n) }));
    items.push({ label: T('sleep.track_end'), icon: 'moon', check: PL.sleepTrack, on: () => PL.setSleep('track') });
    return ui.menu(items, { anchor, title: T('np.sleep'), right: true });
  };

  ui.sw = sw; ui.seg = seg;                                     // shared with the Sound Studio

  /* ================================================================ equaliser panel */
  const EQ_MIN = -12, EQ_MAX = 12;
  const freqLabel = f => f >= 1000 ? (f / 1000) + 'k' : String(f);
  ui.eqPanel = function () {
    const bands = (P.setting('eq') || []).slice(0, 10); while (bands.length < 10) bands.push(0);
    const root = h('div.eq');
    const curve = h('canvas.eq-curve', { 'aria-hidden': 'true', width: 600, height: 120 });
    const on = sw(P.setting('eqon'), v => { P.set('eqon', v); root.classList.toggle('off', !v); }, T('eq.on'));
    root.classList.toggle('off', !P.setting('eqon'));
    const presetRow = h('div.chips.eq-presets');
    const names = { flat: 'eq.p_flat', bass: 'eq.p_bass', treble: 'eq.p_treble', vocal: 'eq.p_vocal', rock: 'eq.p_rock', pop: 'eq.p_pop', electronic: 'eq.p_electronic', acoustic: 'eq.p_acoustic' };
    const els = [];
    const same = (a, b) => a.every((v, i) => v === b[i]);
    function markPresets() { RW.$$('.chip', presetRow).forEach(c => c.classList.toggle('on', same(bands, PL.EQ_PRESETS[c.dataset.p]))); }
    function commit(quiet) { P.set('eq', bands.slice(), quiet); draw(); markPresets(); }
    function setBand(i, v) {
      v = Math.round(RW.clamp(v, EQ_MIN, EQ_MAX)); if (bands[i] === v) return;
      bands[i] = v; paintBand(i); commit(false);
      if (!P.setting('eqon')) { on.set(true); P.set('eqon', true); root.classList.remove('off'); }
    }
    function paintBand(i) {
      const e = els[i], v = bands[i], pct = (EQ_MAX - v) / (EQ_MAX - EQ_MIN) * 100;
      e.thumb.style.top = pct + '%';
      const a = Math.min(50, pct), b = Math.max(50, pct); e.fill.style.top = a + '%'; e.fill.style.height = (b - a) + '%';
      e.val.textContent = (v > 0 ? '+' : '') + v; e.track.setAttribute('aria-valuenow', v); e.band.classList.toggle('pos', v > 0); e.band.classList.toggle('neg', v < 0);
    }
    Object.entries(names).forEach(([k, key]) => presetRow.appendChild(h('button', { type: 'button', class: 'chip', data: { p: k }, text: T(key), on: { click: () => { PL.EQ_PRESETS[k].forEach((v, i) => { bands[i] = v; paintBand(i); }); if (!P.setting('eqon')) { on.set(true); P.set('eqon', true); root.classList.remove('off'); } commit(false); } } })));
    const grid = h('div.eq-bands');
    PL.EQ_FREQS.forEach((f, i) => {
      const track = h('div', { class: 'eq-track', role: 'slider', tabindex: 0, 'aria-label': freqLabel(f) + ' Hz', 'aria-valuemin': EQ_MIN, 'aria-valuemax': EQ_MAX, 'aria-valuenow': 0 });
      const fill = h('i.eq-fill'), thumb = h('i.eq-thumb'), val = h('span.eq-val', { text: '0' });
      track.append(h('i.eq-zero'), fill, thumb);
      const band = h('div.eq-band', val, track, h('span.eq-f', { text: freqLabel(f) }));
      els.push({ band, track, fill, thumb, val });
      const fromY = e => { const r = track.getBoundingClientRect(); return EQ_MAX - RW.clamp((e.clientY - r.top) / r.height, 0, 1) * (EQ_MAX - EQ_MIN); };
      track.addEventListener('pointerdown', e => { track.setPointerCapture(e.pointerId); track.classList.add('drag'); setBand(i, fromY(e)); e.preventDefault(); });
      track.addEventListener('pointermove', e => { if (track.classList.contains('drag')) setBand(i, fromY(e)); });
      const end = () => track.classList.remove('drag'); track.addEventListener('pointerup', end); track.addEventListener('pointercancel', end);
      track.addEventListener('dblclick', () => setBand(i, 0));
      track.addEventListener('keydown', e => {
        const k = e.key; let v = bands[i];
        if (k === 'ArrowUp' || k === 'ArrowRight') v += 1; else if (k === 'ArrowDown' || k === 'ArrowLeft') v -= 1; else if (k === 'PageUp') v += 3; else if (k === 'PageDown') v -= 3; else if (k === 'Home') v = EQ_MAX; else if (k === 'End') v = EQ_MIN; else if (k === '0') v = 0; else return;
        e.preventDefault(); setBand(i, v);
      });
      grid.appendChild(band);
    });
    const scale = h('div.eq-scale', h('span', { text: '+12 dB' }), h('span', { text: '0' }), h('span', { text: '-12 dB' }));
    const reset = h('button', { type: 'button', class: 'btn pill', text: T('eq.reset'), on: { click: () => { PL.EQ_PRESETS.flat.forEach((v, i) => { bands[i] = v; paintBand(i); }); commit(false); } } });
    function draw() {
      const g = curve.getContext('2d'), W = curve.width, H = curve.height; g.clearRect(0, 0, W, H);
      const cs = getComputedStyle(document.documentElement), acc = cs.getPropertyValue('--accent').trim() || '#1fb67a', grid2 = cs.getPropertyValue('--grid').trim() || '#333';
      g.strokeStyle = grid2; g.lineWidth = 1; g.setLineDash([4, 5]); g.beginPath(); g.moveTo(0, H / 2); g.lineTo(W, H / 2); g.stroke(); g.setLineDash([]);
      const pts = bands.map((v, i) => [(i + 0.5) / 10 * W, H / 2 - v / 12 * (H / 2 - 10)]);
      const sm = x => { // smooth (cosine) interpolation between band centres
        if (x <= pts[0][0]) return pts[0][1]; if (x >= pts[9][0]) return pts[9][1];
        const k = Math.min(8, Math.floor((x - pts[0][0]) / (pts[1][0] - pts[0][0]))), t = (x - pts[k][0]) / (pts[k + 1][0] - pts[k][0]), s = (1 - Math.cos(t * Math.PI)) / 2;
        return pts[k][1] * (1 - s) + pts[k + 1][1] * s;
      };
      g.beginPath(); g.moveTo(0, sm(0)); for (let x = 0; x <= W; x += 4) g.lineTo(x, sm(x));
      g.lineWidth = 3; g.lineJoin = 'round'; g.strokeStyle = acc; g.shadowColor = acc; g.shadowBlur = 12; g.stroke(); g.shadowBlur = 0;
      g.lineTo(W, H); g.lineTo(0, H); g.closePath(); const fg = g.createLinearGradient(0, 0, 0, H); fg.addColorStop(0, acc); fg.addColorStop(1, 'transparent'); g.globalAlpha = .18; g.fillStyle = fg; g.fill(); g.globalAlpha = 1;
      pts.forEach(p => { g.beginPath(); g.arc(p[0], p[1], 3.5, 0, 6.3); g.fillStyle = acc; g.fill(); });
    }
    root.append(h('div.eq-head', h('div.eq-on', on, h('b', { text: T('eq.on') })), reset), presetRow, curve, h('div.eq-main', scale, grid));
    if (RW.isIOS) root.appendChild(h('p.eq-note', { text: T('eq.ios') }));
    bands.forEach((_, i) => paintBand(i)); markPresets();
    requestAnimationFrame(draw); const ro = new ResizeObserver(() => { const w = Math.round(curve.clientWidth * Math.min(2, devicePixelRatio || 1)), hh = Math.round(curve.clientHeight * Math.min(2, devicePixelRatio || 1)); if (w && (curve.width !== w || curve.height !== hh)) { curve.width = w; curve.height = hh; draw(); } }); ro.observe(curve);
    const off1 = RW.on('setting:theme', () => setTimeout(draw, 80)), off2 = RW.on('setting:accent', () => setTimeout(draw, 80));
    const mo = new MutationObserver(() => { if (!root.isConnected) { ro.disconnect(); mo.disconnect(); off1(); off2(); } }); mo.observe(document.body, { childList: true, subtree: true });
    return root;
  };

  /* ================================================================ small drawn previews */
  function themePreview(t) {
    const b = h('button', { type: 'button', class: 'set-theme' + ((P.setting('theme') || 'laut') === t.id ? ' on' : ''), role: 'radio', 'aria-checked': String((P.setting('theme') || 'laut') === t.id), 'aria-label': t.name, data: { t: t.id },
      style: { '--pb': t.bg, '--pp': t.panel, '--pa': t.acc, '--pt': t.txt, '--pd': t.dim } },
    h('div.stp', h('i.stp-side'), h('div.stp-main', h('i.stp-hero'), h('i.stp-row'), h('i.stp-row.s'), h('i.stp-row'), h('i.stp-play'))),
    h('div.set-theme-n', h('b', { text: t.name }), h('span', { html: RW.icon('check', 16) })));
    b.addEventListener('click', () => { P.set('theme', t.id); RW.applyLook(); RW.$$('.set-theme').forEach(x => { const m = x.dataset.t === t.id; x.classList.toggle('on', m); x.setAttribute('aria-checked', String(m)); }); });
    return b;
  }
  function visPreview(mode) {
    const s = document.createElementNS(SVGNS, 'svg'); s.setAttribute('viewBox', '0 0 80 44'); s.setAttribute('class', 'vis-svg'); s.setAttribute('aria-hidden', 'true');
    const add = (tag, at) => { const e = document.createElementNS(SVGNS, tag); Object.keys(at).forEach(k => e.setAttribute(k, at[k])); s.appendChild(e); return e; };
    if (mode === 'bars') { for (let i = 0; i < 14; i++) { const hh = 6 + Math.abs(Math.sin(i * 1.3) * 22) + (i % 3) * 3; add('rect', { x: 3 + i * 5.4, y: 42 - hh, width: 3.4, height: hh, rx: 1.7, fill: 'currentColor', class: 'vb', style: 'animation-delay:' + (-i * 0.11).toFixed(2) + 's' }); } }
    else if (mode === 'wave') { add('path', { d: 'M2 22 C 14 4, 22 40, 34 22 S 56 6, 78 22', fill: 'none', stroke: 'currentColor', 'stroke-width': 3, 'stroke-linecap': 'round', class: 'vw' }); add('path', { d: 'M2 22 C 14 36, 22 8, 34 22 S 56 38, 78 22', fill: 'none', stroke: 'currentColor', 'stroke-width': 1.6, opacity: .45, class: 'vw2' }); }
    else if (mode === 'ring') { add('circle', { cx: 40, cy: 22, r: 9, fill: 'currentColor', opacity: .3 }); for (let i = 0; i < 28; i++) { const a = i / 28 * 6.2832, l = 3 + Math.abs(Math.sin(i * 1.7)) * 5; add('line', { x1: 40 + Math.cos(a) * 13, y1: 22 + Math.sin(a) * 13, x2: 40 + Math.cos(a) * (13 + l), y2: 22 + Math.sin(a) * (13 + l), stroke: 'currentColor', 'stroke-width': 1.8, 'stroke-linecap': 'round' }); } }
    else { add('rect', { x: 26, y: 20, width: 28, height: 4, rx: 2, fill: 'currentColor', opacity: .4 }); }
    return s;
  }

  /* ================================================================ the page */
  RW.views.settings = async function (el, args, ctx) {
    ctx.title(T('nav.settings'));
    try { const inf = await RW.api.get('/api/info'); if (inf && inf.ok) RW.state.info = inf; } catch (e) { /* the page works without it */ }
    if (ctx.destroyed) return;
    const info = () => RW.state.info || {};
    const page = h('div.v-settings');
    page.appendChild(h('div.v-head', h('div.v-head-t', h('h1.page-title', { text: T('nav.settings') }))));
    const nav = h('div.chips.set-nav');
    const secs = [];
    const add = (id, icon, titleKey, ...kids) => { secs.push([id, titleKey]); page.appendChild(section(id, icon, T(titleKey), ...kids)); };

    /* ---- general */
    const langBtn = h('button', { type: 'button', class: 'btn pill', on: { click: e => ui.menu(Object.entries(RW.i18n.langs).map(([c, n]) => ({ label: n, check: c === RW.i18n.lang, on: async () => { P.set('lang', c); await RW.setLang(c); } })), { anchor: e.currentTarget, right: true, title: T('settings.language') }) } },
      h('span', { html: RW.icon('globe', 18) }), h('span', { text: RW.i18n.langs[RW.i18n.lang] || RW.i18n.lang }));
    const themes = h('div.set-themes', { role: 'radiogroup', 'aria-label': T('settings.theme') }, THEMES.map(themePreview));
    const accentSeg = seg([['cover', T('settings.accent_cover')], ['theme', T('settings.accent_theme')]], RW.accentMode(), v => { P.set('accent', v); RW.applyLook(); });
    add('general', 'settings', 'settings.general',
      card(row(T('settings.language'), T('settings.language_d'), langBtn),
        h('div.set-row.col', h('div.set-l', h('b', { text: T('settings.theme') }), h('span', { text: T('settings.theme_d') })), themes),
        row(T('settings.accent'), T('settings.accent_d'), accentSeg),
        row(T('settings.motion'), T('settings.motion_d'), sw(P.setting('motion') !== false, v => { P.set('motion', v); RW.applyLook(); }, T('settings.motion'))),
        row(T('settings.disc'), T('settings.disc_d'), sw(P.setting('disc') !== false, v => { P.set('disc', v); RW.applyLook(); }, T('settings.disc'))),
        RW.setLite ? row(T('settings.lite'), T('settings.lite_d'), sw(RW.liteOn(), v => RW.setLite(v), T('settings.lite'))) : null,
        mediaControlsRow(), ...healthRows()));

    /* ---- playback */
    const qDesc = h('p.set-hint');
    const qOpts = h('div.set-qual', { role: 'radiogroup', 'aria-label': T('settings.quality') });
    const curQ = () => P.setting('quality') || 'orig';
    const showQ = () => { const q = QUALITIES.find(x => x[0] === curQ()) || QUALITIES[0]; qDesc.textContent = T(q[2]) + (curQ() !== 'orig' && info().stream && !info().stream.convert ? ' · ' + T('settings.q_noconv') : ''); };
    QUALITIES.forEach(([id, k, d]) => qOpts.appendChild(h('button', { type: 'button', role: 'radio', class: 'set-q' + (curQ() === id ? ' on' : ''), 'aria-checked': String(curQ() === id), data: { q: id },
      on: { click: () => { P.set('quality', id); RW.$$('.set-q', qOpts).forEach(x => { const m = x.dataset.q === id; x.classList.toggle('on', m); x.setAttribute('aria-checked', String(m)); }); showQ(); } } },
    h('b', { text: T(k) }), h('span', { text: T(d) }), h('i', { html: RW.icon('check', 16) }))));
    showQ();
    const xf = +P.setting('crossfade') || 0;
    const xfVal = h('span.set-val', { text: xf ? T('settings.seconds', { n: xf }) : T('settings.off') });
    const xfRange = h('input', { class: 'rng', type: 'range', min: 0, max: 12, step: 1, value: xf, 'aria-label': T('settings.crossfade') });
    const xfPaint = () => xfRange.style.setProperty('--p', (xfRange.value / 12 * 100) + '%'); xfPaint();
    xfRange.addEventListener('input', () => { xfPaint(); const v = +xfRange.value; xfVal.textContent = v ? T('settings.seconds', { n: v }) : T('settings.off'); P.set('crossfade', v); });
    const sleepBtn = h('button', { type: 'button', class: 'btn pill', on: { click: e => ui.sleepMenu(e.currentTarget) } }, h('span', { html: RW.icon('moon', 18) }), h('span', { text: T('np.sleep') }));
    add('playback', 'play', 'settings.playback',
      card(h('div.set-row.col', h('div.set-l', h('b', { text: T('settings.quality') }), h('span', { text: T('settings.quality_d') })), qOpts, qDesc),
        row(T('settings.autoplay'), T('settings.autoplay_d'), sw(P.setting('autoplay') !== false, v => P.set('autoplay', v), T('settings.autoplay'))),
        h('div.set-row', h('div.set-l', h('b', { text: T('settings.crossfade') }), h('span', { text: T('settings.crossfade_d') + (RW.isIOS ? ' · ' + T('eq.ios') : '') })), h('div.set-r.set-slider', xfRange, xfVal)),
        row(T('np.sleep'), T('settings.sleep_d'), sleepBtn)));

    /* ---- equaliser */
    add('eq', 'mixer', 'studio.title', card(h('div.set-eq', ui.studio ? ui.studio() : ui.eqPanel())));

    /* ---- visual */
    const visRow = h('div.set-vis', { role: 'radiogroup', 'aria-label': T('np.vis') });
    VIS.forEach(m => visRow.appendChild(h('button', { type: 'button', role: 'radio', class: 'set-vis-b' + ((P.setting('vis') || 'bars') === m ? ' on' : ''), 'aria-checked': String((P.setting('vis') || 'bars') === m), data: { m },
      on: { click: () => { P.set('vis', m); RW.$$('.set-vis-b', visRow).forEach(x => { const on = x.dataset.m === m; x.classList.toggle('on', on); x.setAttribute('aria-checked', String(on)); }); } } }, visPreview(m), h('b', { text: T('vis.' + m) }))));
    add('visual', 'wave', 'settings.visual', card(h('div.set-row.col', h('div.set-l', h('b', { text: T('np.vis') }), h('span', { text: T('settings.vis_d') })), visRow)));

    /* ---- lyrics */
    const lySample = h('div.set-ly', { data: { size: P.setting('lyrics_size') || 'm' } }, h('div', { text: T('settings.ly_sample1') }), h('div.on', { text: T('settings.ly_sample2') }), h('div', { text: T('settings.ly_sample3') }));
    add('lyrics', 'lyrics', 'player.lyrics',
      card(row(T('lyrics.size'), T('settings.ly_size_d'), seg([['s', T('settings.small')], ['m', T('settings.medium')], ['l', T('settings.large')]], P.setting('lyrics_size') || 'm', v => { P.set('lyrics_size', v); lySample.dataset.size = v; })),
        h('div.set-row.col', lySample),
        info().lyrics === false ? h('p.set-hint', { text: T('settings.ly_off') }) : null));

    /* ---- privacy */
    add('privacy', 'shield', 'settings.privacy',
      card(row(T('settings.share'), T('settings.share_d'), sw(P.setting('share') !== false, v => P.set('share', v), T('settings.share'))),
        row(T('settings.https'), info().https ? T('settings.https_on') : T('settings.https_off'), h('span', { class: 'set-tag ' + (info().https ? 'ok' : 'warn'), text: info().https ? 'HTTPS' : 'HTTP' }))));

    /* ---- account + library + about */
    const me = RW.state.user || {};
    const acctRows = RW.acct && RW.state.session && RW.state.session.accounts ? RW.acct.settingsCard(me, card, row, T)
      : [h('div.set-row', h('div.set-l.who', h('div.avatar.big', { text: (me.name || '?').slice(0, 1) }), h('div', h('b', { text: me.name || '' }), h('span', { text: T('settings.account_d') }))), h('div.set-r', h('button', { type: 'button', class: 'btn pill danger', on: { click: () => RW.logout() } }, h('span', { html: RW.icon('logout', 18) }), h('span', { text: T('menu.logout') }))))];
    const appRow = RW.state.session && RW.state.session.apk && RW.acct && !(RW.appenv && RW.appenv.inApp)
      ? row(T('app.nav'), T('app.sub'), h('button', { type: 'button', class: 'btn pill', on: { click: () => RW.go('#/app') } }, h('span', { html: RW.icon('download', 18) }), h('span', { text: T('app.download') }))) : null;
    add('account', 'user', 'settings.account',
      card(...acctRows, appRow,
        row(T('settings.library'), T('settings.library_d', { n: RW.lib.songs.length }))));
    const i = info();
    const facts = h('dl.set-facts');
    const fact = (k, v) => { if (v == null || v === '') return; facts.append(h('dt', { text: k }), h('dd', { text: String(v) })); };
    fact(T('settings.v_version'), i.version ? 'Rofpalys Web ' + i.version : ''); fact(T('settings.v_server'), i.host); fact(T('settings.v_songs'), i.songs);
    (i.servers || []).forEach(x => { if ((i.servers || []).length > 1) fact(T('servers.server_n', { n: x.role }), (x.self ? T('servers.this') + ' · ' : '') + (x.online ? T('servers.online') : T('servers.offline'))); });
    fact(T('settings.v_transcode'), i.stream ? (i.stream.convert ? (i.stream.format || '').toUpperCase() : T('settings.off')) : ''); fact(T('settings.v_listeners'), i.listeners);
    const kb = h('button', { type: 'button', class: 'btn pill', on: { click: () => RW.showShortcuts() } }, h('span', { html: RW.icon('keyboard', 18) }), h('span', { text: T('menu.shortcuts') }));
    add('about', 'info', 'settings.about', card(h('div.set-row.col', facts), RW.updateRow ? RW.updateRow(row) : null, row(T('menu.shortcuts'), T('settings.shortcuts_d'), kb)));
    page.appendChild(h('p.set-copy', { text: 'Rofpalys · rofpalys-nagiryu · GPL-3.0-or-later' }));

    secs.forEach(([id, k]) => nav.appendChild(h('button', { type: 'button', class: 'chip', data: { s: id }, text: T(k), on: { click: () => { const t = page.querySelector('#set-' + id); if (t) t.scrollIntoView({ behavior: RW.reduceMotion() ? 'auto' : 'smooth', block: 'start' }); } } })));
    page.insertBefore(nav, page.children[1]);
    el.appendChild(page);

    /* the chip of the section on screen is highlighted */
    const main = RW.$('.main');
    if ('IntersectionObserver' in window && main) {
      const io = new IntersectionObserver(es => { es.forEach(e => { if (e.isIntersecting) { RW.$$('.chip', nav).forEach(c => c.classList.toggle('on', c.dataset.s === e.target.dataset.s)); } }); }, { root: main, rootMargin: '-90px 0px -65% 0px' });
      RW.$$('.set-sec', page).forEach(s => io.observe(s));
      const stop = new MutationObserver(() => { if (!page.isConnected) { io.disconnect(); stop.disconnect(); } }); stop.observe(el.parentNode || document.body, { childList: true, subtree: true });
    }
    const want = args && args[0]; if (want) setTimeout(() => { const t = page.querySelector('#set-' + want); if (t) t.scrollIntoView({ block: 'start' }); }, 60);
  };
})();
