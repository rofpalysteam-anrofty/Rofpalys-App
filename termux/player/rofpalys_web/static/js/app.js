/* Rofpalys Web - the app: login, frame (sidebar / top bar / player bar / mini player / tabs / right panel), router, keyboard
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Pages are functions  RW.views.<name>(el, args, ctx)  (see js/views.js); the router calls them with an empty element, the route arguments (decoded) and ctx = {on(ev,fn), title(text), ambient(rgb)}.  */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, lib = RW.lib, P = RW.profile, PL = RW.player;
  const root = document.getElementById('app');
  const THEME_RGB = { laut: '255 179 42', aurora: '138 164 255', modern: '31 182 122', classic: '169 111 58', cyberpunk: '255 43 214' };
  const THEMES = ['laut', 'aurora', 'modern', 'classic', 'cyberpunk'];

  /* ---------------------------------------------------------------- look: theme, accent, motion, cover colour */
  /** 'cover' (colour of the album art) or 'theme'. Not chosen yet: Aurora and Modern follow the cover, Classic and Cyberpunk keep their own colour. */
  RW.accentMode = function () {
    const ac = P.setting('accent'), th = P.setting('theme') || 'laut';
    return ac === 'cover' || ac === 'theme' ? ac : (th === 'aurora' || th === 'modern' ? 'cover' : 'theme');
  };
  /** 5.21: the look "Laut" is the new default. A person who still has the old default (Aurora) moves to it once; a person who chooses Aurora again keeps it. */
  function migrateLook() {
    try {
      if (RW.lsGet('look_v', 0) >= 2) return;
      RW.lsSet('look_v', 2);
      if (P.setting('theme') === 'aurora') P.set('theme', 'laut', true);
    } catch (e) { /* the old look stays */ }
  }
  RW.applyLook = function () {
    const th = P.setting('theme') || 'laut', de = document.documentElement;
    de.dataset.theme = THEMES.includes(th) ? th : 'laut';
    de.dataset.disc = P.setting('disc') === false ? 'off' : 'on';
    de.dataset.accent = RW.accentMode();
    de.classList.toggle('nomotion', RW.reduceMotion());
    const meta = document.querySelector('meta[name=theme-color]');
    if (meta) meta.content = getComputedStyle(de).getPropertyValue('--bg').trim() || '#0a0b0d';
    paintAmbient();
  };
  let ambLayer = 0, curAmb = null;
  function paintAmbient() {
    const stage = document.querySelector('.ambient'); if (!stage) return;
    const rgb = curAmb || THEME_RGB[document.documentElement.dataset.theme] || THEME_RGB.laut;
    const layers = stage.children; ambLayer = 1 - ambLayer;
    const on = layers[ambLayer], off = layers[1 - ambLayer];
    on.style.setProperty('--amb', rgb.replace(/ /g, ', ')); on.classList.add('on'); off.classList.remove('on');
  }
  /** a page may tint the top of the page with its own colour: RW.setAmbient([r,g,b]) ; RW.setAmbient(null) = the colour of the song that plays */
  RW.setAmbient = rgb => { curAmb = rgb ? rgb.slice(0, 3).join(' ') : (nowRgb || null); paintAmbient(); };
  let nowRgb = null;
  async function paintTrack(s) {
    const c = await RW.coverColor(s ? s.id : null);
    if (PL.song() !== s && s) return;
    nowRgb = s ? c.r + ' ' + c.g + ' ' + c.b : null;                       // the raw colour tints the backgrounds ...
    document.documentElement.style.setProperty('--cover-rgb', s && c.acc ? c.acc.join(' ') : THEME_RGB[document.documentElement.dataset.theme]);   // ... a bright version is the accent
    if (!pageAmbient) { curAmb = nowRgb; paintAmbient(); }
    const mini = document.querySelector('.mini'); if (mini) mini.style.setProperty('--amb', (nowRgb || THEME_RGB.laut).replace(/ /g, ', '));
  }
  let pageAmbient = false;

  /* ---------------------------------------------------------------- login */
  let loginOpen = false;
  function showLogin(reason) {
    if (loginOpen) return; loginOpen = true;
    RW.clear(root); document.querySelectorAll('#np,.menu-back,.modal-back').forEach(e => e.remove());
    const S = RW.state.session || {}, env = RW.appenv || {};
    const accounts = !!(S.accounts && RW.acct && RW.acct.flow);
    let timer = null;
    const card = h('div.login-card');
    const shake = () => { card.classList.remove('shake'); void card.offsetWidth; card.classList.add('shake'); };
    const done = name => { RW.lsSet('name', name); loginOpen = false; clearTimeout(timer); start(); };

    const langs = h('div.lang');
    Object.entries(RW.i18n.langs).forEach(([code, label]) => langs.appendChild(h('button', { type: 'button', class: code === RW.i18n.lang ? 'on' : '', text: label, on: { click: async () => { loginOpen = false; clearTimeout(timer); await RW.setLang(code); showLogin(reason); } } })));

    if (accounts) {
      /* welcome -> Free Registration | Sign in with Account  (the model of the app) */
      const flow = RW.acct.flow({ session: S, reason, done, shake });
      card.classList.add('auth-card');
      card.appendChild(flow);
    } else {
      card.append(RW.logo(84, 'hero'), h('h1', { text: 'Rofpalys' }), h('p.sub', { text: RW.t('login.offline') }), h('button', { type: 'button', class: 'btn primary pill', text: RW.t('common.retry'), on: { click: () => location.reload() } }));
    }

    /* "App Rofpalys  [Download]" - on the web page only (the app itself does not offer its own download) */
    if (S.apk && RW.acct && !env.inApp) {
      const dl = h('button', { type: 'button', class: 'btn pill app-dl', on: { click: () => RW.acct.appModal() } }, h('span', { html: RW.icon('download', 16) }), h('span', { text: RW.t('app.download') }));
      card.appendChild(h('div.login-app', h('div.la-ic', { html: RW.icon('phone', 22) }), h('div.la-tx', h('b', { text: RW.t('login.get_app') }), h('span', { text: RW.t('login.get_app_d') })), dl));
    }
    card.appendChild(langs);
    if (env.inApp && env.canChange) card.appendChild(h('button', { type: 'button', class: 'link login-change', text: RW.t('srv.change'), on: { click: () => RW.appChangeServer() } }));
    root.appendChild(h('div.login', h('i.blob.b1'), h('i.blob.b2'), h('i.blob.b3'), card));
    RW.applyLook();
  }
  RW.on('auth:lost', async () => { if (RW.state.user) { RW.state.user = null; PL.pause(); } await RW.refreshSession(); showLogin('expired'); });

  /* ---------------------------------------------------------------- frame */
  const els = {};
  function mountShell() {
    RW.clear(root);
    const shell = h('div', { class: 'shell' + (RW.lsGet('side_min', false) && document.documentElement.dataset.theme !== 'aurora' ? ' side-min' : '') + (RW.lsGet('right', false) ? ' with-right' : '') });
    els.shell = shell;

    /* sidebar */
    const chatOn = !!(RW.chat && RW.chat.enabled());
    const navDefs = [['home', 'home', 'nav.home'], ['search', 'search', 'nav.search'], ['library', 'library', 'nav.library'], ['studio', 'mixer', 'studio.title'], ...(chatOn ? [['chat', 'chat', 'nav.chat']] : []), ['listeners', 'users', 'nav.listeners'], ['settings', 'settings', 'nav.settings']];
    const nav = h('nav.nav', { 'aria-label': 'Main' }, navDefs.map(([r, ic, k]) => {
      const a = h('a', { class: 'nav-i', href: '#/' + r, data: { r }, title: RW.t(k) }); a.innerHTML = RW.icon(ic, 24) + '<span class="nl"></span>'; a.querySelector('.nl').textContent = RW.t(k);
      if (r === 'listeners') { a.appendChild(h('span.badge', { hidden: true })); }
      if (r === 'chat') { a.appendChild(h('span.cbadge', { hidden: true })); }
      return a;
    }));
    els.libList = h('div.lib-list');
    const collapse = h('div.t', { title: RW.t('nav.collapse'), on: { click: () => { shell.classList.toggle('side-min'); RW.lsSet('side_min', shell.classList.contains('side-min')); } } }); collapse.innerHTML = RW.icon('library', 24) + '<span></span>'; collapse.lastChild.textContent = RW.t('nav.your_library');
    const addPl = RW.btn('plus', { cls: 'add', label: RW.t('playlist.new'), on: { click: () => ui.newPlaylist().then(p => p && RW.go('#/playlist/' + p.id)) } });
    const appCard = appOffer() ? h('a.side-app', { href: '#/app', title: RW.t('app.nav') }, h('span.sa-ic', { html: RW.icon('phone', 20) }), h('span.sa-tx', h('b', { text: RW.t('app.nav') }), h('em', { text: RW.t('app.download') }))) : null;
    const side = h('aside.side', h('div.side-top', h('a.brand', { href: '#/home' }, h('img', { src: '/img/icon.svg', alt: '' }), h('span', { text: 'Rofpalys' }), h('em', { text: 'web' })), nav),
      h('div.lib-panel', h('div.lib-head', collapse, addPl), els.libList), appCard);

    /* top bar */
    const search = h('input', { type: 'search', placeholder: RW.t('search.placeholder'), 'aria-label': RW.t('nav.search'), autocomplete: 'off', spellcheck: 'false', enterkeyhint: 'search' });
    els.search = search;
    const searchBox = h('div.top-search'); searchBox.innerHTML = RW.icon('search', 20); searchBox.append(search, h('kbd', { text: '/' }));
    const pill = h('a.pill-listen', { href: '#/listeners', hidden: true }); pill.innerHTML = '<i class="dot"></i><span></span>'; els.pill = pill;
    const av = h('button', { type: 'button', class: 'avatar-btn', 'aria-label': RW.t('menu.account'), on: { click: e => { if (RW.isMobile() && RW.drawer) RW.drawer.open(); else userMenu(e.currentTarget); } } }, h('div.avatar', { text: ((RW.state.user && RW.state.user.name) || '?').slice(0, 1) }), chatOn ? h('span.cbadge.on-av', { hidden: true }) : null);
    const top = h('header.top', h('div.brand-m', h('img', { src: '/img/icon.svg', alt: '' }), h('span', { text: 'Rofpalys' })),
      RW.btn('chev-left', { cls: 'nav-btn', label: RW.t('common.back'), on: { click: () => history.back() } }), RW.btn('chev-right', { cls: 'nav-btn', label: RW.t('common.next'), on: { click: () => history.forward() } }),
      searchBox, h('div.spacer'), pill, av);
    els.top = top;
    els.main = h('main.main#main', { tabindex: -1 }, h('div#view.view'));
    els.main.addEventListener('scroll', RW.throttle(() => top.classList.toggle('solid', els.main.scrollTop > 40), 80), { passive: true });
    const stage = h('div.stage', h('div.ambient', h('i'), h('i')), top, els.main);

    /* right panel */
    els.right = h('aside.right', h('div.rp'));
    /* player bar */
    const bar = buildBar();
    /* phones: mini player + tabs */
    const mini = buildMini();
    const tabs = h('nav.tabs', { 'aria-label': 'Main' }, [['home', '#/home', 'home', 'nav.home'], ['search', '#/search', 'search', 'nav.search'], ['library', '#/library/artists', 'library', 'nav.my_library'], ['playlists', '#/library/playlists', 'playlist', 'nav.playlist']].map(([r, href, ic, k]) => {
      const a = h('a', { class: 'tab', href, data: { r } }); a.innerHTML = RW.icon(ic, 24) + '<span></span>'; a.lastChild.textContent = RW.t(k);
      return a;
    }));
    shell.append(side, stage, els.right, bar, mini, tabs);
    root.appendChild(shell);
    wireSearch();
    renderLib(); renderBarTrack(PL.song()); renderBarState(); renderMode(); renderRight(); paintAmbient(); updateListeners();
    if (PL.song()) paintTrack(PL.song());
  }

  function buildBar() {
    const b = {};
    b.cover = h('div.cover-slot'); b.title = h('div.bar-title', { role: 'button', tabindex: 0, on: { click: () => RW.np && RW.np.open() } }); b.artist = h('div.bar-artist'); b.heart = h('span.heart');
    const left = h('div.bar-l', b.cover, h('div.bt', b.title, b.artist), b.heart);
    b.shuffle = RW.btn('shuffle', { label: RW.t('player.shuffle'), size: 18, on: { click: () => PL.toggleShuffle() } });
    b.prev = RW.btn('prev', { label: RW.t('player.prev'), size: 20, on: { click: () => PL.prev() } });
    b.play = h('button', { type: 'button', class: 'bar-play', 'aria-label': RW.t('common.play'), on: { click: () => PL.toggle() } });
    b.next = RW.btn('next', { label: RW.t('player.next'), size: 20, on: { click: () => PL.next() } });
    b.repeat = RW.btn('repeat', { label: RW.t('player.repeat'), size: 18, on: { click: () => PL.cycleRepeat() } });
    b.cur = h('span', { text: '0:00' }); b.dur = h('span', { text: '0:00' });
    b.seek = h('input', { class: 'rng', type: 'range', min: 0, max: 1000, value: 0, step: 1, 'aria-label': RW.t('player.seek') });
    wireSeek(b.seek, b.cur);
    const center = h('div.bar-c', h('div.bar-ctl', b.shuffle, b.prev, b.play, b.next, b.repeat), h('div.bar-seek', b.cur, b.seek, b.dur));
    b.lyr = RW.btn('lyrics', { label: RW.t('player.lyrics'), size: 18, on: { click: () => RW.np && RW.np.open('lyrics') } });
    b.queue = RW.btn('queue', { label: RW.t('nav.queue'), size: 18, on: { click: () => RW.go('#/queue') } });
    b.panel = RW.btn('sliders', { label: RW.t('player.panel'), size: 18, on: { click: () => toggleRight() } });
    b.mute = RW.btn('volume', { label: RW.t('player.mute'), size: 18, on: { click: () => PL.toggleMute() } });
    b.vol = h('input', { class: 'rng', type: 'range', min: 0, max: 100, value: 85, 'aria-label': RW.t('player.volume') });
    b.vol.addEventListener('input', () => { PL.setVolume(b.vol.value / 100); b.vol.style.setProperty('--p', b.vol.value + '%'); });
    b.expand = RW.btn('expand', { label: RW.t('player.fullscreen'), size: 18, on: { click: () => RW.np && RW.np.open() } });
    const right = h('div.bar-r', b.lyr, b.queue, b.panel, b.mute, h('div.bar-vol', b.vol), b.expand);
    const bar = h('footer.bar', left, center, right);
    els.bar = Object.assign(bar, { b });
    return bar;
  }
  function buildMini() {
    const m = {};
    m.cover = h('div.cover-slot'); m.t = h('b'); m.a = h('span'); m.prog = h('i');
    m.play = h('button', { type: 'button', class: 'mini-play', 'aria-label': RW.t('common.play'), on: { click: e => { e.stopPropagation(); PL.toggle(); } } });
    m.heart = h('span.heart');
    const el = h('div.mini.hide', { role: 'button', tabindex: 0, on: { click: () => RW.np && RW.np.open() } }, m.cover, h('div.mt', m.t, m.a), m.heart, m.play, h('div.mini-prog', m.prog));
    let y0 = null;
    el.addEventListener('touchstart', e => { y0 = e.touches[0].clientY; }, { passive: true });
    el.addEventListener('touchend', e => { if (y0 != null && y0 - e.changedTouches[0].clientY > 30 && RW.np) RW.np.open(); y0 = null; }, { passive: true });
    els.mini = Object.assign(el, { m });
    return el;
  }
  function wireSeek(input, curEl) {
    let drag = false;
    input.addEventListener('pointerdown', () => { drag = true; input.classList.add('drag'); });
    const end = () => { if (drag) { drag = false; input.classList.remove('drag'); } };
    addEventListener('pointerup', end); addEventListener('pointercancel', end);
    input.addEventListener('input', () => { input.style.setProperty('--p', (input.value / 10) + '%'); const d = PL.duration(); if (curEl) curEl.textContent = RW.fmt(input.value / 1000 * d); });
    input.addEventListener('change', () => { const d = PL.duration(); if (d) PL.seek(input.value / 1000 * d); });
    input.isDragging = () => drag;
  }

  /* ---------------------------------------------------------------- the player bar follows the player */
  function heartFor(slot, s) { RW.clear(slot); if (s) slot.appendChild(ui.heart(s.id)); }
  function renderBarTrack(s) {
    if (!els.bar) return;
    const b = els.bar.b, m = els.mini.m;
    els.bar.classList.toggle('bar-empty', !s);
    RW.clear(b.cover); RW.clear(m.cover);
    if (s) {
      const cv = ui.cover(s.id, { size: 96, eager: true }); cv.addEventListener('click', () => RW.np && RW.np.open()); b.cover.appendChild(cv); m.cover.appendChild(ui.cover(s.id, { size: 96, eager: true }));
    } else b.cover.appendChild(ui.cover(null));
    b.title.textContent = s ? s.title : RW.t('player.nothing'); RW.clear(b.artist); if (s) ui.artistLinks(s).forEach(n => b.artist.appendChild(n));
    m.t.textContent = s ? s.title : ''; m.a.textContent = s ? (s.artist || RW.t('common.unknown_artist')) : '';
    heartFor(b.heart, s); heartFor(m.heart, s);
    els.mini.classList.toggle('hide', !s);
    b.dur.textContent = s && s.dur ? RW.fmt(s.dur) : '0:00';
    document.title = s ? s.title + ' · ' + (s.artist || 'Rofpalys') : 'Rofpalys Web';
    renderRight();
    if (b.seek && !b.seek.isDragging()) { b.seek.value = 0; b.seek.style.setProperty('--p', '0%'); b.cur.textContent = '0:00'; }
  }
  function renderBarState() {
    if (!els.bar) return;
    const on = PL.playing, b = els.bar.b, m = els.mini.m;
    b.play.innerHTML = RW.icon(on ? 'pause' : 'play', 20); m.play.innerHTML = RW.icon(on ? 'pause' : 'play', 20);
    b.play.setAttribute('aria-label', on ? RW.t('common.pause') : RW.t('common.play'));
    b.play.classList.toggle('busy', !!PL.buffering && on);
  }
  function renderMode() {
    if (!els.bar) return;
    const b = els.bar.b;
    b.shuffle.classList.toggle('on', PL.shuffle); b.repeat.classList.toggle('on', PL.repeat !== 'off'); RW.setIcon(b.repeat, PL.repeat === 'one' ? 'repeat-one' : 'repeat', 18);
    const v = PL.muted ? 0 : PL.volume; RW.setIcon(b.mute, v === 0 ? 'mute' : v < 0.45 ? 'volume-low' : 'volume', 18);
    b.vol.value = Math.round(PL.volume * 100); b.vol.style.setProperty('--p', Math.round((PL.muted ? 0 : PL.volume) * 100) + '%');
  }
  function renderTime() {
    if (!els.bar) return;
    const b = els.bar.b, t = PL.now(), d = PL.duration();
    if (!b.seek.isDragging()) { const p = d ? RW.clamp(t / d, 0, 1) : 0; b.seek.value = Math.round(p * 1000); b.seek.style.setProperty('--p', (p * 100) + '%'); b.cur.textContent = RW.fmt(t); }
    b.dur.textContent = d ? RW.fmt(d) : '0:00';
    els.mini.m.prog.style.width = (d ? RW.clamp(t / d, 0, 1) * 100 : 0) + '%';
  }
  RW.on('player:track', s => { renderBarTrack(s); paintTrack(s); });
  RW.on('player:state', renderBarState); RW.on('player:buffering', renderBarState); RW.on('player:mode', renderMode); RW.on('player:time', renderTime);
  RW.on('player:queue', () => renderRight());
  setInterval(() => { if (PL.playing) renderTime(); }, 250);

  /* ---------------------------------------------------------------- right panel: what plays now + next */
  function toggleRight(force) {
    const on = force === undefined ? !els.shell.classList.contains('with-right') : force;
    els.shell.classList.toggle('with-right', on); RW.lsSet('right', on); els.bar.b.panel.classList.toggle('on', on); renderRight();
  }
  function renderRight() {
    if (!els.right) return;
    const box = els.right.firstChild; RW.clear(box);
    if (!els.shell.classList.contains('with-right')) return;
    const s = PL.song();
    box.appendChild(h('div.rp-head', h('span', { text: PL.ctx && PL.ctx.name ? PL.ctx.name : RW.t('player.now') }), RW.btn('close', { label: RW.t('common.close'), size: 18, on: { click: () => toggleRight(false) } })));
    if (!s) { box.appendChild(ui.empty('note', RW.t('player.nothing'), RW.t('player.nothing_sub'))); return; }
    box.appendChild(h('div.rp-cover-wrap', { key: s.id }, ui.cover(s.id, { size: 640, eager: true })));
    box.appendChild(h('div', h('div.rp-title', { text: s.title }), h('div.rp-artist', ui.artistLinks(s))));
    const next = PL.queue.slice(PL.index + 1, PL.index + 6);
    if (next.length) {
      const list = h('div.rp-next', h('h4', { text: RW.t('queue.next') }));
      next.forEach((id, k) => { const ns = lib.song(id); if (!ns) return; const row = ui.songRow(ns, { queue: [ns.id] }); row.addEventListener('dblclick', () => PL.playAt(PL.index + 1 + k)); row.addEventListener('click', e => { if (!e.target.closest('button,a')) PL.playAt(PL.index + 1 + k); }); list.appendChild(row); });
      box.appendChild(list);
    }
  }

  /* ---------------------------------------------------------------- sidebar library list + badges */
  function renderLib() {
    if (!els.libList) return;
    RW.clear(els.libList);
    const liked = h('div', { class: 'lib-item liked', data: { href: '#/liked' }, on: { click: () => RW.go('#/liked') } }, h('div.cover', { style: { aspectRatio: '1', display: 'grid', placeItems: 'center' }, html: RW.icon('heart-fill', 22) }), h('div.lt', h('b', { text: RW.t('nav.liked') }), h('span', { text: RW.t('playlist.kind') })));
    liked.querySelector('.cover').style.color = '#fff';
    els.libList.appendChild(liked);
    P.data.playlists.forEach(p => els.libList.appendChild(h('div', { class: 'lib-item', data: { href: '#/playlist/' + p.id }, title: p.name, on: { click: () => RW.go('#/playlist/' + p.id) } },
      ui.collage(p.songs.slice(0, 4), { size: 96 }), h('div.lt', h('b', { text: p.name }), h('span', { text: RW.t('playlist.kind') })))));
    markNav();
  }
  RW.on('profile:change', k => { if (k === 'playlists' || k === 'fav' || k === 'load') renderLib(); });

  let listenersN = 0;
  async function updateListeners() {
    if (!RW.state.user || document.hidden) return;
    try {
      const r = await RW.api.get('/api/listeners'); const others = r.listeners.filter(x => !x.me); RW.state.listeners = r.listeners; listenersN = others.length;
      RW.emit('listeners', r.listeners);
      document.querySelectorAll('.nav-i .badge,.tab .badge').forEach(b => { b.hidden = !listenersN; b.textContent = listenersN; });
      if (els.pill) { els.pill.hidden = !listenersN || RW.isMobile(); els.pill.lastChild.textContent = RW.t(listenersN === 1 ? 'listeners.n_one' : 'listeners.n_other', { n: listenersN }); }
    } catch (e) { /* offline */ }
  }
  setInterval(() => { if (!document.hidden) updateListeners(); }, 10000);          // not in the background: nobody looks, and each poll goes through the tunnel

  function markNav() {
    const seg = location.hash.slice(2).split('/'), r = seg[0] || 'home', href = location.hash;
    const tabKey = (r === 'library' && seg[1] === 'playlists') || r === 'playlist' || r === 'liked' ? 'playlists' : ['library', 'artist', 'album', 'songs', 'recent', 'genre', 'mix'].includes(r) ? 'library' : r;
    document.querySelectorAll('.nav-i').forEach(a => a.classList.toggle('on', a.dataset.r === r));
    document.querySelectorAll('.tab').forEach(a => a.classList.toggle('on', a.dataset.r === tabKey));
    document.querySelectorAll('.lib-item').forEach(a => a.classList.toggle('on', a.dataset.href === href));
    document.querySelector('.nav-i[data-r="library"]') && document.querySelector('.nav-i[data-r="library"]').classList.toggle('on', ['library', 'artist', 'album'].includes(r));
  }

  /* ---------------------------------------------------------------- search box in the top bar */
  function wireSearch() {
    const s = els.search; let t;
    s.addEventListener('focus', () => { if (!location.hash.startsWith('#/search')) RW.go('#/search'); });
    s.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { const q = s.value.trim(); const h2 = q ? '#/search/' + encodeURIComponent(q) : '#/search'; if (location.hash !== h2) history.replaceState(null, '', h2), route(true); }, 220); });
    s.addEventListener('keydown', e => { if (e.key === 'Escape') { s.value = ''; s.dispatchEvent(new Event('input')); s.blur(); } });
  }

  /* ---------------------------------------------------------------- menus */
  const appOffer = () => !!(RW.state.session && RW.state.session.apk && RW.acct && !(RW.appenv && RW.appenv.inApp));
  function userMenu(anchor) {
    const langs = Object.entries(RW.i18n.langs).map(([c, n]) => ({ label: n, check: c === RW.i18n.lang, on: async () => { P.set('lang', c); await RW.setLang(c); } }));
    const themes = [['laut', 'Laut'], ['aurora', 'Aurora'], ['modern', 'Modern'], ['classic', 'Classic'], ['cyberpunk', 'Cyberpunk']].map(([c, n]) => ({ label: n, check: (P.setting('theme') || 'laut') === c, on: () => { P.set('theme', c); RW.applyLook(); } }));
    ui.menu([
      { label: RW.t('nav.settings'), icon: 'settings', on: () => RW.go('#/settings') },
      { label: RW.t('drawer.stats'), icon: 'chart', on: () => RW.go('#/stats') },
      { label: RW.t('studio.title'), icon: 'mixer', on: () => RW.go('#/studio') },
      { label: RW.t('settings.language'), icon: 'globe', sub: langs },
      { label: RW.t('settings.theme'), icon: 'palette', sub: themes },
      { label: RW.t('menu.shortcuts'), icon: 'keyboard', on: showShortcuts },
      ...(appOffer() ? [{ label: RW.t('app.nav'), icon: 'download', on: () => RW.go('#/app') }] : []),
      '-',
      { label: RW.t('menu.logout'), icon: 'logout', danger: true, on: logout },
    ], { anchor, right: true, title: (RW.state.user && RW.state.user.name) || '' });
  }
  async function logout(gone) { if (gone !== true) { try { await RW.api.post('/api/logout'); } catch (e) { /* */ } } PL.pause(); RW.state.user = null; loginOpen = false; try { if (RW.cc) await RW.cc.forget(); if (RW.chat) RW.chat.reset(); } catch (e) { /* */ } await RW.refreshSession(); showLogin(); }
  RW.logout = logout;
  function showShortcuts() {
    const rows = [['Space', 'kb.play'], ['← / →', 'kb.seek'], ['Shift + ← / →', 'kb.seek_big'], ['↑ / ↓', 'kb.volume'], ['N / P', 'kb.next_prev'], ['S / R', 'kb.shuffle_repeat'], ['L', 'kb.like'], ['M', 'kb.mute'], ['F', 'kb.full'], ['Y', 'kb.lyrics'], ['Q', 'kb.queue'], ['/', 'kb.search'], ['?', 'kb.help'], ['Esc', 'kb.close']];
    const g = h('div.kbd-grid'); rows.forEach(([k, d]) => g.append(h('kbd', { text: k }), h('span', { text: RW.t(d) })));
    ui.modal({ title: RW.t('menu.shortcuts'), body: g, actions: [{ label: RW.t('common.close'), primary: true }] });
  }
  RW.showShortcuts = showShortcuts;

  /* ---------------------------------------------------------------- keyboard */
  addEventListener('keydown', e => {
    const tg = e.target, typing = tg && (/^(INPUT|TEXTAREA|SELECT)$/.test(tg.tagName) && tg.type !== 'range') || (tg && tg.isContentEditable);
    if (!RW.state.user || e.ctrlKey || e.metaKey || e.altKey) return;
    if (typing) return;
    const k = e.key;
    const np = RW.np && RW.np.isOpen && RW.np.isOpen();
    if (k === ' ' && !(tg && tg.closest && tg.closest('button,a,.row'))) { e.preventDefault(); PL.toggle(); }
    else if (k === 'ArrowRight') { e.preventDefault(); PL.seekBy(e.shiftKey ? 15 : 5); }
    else if (k === 'ArrowLeft') { e.preventDefault(); PL.seekBy(e.shiftKey ? -15 : -5); }
    else if (k === 'ArrowUp') { e.preventDefault(); PL.setVolume(PL.volume + 0.05); }
    else if (k === 'ArrowDown') { e.preventDefault(); PL.setVolume(PL.volume - 0.05); }
    else if (k === 'n' || k === 'N') PL.next(); else if (k === 'p' || k === 'P') PL.prev();
    else if (k === 's' || k === 'S') PL.toggleShuffle(); else if (k === 'r' || k === 'R') PL.cycleRepeat();
    else if (k === 'm' || k === 'M') PL.toggleMute();
    else if (k === 'l' || k === 'L') { const s = PL.song(); if (s) { const on = P.toggleFav(s.id); ui.toast(RW.t(on ? 'song.liked_toast' : 'song.unliked_toast'), on ? 'heart-fill' : 'heart'); } }
    else if (k === 'f' || k === 'F') { if (RW.np) np ? RW.np.close() : RW.np.open(); }
    else if (k === 'y' || k === 'Y') { if (RW.np) RW.np.open('lyrics'); }
    else if (k === 'q' || k === 'Q') RW.go('#/queue');
    else if (k === '/') { e.preventDefault(); if (RW.isMobile()) RW.go('#/search'); else els.search.focus(); }
    else if (k === '?') showShortcuts();
    else if (k === 'Escape' && np) RW.np.close();
  });

  /* ---------------------------------------------------------------- router */
  const ROUTES = [['home', /^home$/], ['search', /^search(?:\/(.*))?$/], ['library', /^library(?:\/([a-z]+))?$/], ['artist', /^artist\/(.+)$/], ['album', /^album\/(.+)$/], ['playlist', /^playlist\/([0-9a-f]{8})$/],
    ['liked', /^liked$/], ['recent', /^recent$/], ['songs', /^songs$/], ['queue', /^queue$/], ['listeners', /^listeners$/], ['app', /^app$/], ['settings', /^settings(?:\/([a-z]+))?$/], ['mix', /^mix\/(.+)$/], ['genre', /^genre\/(.+)$/], ['top', /^top$/],
    ['chat', /^chat(?:\/(.*))?$/], ['studio', /^studio(?:\/([a-z]+))?$/], ['stats', /^stats$/], ['soon', /^soon\/([a-z]+)$/]];
  let cur = null;
  function route(soft) {
    if (!els.main) return;
    const path = location.hash.replace(/^#\/?/, '') || 'home';
    let name = 'home', args = [];
    for (const [n, re] of ROUTES) { const m = re.exec(path); if (m) { name = n; args = m.slice(1).map(x => { try { return x == null ? '' : decodeURIComponent(x); } catch (e) { return x; } }); break; } }
    if (cur && cur.destroy) { try { cur.destroy(); } catch (e) { console.error(e); } }
    const handlers = [];
    const ctx = { name, args, destroyed: false, on: (ev, fn) => { const off = RW.on(ev, (a, b) => { if (!ctx.destroyed) fn(a, b); }); handlers.push(off); return off; },
      cleanup: fn => { handlers.push(fn); }, title: t => { document.title = (t ? t + ' · ' : '') + 'Rofpalys Web'; }, ambient: rgb => { pageAmbient = !!rgb; RW.setAmbient(rgb); } };
    cur = { destroy: () => { ctx.destroyed = true; handlers.forEach(f => f()); pageAmbient = false; } };
    pageAmbient = false; RW.setAmbient(null);
    const view = h('div.view#view', { data: { route: name } });
    const old = document.getElementById('view');
    if (old) old.replaceWith(view); else els.main.appendChild(view);
    if (!soft) els.main.scrollTop = 0;
    markNav();
    if (name !== 'search' && els.search && document.activeElement !== els.search) els.search.value = '';
    if (name === 'search' && els.search && document.activeElement !== els.search) els.search.value = args[0] || '';
    const fn = RW.views[name];
    try {
      if (!fn) { view.appendChild(ui.empty('info', RW.t('common.soon'), name)); return; }
      const res = fn(view, args, ctx);
      if (res && res.then) res.catch(err => fail(view, err));
    } catch (err) { fail(view, err); }
    RW.emit('route', name, args);
  }
  function fail(view, err) { console.error('[RW] view', err); RW.clear(view); view.appendChild(ui.empty('info', RW.t('common.error'), String(err && err.message || err))); }
  RW.route = route;
  addEventListener('hashchange', () => { ui.closeMenu(); route(false); });
  RW.on('route:again', () => route(false));
  RW.on('lang:change', () => { if (RW.state.user) { mountShell(); route(false); if (RW.np && RW.np.init) RW.np.init(); } });
  RW.on('setting:motion', RW.applyLook); RW.on('setting:accent', RW.applyLook); RW.on('setting:theme', RW.applyLook);
  matchMedia('(max-width: 859px)').addEventListener('change', () => { if (RW.state.user) { renderRight(); updateListeners(); } });

  /* ---------------------------------------------------------------- start */
  async function start() {
    RW.clear(root);
    root.appendChild(h('div.login', h('i.blob.b1'), h('i.blob.b2'), RW.logo(84, 'hero')));
    try {
      await Promise.all([P.load(), lib.load(), RW.refreshSession()]);
    } catch (e) { if (e.message !== 'login') { RW.clear(root); if (e.status === 0 || e.message === 'offline') RW.srv.show({ reload: true }); else root.appendChild(ui.empty('wifi', RW.t('login.offline'), '', { label: RW.t('common.retry'), on: () => location.reload() })); } return; }
    const want = P.setting('lang') || RW.lsGet('lang', '') || RW.detectLang();
    if (want !== RW.i18n.lang) await RW.setLang(want);
    migrateLook();
    RW.applyLook();
    PL.restore();
    mountShell();
    if (RW.np && RW.np.init) RW.np.init();
    if (!location.hash || location.hash === '#') history.replaceState(null, '', '#/home');
    route(false);
    lib.watch();
    lib.autoScan();
    updateListeners();
    RW.api.get('/api/info').then(i => { RW.state.info = i; }).catch(() => { });
    RW.emit('ready');
  }
  RW.on('profile:change', k => { if (k === 'settings') RW.applyLook(); });

  async function boot() {
    RW.applyLook = RW.applyLook;
    const th0 = RW.lsGet('s_theme', 'laut'), th = th0 === 'aurora' && RW.lsGet('look_v', 0) < 2 ? 'laut' : th0; document.documentElement.dataset.theme = THEMES.includes(th) ? th : 'laut';
    { const a = RW.lsGet('s_accent', ''), t = th; document.documentElement.dataset.accent = a === 'cover' || a === 'theme' ? a : (t === 'aurora' || t === 'modern' ? 'cover' : 'theme'); }
    await RW.setLang(RW.lsGet('lang', '') || RW.detectLang());
    let s = null;
    try { s = await RW.api.get('/api/session'); } catch (e) { root.appendChild(h('div.login', h('i.blob.b1'), h('i.blob.b2'), RW.logo(84, 'hero'))); RW.srv.show({ reload: true }); return; }
    RW.state.session = s;
    RW.state.info.host = s.host;
    if (s.ok) { RW.state.user = { name: s.name }; start(); } else showLogin();
  }
  if (document.readyState === 'complete') boot(); else addEventListener('load', boot);   // after every script (views.js ...) has run
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) navigator.serviceWorker.register('/sw.js').catch(() => { });
})();
