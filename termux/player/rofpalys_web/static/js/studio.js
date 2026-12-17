/* Rofpalys Web - Sound Studio: presets, tone and voice characters for the song that plays
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   RW.ui.studio() -> element           the studio (3 tabs: Presets | Tone | Voice) - used inside a modal (Now Playing) and as a page
   RW.ui.studioModal()                 opens it in a modal
   RW.views.studio(el, args, ctx)      the page  #/studio  (args[0] may be a tab: presets | tone | voice)
   The sound itself is made by RW.fx (fx.js); this file only draws the controls and writes the settings. */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, FX = RW.fx;
  const T = (k, v) => RW.t(k, v);
  const TABS = ['presets', 'tone', 'voice'];
  const EMOJI = { none: '🎤', alien: '👽', robot: '🤖', man: '🧔', woman: '👩', child: '🧒', monster: '👹', ghost: '👻', radio: '📻', megaphone: '📢', underwater: '🌊', echo: '🏟️' };
  const fmtDb = v => (v > 0 ? '+' : '') + (Math.round(v * 10) / 10) + ' dB';

  /** a labelled slider; returns the element with .set(value) */
  function slider(o) {
    const out = h('output', { class: 'fx-val' }), inp = h('input', { type: 'range', class: 'rng fx-range', min: o.min, max: o.max, step: o.step, value: o.value, 'aria-label': o.label });
    const paint = () => { const v = +inp.value; out.textContent = o.fmt(v); inp.style.setProperty('--p', ((v - o.min) / (o.max - o.min) * 100) + '%'); inp.style.setProperty('--z', ((o.zero - o.min) / (o.max - o.min) * 100) + '%'); };
    inp.addEventListener('input', () => { paint(); o.on(+inp.value); });
    inp.addEventListener('dblclick', () => { inp.value = o.zero; paint(); o.on(o.zero); });
    const box = h('div', { class: 'fx-slider' }, h('div.fx-lab', h('span', { text: o.label }), out), inp);
    box.set = v => { inp.value = v; paint(); };
    paint();
    return box;
  }
  const glyph = bars => '<svg viewBox="0 0 28 20" width="34" height="24" aria-hidden="true">' + bars.map((v, i) => { const hh = Math.round(v * 18 * 10) / 10; return '<rect x="' + (i * 4 + 0.5) + '" y="' + (19 - hh) + '" width="2.6" height="' + hh + '" rx="1.3"/>'; }).join('') + '</svg>';
  /** a few words about what a preset does, from its numbers */
  function caption(name) {
    const v = Object.assign({}, FX.DEFAULTS, FX.PRESET_VALUES[name] || {}), p = [];
    if (v.speed !== 1) p.push(v.speed + '×');
    if (v.bass) p.push(T('studio.bass') + ' ' + (v.bass > 0 ? '+' : '') + v.bass);
    if (v.mid > 1) p.push(T('studio.p_vocal') + ' +' + v.mid);
    if (v.treble > 1) p.push(T('studio.treble') + ' +' + v.treble);
    if (v.reverb) p.push(T('studio.reverb') + ' ' + v.reverb + '%');
    if (v.width !== 100) p.push(T('studio.width') + ' ' + v.width + '%');
    if (v.eight_d) p.push('8D');
    if (v.lofi) p.push('Lo-Fi');
    return p.slice(0, 2).join(' · ') || T('studio.flat');
  }

  ui.studio = function (opts) {
    opts = opts || {};
    const root = h('div', { class: 'studio' });
    let tab = opts.tab && TABS.includes(opts.tab) ? opts.tab : RW.lsGet('studio_tab', 'presets'); if (!TABS.includes(tab)) tab = 'presets';
    const body = h('div.studio-body'), tabs = h('div.chips.studio-tabs'), status = h('div.studio-status');
    const sliders = {}, tiles = {}, switches = {};
    let roomRow = null, tapeNote = null;
    const cfg = () => FX.get();
    const change = patch => { FX.set(Object.assign({ preset: 'custom' }, patch)); refresh(); };

    /* ---------------------------------------------------------- the top: switch, status, reset */
    const sw = ui.sw ? ui.sw(cfg().on, v => { FX.toggle(v); refresh(); }, T('studio.on')) : null;
    const resetBtn = h('button', { type: 'button', class: 'btn pill', text: T('studio.reset'), on: { click: () => { FX.reset(); refresh(); } } });
    const head = h('div.studio-head', h('div.studio-on', sw, h('div.studio-on-t', h('b', { text: T('studio.on') }), status)), resetBtn);

    /* ---------------------------------------------------------- tab: presets */
    function presetsTab() {
      const grid = h('div.fx-grid');
      FX.PRESETS.forEach((p, i) => {
        const t = h('button', { type: 'button', class: 'fx-tile', data: { p }, style: { '--h': (i * 47 + 150) % 360 }, 'aria-pressed': 'false', on: { click: () => { FX.preset(p); refresh(); } } },
          h('span', { class: 'fx-glyph', html: glyph(FX.glyph(p)) }), h('b', { text: T('studio.p_' + p) }), h('small', { text: caption(p) }));
        tiles[p] = t; grid.appendChild(t);
      });
      return grid;
    }
    /* ---------------------------------------------------------- tab: tone */
    function toneTab() {
      const c = cfg(), box = h('div.fx-tone');
      const add = (key, label, min, max, step, fmt, zero) => { const s = slider({ label, min, max, step, value: c[key], fmt, zero: zero === undefined ? 0 : zero, on: v => change({ [key]: v }) }); sliders[key] = s; return s; };
      const sw2 = (key, title, desc) => {
        const s = ui.sw(c[key], v => change({ [key]: v }), title); switches[key] = s;
        return h('div', { class: 'fx-sw' }, h('div.fx-sw-t', h('b', { text: title }), h('span', { text: desc })), s);
      };
      box.appendChild(h('h4.fx-h', { text: T('studio.sec_tone') }));
      box.appendChild(h('div.fx-sliders', add('bass', T('studio.bass'), -12, 15, 0.5, fmtDb), add('mid', T('studio.mid'), -12, 12, 0.5, fmtDb), add('treble', T('studio.treble'), -12, 12, 0.5, fmtDb), add('gain', T('studio.gain'), -12, 12, 0.5, fmtDb)));
      box.appendChild(h('h4.fx-h', { text: T('studio.sec_space') }));
      roomRow = h('div.chips.fx-rooms', FX.ROOMS.map(r => h('button', { type: 'button', class: 'chip', data: { r }, text: T('studio.room_' + r), on: { click: () => { FX.set({ room: r, preset: 'custom' }); refresh(); } } })));
      box.appendChild(h('div.fx-sliders', add('reverb', T('studio.reverb'), 0, 100, 1, v => v + '%'), roomRow, add('width', T('studio.width'), 0, 200, 1, v => v + '%', 100)));
      box.appendChild(h('h4.fx-h', { text: T('studio.sec_speed') }));
      const quick = h('div.chips.fx-quick', [0.5, 0.75, 0.85, 1, 1.25, 1.5, 2].map(x => h('button', { type: 'button', class: 'chip', data: { x }, text: x + '×', on: { click: () => change({ speed: x }) } })));
      box.appendChild(h('div.fx-sliders', add('speed', T('studio.speed'), 0.5, 2, 0.01, v => (Math.round(v * 100) / 100) + '×', 1), quick, add('pitch', T('studio.pitch'), -12, 12, 1, v => (v > 0 ? '+' : '') + v + ' st')));
      box.appendChild(sw2('tape', T('studio.tape'), T('studio.tape_d')));
      box.appendChild(h('h4.fx-h', { text: T('studio.sec_fx') }));
      box.appendChild(h('div.fx-sws', sw2('eight_d', T('studio.eight_d'), T('studio.eight_d_d')), sw2('lofi', T('studio.lofi'), T('studio.lofi_d')), sw2('night', T('studio.night'), T('studio.night_d'))));
      if (ui.eqPanel) box.appendChild(h('div.fx-eq', h('h4.fx-h', { text: T('studio.eq') }), ui.eqPanel()));
      return box;
    }
    /* ---------------------------------------------------------- tab: voice */
    function voiceTab() {
      const grid = h('div.fx-grid.voices');
      FX.VOICES.forEach((v, i) => {
        const t = h('button', { type: 'button', class: 'fx-tile voice', data: { v }, style: { '--h': (i * 31 + 20) % 360 }, 'aria-pressed': 'false', on: { click: () => { FX.voice(v); refresh(); } } },
          h('span', { class: 'fx-emoji', text: EMOJI[v], 'aria-hidden': 'true' }), h('b', { text: T('studio.v_' + v) }));
        tiles['v:' + v] = t; grid.appendChild(t);
      });
      return h('div.fx-voice', h('p.fx-note', { text: T('studio.voice_d') }), grid);
    }

    /* ---------------------------------------------------------- state -> screen */
    function refresh() {
      const c = cfg();
      if (sw) sw.set(c.on);
      root.classList.toggle('off', !c.on);
      const name = c.preset === 'custom' ? T('studio.p_custom') : T('studio.p_' + c.preset);
      const parts = [name]; if (c.voice !== 'none') parts.push(T('studio.v_' + c.voice));
      status.textContent = c.on ? parts.join(' · ') : T('studio.off');
      Object.keys(tiles).forEach(k => { const on = c.on && (k.startsWith('v:') ? c.voice === k.slice(2) : c.preset === k); tiles[k].classList.toggle('on', on); tiles[k].setAttribute('aria-pressed', String(on)); });
      Object.keys(sliders).forEach(k => sliders[k].set(c[k]));
      Object.keys(switches).forEach(k => switches[k].set(c[k]));
      if (roomRow) RW.$$('.chip', roomRow).forEach(b => b.classList.toggle('on', b.dataset.r === c.room));
      RW.$$('.fx-quick .chip', body).forEach(b => b.classList.toggle('on', +b.dataset.x === c.speed));
    }
    function drawTabs() {
      RW.clear(tabs);
      TABS.forEach(t => tabs.appendChild(ui.chip(T('studio.tab_' + t), t === tab, () => { if (t === tab) return; tab = t; RW.lsSet('studio_tab', t); draw(); })));
    }
    function draw() {
      drawTabs(); RW.clear(body);
      Object.keys(tiles).forEach(k => delete tiles[k]); Object.keys(sliders).forEach(k => delete sliders[k]); Object.keys(switches).forEach(k => delete switches[k]); roomRow = null;
      body.appendChild(tab === 'presets' ? presetsTab() : tab === 'tone' ? toneTab() : voiceTab());
      body.classList.remove('swap'); void body.offsetWidth; body.classList.add('swap');
      refresh();
    }
    root.append(head, tabs, body);
    if (!(window.AudioContext || window.webkitAudioContext)) root.appendChild(h('p.fx-note.warn', { text: T('studio.no_audio') }));
    else if (RW.isIOS) root.appendChild(h('p.fx-note', { text: T('eq.ios') }));
    root.appendChild(h('p.fx-note.fx-hint', { text: T('studio.hint') }));
    draw();
    return root;
  };

  ui.studioModal = function () {
    return ui.modal({ title: T('studio.title'), body: ui.studio(), cls: 'wide studio-modal', actions: [{ label: T('common.close'), primary: true }] });
  };

  RW.views.studio = function (el, args, ctx) {
    ctx.title(T('studio.title'));
    const wrap = h('div.v-studio', h('div.v-head', h('div.v-head-t', h('h1.page-title', { text: T('studio.title') }), h('div.v-sub', { text: T('studio.sub') }))), ui.studio({ tab: args && args[0] }));
    el.appendChild(wrap);
  };
})();
