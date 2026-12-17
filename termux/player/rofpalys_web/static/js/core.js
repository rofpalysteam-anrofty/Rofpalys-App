/* Rofpalys Web - core: DOM helper, icons, events, language, API, small UI parts (menu, modal, toast ...)
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Everything lives in the one global object RW. No framework, no CDN. Build DOM with RW.h() (text is always textContent) - never put file names into innerHTML. */
(function () {
  'use strict';
  const RW = window.RW = { version: '5.19.0', state: { user: null, info: {} }, ui: {}, views: {}, np: null };

  /* ---------------------------------------------------------------- small helpers */
  const $ = RW.$ = (s, el) => (el || document).querySelector(s);
  const $$ = RW.$$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const SVGNS = 'http://www.w3.org/2000/svg';

  /** h('div.card#id', {class:'x', text:'..', on:{click:fn}, style:{...}|'..', data:{id:1}, attrs..}, child, 'text', [children]) */
  RW.h = function h(tag, attrs, ...kids) {
    let cls = '', id = '';
    const m = /^([a-zA-Z][\w-]*)?((?:[.#][\w-]+)*)$/.exec(tag) || [];
    const el = document.createElement(m[1] || 'div');
    (m[2] || '').replace(/([.#])([\w-]+)/g, (_, k, v) => { if (k === '.') cls += ' ' + v; else id = v; });
    if (id) el.id = id;
    if (attrs && (typeof attrs !== 'object' || attrs.nodeType || Array.isArray(attrs) || attrs instanceof Node)) { kids.unshift(attrs); attrs = null; }
    if (attrs) {
      for (const k in attrs) {
        const v = attrs[k];
        if (v == null || v === false) continue;
        if (k === 'class') cls += ' ' + v;
        else if (k === 'text') el.textContent = v;
        else if (k === 'html') el.innerHTML = v;                 // trusted markup only (icons)
        else if (k === 'on') for (const ev in v) el.addEventListener(ev, v[ev]);
        else if (k === 'style') { if (typeof v === 'string') el.style.cssText = v; else for (const p in v) { if (p.startsWith('--')) el.style.setProperty(p, v[p]); else el.style[p] = v[p]; } }
        else if (k === 'data') for (const d in v) el.dataset[d] = v[d];
        else if (v === true) el.setAttribute(k, '');
        else el.setAttribute(k, v);
      }
    }
    if (cls.trim()) el.className = cls.trim();
    (function add(list) {
      for (const k of list) {
        if (k == null || k === false) continue;
        if (Array.isArray(k)) add(k);
        else el.appendChild(k.nodeType ? k : document.createTextNode(String(k)));
      }
    })(kids);
    return el;
  };
  const h = RW.h;
  RW.esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  RW.clear = el => { while (el.firstChild) el.removeChild(el.firstChild); return el; };
  RW.clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  RW.raf = () => new Promise(r => requestAnimationFrame(() => r()));
  RW.sleep = ms => new Promise(r => setTimeout(r, ms));
  RW.debounce = (fn, ms) => { let t; const f = (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; f.flush = (...a) => { clearTimeout(t); fn(...a); }; return f; };
  RW.throttle = (fn, ms) => { let last = 0, t; return (...a) => { const now = Date.now(); if (now - last >= ms) { last = now; fn(...a); } else { clearTimeout(t); t = setTimeout(() => { last = Date.now(); fn(...a); }, ms - (now - last)); } }; };
  RW.norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  RW.isIOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  RW.isTouch = matchMedia('(pointer: coarse)').matches;
  RW.isMobile = () => matchMedia('(max-width: 859px)').matches;
  RW.reduceMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches || (RW.profile && RW.profile.setting('motion') === false);
  RW.lsGet = (k, d) => { try { const v = localStorage.getItem('rfp_' + k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } };
  RW.lsSet = (k, v) => { try { localStorage.setItem('rfp_' + k, JSON.stringify(v)); } catch (e) { /* private window */ } };

  /* ---------------------------------------------------------------- events */
  const handlers = {};
  RW.on = (ev, fn) => { (handlers[ev] = handlers[ev] || new Set()).add(fn); return () => handlers[ev].delete(fn); };
  RW.emit = (ev, a, b) => { (handlers[ev] || []).forEach(fn => { try { fn(a, b); } catch (e) { console.error('[RW] handler', ev, e); } }); };

  /* ---------------------------------------------------------------- icons: RW.icon('play', 20) -> markup string; RW.iconEl('play', 20) -> element */
  const I = {
    play: '<path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/>',
    pause: '<rect x="6" y="5" width="4.2" height="14" rx="1.2"/><rect x="13.8" y="5" width="4.2" height="14" rx="1.2"/>',
    next: '<path d="M6 5.6v12.8a.8.8 0 0 0 1.25.66l8.6-6.4a.8.8 0 0 0 0-1.32l-8.6-6.4A.8.8 0 0 0 6 5.6z"/><rect x="16.5" y="5" width="2.4" height="14" rx="1"/>',
    prev: '<path d="M18 5.6v12.8a.8.8 0 0 1-1.25.66l-8.6-6.4a.8.8 0 0 1 0-1.32l8.6-6.4A.8.8 0 0 1 18 5.6z"/><rect x="5.1" y="5" width="2.4" height="14" rx="1"/>',
    shuffle: '<path d="M16 3h5v5"/><path d="M4 20 21 3"/><path d="M21 16v5h-5"/><path d="M15 15l6 6"/><path d="M4 4l5 5"/>',
    repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
    'repeat-one': '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/><path d="M11 10h1v4"/>',
    heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
    library: '<path d="M4 4v16"/><path d="M9 4v16"/><path d="m14.5 5.2 5.2 14.6"/>',
    queue: '<path d="M3 6h13"/><path d="M3 12h13"/><path d="M3 18h8"/><path d="M17 14l4 3-4 3z"/>',
    lyrics: '<path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M8 8h8"/><path d="M8 12h5"/>',
    mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
    volume: '<path d="M11 5 6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.5 5.5a9 9 0 0 1 0 13"/>',
    'volume-low': '<path d="M11 5 6 9H3v6h3l5 4z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/>',
    mute: '<path d="M11 5 6 9H3v6h3l5 4z"/><path d="m22 9-6 6"/><path d="m16 9 6 6"/>',
    more: '<circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/>',
    'more-v': '<circle cx="12" cy="5" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="12" cy="19" r="1.7"/>',
    plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
    check: '<path d="m4 12.5 5 5L20 6.5"/>',
    close: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    'chev-down': '<path d="m6 9 6 6 6-6"/>', 'chev-up': '<path d="m6 15 6-6 6 6"/>', 'chev-left': '<path d="m15 6-6 6 6 6"/>', 'chev-right': '<path d="m9 6 6 6-6 6"/>',
    'arrow-left': '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>', 'arrow-right': '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    sliders: '<path d="M4 6h10"/><path d="M18 6h2"/><circle cx="16" cy="6" r="2"/><path d="M4 12h2"/><path d="M10 12h10"/><circle cx="8" cy="12" r="2"/><path d="M4 18h12"/><path d="M20 18h0"/><circle cx="18" cy="18" r="2"/>',
    users: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    disc: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/>',
    note: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    trash: '<path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18"/><path d="M12 3a14 14 0 0 0 0 18"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
    sparkles: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 15l.7 1.8 1.8.7-1.8.7L19 20l-.7-1.8-1.8-.7 1.8-.7z"/>',
    expand: '<path d="M15 3h6v6"/><path d="M9 21H3v-6"/><path d="M21 3l-7 7"/><path d="M3 21l7-7"/>',
    link: '<path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.7-1.7"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    wave: '<path d="M4 10v4"/><path d="M8 6v12"/><path d="M12 3v18"/><path d="M16 8v8"/><path d="M20 11v2"/>',
    playlist: '<path d="M3 6h12"/><path d="M3 12h12"/><path d="M3 18h6"/><path d="M19 8v8"/><circle cx="17" cy="16" r="2"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    grid: '<rect x="4" y="4" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1"/>',
    rows: '<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.9 4.9 1.4 1.4"/><path d="m17.7 17.7 1.4 1.4"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.3 17.7-1.4 1.4"/><path d="m19.1 4.9-1.4 1.4"/>',
    palette: '<circle cx="12" cy="12" r="9"/><circle cx="8" cy="10" r="1.2"/><circle cx="12" cy="7.5" r="1.2"/><circle cx="16" cy="10" r="1.2"/><path d="M12 21c-1.5 0-2-1-1.4-2 .7-1.2 0-2.5-1.3-2.5H8"/>',
    keyboard: '<rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01"/><path d="M10 10h.01"/><path d="M14 10h.01"/><path d="M18 10h.01"/><path d="M7 14h10"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    refresh: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M3 21v-5h5"/>',
    'skip-b': '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
    mixer: '<path d="M6 3v18"/><path d="M12 3v18"/><path d="M18 3v18"/><rect x="4" y="13" width="4" height="3" rx="1"/><rect x="10" y="7" width="4" height="3" rx="1"/><rect x="16" y="15" width="4" height="3" rx="1"/>',
    star: '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    flame: '<path d="M12 3c1 3.5 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5 0 1.5.8 2.5 1.8 2.5C11 8.5 10.5 5.5 12 3z"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.2"/><path d="M11 18.5h2"/>',
    lock: '<rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><path d="M12 15v2"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    eyeoff: '<path d="M10.7 5.1A10 10 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.2 4.1"/><path d="M6.6 6.6A17 17 0 0 0 2 12s3.6 7 10 7a9.7 9.7 0 0 0 5.4-1.6"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/><path d="m3 3 18 18"/>',
    monitor: '<rect x="2.5" y="4" width="19" height="12.5" rx="2"/><path d="M8 20.5h8"/><path d="M12 16.5v4"/>',
    copy: '<rect x="8.5" y="8.5" width="12" height="12" rx="2"/><path d="M15.5 8.5V5.5a2 2 0 0 0-2-2h-8a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h3"/>',
    plug: '<path d="M9 2v5"/><path d="M15 2v5"/><path d="M6 7h12v4a6 6 0 0 1-12 0z"/><path d="M12 17v5"/>',
    android: '<path d="M5 17a7 7 0 0 1 14 0z"/><path d="m7.5 7.5-1.6-2.4"/><path d="m16.5 7.5 1.6-2.4"/><path d="M9.5 13h.01"/><path d="M14.5 13h.01"/>',
    chat: '<path d="M21 11.5a8.4 8.4 0 0 1-8.9 8.4 9 9 0 0 1-3.6-.8L3 21l1.9-5.1A8.4 8.4 0 0 1 3 11.5 8.5 8.5 0 0 1 12 3a8.5 8.5 0 0 1 9 8.5z"/>',
    send: '<path d="m22 2-11 11"/><path d="M22 2 15 22l-4-9-9-4z"/>',
    userplus: '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><path d="M20 8v6"/><path d="M23 11h-6"/>',
    chart: '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
    activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    wifi: '<path d="M2 9a15 15 0 0 1 20 0"/><path d="M5 12.5a10 10 0 0 1 14 0"/><path d="M8.5 16a5 5 0 0 1 7 0"/><path d="M12 19.5h.01"/>',
  };
  const SOLID = new Set(['play', 'pause', 'next', 'prev', 'more', 'more-v']);
  RW.icon = (name, size, cls) => {
    const body = I[name] || I.note;
    const solid = SOLID.has(name) || /^heart-fill$|^star-fill$/.test(name);
    const inner = name === 'heart-fill' ? I.heart : name === 'star-fill' ? I.star : body;
    return '<svg class="ic ' + (cls || '') + '" width="' + (size || 20) + '" height="' + (size || 20) + '" viewBox="0 0 24 24" ' +
      (solid ? 'fill="currentColor" stroke="none"' : (name === 'heart-fill' || name === 'star-fill') ? 'fill="currentColor" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"'
        : 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"') + ' aria-hidden="true">' + inner + '</svg>';
  };
  RW.iconEl = (name, size, cls) => { const s = document.createElement('span'); s.className = 'icw'; s.innerHTML = RW.icon(name, size, cls); return s; };
  /** a button with an icon: RW.btn('play', {label:'Play', cls:'primary', size:20, on:{click}}) */
  RW.btn = (icon, o) => {
    o = o || {};
    const b = h('button', { type: 'button', class: 'btn ' + (o.cls || ''), 'aria-label': o.label || '', title: o.title || o.label || '', on: o.on || {} });
    b.innerHTML = (icon ? RW.icon(icon, o.size || 20) : '') + (o.text ? '<span class="bt"></span>' : '');
    if (o.text) b.querySelector('.bt').textContent = o.text;
    return b;
  };
  RW.setIcon = (el, name, size) => { el.innerHTML = RW.icon(name, size || 20); };

  /* ---------------------------------------------------------------- time / text formats */
  RW.fmt = s => { s = Math.max(0, Math.round(+s || 0)); const m = Math.floor(s / 60), x = s % 60; return (m >= 60 ? Math.floor(m / 60) + ':' + String(m % 60).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0'); };
  RW.fmtLong = s => { s = Math.round(+s || 0); const hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60); return hh ? RW.t('time.hm', { h: hh, m: mm }) : RW.t('time.m', { m: Math.max(1, mm) }); };
  RW.ago = sec => { sec = Math.max(0, sec | 0); if (sec < 60) return RW.t('time.now'); if (sec < 3600) return RW.t('time.min_ago', { n: Math.floor(sec / 60) }); if (sec < 86400) return RW.t('time.hr_ago', { n: Math.floor(sec / 3600) }); return RW.t('time.day_ago', { n: Math.floor(sec / 86400) }); };
  RW.greeting = () => { const hr = new Date().getHours(); return RW.t(hr < 4 ? 'greet.night' : hr < 11 ? 'greet.morning' : hr < 15 ? 'greet.day' : hr < 19 ? 'greet.evening' : 'greet.night'); };

  /* ---------------------------------------------------------------- language */
  const LANGS = { en: 'English', id: 'Bahasa Indonesia', zh: '中文', de: 'Deutsch', ja: '日本語', ru: 'Русский' };
  const L = RW.i18n = { lang: 'en', dict: {}, fb: {}, langs: LANGS };
  RW.detectLang = () => 'en';          // English is the default (the language you choose is remembered per account and per browser)
  async function fetchLang(code) { try { const r = await fetch('/i18n/' + code + '.json', { cache: 'no-cache' }); return r.ok ? await r.json() : {}; } catch (e) { return {}; } }
  RW.setLang = async code => {
    if (!LANGS[code]) code = 'en';
    if (!Object.keys(L.fb).length) L.fb = await fetchLang('en');
    L.dict = code === 'en' ? L.fb : await fetchLang(code);
    L.lang = code;
    document.documentElement.lang = code;
    RW.lsSet('lang', code);
    RW.applyI18n(document);
    RW.emit('lang:change', code);
  };
  /** RW.t('nav.home'), RW.t('x.y', {n: 3}) -> replaces {n}. Missing keys fall back to English, then to the key. */
  RW.t = (key, vars) => {
    let s = L.dict[key];
    if (s == null) s = L.fb[key];
    if (s == null) s = key;
    if (vars) s = s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
    return s;
  };
  /** plural by count: RW.tn('n.songs', 3) uses 'n.songs_one' (n==1) or 'n.songs_other' */
  RW.tn = (key, n) => RW.t(key + (n === 1 ? '_one' : '_other'), { n: n.toLocaleString(L.lang) });
  RW.applyI18n = root => {
    $$('[data-i18n]', root).forEach(e => { e.textContent = RW.t(e.dataset.i18n); });
    $$('[data-i18n-ph]', root).forEach(e => { e.setAttribute('placeholder', RW.t(e.dataset.i18nPh)); });
    $$('[data-i18n-title]', root).forEach(e => { e.title = RW.t(e.dataset.i18nTitle); e.setAttribute('aria-label', e.title); });
  };

  /* ---------------------------------------------------------------- API */
  async function call(method, path, body) {
    const opt = { method, credentials: 'same-origin', headers: { 'ngrok-skip-browser-warning': '1' } };   // (free ngrok shows a warning page to browser GETs; same origin: no preflight)
    if (method === 'POST') { opt.headers['X-Rofpalys'] = '1'; opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body || {}); }
    let r;
    try { r = await fetch(path, opt); } catch (e) { const err = new Error('offline'); err.status = 0; RW.emit('net:error', err); throw err; }
    let data = null;
    try { data = await r.json(); } catch (e) { data = null; }
    if (r.status === 401 && path !== '/api/login' && path !== '/api/session' && !/^\/api\/account\/(login|register|password|delete)$/.test(path)) RW.emit('auth:lost');
    if (!r.ok) { const err = new Error((data && data.error) || ('HTTP ' + r.status)); err.status = r.status; err.data = data; throw err; }
    return data;
  }
  RW.api = { get: p => call('GET', p), post: (p, b) => call('POST', p, b) };
  RW.coverUrl = (id, size) => '/api/cover/' + id + '?s=' + (size || 256);
  RW.streamUrl = (id, q, wait) => '/api/stream/' + id + '?q=' + (q || 'orig') + (wait ? '&wait=1' : '');
  RW.downloadUrl = id => '/api/download/' + id;

  /* ---------------------------------------------------------------- colour of a cover (for ambient light + accent) */
  const colCache = {};
  RW.hueOf = id => { let x = 0; for (let i = 0; i < id.length; i++) x = (x * 31 + id.charCodeAt(i)) >>> 0; return x % 360; };
  RW.placeholderGradient = id => { const a = RW.hueOf(id || 'x'), b = (a + 48) % 360; return 'linear-gradient(135deg,hsl(' + a + ' 62% 38%),hsl(' + b + ' 70% 22%))'; };
  /** async -> {r,g,b,h,s,l} of the cover (average of its vivid pixels), or a colour made from the id when there is no cover. */
  RW.coverColor = id => {
    if (!id) return Promise.resolve({ r: 31, g: 182, b: 122, none: true });
    if (colCache[id]) return colCache[id];
    colCache[id] = new Promise(res => {
      const fallback = () => { const hh = RW.hueOf(id); const c = hsl2rgb(hh / 360, 0.6, 0.42); res({ r: c[0], g: c[1], b: c[2], acc: accentOf(c[0], c[1], c[2]), none: true }); };
      const img = new Image();
      img.onload = () => {
        try {
          const cv = document.createElement('canvas'); cv.width = cv.height = 24;
          const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0, 24, 24);
          const d = cx.getImageData(0, 0, 24, 24).data; let r = 0, g = 0, b = 0, w = 0;
          for (let i = 0; i < d.length; i += 4) {
            const mx = Math.max(d[i], d[i + 1], d[i + 2]), mn = Math.min(d[i], d[i + 1], d[i + 2]);
            const sat = mx ? (mx - mn) / mx : 0, lum = (mx + mn) / 510;
            const wt = 0.15 + sat * 2.2 * (lum > 0.1 && lum < 0.9 ? 1 : 0.2);
            r += d[i] * wt; g += d[i + 1] * wt; b += d[i + 2] * wt; w += wt;
          }
          r /= w; g /= w; b /= w;
          const mx = Math.max(r, g, b);
          if (mx < 70) { const k = 90 / Math.max(mx, 1); r *= k; g *= k; b *= k; }      // very dark covers: lift so the glow is visible
          res({ r: r | 0, g: g | 0, b: b | 0, acc: accentOf(r, g, b) });
        } catch (e) { fallback(); }
      };
      img.onerror = fallback;
      img.src = RW.coverUrl(id, 96);
    });
    return colCache[id];
  };
  /** the colour of a cover turned into an accent that is always readable on the dark pages: vivid and not too dark (HSL lightness 0.55-0.68) */
  function accentOf(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b); let hh = 0, ss = 0; const ll = (mx + mn) / 2, d = mx - mn;
    if (d > 0) { ss = d / (1 - Math.abs(2 * ll - 1)); hh = mx === r ? ((g - b) / d + (g < b ? 6 : 0)) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; hh /= 6; }
    return hsl2rgb(hh, RW.clamp(ss, 0.55, 0.92), RW.clamp(ll, 0.56, 0.68));
  }
  function hsl2rgb(h, s, l) { const f = n => { const k = (n + h * 12) % 12, a = s * Math.min(l, 1 - l); return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); }; return [f(0), f(8), f(4)]; }

  /* ---------------------------------------------------------------- UI: cover, toast, menu, modal ... */
  const ui = RW.ui;
  /** square cover: gradient placeholder with a note, the picture fades in when it has loaded. ui.cover(songId, {size:256, cls:'round'}) */
  ui.cover = (id, o) => {
    o = o || {};
    const box = h('div', { class: 'cover ' + (o.cls || ''), style: { background: RW.placeholderGradient(id || 'x') } });
    box.innerHTML = RW.icon('note', 0, 'cv-note').replace('width="0" height="0"', 'width="40%" height="40%"');
    if (id) {
      const img = new Image(); img.alt = ''; img.decoding = 'async'; img.loading = o.eager ? 'eager' : 'lazy'; img.draggable = false;
      img.addEventListener('load', () => { box.classList.add('has'); }, { once: true });
      img.addEventListener('error', () => { img.remove(); }, { once: true });
      img.src = RW.coverUrl(id, o.size || 256);
      box.appendChild(img);
    }
    return box;
  };
  /** collage of up to 4 covers (playlists, artists without a picture) */
  ui.collage = (ids, o) => {
    ids = (ids || []).filter(Boolean);
    if (ids.length < 4) return ui.cover(ids[0], o);
    const b = h('div', { class: 'cover collage ' + ((o && o.cls) || '') });
    ids.slice(0, 4).forEach(id => b.appendChild(ui.cover(id, { size: 96 })));
    return b;
  };

  const toastBox = () => $('#toasts') || document.body.appendChild(h('div#toasts'));
  ui.toast = (msg, icon, ms) => {
    const t = h('div', { class: 'toast', role: 'status' });
    t.innerHTML = (icon ? RW.icon(icon, 18) : '') + '<span></span>';
    t.lastChild.textContent = msg;
    toastBox().appendChild(t);
    requestAnimationFrame(() => t.classList.add('in'));
    setTimeout(() => { t.classList.remove('in'); setTimeout(() => t.remove(), 350); }, ms || 2600);
  };

  let openMenu = null;
  ui.closeMenu = () => { if (openMenu) { openMenu.close(); openMenu = null; } };
  /** ui.menu(items, {x, y} | {anchor: el}) ; items: {label, icon, on(), danger, sub:[items], disabled, check} or '-' for a separator. On phones it is a bottom sheet. */
  ui.menu = (items, pos) => {
    ui.closeMenu();
    pos = pos || {};
    const mobile = RW.isMobile();
    const back = h('div', { class: 'menu-back' + (mobile ? ' sheet' : '') });
    const box = h('div', { class: 'menu' + (mobile ? ' sheet' : ''), role: 'menu' });
    if (pos.title && mobile) box.appendChild(h('div.menu-title', { text: pos.title }));
    const close = () => { box.classList.remove('in'); back.classList.remove('in'); document.removeEventListener('keydown', onKey, true); setTimeout(() => back.remove(), 220); };
    const onKey = e => { if (e.key === 'Escape') { e.stopPropagation(); ui.closeMenu(); } };
    const build = list => {
      RW.clear(box);
      if (pos.title && mobile) box.appendChild(h('div.menu-title', { text: pos.title }));
      list.forEach(it => {
        if (it === '-') { box.appendChild(h('div.menu-sep')); return; }
        if (!it) return;
        const row = h('button', { type: 'button', class: 'menu-item' + (it.danger ? ' danger' : '') + (it.disabled ? ' off' : ''), role: 'menuitem' });
        row.innerHTML = (it.icon ? RW.icon(it.icon, 18) : '<span class="ic0"></span>') + '<span class="ml"></span>' + (it.check ? RW.icon('check', 16, 'mc') : '') + (it.sub ? RW.icon('chev-right', 16, 'mc') : '');
        row.querySelector('.ml').textContent = it.label;
        row.addEventListener('click', e => {
          e.stopPropagation();
          if (it.disabled) return;
          if (it.sub) { build([{ label: RW.t('common.back'), icon: 'chev-left', on: () => build(list), keep: true }, '-'].concat(it.sub)); return; }
          if (!it.keep) ui.closeMenu();
          if (it.on) it.on(e);
        });
        box.appendChild(row);
      });
    };
    build(items);
    back.appendChild(box);
    back.addEventListener('pointerdown', e => { if (e.target === back) ui.closeMenu(); });
    back.addEventListener('contextmenu', e => { if (e.target === back) { e.preventDefault(); ui.closeMenu(); } });
    document.body.appendChild(back);
    document.addEventListener('keydown', onKey, true);
    if (!mobile) {
      let x = pos.x || 0, y = pos.y || 0;
      if (pos.anchor) { const r = pos.anchor.getBoundingClientRect(); x = pos.right ? r.right : r.left; y = r.bottom + 6; }
      box.style.left = '0px'; box.style.top = '0px';
      const bw = box.offsetWidth, bh = box.offsetHeight;
      if (pos.anchor && pos.right) x -= bw;
      x = RW.clamp(x, 8, innerWidth - bw - 8); y = RW.clamp(y, 8, innerHeight - bh - 8);
      if (pos.anchor && y + bh > innerHeight - 8) y = pos.anchor.getBoundingClientRect().top - bh - 6;
      box.style.left = x + 'px'; box.style.top = Math.max(8, y) + 'px';
    }
    requestAnimationFrame(() => { back.classList.add('in'); box.classList.add('in'); });
    openMenu = { close };
    return openMenu;
  };

  /** ui.modal({title, body: Node|string, actions:[{label, primary, danger, on()->false keeps open}], cls, onClose}) -> {el, close()} */
  ui.modal = o => {
    const prev = document.activeElement;
    const back = h('div', { class: 'modal-back', role: 'dialog', 'aria-modal': 'true' });
    const box = h('div', { class: 'modal ' + (o.cls || '') });
    if (o.title) box.appendChild(h('h3.modal-title', { text: o.title }));
    const body = h('div.modal-body');
    if (o.body) body.appendChild(typeof o.body === 'string' ? h('p', { text: o.body }) : o.body);
    box.appendChild(body);
    const close = res => { back.classList.remove('in'); document.removeEventListener('keydown', onKey, true); setTimeout(() => back.remove(), 220); if (prev && prev.focus) { try { prev.focus(); } catch (e) { /* gone */ } } if (o.onClose) o.onClose(res); };
    const onKey = e => { if (e.key === 'Escape') { e.stopPropagation(); close(null); } };
    if (o.actions && o.actions.length) {
      const bar = h('div.modal-actions');
      o.actions.forEach(a => {
        const b = h('button', { type: 'button', class: 'btn txt ' + (a.primary ? 'primary' : '') + (a.danger ? ' danger' : ''), text: a.label });
        b.addEventListener('click', async () => { const r = a.on ? await a.on() : undefined; if (r !== false) close(a.value); });
        bar.appendChild(b);
      });
      box.appendChild(bar);
    }
    back.appendChild(box);
    back.addEventListener('pointerdown', e => { if (e.target === back && !o.sticky) close(null); });
    document.body.appendChild(back);
    document.addEventListener('keydown', onKey, true);
    requestAnimationFrame(() => { back.classList.add('in'); const f = $('input,textarea,button.primary', box); if (f) f.focus(); });
    return { el: box, close };
  };
  /** ui.prompt(title, value, {placeholder, ok}) -> Promise<string|null> */
  ui.prompt = (title, value, o) => new Promise(res => {
    o = o || {};
    const inp = h('input', { class: 'input', type: 'text', value: value || '', maxlength: o.max || 60, placeholder: o.placeholder || '' });
    let done = false;
    const m = ui.modal({
      title, body: inp, cls: 'small',
      actions: [{ label: RW.t('common.cancel'), value: null }, { label: o.ok || RW.t('common.save'), primary: true, on: () => { done = true; res(inp.value.trim()); } }],
      onClose: () => { if (!done) res(null); },
    });
    inp.addEventListener('keydown', e => { if (e.key === 'Enter') { done = true; res(inp.value.trim()); m.close(); } });
    setTimeout(() => { inp.focus(); inp.select(); }, 60);
  });
  ui.confirm = (title, text, o) => new Promise(res => {
    o = o || {};
    let yes = false;
    ui.modal({ title, body: text || '', cls: 'small', actions: [{ label: RW.t('common.cancel') }, { label: o.ok || RW.t('common.ok'), primary: true, danger: !!o.danger, on: () => { yes = true; } }], onClose: () => res(yes) });
  });

  ui.empty = (icon, title, text, action) => {
    const e = h('div.empty');
    e.innerHTML = '<div class="empty-ic">' + RW.icon(icon || 'note', 44) + '</div><h3></h3><p></p>';
    e.querySelector('h3').textContent = title || ''; e.querySelector('p').textContent = text || '';
    if (action) e.appendChild(h('button', { type: 'button', class: 'btn pill primary', text: action.label, on: { click: action.on } }));
    return e;
  };
  ui.chip = (label, active, on) => h('button', { type: 'button', class: 'chip' + (active ? ' on' : ''), text: label, on: { click: on } });
  ui.skeletonRows = n => h('div.skel-list', Array.from({ length: n || 8 }, () => h('div.skel-row', h('i.skel.sq'), h('div.skel-col', h('i.skel.l1'), h('i.skel.l2')))));
  ui.skeletonCards = n => h('div.cards', Array.from({ length: n || 8 }, () => h('div.skel-card', h('i.skel.sq'), h('i.skel.l1'), h('i.skel.l2'))));
  ui.section = (title, more, content) => {
    const head = h('div.sec-head', h('h2', { text: title }));
    if (more) head.appendChild(h('button', { type: 'button', class: 'link', text: more.label, on: { click: more.on } }));
    return h('section.sec', head, content);
  };
  /** horizontal scroller of cards with arrows (desktop) */
  ui.shelf = (title, cards, more) => {
    const row = h('div.shelf-row', cards);
    const mk = dir => RW.btn(dir < 0 ? 'chev-left' : 'chev-right', { cls: 'shelf-arrow ' + (dir < 0 ? 'l' : 'r'), label: dir < 0 ? RW.t('common.prev') : RW.t('common.next'), size: 18, on: { click: () => row.scrollBy({ left: dir * row.clientWidth * 0.85, behavior: 'smooth' }) } });
    const wrap = h('div.shelf-wrap', row, mk(-1), mk(1));
    return ui.section(title, more, wrap);
  };
  /** square card: ui.card({id|ids, title, sub, round, on(), play(): shows a round play button on hover, cls}) */
  ui.card = o => {
    const art = o.ids ? ui.collage(o.ids, { cls: o.round ? 'circle' : '' }) : ui.cover(o.id, { size: o.size || 256, cls: o.round ? 'circle' : '' });
    const c = h('div', { class: 'card ' + (o.cls || '') + (o.round ? ' round' : ''), tabindex: 0, role: 'button', 'aria-label': o.title }, h('div.card-art', art), h('div.card-t', { text: o.title }), h('div.card-s', { text: o.sub || '' }));
    if (o.play) {
      const p = RW.btn('play', { cls: 'card-play', size: 22, label: RW.t('common.play'), on: { click: e => { e.stopPropagation(); o.play(); } } });
      c.querySelector('.card-art').appendChild(p);
    }
    c.addEventListener('click', () => o.on && o.on());
    c.addEventListener('keydown', e => { if (e.key === 'Enter' && o.on) o.on(); });
    if (o.menu) c.addEventListener('contextmenu', e => { e.preventDefault(); o.menu({ x: e.clientX, y: e.clientY }); });
    return c;
  };

  /* ---------------------------------------------------------------- keep the page honest about being offline */
  addEventListener('online', () => ui.toast(RW.t('net.back'), 'wifi'));
  addEventListener('offline', () => ui.toast(RW.t('net.lost'), 'wifi', 4000));
})();
