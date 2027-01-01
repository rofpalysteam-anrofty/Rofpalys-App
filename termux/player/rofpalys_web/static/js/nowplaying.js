/* Rofpalys Web - the full-screen player: big cover, synced (karaoke) lyrics, audio visualizer, queue, sleep timer, equaliser
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   RW.np = { init(), open(tab: 'now'|'lyrics'|'queue'), close(), isOpen() }  - the player bar, the mini player and the keys F / Y call these. */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, lib = RW.lib, P = RW.profile, PL = RW.player;
  const T = (k, v) => RW.t(k, v);

  let root = null, isOpen = false, tab = 'now', raf = 0, curId = null;
  const E = {};                                              // the elements we update often
  const lyr = { id: null, data: null, els: [], active: -1, userUntil: 0, timer: 0, cache: new Map(), tr: null, trTimer: 0 };
  const spec = new Uint8Array(256), vals = new Float32Array(64), peaks = new Float32Array(64);
  let accent = 'rgb(31,182,122)', idle = 0, lastSec = -1, dpr = 1, cw = 0, ch = 0, ring = { x: 0, y: 0, r: 0 };

  const np = RW.np = { init, open, close, isOpen: () => isOpen };

  /* ================================================================ build (once; init() again only refreshes the labels) */
  function init() {
    if (root) { root.remove(); stopLoop(); }
    root = h('div.np#np', { role: 'dialog', 'aria-modal': 'true', 'aria-label': T('np.title'), data: { tab: 'now' } });
    E.bgA = h('div.np-bgl'); E.bgB = h('div.np-bgl'); E.tint = h('div.np-tint');
    E.viz = h('canvas.np-viz', { 'aria-hidden': 'true' });
    root.append(h('div.np-bg', E.bgA, E.bgB, E.tint), E.viz);

    /* header */
    E.ctx = h('div.np-ctx-t'); E.ctxSub = h('div.np-ctx-s');
    const top = h('div.np-top', RW.btn('chev-down', { cls: 'np-x', label: T('np.close'), size: 26, on: { click: close } }),
      h('div.np-ctx', E.ctxSub, E.ctx), RW.btn('more', { cls: 'np-more', label: T('common.more'), size: 22, on: { click: e => { const s = PL.song(); if (s) ui.songMenu(s, { anchor: e.currentTarget, right: true }); } } }));
    root.appendChild(top);

    /* left / main stage */
    E.coverBox = h('div.np-cover-box'); E.cover = null;
    E.title = h('a.np-title', { href: '#' }); E.artist = h('div.np-artist'); E.heart = h('span.np-heart');
    const meta = h('div.np-meta', h('div.np-mt', E.title, E.artist), E.heart,
      RW.btn('playlist', { cls: 'np-addpl', label: T('np.add_playlist'), size: 22, on: { click: () => { const s = PL.song(); if (s) ui.pickPlaylist(s.id); } } }));
    E.cur = h('span', { text: '0:00' }); E.dur = h('span', { text: '0:00' });
    E.seek = h('input', { class: 'rng np-seekbar', type: 'range', min: 0, max: 1000, value: 0, step: 1, 'aria-label': T('player.seek') });
    wireSeek();
    E.shuffle = RW.btn('shuffle', { cls: 'np-sm', label: T('player.shuffle'), size: 22, on: { click: () => PL.toggleShuffle() } });
    E.prev = RW.btn('prev', { cls: 'np-sk', label: T('player.prev'), size: 28, on: { click: () => PL.prev() } });
    E.play = h('button', { type: 'button', class: 'np-play', 'aria-label': T('common.play'), on: { click: () => PL.toggle() } });
    E.next = RW.btn('next', { cls: 'np-sk', label: T('player.next'), size: 28, on: { click: () => PL.next() } });
    E.repeat = RW.btn('repeat', { cls: 'np-sm', label: T('player.repeat'), size: 22, on: { click: () => PL.cycleRepeat() } });
    E.lyrBtn = RW.btn('lyrics', { cls: 'np-tool', label: T('player.lyrics'), size: 20, on: { click: () => setTab(tab === 'lyrics' ? 'now' : 'lyrics', true) } });
    E.queBtn = RW.btn('queue', { cls: 'np-tool', label: T('nav.queue'), size: 20, on: { click: () => setTab(tab === 'queue' ? 'now' : 'queue', true) } });
    E.sleepBtn = RW.btn('moon', { cls: 'np-tool', label: T('np.sleep'), size: 20, on: { click: e => ui.sleepMenu && ui.sleepMenu(e.currentTarget) } });
    E.sleepLeft = h('span.np-sleep-left');
    E.eqBtn = RW.btn('mixer', { cls: 'np-tool', label: T('studio.title'), size: 20, on: { click: openEq } });
    E.visBtn = RW.btn('wave', { cls: 'np-tool', label: T('np.vis'), size: 20, on: { click: cycleVis } });
    E.mute = RW.btn('volume', { cls: 'np-tool np-mute', label: T('player.mute'), size: 20, on: { click: () => PL.toggleMute() } });
    E.vol = h('input', { class: 'rng np-vol', type: 'range', min: 0, max: 100, value: 85, 'aria-label': T('player.volume') });
    E.vol.addEventListener('input', () => PL.setVolume(E.vol.value / 100));
    E.badge = h('div.np-q');
    E.tools = h('div.np-tools', E.lyrBtn, E.queBtn, E.sleepBtn, E.sleepLeft, E.eqBtn, E.visBtn, h('span.sp'), E.badge, h('div.np-volbox', E.mute, E.vol));
    E.stage = h('div.np-stage', h('div.np-art', E.coverBox), meta, h('div.np-seek', E.cur, E.seek, E.dur), h('div.np-ctl', E.shuffle, E.prev, E.play, E.next, E.repeat), E.tools);

    /* right side: lyrics / queue */
    E.lyrTr = RW.btn('globe', { cls: 'np-size np-tr', label: T('lyrics.translate'), size: 18, on: { click: trMenu } });
    E.lyrTr.classList.toggle('on', !!P.setting('lyrics_tr'));
    E.lyrHead = h('div.np-pane-h', h('h3', { text: T('player.lyrics') }), h('span.np-src'), E.lyrTr, RW.btn('', { cls: 'np-size', label: T('lyrics.size'), text: 'Aa', on: { click: cycleSize } }));
    E.lyrScroll = h('div.ly-scroll', { tabindex: 0 });
    ['wheel', 'touchstart', 'pointerdown'].forEach(ev => E.lyrScroll.addEventListener(ev, () => { lyr.userUntil = Date.now() + 3200; }, { passive: true }));
    E.lyrics = h('section.np-lyrics', E.lyrHead, E.lyrScroll);
    E.qList = h('div.q-list'); E.qHead = h('div.np-pane-h', h('h3', { text: T('nav.queue') }), h('span.np-src'), RW.btn('trash', { cls: 'np-size', label: T('queue.clear'), size: 18, on: { click: () => { PL.clearUpcoming(); } } }));
    E.queue = h('section.np-queue', E.qHead, E.qList);
    E.side = h('div.np-side', E.lyrics, E.queue);
    root.appendChild(h('div.np-body', E.stage, E.side));

    /* phones: bottom tabs */
    E.tabs = h('nav.np-tabs', ['now', 'lyrics', 'queue'].map(k => h('button', { type: 'button', class: 'np-tab', data: { t: k }, on: { click: () => setTab(k, true) } },
      h('span', { html: RW.icon(k === 'now' ? 'disc' : k === 'lyrics' ? 'lyrics' : 'queue', 22) }), h('b', { text: k === 'now' ? T('np.tab_now') : k === 'lyrics' ? T('player.lyrics') : T('nav.queue') }))), h('i.np-tab-ind'));
    E.miniT = h('div.np-mini-t'); E.miniP = h('button', { type: 'button', class: 'np-mini-play', 'aria-label': T('common.play'), on: { click: () => PL.toggle() } }); E.miniBar = h('i');
    E.mini = h('div.np-mini', E.miniT, RW.btn('prev', { cls: 'np-mini-b', label: T('player.prev'), size: 22, on: { click: () => PL.prev() } }), E.miniP,
      RW.btn('next', { cls: 'np-mini-b', label: T('player.next'), size: 22, on: { click: () => PL.next() } }), h('div.np-mini-prog', E.miniBar));
    root.append(E.mini, E.tabs);
    document.body.appendChild(root);
    wireSwipe();
    new ResizeObserver(resize).observe(root);

    renderTrack(PL.song(), true); renderState(); renderMode(); renderSleep(); renderVisIcon(); setTab(tab, false);
    if (isOpen) { root.classList.add('open'); startLoop(); }
  }

  /* ================================================================ open / close / tabs */
  function open(t) {
    if (!root) init();
    if (!PL.song()) { ui.toast(T('player.nothing'), 'note'); return; }
    isOpen = true; setTab(t || tab || 'now', false);
    root.style.transform = ''; root.classList.remove('closing');
    requestAnimationFrame(() => { root.classList.add('open'); });
    document.body.classList.add('np-on');
    renderTrack(PL.song(), true); renderState(); renderMode(); renderQueue(); loadLyrics(PL.song());
    resize(); startLoop();
    setTimeout(() => { const b = RW.$('.np-play', root); if (b) b.focus({ preventScroll: true }); }, 350);
  }
  function close() {
    if (!isOpen) return;
    isOpen = false; root.classList.remove('open'); root.classList.add('closing'); document.body.classList.remove('np-on');
    setTimeout(() => { if (!isOpen) { root.classList.remove('closing'); stopLoop(); } }, 420);
  }
  function setTab(t, user) {
    tab = t; if (!root) return;
    root.dataset.tab = t;
    RW.$$('.np-tab', root).forEach(b => b.classList.toggle('on', b.dataset.t === t));
    const idx = ['now', 'lyrics', 'queue'].indexOf(t); root.style.setProperty('--ti', idx);
    E.lyrBtn.classList.toggle('on', t === 'lyrics'); E.queBtn.classList.toggle('on', t === 'queue');
    if (t === 'lyrics' || (t === 'now' && !RW.isMobile())) { if (isOpen) loadLyrics(PL.song()); }
    if (t === 'queue') renderQueue();
    if (user) lyr.userUntil = 0;
    if (t !== 'queue') requestAnimationFrame(() => centerLyric(true));
  }

  /* ================================================================ track / state */
  function renderTrack(s, force) {
    if (!root) return;
    const id = s ? s.id : null;
    if (id === curId && !force) return;
    const changed = id !== curId; curId = id;
    if (!s) { E.title.textContent = ''; RW.clear(E.artist); RW.clear(E.miniT); return; }
    RW.clear(E.miniT); E.miniT.append(h('b', { text: s.title }), h('span', { text: s.artist || T('common.unknown_artist') }));
    E.title.textContent = s.title; E.title.href = s.album ? '#/songs' : '#/songs';
    E.title.onclick = e => { e.preventDefault(); const al = lib.albums.find(a => a.songs.includes(s)); close(); RW.go(al ? RW.albumHref(al.key) : '#/songs'); };
    RW.clear(E.artist); ui.artistLinks(s).forEach(n => { if (n.tagName === 'A') n.addEventListener('click', () => close()); E.artist.appendChild(n); });
    RW.clear(E.heart); E.heart.appendChild(ui.heart(s.id));
    E.dur.textContent = s.dur ? RW.fmt(s.dur) : '0:00';
    const ctxName = PL.ctx && PL.ctx.name;
    E.ctxSub.textContent = T('np.playing_from_label'); E.ctx.textContent = ctxName || T('player.now');
    /* cover: the old one slides out, the new one pops in */
    const nc = ui.cover(s.id, { size: 640, eager: true }); nc.classList.add('np-cover');
    if (changed && E.cover && !RW.reduceMotion()) { const old = E.cover; old.classList.add('np-cover-out'); setTimeout(() => old.remove(), 420); nc.classList.add('np-cover-in'); }
    else if (E.cover) E.cover.remove();
    E.coverBox.appendChild(nc); E.cover = nc;
    /* blurred cover as the background, cross-faded; colour glow behind the cover */
    const layers = [E.bgA, E.bgB]; const nb = layers.find(l => !l.classList.contains('on')) || E.bgA, ob = nb === E.bgA ? E.bgB : E.bgA;
    nb.style.backgroundImage = 'url("' + RW.coverUrl(s.id, 256) + '")'; nb.style.setProperty('--ph', RW.placeholderGradient(s.id)); nb.classList.add('on'); ob.classList.remove('on');
    RW.coverColor(s.id).then(c => { if (curId !== s.id) return; root.style.setProperty('--glow-rgb', c.r + ', ' + c.g + ', ' + c.b); readAccent(); });
    E.badge.textContent = qualityText(s);
    document.title = s.title + ' · ' + (s.artist || 'Rofpalys');
    if (isOpen) { loadLyrics(s); renderQueue(); }
  }
  function qualityText(s) {
    const q = P.setting('quality') || 'orig', fmt = (s.ext || '').toUpperCase();
    if (q === 'orig' && s.native) return T('np.q_orig', { fmt });
    const kbps = { orig: 256, high: 256, normal: 160, low: 96 }[q];
    return T('np.q_conv', { fmt, kbps });
  }
  function readAccent() { const v = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(); if (v) accent = v; }
  function renderState() {
    if (!root) return;
    const on = PL.playing;
    E.play.innerHTML = RW.icon(on ? 'pause' : 'play', 30); E.play.setAttribute('aria-label', on ? T('common.pause') : T('common.play'));
    E.play.classList.toggle('busy', !!PL.buffering && on); root.classList.toggle('is-playing', on);
    E.miniP.innerHTML = RW.icon(on ? 'pause' : 'play', 22); E.miniP.setAttribute('aria-label', on ? T('common.pause') : T('common.play'));
    idle = 0;
  }
  function renderMode() {
    if (!root) return;
    E.shuffle.classList.toggle('on', PL.shuffle); E.repeat.classList.toggle('on', PL.repeat !== 'off'); RW.setIcon(E.repeat, PL.repeat === 'one' ? 'repeat-one' : 'repeat', 22);
    const v = PL.muted ? 0 : PL.volume; RW.setIcon(E.mute, v === 0 ? 'mute' : v < 0.45 ? 'volume-low' : 'volume', 20);
    E.vol.value = Math.round(PL.volume * 100); E.vol.style.setProperty('--p', Math.round(v * 100) + '%');
  }
  function renderSleep() {
    if (!root) return;
    const left = PL.sleepLeft(), on = left > 0 || PL.sleepTrack;
    E.sleepBtn.classList.toggle('on', on);
    E.sleepLeft.textContent = left > 0 ? Math.ceil(left / 60) + ' ' + T('np.min') : (PL.sleepTrack ? T('np.song_end') : '');
  }
  RW.on('player:track', s => { renderTrack(s, false); });
  RW.on('player:state', renderState); RW.on('player:buffering', renderState); RW.on('player:mode', renderMode); RW.on('player:sleep', renderSleep);
  RW.on('player:queue', () => { if (isOpen) renderQueue(); });
  RW.on('lang:change', () => { if (root) init(); });
  RW.on('setting:vis', () => { renderVisIcon(); idle = 0; });
  RW.on('setting:quality', () => { const s = PL.song(); if (s && E.badge) E.badge.textContent = qualityText(s); });
  RW.on('setting:lyrics_size', v => { if (E.lyrScroll) E.lyrScroll.dataset.size = v; });
  RW.on('setting:theme', () => setTimeout(readAccent, 60)); RW.on('setting:accent', () => setTimeout(readAccent, 60));
  setInterval(() => { if (isOpen) renderSleep(); }, 1000);

  /* ================================================================ seek bar */
  function wireSeek() {
    let drag = false;
    E.seek.addEventListener('pointerdown', () => { drag = true; E.seek.classList.add('drag'); });
    const end = () => { drag = false; E.seek.classList.remove('drag'); };
    addEventListener('pointerup', end); addEventListener('pointercancel', end);
    E.seek.addEventListener('input', () => { E.seek.style.setProperty('--p', (E.seek.value / 10) + '%'); E.cur.textContent = RW.fmt(E.seek.value / 1000 * PL.duration()); });
    E.seek.addEventListener('change', () => { const d = PL.duration(); if (d) PL.seek(E.seek.value / 1000 * d); });
    E.seek.isDragging = () => drag;
  }

  /* ================================================================ lyrics */
  async function loadLyrics(s) {
    if (!s || !root) return;
    clearTimeout(lyr.timer);
    const id = s.id;
    if (lyr.id === id && lyr.data && lyr.data.state === 'ready') return;
    lyr.id = id; lyr.data = null; lyr.els = []; lyr.active = -1;
    const hit = lyr.cache.get(id);
    if (hit && hit.state === 'ready') { drawLyrics(hit); return; }
    drawLyrics({ state: 'loading' });
    const poll = async () => {
      if (lyr.id !== id || !isOpen) return;
      let r; try { r = await RW.api.get('/api/lyrics/' + id); } catch (e) { r = { state: 'none' }; }
      if (lyr.id !== id) return;
      if (r.state === 'ready') lyr.cache.set(id, r);
      drawLyrics(r);
      if (r.state === 'loading' || r.state === 'busy') lyr.timer = setTimeout(poll, r.state === 'busy' ? 6000 : 2000);
    };
    poll();
  }
  function drawLyrics(r) {
    lyr.data = r; lyr.els = []; lyr.active = -1;
    const box = E.lyrScroll; RW.clear(box); box.dataset.size = P.setting('lyrics_size') || 'm'; box.dataset.state = r.state; box.scrollTop = 0;
    const src = RW.$('.np-src', E.lyrHead); src.textContent = r.state === 'ready' && r.source ? T('lyrics.source', { src: r.source }) : '';
    if (r.state === 'loading') { box.appendChild(h('div.ly-wait', Array.from({ length: 7 }, (_, i) => h('i.skel', { style: { width: (40 + (i * 37) % 50) + '%', animationDelay: (i * 90) + 'ms' } })), h('p', { text: T('lyrics.loading') }))); return; }
    if (r.state === 'busy') { box.appendChild(ui.empty('lyrics', T('lyrics.busy'), '')); return; }
    if (r.state !== 'ready') { box.appendChild(ui.empty('lyrics', r.reason === 'off' ? T('lyrics.off') : T('lyrics.none'), T('lyrics.none_sub'))); return; }
    box.appendChild(h('div.ly-pad'));
    r.lines.forEach((ln, i) => {
      const t = ln[0], text = ln[1];
      let el;
      if (r.synced && !text) { el = h('div.ly-line.ly-dots', h('i'), h('i'), h('i')); }
      else el = h('div', { class: 'ly-line' + (r.synced ? '' : ' plain') }, h('span.ly-tx', { text }));
      if (r.synced) { el.addEventListener('click', () => { PL.seek(t); lyr.userUntil = 0; }); el.tabIndex = 0; el.addEventListener('keydown', e => { if (e.key === 'Enter') PL.seek(t); }); }
      el.style.setProperty('--i', Math.min(i, 12));
      box.appendChild(el); lyr.els.push(el);
    });
    box.appendChild(h('div.ly-pad'));
    paintTr();
    centerLyric(true);
    if (trLang()) pollTr();
  }

  /* ---- translation under every lyric line (machine translation by an online service; the server does it and keeps the result) */
  const trLang = () => P.setting('lyrics_tr') || '';
  const langName = c => RW.i18n.langs[c] || c;
  function trSay(key, v) { const src = RW.$('.np-src', E.lyrHead); if (src) src.textContent = key ? T(key, v) : ((lyr.data && lyr.data.state === 'ready' && lyr.data.source) ? T('lyrics.source', { src: lyr.data.source }) : ''); }
  function paintTr() {
    const d = lyr.data, tr = lyr.tr;
    if (!d || d.state !== 'ready') return;
    const on = !!(tr && tr.id === lyr.id && tr.to === trLang() && tr.lines);
    lyr.els.forEach((el, i) => {
      const old = el.querySelector('.ly-tr'); if (old) old.remove();
      const t = on && tr.lines[i];
      if (t) el.appendChild(h('small.ly-tr', { text: t, lang: tr.to }));
    });
    E.lyrScroll.classList.toggle('has-tr', on);
    if (on) { trSay('lyrics.tr_ready', { lang: langName(tr.to) }); setTimeout(() => centerLyric(true), 60); }
  }
  async function pollTr() {
    clearTimeout(lyr.trTimer);
    const id = lyr.id, to = trLang();
    if (!to || !lyr.data || lyr.data.state !== 'ready') return;
    if (lyr.tr && lyr.tr.id === id && lyr.tr.to === to) { paintTr(); return; }
    let r; try { r = await RW.api.get('/api/lyrtrans?sid=' + encodeURIComponent(id) + '&to=' + encodeURIComponent(to)); } catch (e) { r = { state: 'net' }; }
    if (lyr.id !== id || trLang() !== to) return;
    if (r.state === 'ready') { lyr.tr = { id, to, lines: r.lines }; paintTr(); return; }
    if (r.state === 'busy') { trSay('lyrics.tr_busy', { lang: langName(to) }); lyr.trTimer = setTimeout(pollTr, 2000); return; }
    trSay(r.state === 'same' ? 'lyrics.tr_same' : r.state === 'quota' ? 'lyrics.tr_quota' : r.state === 'off' ? 'lyrics.tr_off_srv' : r.state === 'none' ? 'lyrics.tr_none' : 'lyrics.tr_net', { lang: langName(to) });
  }
  async function setTr(code) {
    if (code && !P.setting('lyrics_tr_ok')) {
      if (!(await ui.confirm(T('lyrics.tr_ask_t'), T('lyrics.tr_ask_d'), { ok: T('lyrics.tr_ask_ok') }))) return;
      P.set('lyrics_tr_ok', true);
    }
    P.set('lyrics_tr', code);
    E.lyrTr.classList.toggle('on', !!code);
    lyr.tr = null; clearTimeout(lyr.trTimer);
    if (code) pollTr(); else { paintTr(); trSay(''); }
  }
  function trMenu(e) {
    const cur = trLang();
    ui.menu([{ label: T('lyrics.tr_none_item'), check: !cur, on: () => setTr('') }, '-',
      ...Object.entries(RW.i18n.langs).map(([c, n]) => ({ label: n, check: cur === c, on: () => setTr(c) }))], { anchor: e.currentTarget, right: true, title: T('lyrics.translate') });
  }
  RW.on('setting:lyrics_tr', () => { if (E.lyrTr) E.lyrTr.classList.toggle('on', !!trLang()); });
  function cycleSize() { const order = ['s', 'm', 'l'], cur = P.setting('lyrics_size') || 'm'; const nx = order[(order.indexOf(cur) + 1) % 3]; P.set('lyrics_size', nx); E.lyrScroll.dataset.size = nx; setTimeout(() => centerLyric(true), 60); }
  /** index of the line that is being sung now (binary search) */
  function lineAt(t) { const L = lyr.data.lines; let lo = 0, hi = L.length - 1, a = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (L[m][0] <= t) { a = m; lo = m + 1; } else hi = m - 1; } return a; }
  function tickLyrics(t) {
    const d = lyr.data; if (!d || d.state !== 'ready' || !d.synced) return;
    const a = lineAt(t + 0.25), els = lyr.els;
    if (a !== lyr.active) {
      const lo = Math.max(0, Math.min(a, lyr.active) - 5), hi = Math.min(els.length - 1, Math.max(a, lyr.active) + 5);
      for (let i = lo; i <= hi; i++) { const dist = a < 0 ? 9 : Math.min(Math.abs(i - a), 5); els[i].dataset.d = dist; els[i].classList.toggle('on', i === a); els[i].classList.toggle('past', a >= 0 && i < a); }
      lyr.active = a; centerLyric(false);
    }
    if (a >= 0 && els[a] && els[a].classList.contains('ly-dots')) {
      const L = d.lines, t0 = L[a][0], t1 = a + 1 < L.length ? L[a + 1][0] : t0 + 5;
      els[a].style.setProperty('--p', RW.clamp((t - t0) / Math.max(0.5, t1 - t0), 0, 1).toFixed(3));
    }
  }
  function centerLyric(instant) {
    const box = E.lyrScroll, a = lyr.active; if (!box || !isOpen || !lyr.els.length) return;
    if (!instant && Date.now() < lyr.userUntil) return;
    const el = a >= 0 ? lyr.els[a] : lyr.els[0]; if (!el || !box.clientHeight) return;
    const top = el.offsetTop - box.clientHeight * 0.38 + el.offsetHeight / 2;
    box.scrollTo({ top: Math.max(0, top), behavior: instant || RW.reduceMotion() ? 'auto' : 'smooth' });
  }

  /* ================================================================ queue pane */
  let qPending = false;
  function renderQueue() {
    if (!root || qPending) return; qPending = true;
    requestAnimationFrame(() => {
      qPending = false;
      const L = E.qList; RW.clear(L);
      if (!PL.queue.length) { L.appendChild(ui.empty('queue', T('np.empty_queue'), '')); return; }
      RW.$('.np-src', E.qHead).textContent = PL.ctx && PL.ctx.name ? T('np.playing_from', { name: PL.ctx.name }) : '';
      const cur = PL.song();
      if (cur) { L.appendChild(h('h4.q-h', { text: T('player.now') })); L.appendChild(qRow(cur, PL.index, true)); }
      const next = PL.queue.slice(PL.index + 1);
      if (next.length) { L.appendChild(h('h4.q-h', { text: T('queue.next') })); next.slice(0, 150).forEach((id, k) => { const s = lib.song(id); if (s) L.appendChild(qRow(s, PL.index + 1 + k, false)); }); }
    });
  }
  function qRow(s, index, now) {
    const row = h('div', { class: 'q-row' + (now ? ' now' : ''), draggable: !now && !RW.isTouch, data: { i: index } },
      ui.cover(s.id, { size: 96 }), h('div.q-t', h('b', { text: s.title }), h('span', { text: s.artist || T('common.unknown_artist') })));
    if (now) row.appendChild(h('span.eqbars' + (PL.playing ? '' : '.paused'), h('i'), h('i'), h('i'), h('i')));
    else row.appendChild(RW.btn('close', { cls: 'q-x', label: T('common.delete'), size: 16, on: { click: e => { e.stopPropagation(); PL.removeAt(index); } } }));
    if (!now) {
      row.addEventListener('click', () => PL.playAt(index));
      row.addEventListener('dragstart', e => { row.classList.add('dragging'); e.dataTransfer.setData('text/plain', String(index)); e.dataTransfer.effectAllowed = 'move'; });
      row.addEventListener('dragend', () => { row.classList.remove('dragging'); RW.$$('.drag-over', E.qList).forEach(r => r.classList.remove('drag-over')); });
      row.addEventListener('dragover', e => { e.preventDefault(); row.classList.add('drag-over'); });
      row.addEventListener('dragleave', () => row.classList.remove('drag-over'));
      row.addEventListener('drop', e => { e.preventDefault(); const from = parseInt(e.dataTransfer.getData('text/plain'), 10); if (!isNaN(from)) PL.moveQueue(from, index); });
    }
    return row;
  }

  /* ================================================================ equaliser / visualizer buttons */
  function openEq() { if (ui.studioModal) { ui.studioModal(); return; } if (!ui.eqPanel) return; ui.modal({ title: T('np.eq'), body: ui.eqPanel(), cls: 'wide', actions: [{ label: T('common.close'), primary: true }] }); }
  const VIS = ['bars', 'wave', 'ring', 'off'];
  function cycleVis() { const cur = P.setting('vis') || 'bars'; const nx = VIS[(VIS.indexOf(cur) + 1) % VIS.length]; P.set('vis', nx); ui.toast(T('np.vis_mode', { mode: T('vis.' + nx) }), 'wave', 1400); }
  function renderVisIcon() { if (E.visBtn) E.visBtn.classList.toggle('on', (P.setting('vis') || 'bars') !== 'off'); }

  /* ================================================================ the animation loop: seek bar, lyrics, breathing cover, visualizer */
  let liteTick = 0;
  function startLoop() { if (raf) return; idle = 0; raf = requestAnimationFrame(frame); }
  function stopLoop() { cancelAnimationFrame(raf); raf = 0; }
  document.addEventListener('visibilitychange', () => { if (document.hidden) stopLoop(); else if (isOpen) startLoop(); });
  function resize() {
    if (!root || !E.viz) return;
    dpr = document.documentElement.classList.contains('lite') ? 1 : Math.min(window.devicePixelRatio || 1, 2); const r = root.getBoundingClientRect();
    cw = Math.max(1, r.width); ch = Math.max(1, r.height);
    E.viz.width = Math.round(cw * dpr); E.viz.height = Math.round(ch * dpr);
    if (E.cover) { const c = E.cover.getBoundingClientRect(); ring = { x: c.left - r.left + c.width / 2, y: c.top - r.top + c.height / 2, r: c.width / 2 }; }
    idle = 0;
  }
  function frame() {
    raf = requestAnimationFrame(frame);
    if (!isOpen) return;
    const t = PL.now(), d = PL.duration(), playing = PL.playing;
    /* seek bar + clock */
    E.miniBar.style.width = (d ? RW.clamp(t / d, 0, 1) * 100 : 0).toFixed(2) + '%';
    if (!E.seek.isDragging()) { const p = d ? RW.clamp(t / d, 0, 1) : 0; E.seek.value = Math.round(p * 1000); E.seek.style.setProperty('--p', (p * 100) + '%'); const sec = Math.floor(t); if (sec !== lastSec) { lastSec = sec; E.cur.textContent = RW.fmt(t); E.dur.textContent = d ? RW.fmt(d) : '0:00'; } }
    if (tab !== 'queue' || !RW.isMobile()) tickLyrics(t);
    /* when paused and everything has settled, draw rarely */
    if (!playing) { idle++; if (idle > 45 && idle % 8) return; } else idle = 0;
    const lite = document.documentElement.classList.contains('lite');
    if (lite && playing && (liteTick ^= 1)) return;            // Lite: the picture at 30 frames a second (the bar and the lyrics above still run every frame)
    const mode = P.setting('vis') || 'bars', still = RW.reduceMotion();
    PL.spectrum(spec);
    const n = vals.length;
    for (let i = 0; i < n; i++) {                            // 64 bands on a curve (more detail in the bass); smooth rise, slower fall
      const a = Math.floor(Math.pow(i / n, 1.7) * 230) + 2, b = Math.max(a + 1, Math.floor(Math.pow((i + 1) / n, 1.7) * 230) + 3);
      let m = 0; for (let k = a; k < b; k++) if (spec[k] > m) m = spec[k];
      const tv = playing ? m / 255 : 0;
      vals[i] = tv > vals[i] ? vals[i] + (tv - vals[i]) * 0.55 : Math.max(tv, vals[i] - 0.025);
      peaks[i] = Math.max(vals[i], peaks[i] - 0.008);
    }
    if (E.cover && !still && !lite) { let lv = 0; for (let i = 0; i < 6; i++) lv += vals[i]; lv /= 6; E.cover.style.transform = playing ? 'scale(' + (1 + lv * 0.045).toFixed(4) + ')' : ''; }
    draw(mode, still);
  }
  function draw(mode, still) {
    const g = E.viz.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, cw, ch);
    if (mode === 'off') return;
    const n = vals.length, grad = (x0, y0, x1, y1) => { const gr = g.createLinearGradient(x0, y0, x1, y1); gr.addColorStop(0, accent); gr.addColorStop(1, 'rgba(255,255,255,.12)'); return gr; };
    if (mode === 'bars') {                                   // mirrored rounded bars from the bottom, with falling caps
      const mob = RW.isMobile(), base = mob ? ch - 64 : ch - 4, maxH = ch * (mob ? 0.16 : 0.2), w = cw / n, bw = Math.max(2, w * 0.58);
      g.globalAlpha = 0.34; g.fillStyle = grad(0, base, 0, base - maxH);
      for (let i = 0; i < n; i++) { const v = still ? 0.1 : vals[i]; if (v < 0.02) continue; const hh = Math.max(3, v * maxH), x = i * w + (w - bw) / 2; rr(g, x, base - hh, bw, hh, bw / 2); }
      g.fill(); g.globalAlpha = 0.6; g.fillStyle = accent;
      for (let i = 0; i < n; i++) { const pk = still ? 0 : peaks[i] * maxH; if (pk > 8) g.fillRect(i * w + (w - bw) / 2, base - pk - 5, bw, 2); }
      g.globalAlpha = 1;
    } else if (mode === 'wave') {                            // two flowing mirrored lines
      const mid = ch * (RW.isMobile() ? 0.62 : 0.8), amp = ch * 0.14, tt = still ? 0 : performance.now() / 1400;
      for (let pass = 0; pass < 2; pass++) {
        g.beginPath(); g.lineWidth = pass ? 2 : 3.5; g.strokeStyle = pass ? 'rgba(255,255,255,.35)' : accent; g.globalAlpha = pass ? 0.8 : 0.7; g.shadowColor = accent; g.shadowBlur = pass ? 0 : 14;
        for (let x = 0; x <= cw; x += 6) {
          const k = x / cw, idx = Math.min(n - 1, Math.floor(Math.abs(k - 0.5) * 2 * n * 0.8)), v = still ? 0.1 : vals[idx];
          const y = mid + Math.sin(k * 9 + tt * (pass ? -1.2 : 1) + pass) * amp * (0.2 + v) * (pass ? -0.7 : 1) * Math.sin(Math.PI * k);
          if (x === 0) g.moveTo(x, y); else g.lineTo(x, y);
        }
        g.stroke();
      }
      g.shadowBlur = 0; g.globalAlpha = 1;
    } else if (mode === 'ring') {                            // spectrum on a circle around the cover
      if (!ring.r) return;
      const R = ring.r * 1.12, L = ring.r * 0.42, m = n;
      g.save(); g.translate(ring.x, ring.y); g.lineCap = 'round'; g.lineWidth = Math.max(2, (2 * Math.PI * R / (m * 2)) * 0.62); g.strokeStyle = accent; g.globalAlpha = 0.85;
      g.rotate(still ? 0 : performance.now() / 30000);
      g.beginPath();
      for (let i = 0; i < m * 2; i++) { const v = still ? 0.12 : vals[i < m ? i : 2 * m - 1 - i], a = (i / (m * 2)) * Math.PI * 2, r1 = R, r2 = R + 3 + v * L; g.moveTo(Math.cos(a) * r1, Math.sin(a) * r1); g.lineTo(Math.cos(a) * r2, Math.sin(a) * r2); }
      g.stroke(); g.restore(); g.globalAlpha = 1;
    }
  }
  function rr(g, x, y, w, hh, r) { g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + hh, r); g.lineTo(x + w, y + hh); g.lineTo(x, y + hh); g.arcTo(x, y, x + w, y, r); }

  /* ================================================================ phones: drag the sheet down to close */
  function wireSwipe() {
    let y0 = null, dy = 0, tgt = null;
    const start = e => { if (!RW.isMobile() || (root.dataset.tab !== 'now' && !e.target.closest('.np-top'))) return; if (e.target.closest('input,button,a,.ly-scroll,.q-list')) return; y0 = e.touches[0].clientY; dy = 0; tgt = root; root.style.transition = 'none'; };
    const move = e => { if (y0 == null) return; dy = Math.max(0, e.touches[0].clientY - y0); root.style.transform = 'translateY(' + dy + 'px)'; };
    const end = () => { if (y0 == null) return; root.style.transition = ''; const go = dy > 130; y0 = null; if (go) { root.style.transform = ''; close(); } else root.style.transform = ''; };
    root.addEventListener('touchstart', start, { passive: true }); root.addEventListener('touchmove', move, { passive: true }); root.addEventListener('touchend', end); root.addEventListener('touchcancel', end);
    void tgt;
  }
})();
