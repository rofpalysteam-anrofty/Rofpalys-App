/* Rofpalys Web - pages: home, search, library, artist, album, playlist, liked, recent, top, songs, mix, genre, queue, listeners
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Every page is  RW.views.<name>(el, args, ctx)  (see app.js).  The file is ordered like this:
     1. small helpers   2. mixes (Daily Mix, Discover ...)   3. cards, heroes, buttons, lists   4. one function per page.
   Rule: titles / artists / albums come from the phone's files. They are only put on the page with RW.h() (textContent) - never with innerHTML. */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, lib = RW.lib, P = RW.profile, PL = RW.player;
  const V = RW.views;
  const T = (k, v) => RW.t(k, v);
  const TN = (k, n) => RW.tn(k, n);

  /* ================================================================ 1. small helpers */
  const UNKNOWN = '—';                                          // lib.js names artist-less songs with this dash
  const SEP = ' · ';
  const hueOf = RW.hueOf;
  const nameOf = n => (!n || n === UNKNOWN ? T('common.unknown_artist') : n);
  const rise = (el, i) => { el.classList.add('rise'); el.style.setProperty('--i', Math.min(i || 0, 9)); return el; };
  const setKids = (el, nodes) => { RW.clear(el); (Array.isArray(nodes) ? nodes : [nodes]).forEach(n => n && el.appendChild(n)); return el; };
  const playsOf = s => P.data.plays[s.id] || 0;
  const byAdded = (a, b) => (b.added || 0) - (a.added || 0) || a.title.localeCompare(b.title);
  const byTitle = (a, b) => a.title.localeCompare(b.title);
  const byPlays = (a, b) => playsOf(b) - playsOf(a) || byAdded(a, b);
  const userName = () => (RW.state.user && RW.state.user.name) || '';
  const hrefMix = id => '#/mix/' + encodeURIComponent(id);
  const hrefGenre = name => '#/genre/' + encodeURIComponent(name);
  const albumCtx = al => ({ name: al.name, href: RW.albumHref(al.key) });
  const artistCtx = a => ({ name: nameOf(a.name), href: RW.artistHref(a.name) });
  const playlistCtx = p => ({ name: p.name, href: '#/playlist/' + p.id });
  const uniq = list => Array.from(new Set(list));

  /** song id -> album object (built once per library) */
  let albumIdx = { src: null, map: new Map() };
  function albumOf(s) {
    if (albumIdx.src !== lib.albums) { albumIdx = { src: lib.albums, map: new Map() }; lib.albums.forEach(a => a.songs.forEach(x => albumIdx.map.set(x.id, a))); }
    return albumIdx.map.get(s.id);
  }
  /** albums of one artist (objects) */
  function albumsOfArtist(a) { return Array.from(a.albums).map(k => lib.albumMap.get(encodeURIComponent(k))).filter(Boolean).sort((x, y) => (y.year || 0) - (x.year || 0) || x.name.localeCompare(y.name)); }

  /** the shuffle of a mix must stay the same during one day: a small seeded random generator */
  function seeded(seed) {
    let x = 2166136261 >>> 0;
    for (let i = 0; i < seed.length; i++) { x ^= seed.charCodeAt(i); x = Math.imul(x, 16777619) >>> 0; }
    return () => { x = (x + 0x6D2B79F5) | 0; let t = Math.imul(x ^ (x >>> 15), 1 | x); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function shuffled(arr, seed) { const r = seeded(seed), a = arr.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
  const dayKey = () => { const d = new Date(); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); };

  /** draw a list of items a few at a time, so a library with thousands of albums opens at once */
  function fillChunks(box, items, make, size, vctx) {
    size = size || 48; let i = 0;
    const step = () => {
      if (i > 0 && (!box.isConnected || (vctx && vctx.destroyed))) return;
      const frag = document.createDocumentFragment();
      for (let n = 0; n < size && i < items.length; n++, i++) frag.appendChild(make(items[i], i));
      box.appendChild(frag);
      if (i < items.length) requestAnimationFrame(step);
    };
    step();
    return box;
  }

  /** look again when something changes, but not more than once in a while (profile changes: only the `kinds` given) */
  function refresher(vctx, fn, ms, events, kinds) {
    const d = RW.debounce(() => { if (!vctx.destroyed) fn(); }, ms || 400);
    kinds = kinds || ['playlists', 'load'];
    (events || ['lib:change']).forEach(ev => vctx.on(ev, a => { if (ev === 'profile:change' && !kinds.includes(a)) return; d(); }));
    return d;
  }

  /** the player says what is playing: run fn now and every time it changes (stops by itself when `node` has left the page) */
  function followPlayer(vctx, fn, node) {
    const f = RW.debounce(() => { if (!node || node.isConnected) fn(); }, 16);
    vctx.on('player:track', f); vctx.on('player:state', f); vctx.on('player:queue', f);
    fn();
  }
  const isCtx = c => !!(c && c.href && PL.ctx && PL.ctx.href === c.href && PL.queue.length);
  const isCtxPlaying = c => isCtx(c) && PL.playing;

  function playSongs(songs, c, o) { ui.playSongs(songs, Object.assign({ ctx: c }, o || {})); }
  /** play one song of a list (a second click on the playing song pauses it) */
  function playOne(s, ids, c) {
    const cur = PL.song();
    if (cur && cur.id === s.id && PL.queue.length) { PL.toggle(); return; }
    PL.playList(ids, Math.max(0, ids.indexOf(s.id)), c);
  }

  /** the matching colour of a cover goes to --hcc (animated) and tints the top of the page */
  function tint(el, songId, vctx) {
    return RW.coverColor(songId).then(c => {
      if (vctx && vctx.destroyed) return;
      el.style.setProperty('--hcc', 'rgb(' + c.r + ' ' + c.g + ' ' + c.b + ')');
      if (vctx) vctx.ambient([c.r, c.g, c.b]);
    });
  }
  /** tint from a hue (collections without one cover: mixes, genres, liked songs) */
  function tintHue(el, hue, vctx) {
    el.style.setProperty('--hcc', 'hsl(' + hue + ' 62% 40%)');
    if (vctx) vctx.ambient(hslToRgb(hue / 360, 0.62, 0.4));
  }
  function hslToRgb(hh, s, l) { const f = n => { const k = (n + hh * 12) % 12, a = s * Math.min(l, 1 - l); return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); }; return [f(0), f(8), f(4)]; }

  /* ---------------------------------------------------------------- highlight: text with <mark> around the words that matched (DOM nodes only) */
  function highlight(text, words) {
    const frag = document.createDocumentFragment();
    text = String(text || '');
    if (!words || !words.length) { frag.appendChild(document.createTextNode(text)); return frag; }
    // RW.norm() can change the length of a text (accents): keep a map from the normalised text back to the original
    let norm = '', from = [], to = [], pos = 0;
    for (const ch of text) {
      const n = RW.norm(ch);
      for (let k = 0; k < n.length; k++) { from.push(pos); to.push(pos + ch.length); }
      norm += n; pos += ch.length;
    }
    const marks = [];
    for (const w of words) { let i = norm.indexOf(w); while (i >= 0 && w) { marks.push([from[i], to[i + w.length - 1]]); i = norm.indexOf(w, i + w.length); } }
    marks.sort((a, b) => a[0] - b[0]);
    const merged = [];
    marks.forEach(m => { const l = merged[merged.length - 1]; if (l && m[0] <= l[1]) l[1] = Math.max(l[1], m[1]); else merged.push(m.slice()); });
    let at = 0;
    merged.forEach(([a, b]) => { if (a > at) frag.appendChild(document.createTextNode(text.slice(at, a))); frag.appendChild(h('mark', { text: text.slice(a, b) })); at = b; });
    if (at < text.length) frag.appendChild(document.createTextNode(text.slice(at)));
    return frag;
  }
  const wordsOf = q => RW.norm(q).split(/\s+/).filter(Boolean);

  /* ================================================================ 2. mixes (made from this profile's listening)
     RW.views.mixSongs(id) -> {title, subtitle, songs, ids}      ids: daily1..daily3 | discover | decade<year> | because-<artist key>
     RW.views.mixList()    -> the mixes Home shows (same shape + id, kind, label, big, cover) */
  let mixModel = null;
  function model() {
    const d = P.data, day = dayKey();
    const key = [lib.songs.length, lib.artists.length, d.favorites.length, d.recents[0] || '', Object.keys(d.plays).length, day].join('|');
    if (mixModel && mixModel.key === key) return mixModel;
    // how much this profile likes every artist: plays, likes and what was played lately
    const score = new Map();
    const add = (s, w) => (s.artists.length ? s.artists : [UNKNOWN]).forEach(n => { const k = RW.norm(n); score.set(k, (score.get(k) || 0) + w); });
    for (const id in d.plays) { const s = lib.song(id); if (s) add(s, d.plays[id]); }
    d.favorites.forEach(id => { const s = lib.song(id); if (s) add(s, 3); });
    d.recents.slice(0, 30).forEach((id, i) => { const s = lib.song(id); if (s) add(s, 2 - i / 20); });
    const ranked = lib.artists.filter(a => a.name !== UNKNOWN).sort((a, b) => (score.get(b.key) || 0) - (score.get(a.key) || 0) || b.songs.length - a.songs.length || a.name.localeCompare(b.name));
    const listened = ranked.filter(a => (score.get(a.key) || 0) > 0);
    mixModel = { key, day, score, ranked, listened, pool: ranked.slice(0, 15), byId: new Map(), list: null };
    return mixModel;
  }
  /** four different covers for the collage of a mix */
  function mixCover(songs) {
    const seen = new Set(), out = [];
    for (const s of songs) { const k = s.album ? s.album + '|' + s.artist : s.id; if (!seen.has(k)) { seen.add(k); out.push(s.id); if (out.length === 4) break; } }
    for (const s of songs) { if (out.length >= 4) break; if (!out.includes(s.id)) out.push(s.id); }
    return out;
  }
  const decadeOf = y => Math.floor(y / 10) * 10;

  function makeMix(M, id) {
    if (M.byId.has(id)) return M.byId.get(id);
    const seed = id + '|' + M.day;
    let m = null, r;
    const finish = (o, songs) => { if (songs.length < 3) return null; return Object.assign(o, { id, songs, ids: lib.ids(songs), cover: mixCover(songs) }); };
    if ((r = /^daily([1-3])$/.exec(id))) {
      const g = +r[1] - 1;
      const seeds = M.pool.filter((a, i) => i % 3 === g).slice(0, 4);
      if (seeds.length) {
        const mine = new Set(seeds.map(a => a.key));
        const own = uniq(seeds.flatMap(a => a.songs));
        const genres = new Set(own.map(s => s.genre).filter(Boolean));
        const near = lib.songs.filter(s => s.genre && genres.has(s.genre) && !s.artists.some(n => mine.has(RW.norm(n))));
        const list = uniq(shuffled(own, seed).slice(0, 36).concat(shuffled(near, seed + 'n').slice(0, 14)));
        const names = seeds.slice(0, 3).map(a => a.name).join(', ');
        m = finish({ kind: 'daily', title: T('mix.daily', { n: g + 1 }), subtitle: T('mix.with', { names }), label: T('mix.daily_label'), big: String(g + 1).padStart(2, '0'), n: g + 1 }, shuffled(list, seed + 'm'));
      }
    } else if (id === 'discover') {
      const fresh = lib.songs.filter(s => !P.data.plays[s.id]);
      m = finish({ kind: 'discover', title: T('mix.discover'), subtitle: T('mix.discover_sub'), label: T('mix.discover'), icon: 'sparkles' }, shuffled(fresh, seed).slice(0, 50));
    } else if ((r = /^decade(\d{4})$/.exec(id))) {
      const dec = +r[1];
      const list = lib.songs.filter(s => s.year && decadeOf(s.year) === dec).sort((a, b) => a.year - b.year || b.dur - a.dur);
      if (list.length) {
        m = finish({ kind: 'capsule', title: T('mix.capsule', { decade: dec }), subtitle: T('mix.capsule_sub', { from: list[0].year, to: list[list.length - 1].year }), label: T('mix.capsule_label'), big: String(dec % 100).padStart(2, '0') + 's', decade: dec }, list);
      }
    } else if (id.startsWith('because-')) {
      const a = lib.artistMap.get(id.slice(8));
      if (a) {
        const genres = new Set(a.songs.map(s => s.genre).filter(Boolean));
        const near = lib.songs.filter(s => s.genre && genres.has(s.genre) && !s.artists.some(n => RW.norm(n) === a.key));
        const list = uniq(a.songs.slice().sort(byPlays).slice(0, 8).concat(shuffled(near, seed).slice(0, 30)).concat(shuffled(a.songs, seed)));
        m = finish({ kind: 'because', title: T('mix.because_short', { artist: nameOf(a.name) }), subtitle: T('mix.because', { artist: nameOf(a.name) }), label: T('mix.for_you'), icon: 'star', artist: a.name }, list.slice(0, 40));
      }
    }
    M.byId.set(id, m);
    return m;
  }
  V.mixSongs = id => { const m = makeMix(model(), id); return m ? { title: m.title, subtitle: m.subtitle, songs: m.songs, ids: m.ids, mix: m } : null; };
  V.mixList = () => {
    const M = model();
    if (M.list) return M.list;
    const ids = ['daily1', 'daily2', 'daily3', 'discover'];
    // time capsules: the two decades with most songs (and plays)
    const dec = new Map();
    lib.songs.forEach(s => { if (s.year) { const k = decadeOf(s.year); dec.set(k, (dec.get(k) || 0) + 1 + playsOf(s) * 2); } });
    Array.from(dec).filter(e => e[1] >= 3).sort((a, b) => b[1] - a[1]).slice(0, 2).sort((a, b) => b[0] - a[0]).forEach(e => ids.push('decade' + e[0]));
    (M.listened.length ? M.listened : M.pool).slice(0, M.listened.length > 1 ? 2 : 1).forEach(a => ids.push('because-' + a.key));
    M.list = ids.map(i => makeMix(M, i)).filter(Boolean);
    return M.list;
  };
  const mixCtx = m => ({ name: m.title, href: hrefMix(m.id) });

  /* ================================================================ 3. building blocks */

  /* ---------------------------------------------------------------- the menu of a whole collection (album, playlist, mix ...) */
  function collectionMenu(songs, c, pos, extra) {
    const ids = lib.ids(songs);
    const items = [
      { label: T('common.play'), icon: 'play', on: () => playSongs(songs, c, { shuffle: false }) },
      { label: T('player.shuffle'), icon: 'shuffle', on: () => playSongs(songs, c, { shuffle: true }) },
      { label: T('song.play_next'), icon: 'queue', on: () => { PL.addNext(ids); ui.toast(T('queue.next_added'), 'queue'); } },
      { label: T('song.add_queue'), icon: 'plus', on: () => PL.addEnd(ids) },
      { label: T('song.add_playlist'), icon: 'playlist', on: () => ui.pickPlaylist(ids) },
    ];
    if (extra && extra.length) { items.push('-'); extra.forEach(x => items.push(x)); }
    return ui.menu(items, Object.assign({ title: c && c.name }, pos));
  }

  /* ---------------------------------------------------------------- cards */
  const typeLine = (kind, extra) => [T('view.type_' + kind)].concat(extra ? [extra] : []).join(SEP);
  function songCard(s, ids, c) {
    return ui.card({ id: s.id, title: s.title, sub: s.artist || T('common.unknown_artist'), on: () => playOne(s, ids, c), play: () => playOne(s, ids, c), menu: pos => ui.songMenu(s, pos) });
  }
  function albumCard(al, sub) {
    const c = albumCtx(al);
    return ui.card({ id: al.cover, title: al.name, sub: sub || [al.year || '', nameOf(al.artist)].filter(Boolean).join(SEP), on: () => RW.go(RW.albumHref(al.key)), play: () => playSongs(al.songs, c, { shuffle: false }), menu: pos => collectionMenu(al.songs, c, pos, [{ label: T('song.go_artist'), icon: 'user', on: () => RW.go(RW.artistHref(al.artist)) }]) });
  }
  function artistCard(a, sub) {
    const c = artistCtx(a);
    return ui.card({ id: a.cover, round: true, title: nameOf(a.name), sub: sub || T('view.type_artist'), on: () => RW.go(RW.artistHref(a.name)), play: () => playSongs(a.songs.slice().sort(byPlays), c, { shuffle: false }), menu: pos => collectionMenu(a.songs, c, pos) });
  }
  function playlistCard(p) {
    const c = playlistCtx(p);
    return ui.card({ ids: p.songs.slice(0, 4), title: p.name, sub: typeLine('playlist'), on: () => RW.go(c.href), play: () => { const s = P.playlistSongs(p.id); if (s.length) playSongs(s, c, { shuffle: false }); else RW.go(c.href); },
      menu: pos => collectionMenu(P.playlistSongs(p.id), c, pos) });
  }
  function mixCard(m) {
    const c = mixCtx(m);
    const card = ui.card({ ids: m.cover, title: m.title, sub: m.subtitle, cls: 'v-mixcard', on: () => RW.go(c.href), play: () => playSongs(m.songs, c, { shuffle: false }), menu: pos => collectionMenu(m.songs, c, pos) });
    card.style.setProperty('--h', hueOf(m.id));
    const tag = h('div.v-mixtag', h('span', { text: m.label }));
    tag.appendChild(m.icon ? h('i', { html: RW.icon(m.icon, 22) }) : h('b', { text: m.big }));
    card.querySelector('.card-art').appendChild(tag);
    return card;
  }
  /** a colourful tile for a genre (links to #/genre/<name>) */
  function genreTile(g) {
    return h('a', { class: 'tile v-genre', href: hrefGenre(g.name), style: { '--h': hueOf(g.name) } },
      h('span.v-genre-n', { text: g.name }), h('div.v-genre-art', ui.cover(g.songs[0].id, { size: 96 })));
  }
  const cardsGrid = (nodes, cls) => h('div', { class: 'cards ' + (cls || '') }, nodes.map((n, i) => (i < 18 ? rise(n, i % 9 + (i > 8 ? 0 : 0)) : n)));

  /* ---------------------------------------------------------------- round play button that shows "pause" while this collection plays */
  function playButton(getSongs, c, vctx, o) {
    o = o || {};
    const b = h('button', { type: 'button', class: 'v-play' + (o.cls ? ' ' + o.cls : '') });
    const paint = () => {
      const on = isCtxPlaying(c);
      b.classList.toggle('on', on);
      b.innerHTML = RW.icon(on ? 'pause' : 'play', o.size || 26);
      b.setAttribute('aria-label', on ? T('common.pause') : T('common.play'));
    };
    b.addEventListener('click', () => {
      if (isCtx(c)) { PL.toggle(); return; }
      const list = getSongs();
      if (list.length) playSongs(list, c, { shuffle: false });
    });
    followPlayer(vctx, paint, b);
    return b;
  }
  function shuffleButton(getSongs, c) {
    const b = RW.btn('shuffle', { cls: 'pill v-act', label: T('player.shuffle'), text: T('player.shuffle'), size: 18, on: { click: () => { const l = getSongs(); if (l.length) playSongs(l, c, { shuffle: true }); } } });
    return b;
  }
  /** "Like all": fills the heart of every song of the list (a second click takes them out again) */
  function likeAllButton(getSongs, vctx) {
    const b = RW.btn('heart', { cls: 'pill v-act v-like', label: T('view.like_all'), text: T('view.like_all'), size: 18 });
    const sync = () => {
      const l = getSongs(), all = l.length > 0 && l.every(s => P.isFav(s.id));
      b.classList.toggle('on', all);
      RW.setIcon(b, all ? 'heart-fill' : 'heart', 18);
      b.insertAdjacentHTML('beforeend', '<span class="bt"></span>');
      b.lastChild.textContent = all ? T('view.unlike_all') : T('view.like_all');
      b.setAttribute('aria-label', b.lastChild.textContent); b.title = b.lastChild.textContent;
      b.disabled = !l.length;
    };
    b.addEventListener('click', () => {
      const l = getSongs(), all = l.every(s => P.isFav(s.id));
      const todo = l.filter(s => P.isFav(s.id) === all);
      todo.forEach(s => P.toggleFav(s.id, !all));
      if (todo.length) ui.toast(T(all ? 'view.unliked_n' : 'view.liked_n', { n: todo.length }), all ? 'heart' : 'heart-fill');
      b.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.12)' }, { transform: 'scale(1)' }], { duration: 300, easing: 'cubic-bezier(.2,.9,.3,1.4)' });
    });
    const later = RW.debounce(sync, 40);
    vctx.on('fav', later); vctx.on('profile:change', k => { if (k === 'load' || k === 'fav') later(); });
    sync();
    return b;
  }
  /** play + shuffle + like all (+ extra nodes) */
  function actionBar(o) {
    const bar = h('div.v-actions', playButton(o.songs, o.ctx, o.vctx), shuffleButton(o.songs, o.ctx));
    if (o.like !== false) bar.appendChild(likeAllButton(o.songs, o.vctx));
    (o.extra || []).forEach(x => bar.appendChild(x));
    if (o.more) bar.appendChild(RW.btn('more', { cls: 'v-more', label: T('common.more'), size: 22, on: { click: e => o.more({ anchor: e.currentTarget, right: false }) } }));
    return bar;
  }

  /* ---------------------------------------------------------------- hero: tinted header of a collection page
     o: {kind, title, meta: [node|string], art: node, round, bg: songId (blurred backdrop), cls, actions: node, titleNode} */
  function hero(o) {
    const long = String(o.title || '').length > 22 ? ' long' : '';
    const title = o.titleNode || h('h1', { class: 'v-hero-title' + long, text: o.title });
    const meta = h('div.v-hero-meta');
    (o.meta || []).forEach((m, i) => { if (i) meta.appendChild(h('span.dot', { text: '·', 'aria-hidden': 'true' })); meta.appendChild(typeof m === 'string' ? h('span', { text: m }) : m); });
    const art = o.art ? h('div', { class: 'v-hero-art' + (o.round ? ' round' : '') }, o.art) : null;
    const el = h('header', { class: 'v-hero ' + (o.cls || '') },
      o.bg ? h('div.v-hero-bg', ui.cover(o.bg, { size: 256, eager: true })) : null,
      h('div.v-hero-in', art, h('div.v-hero-txt', h('div.v-eyebrow', { text: o.kind }), title, o.desc ? h('p.v-hero-desc', { text: o.desc }) : null, meta, o.actions ? h('div.v-hero-act', o.actions) : null)));
    return el;
  }
  /** a page with a hero: the hero and the content under it share one tint (--hcc); the page runs edge to edge under the top bar */
  function heroPage(el, heroEl, kids) {
    el.classList.add('v-bleed');
    const pg = h('div.v-page', heroEl, h('div.v-body', kids));
    setKids(el, pg);
    return pg;
  }
  const playsTag = (row, s) => { const n = playsOf(s); if (n) row.querySelector('.r-sub').appendChild(h('span.v-plays', { text: SEP + TN('view.plays', n) })); };

  /* ---------------------------------------------------------------- lists */
  /** like RW.ui.trackList, but it also hands over onMove (drag to reorder) and lets a page decorate rows.
      o: {ctx, queue, header, reorder, onMove(from,to), playlistId, onChange, limit, decorate(row, song, i), extraCols} */
  function trackTable(songs, o) {
    o = o || {};
    const ids = o.queue || songs.map(s => s.id);
    const wrap = h('div', { class: 'tracks' + (o.cls ? ' ' + o.cls : ''), role: 'table' });
    if (o.header !== false) {
      const head = h('div.tr-head', h('div.t-idx', { text: '#' }), h('div', { text: T('list.title') }), h('div.t-alb', { text: T('list.album') }), h('span'), h('div.t-dur', { html: RW.icon('clock', 16) }), h('span'));
      for (let k = 0; k < (o.extraCols || 0); k++) head.appendChild(h('span'));
      wrap.appendChild(head);
    }
    const list = o.limit ? songs.slice(0, o.limit) : songs;
    const CH = 70;
    const draw = from => {
      const frag = document.createDocumentFragment();
      for (let i = from; i < Math.min(from + CH, list.length); i++) {
        const row = ui.songRow(list[i], { index: i, queue: ids, ctx: o.ctx, playlistId: o.playlistId, draggable: o.reorder, onMove: o.onMove, onChange: o.onChange, listIndex: i });
        if (o.decorate) o.decorate(row, list[i], i);
        frag.appendChild(row);
      }
      wrap.appendChild(frag);
      if (from + CH < list.length) requestAnimationFrame(() => { if (wrap.isConnected) draw(from + CH); });
    };
    draw(0);
    if (o.reorder) touchReorder(wrap, o.onMove);
    return wrap;
  }
  /** make a row play something else than the default (used by the queue): capture the click before the row sees it */
  function overridePlay(row, fn) {
    const hit = e => !e.target.closest('button:not(.pb),a,.r-heart');
    row.addEventListener('click', e => { if (e.target.closest('.pb') || (RW.isTouch && hit(e))) { e.stopPropagation(); fn(); } }, true);
    row.addEventListener('dblclick', e => { if (hit(e)) { e.stopPropagation(); fn(); } }, true);
    row.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target === row) { e.stopPropagation(); e.preventDefault(); fn(); } }, true);
  }

  /* ---------------------------------------------------------------- reorder with a finger: press a row for a moment, then drag it (the mouse uses the browser's own drag and drop in rows.js) */
  function touchReorder(wrap, onMove) {
    if (!RW.isTouch || !onMove) return;
    let st = null;
    const rows = () => Array.from(wrap.querySelectorAll('.row'));
    const stop = () => { if (!st) return; clearTimeout(st.timer); if (st.row) { st.row.classList.remove('lifting'); st.row.style.transform = ''; rows().forEach(r => { r.style.transform = ''; r.style.transition = ''; }); } st = null; };
    wrap.addEventListener('touchstart', e => {
      const row = e.target.closest('.row'); if (!row || e.target.closest('button,a')) return;
      const t = e.touches[0];
      st = { row, y0: t.clientY, x0: t.clientX, active: false, from: rows().indexOf(row), to: 0, timer: 0 };
      st.timer = setTimeout(() => {
        if (!st) return;
        st.active = true; st.list = rows(); st.rect = st.list.map(r => r.getBoundingClientRect()); st.to = st.from;
        row.classList.add('lifting'); st.list.forEach(r => { if (r !== row) r.style.transition = 'transform .18s ease'; });
        if (navigator.vibrate) { try { navigator.vibrate(12); } catch (x) { /* not supported */ } }
      }, 380);
    }, { passive: true });
    wrap.addEventListener('touchmove', e => {
      if (!st) return;
      const t = e.touches[0];
      if (!st.active) { if (Math.abs(t.clientY - st.y0) > 8 || Math.abs(t.clientX - st.x0) > 8) stop(); return; }
      e.preventDefault();
      const dy = t.clientY - st.y0, rh = st.rect[st.from].height;
      st.row.style.transform = 'translateY(' + dy + 'px) scale(1.02)';
      const mid = st.rect[st.from].top + dy + rh / 2;
      let to = st.from;
      st.rect.forEach((r, i) => { if (i < st.from && mid < r.top + r.height / 2) to = Math.min(to, i); if (i > st.from && mid > r.top + r.height / 2) to = Math.max(to, i); });
      st.to = to;
      st.list.forEach((r, i) => { if (r === st.row) return; const shift = (st.from < to && i > st.from && i <= to) ? -rh : (st.from > to && i < st.from && i >= to) ? rh : 0; r.style.transform = shift ? 'translateY(' + shift + 'px)' : ''; });
    }, { passive: false });
    const end = () => { if (st && st.active && st.to !== st.from) { const f = st.from, t = st.to; stop(); onMove(f, t); } else stop(); };
    wrap.addEventListener('touchend', end); wrap.addEventListener('touchcancel', stop);
  }

  /* ---------------------------------------------------------------- generic page parts */
  function pageHead(title, sub, right) {
    return h('div.v-head', h('div.v-head-t', h('h1.page-title', { text: title }), sub ? h('div.v-sub', { text: sub }) : null), right ? h('div.v-head-r', right) : null);
  }
  const backTo = (label, href) => ({ label, on: () => RW.go(href) });
  function notFound(el, vctx, icon, title, text) {
    vctx.title(title);
    RW.clear(el);
    el.appendChild(ui.empty(icon, title, text, backTo(T('nav.home'), '#/home')));
  }
  /** a search-like text field: icon + input + clear button */
  function field(o) {
    const inp = h('input', { class: 'v-field-in', type: 'search', placeholder: o.placeholder || '', 'aria-label': o.label || o.placeholder || '', autocomplete: 'off', spellcheck: 'false', enterkeyhint: 'search', value: o.value || '' });
    const clr = RW.btn('close', { cls: 'v-field-x', label: T('search.clear'), size: 16, on: { click: () => { inp.value = ''; inp.focus(); inp.dispatchEvent(new Event('input')); } } });
    const box = h('div', { class: 'v-field ' + (o.cls || '') }, h('span.icw', { html: RW.icon('search', 20) }), inp, clr);
    const sync = () => box.classList.toggle('has', !!inp.value);
    inp.addEventListener('input', sync); sync();
    return { box, inp };
  }
  function sortMenu(btn, options, current, on) {
    ui.menu(options.map(([k, label]) => ({ label, check: k === current, on: () => on(k) })), { anchor: btn, right: true, title: T('library.sort') });
  }

  /* ================================================================ 4. pages */

  /* ---------------------------------------------------------------- home */
  /** the library is empty: say why (the phone may still be reading its files) and look again by itself */
  function homeEmpty() {
    const scanning = !!(RW.state.info && RW.state.info.scanning) || (lib.status && lib.status.indexed < lib.status.count);
    const n = (lib.status && lib.status.count) || 0;
    const e = ui.empty(scanning ? 'refresh' : 'note', T(scanning ? 'home.scanning' : 'home.empty_title'), scanning && n ? T('home.scanning_n', { n }) : T('home.empty_text'), {
      label: T('home.check_again'),
      on: async () => { try { RW.state.info = await RW.api.get('/api/info'); await lib.load(); } catch (x) { /* offline */ } if (!lib.songs.length) ui.toast(T('home.still_empty'), 'info'); },
    });
    e.classList.add('v-empty-home'); if (scanning) e.classList.add('scanning');
    return e;
  }

  /** the quick access tiles: liked songs, newest playlists, albums played lately, mixes, top artists (8 at most) */
  function quickItems() {
    const out = [], seen = new Set();
    const push = t => { if (out.length < 6 && !seen.has(t.key)) { seen.add(t.key); out.push(t); } };
    const likedCtx = { name: T('nav.liked'), href: '#/liked' };
    push({ key: 'liked', title: T('nav.liked'), href: '#/liked', art: () => h('div.v-liked-art', { html: RW.icon('heart-fill', 24) }), play: () => { const l = P.liked(); if (l.length) playSongs(l, likedCtx, { shuffle: false }); else RW.go('#/liked'); } });
    P.data.playlists.slice(0, 3).forEach(p => push({ key: 'p' + p.id, title: p.name, href: '#/playlist/' + p.id, art: () => ui.collage(p.songs.slice(0, 4), { size: 96 }), play: () => { const l = P.playlistSongs(p.id); if (l.length) playSongs(l, playlistCtx(p), { shuffle: false }); else RW.go('#/playlist/' + p.id); } }));
    P.recent(40).forEach(s => {
      const al = albumOf(s);
      if (al) push({ key: 'a' + al.key, title: al.name, href: RW.albumHref(al.key), art: () => ui.cover(al.cover, { size: 96 }), play: () => playSongs(al.songs, albumCtx(al), { shuffle: false }) });
      else push({ key: 's' + s.id, title: s.title, href: s.artists[0] ? RW.artistHref(s.artists[0]) : '#/recent', art: () => ui.cover(s.id, { size: 96 }), play: () => playOne(s, [s.id], null) });
    });
    V.mixList().slice(0, 2).forEach(m => push({ key: 'm' + m.id, title: m.title, href: hrefMix(m.id), art: () => ui.collage(m.cover, { size: 96 }), play: () => playSongs(m.songs, mixCtx(m), { shuffle: false }) }));
    model().ranked.slice(0, 4).forEach(a => push({ key: 'r' + a.key, title: nameOf(a.name), href: RW.artistHref(a.name), art: () => ui.cover(a.cover, { size: 96, cls: 'circle' }), play: () => playSongs(a.songs.slice().sort(byPlays), artistCtx(a), { shuffle: false }), round: true }));
    return out;
  }
  function quickTile(t) {
    const play = RW.btn('play', { cls: 'v-tile-play', size: 20, label: T('common.play') + ': ' + t.title, on: { click: e => { e.stopPropagation(); t.play(); } } });
    return h('div', { class: 'tile v-quick' + (t.round ? ' round' : '') }, h('div.v-quick-art', t.art()), h('a.v-quick-t', { href: t.href }, h('span', { text: t.title })), play);
  }

  /** big "Continue listening" banner with the last played song */
  function continueHero(s, vctx) {
    const ids = lib.ids(P.recent(40)), c = { name: T('view.recent'), href: '#/recent' };
    const al = albumOf(s);
    const play = h('button', { type: 'button', class: 'v-play' });
    const eq = h('span.eqbars', h('i'), h('i'), h('i'), h('i'));
    const paint = () => { const on = !!PL.song() && PL.song().id === s.id && PL.playing; play.classList.toggle('on', on); play.innerHTML = RW.icon(on ? 'pause' : 'play', 26); play.setAttribute('aria-label', on ? T('common.pause') : T('common.play')); eq.classList.toggle('paused', !on); box.classList.toggle('now', on); };
    play.addEventListener('click', () => playOne(s, ids, c));
    const links = h('div.v-cont-act', play, al ? h('a', { class: 'btn pill v-act', href: RW.albumHref(al.key) }, h('span.icw', { html: RW.icon('disc', 18) }), h('span.bt', { text: al.name })) : null);
    const box = h('section', { class: 'v-continue' },
      h('div.v-cont-bg', ui.cover(s.id, { size: 256, eager: true })),
      h('div.v-cont-art', ui.cover(s.id, { size: 256, eager: true })),
      h('div.v-cont-txt', h('div.v-eyebrow', eq, h('span', { text: T('home.continue') })), h('div.v-cont-title', { text: s.title }), h('div.v-cont-sub', ui.artistLinks(s)), links));
    followPlayer(vctx, paint, play);
    tint(box, s.id, null);
    return box;
  }

  V.home = function (el, args, vctx) {
    vctx.title(T('nav.home'));
    let first = true, homeChip = 'all';
    const build = () => {
      const R = (n, i) => (first ? rise(n, i) : n);
      const kids = [];
      if (!lib.songs.length) { setKids(el, h('div.v-home', homeEmpty())); first = false; return; }
      let i = 0;
      // greeting
      kids.push(R(h('header', { class: 'v-home-head' },
        h('div', h('h1.v-home-title', { text: T('home.greet', { greet: RW.greeting(), name: userName() }) })),
        RW.btn('shuffle', { cls: 'pill v-act', label: T('home.shuffle_all'), text: T('home.shuffle_all'), size: 18, on: { click: () => playSongs(lib.songs, { name: T('nav.songs'), href: '#/songs' }, { shuffle: true }) } })), i++));
      // All | Music | Novel | Audiobooks (Novel and Audiobooks are not built yet: they open a page that says so)
      kids.push(R(h('div', { class: 'chips v-home-chips', role: 'tablist' }, [['all', 'home.chip_all', null], ['music', 'home.chip_music', null], ['novel', 'home.chip_novel', '#/soon/novel'], ['audiobooks', 'home.chip_audiobooks', '#/soon/audiobooks']].map(([k, key, to]) =>
        h('button', { type: 'button', role: 'tab', class: 'chip' + (k === homeChip ? ' on' : ''), 'aria-selected': String(k === homeChip), text: T(key), data: { k },
          on: { click: () => { if (to) { RW.go(to); return; } homeChip = k; build(); } } }))), i++));
      // continue listening
      const last = P.recent(1)[0];
      if (last) kids.push(R(continueHero(last, vctx), i++));
      // quick access
      const quick = quickItems();
      if (quick.length) kids.push(R(h('div', { class: 'v-quick-grid' }, quick.map(quickTile)), i++));
      const shelf = (title, cards, more) => { if (cards.length) kids.push(R(ui.shelf(title, cards, more), i++)); };
      const more = (href) => ({ label: T('common.see_all'), on: () => RW.go(href) });
      // jump back in
      const rec = P.recent(24), recIds = lib.ids(rec), recCtx = { name: T('view.recent'), href: '#/recent' };
      shelf(T('home.jump_back'), rec.map(s => songCard(s, recIds, recCtx)), more('#/recent'));
      // made for you
      shelf(T('home.made_for_you'), V.mixList().map(mixCard));
      // top artists
      const top = (model().listened.length ? model().listened : model().ranked).slice(0, 16);
      shelf(T('home.top_artists'), top.map(a => artistCard(a)), more('#/library/artists'));
      // recently added: one card per album, single songs for files without an album
      const added = [], seenAl = new Set();
      lib.songs.slice().sort(byAdded).forEach(s => { if (added.length >= 20) return; const al = albumOf(s); if (al) { if (!seenAl.has(al.key)) { seenAl.add(al.key); added.push(albumCard(al)); } } else added.push(songCard(s, [s.id], null)); });
      shelf(T('home.recently_added'), added);
      // most played
      const most = P.top(20).filter(s => playsOf(s) > 0), mostIds = lib.ids(most);
      shelf(T('home.most_played'), most.map(s => songCard(s, mostIds, { name: T('view.top'), href: '#/top' })), more('#/top'));
      // genres
      const genres = lib.genres().filter(g => g.songs.length).slice(0, 12);
      if (genres.length) kids.push(R(ui.section(T('home.genres'), more('#/search'), h('div.v-genres', genres.map(genreTile))), i++));
      // playlists + albums
      shelf(T('home.playlists'), P.data.playlists.map(playlistCard), more('#/library/playlists'));
      shelf(T('home.albums'), lib.albums.slice(0, 24).map(a => albumCard(a)), more('#/library/albums'));
      setKids(el, h('div.v-home', kids));
      first = false;
    };
    build();
    refresher(vctx, build, 500, ['lib:change', 'profile:change']);
  };

  /* ---------------------------------------------------------------- search */
  const RECENT_KEY = 'recent_search';
  const recentSearches = () => { const r = RW.lsGet(RECENT_KEY, []); return Array.isArray(r) ? r.filter(x => typeof x === 'string').slice(0, 10) : []; };
  const saveSearch = q => { q = (q || '').trim(); if (q.length < 2) return; RW.lsSet(RECENT_KEY, [q].concat(recentSearches().filter(x => RW.norm(x) !== RW.norm(q))).slice(0, 10)); };
  let searchFilter = 'all', lastSearchAt = 0;

  /** the "Top result": the best match of artists / albums / songs / playlists, as one big card */
  function topResult(q, res, pls, words, vctx) {
    const nq = RW.norm(q), cands = [];
    const rank = (name, exact, start) => { const n = RW.norm(name); return n === nq ? exact : n.startsWith(nq) ? start : words.every(w => n.includes(w)) ? 22 : 5; };
    if (res.artists[0]) cands.push({ kind: 'artist', v: res.artists[0], sc: rank(res.artists[0].name, 100, 62) });
    if (res.albums[0]) cands.push({ kind: 'album', v: res.albums[0], sc: rank(res.albums[0].name, 90, 52) });
    if (res.songs[0]) cands.push({ kind: 'song', v: res.songs[0], sc: rank(res.songs[0].title, 95, 55) });
    if (pls[0]) cands.push({ kind: 'playlist', v: pls[0], sc: rank(pls[0].name, 85, 50) });
    if (!cands.length) return null;
    cands.sort((a, b) => b.sc - a.sc);
    const top = cands[0], v = top.v;
    let title, sub, art, go, play;
    if (top.kind === 'artist') { title = nameOf(v.name); sub = T('view.type_artist'); art = ui.cover(v.cover, { size: 256, cls: 'circle' }); go = () => RW.go(RW.artistHref(v.name)); play = () => playSongs(v.songs.slice().sort(byPlays), artistCtx(v), { shuffle: false }); }
    else if (top.kind === 'album') { title = v.name; sub = nameOf(v.artist); art = ui.cover(v.cover, { size: 256 }); go = () => RW.go(RW.albumHref(v.key)); play = () => playSongs(v.songs, albumCtx(v), { shuffle: false }); }
    else if (top.kind === 'song') { title = v.title; sub = v.artist || T('common.unknown_artist'); art = ui.cover(v.id, { size: 256 }); go = () => playOne(v, [v.id], null); play = go; }
    else { title = v.name; sub = T('view.type_playlist'); art = ui.collage(v.songs.slice(0, 4), { size: 96 }); go = () => RW.go('#/playlist/' + v.id); play = () => { const l = P.playlistSongs(v.id); if (l.length) playSongs(l, playlistCtx(v), { shuffle: false }); else go(); }; }
    const card = h('div', { class: 'v-topcard', tabindex: 0, role: 'button', 'aria-label': title, on: { click: go, keydown: e => { if (e.key === 'Enter') go(); } } },
      h('div', { class: 'v-topcard-art' + (top.kind === 'artist' ? ' round' : '') }, art),
      h('div.v-topcard-t', highlight(title, words)),
      h('div.v-topcard-s', h('span.v-pill', { text: T('view.type_' + top.kind) }), h('span', { text: sub })),
      RW.btn('play', { cls: 'card-play v-top-play', size: 24, label: T('common.play'), on: { click: e => { e.stopPropagation(); play(); } } }));
    RW.coverColor(top.kind === 'song' ? v.id : top.kind === 'playlist' ? (v.songs[0] || '') : v.cover).then(c => { if (!vctx.destroyed) card.style.setProperty('--hcc', 'rgb(' + c.r + ' ' + c.g + ' ' + c.b + ')'); });
    return card;
  }

  V.search = function (el, args, vctx) {
    vctx.title(T('nav.search'));
    const mobile = RW.isMobile();
    let q = (args[0] || '').trim();
    // typing in the top bar draws this page again for every key: do not repeat the entrance animation then
    const quick = !!q && Date.now() - lastSearchAt < 1800;
    lastSearchAt = Date.now();
    if (quick) el.style.animation = 'none';
    const results = h('div.v-search-res');
    let drawn = false, fld = null;
    const go = text => {           // set the query from a chip / recent search
      q = text;
      if (fld) { fld.inp.value = text; fld.box.classList.toggle('has', !!text); history.replaceState(null, '', text ? '#/search/' + encodeURIComponent(text) : '#/search'); lastSearchAt = Date.now(); draw(); }
      else RW.go(text ? '#/search/' + encodeURIComponent(text) : '#/search');
    };

    /* nothing typed yet: recent searches, top artists, browse all */
    const browse = R => {
      const kids = []; let i = 0;
      const recents = recentSearches();
      if (recents.length) {
        const row = h('div.v-recent');
        const paintRecent = () => {
          RW.clear(row);
          recentSearches().forEach(t => row.appendChild(h('span', { class: 'v-rchip' },
            h('button', { type: 'button', class: 'v-rchip-t', text: t, on: { click: () => go(t) } }),
            h('button', { type: 'button', class: 'v-rchip-x', 'aria-label': T('search.remove', { q: t }), html: RW.icon('close', 14), on: { click: e => { RW.lsSet(RECENT_KEY, recentSearches().filter(x => x !== t)); const chip = e.currentTarget.parentNode; chip.classList.add('gone'); setTimeout(() => { if (!recentSearches().length) sec.remove(); else chip.remove(); }, 180); } } }))));
        };
        paintRecent();
        const sec = ui.section(T('search.recent'), { label: T('search.clear_all'), on: () => { RW.lsSet(RECENT_KEY, []); sec.remove(); } }, row);
        kids.push(R(sec, i++));
      }
      const artists = (model().listened.length ? model().listened : model().ranked).slice(0, 14);
      if (artists.length > 1) kids.push(R(ui.shelf(T('search.top_artists'), artists.map(a => artistCard(a))), i++));
      const genres = lib.genres().filter(g => g.songs.length);
      const tiles = genres.length ? genres.map(g => genreTile(g)) : model().ranked.slice(0, 24).map(a => genreTile({ name: a.name, songs: a.songs }, RW.artistHref(a.name)));
      if (tiles.length) kids.push(R(ui.section(T('search.browse_all'), null, h('div.v-genres.all', tiles.map((t, k) => (k < 14 ? rise(t, k % 9) : t)))), i++));
      if (!kids.length) kids.push(ui.empty('search', T('search.empty_title'), T('search.empty_text')));
      return kids;
    };

    /* something typed: filter chips, top result, songs, artists, albums, playlists */
    const found = R => {
      const res = lib.search(q, 200), words = wordsOf(q);
      const pls = P.data.playlists.filter(p => words.every(w => RW.norm(p.name).includes(w)));
      const counts = { songs: res.songs.length, artists: res.artists.length, albums: res.albums.length, playlists: pls.length };
      const total = counts.songs + counts.artists + counts.albums + counts.playlists;
      if (!total) return [R(ui.empty('search', T('search.no_results', { q }), T('search.no_results_sub')), 0)];
      const kinds = ['all'].concat(['songs', 'artists', 'albums', 'playlists'].filter(k => counts[k]));
      if (!kinds.includes(searchFilter)) searchFilter = 'all';
      const chips = h('div.chips.v-chips', kinds.map(k => ui.chip(T('search.f_' + k), k === searchFilter, () => { searchFilter = k; draw(); })));
      const kids = [R(chips, 0)];
      const sc = { name: T('search.results_for', { q }), href: '#/search/' + encodeURIComponent(q) };
      const sIds = lib.ids(res.songs);
      const songTable = (list, header) => trackTable(list, { header, ctx: sc, queue: sIds, decorate: (row, s) => { const t = row.querySelector('.r-title'); RW.clear(t); t.appendChild(highlight(s.title, words)); } });
      const f = searchFilter;
      if (f === 'all') {
        const top = topResult(q, res, pls, words, vctx);
        const left = h('section.v-search-top', h('div.sec-head', h('h2', { text: T('search.top_result') })), top);
        const right = h('section.v-search-songs', h('div.sec-head', h('h2', { text: T('search.songs') }), res.songs.length > 4 ? h('button', { type: 'button', class: 'link', text: T('common.see_all'), on: { click: () => { searchFilter = 'songs'; draw(); } } }) : null), songTable(res.songs.slice(0, 4), false));
        kids.push(R(h('div.v-search-grid', top ? left : null, res.songs.length ? right : null), 1));
        let i = 2;
        if (counts.artists) kids.push(R(ui.shelf(T('search.artists'), res.artists.map(a => artistCard(a)), counts.artists > 6 ? { label: T('common.see_all'), on: () => { searchFilter = 'artists'; draw(); } } : null), i++));
        if (counts.albums) kids.push(R(ui.shelf(T('search.albums'), res.albums.map(a => albumCard(a)), counts.albums > 6 ? { label: T('common.see_all'), on: () => { searchFilter = 'albums'; draw(); } } : null), i++));
        if (counts.playlists) kids.push(R(ui.shelf(T('search.playlists'), pls.map(playlistCard)), i++));
      } else if (f === 'songs') kids.push(R(h('section.sec', songTable(res.songs, true)), 1));
      else if (f === 'artists') kids.push(R(h('section.sec', h('div.cards', res.artists.map(a => artistCard(a)))), 1));
      else if (f === 'albums') kids.push(R(h('section.sec', h('div.cards', res.albums.map(a => albumCard(a)))), 1));
      else kids.push(R(h('section.sec', h('div.cards', pls.map(playlistCard))), 1));
      return kids;
    };

    const draw = () => {
      const R = (n, i) => (!drawn && !quick ? rise(n, i) : n);
      setKids(results, q ? found(R) : browse(R));
      drawn = true;
    };
    results.addEventListener('click', e => { if (q && e.target.closest('a,.card,.row,.v-topcard')) saveSearch(q); });

    const kids = [];
    if (mobile) {
      fld = field({ placeholder: T('search.placeholder'), value: q, cls: 'big', label: T('nav.search') });
      let t;
      fld.inp.addEventListener('input', () => {
        clearTimeout(t);
        t = setTimeout(() => { q = fld.inp.value.trim(); history.replaceState(null, '', q ? '#/search/' + encodeURIComponent(q) : '#/search'); lastSearchAt = Date.now(); if (!q) searchFilter = 'all'; draw(); }, 140);
      });
      fld.inp.addEventListener('keydown', e => { if (e.key === 'Enter') { saveSearch(fld.inp.value); fld.inp.blur(); } });
      fld.inp.addEventListener('blur', () => saveSearch(fld.inp.value));
      kids.push(h('h1.page-title', { text: T('nav.search') }), fld.box);
    } else if (!q) kids.push(h('h1.page-title.v-desk-title', { text: T('nav.search') }));
    kids.push(results);
    setKids(el, h('div.v-search', kids));
    if (!q) searchFilter = 'all';
    draw();
    refresher(vctx, () => { if (!(fld && document.activeElement === fld.inp)) draw(); }, 600, ['lib:change']);
  };

  /* ---------------------------------------------------------------- library */
  const LIB_TABS = ['playlists', 'artists', 'albums', 'songs'];
  V.library = function (el, args, vctx) {
    vctx.title(T('nav.library'));
    let tab = LIB_TABS.includes(args[0]) ? args[0] : 'playlists';
    const sorts = () => RW.lsGet('lib_sort', {}) || {};
    const sortOf = () => sorts()[tab] || 'recent';
    let mode = RW.lsGet('lib_view', 'grid') === 'list' ? 'list' : 'grid';
    let animate = true;
    const head = h('div.v-lib-head'), tabs = h('div.chips.v-chips'), tools = h('div.v-lib-tools'), content = h('div.v-lib-content');

    /* data of every tab, already sorted */
    const plays = list => list.reduce((t, s) => t + playsOf(s), 0);
    const latest = list => list.reduce((t, s) => Math.max(t, s.added || 0), 0);
    const data = () => {
      const k = sortOf();
      if (tab === 'playlists') {
        const list = P.data.playlists.slice();
        const key = { recent: p => p.created || 0, played: p => plays(lib.pick(p.songs)) };
        if (k === 'az') list.sort((a, b) => a.name.localeCompare(b.name)); else list.sort((a, b) => key[k](b) - key[k](a));
        return list;
      }
      if (tab === 'artists') {
        const list = lib.artists.slice();
        if (k === 'az') list.sort((a, b) => nameOf(a.name).localeCompare(nameOf(b.name)));
        else { const m = new Map(list.map(a => [a, k === 'played' ? plays(a.songs) : latest(a.songs)])); list.sort((a, b) => m.get(b) - m.get(a) || b.songs.length - a.songs.length); }
        return list;
      }
      if (tab === 'albums') {
        const list = lib.albums.slice();
        if (k === 'az') list.sort((a, b) => a.name.localeCompare(b.name));
        else { const m = new Map(list.map(a => [a, k === 'played' ? plays(a.songs) : latest(a.songs)])); list.sort((a, b) => m.get(b) - m.get(a) || a.name.localeCompare(b.name)); }
        return list;
      }
      const list = lib.songs.slice();
      list.sort(k === 'az' ? byTitle : k === 'played' ? byPlays : byAdded);
      return list;
    };

    /* rows for the list view */
    const lrow = (o) => {
      const play = RW.btn('play', { cls: 'v-lrow-play', size: 18, label: T('common.play') + ': ' + o.title, on: { click: e => { e.stopPropagation(); o.play(); } } });
      const r = h('div', { class: 'v-lrow', tabindex: 0, role: 'button', 'aria-label': o.title, on: { click: () => o.go(), keydown: e => { if (e.key === 'Enter') o.go(); }, contextmenu: e => { if (o.menu) { e.preventDefault(); o.menu({ x: e.clientX, y: e.clientY }); } } } },
        h('div', { class: 'v-lrow-art' + (o.round ? ' round' : '') }, o.art, play), h('div.v-lrow-t', h('b', { text: o.title }), h('span', { text: o.sub })), o.end ? h('div.v-lrow-end', { text: o.end }) : null);
      return r;
    };
    const likedCtx = { name: T('nav.liked'), href: '#/liked' };
    const likedSub = () => typeLine('playlist');
    const likedPlay = () => { const l = P.liked(); if (l.length) playSongs(l, likedCtx, { shuffle: false }); else RW.go('#/liked'); };

    const draw = () => {
      const list = data();
      const R = (n, i) => (animate ? rise(n, i) : n);
      setKids(head, [h('h1.page-title', { text: T('nav.your_library') })]);
      setKids(tabs, LIB_TABS.map(t => ui.chip(T('library.' + t), t === tab, () => { if (t === tab) return; tab = t; history.replaceState(null, '', '#/library/' + t); animate = true; draw(); })));
      const sortLabel = { recent: T('library.sort_recent'), az: T('library.sort_az'), played: T('library.sort_played') };
      const sortBtn = RW.btn('sliders', { cls: 'pill v-sortbtn', label: T('library.sort') + ': ' + sortLabel[sortOf()], text: sortLabel[sortOf()], size: 16 });
      sortBtn.addEventListener('click', () => sortMenu(sortBtn, [['recent', sortLabel.recent], ['az', sortLabel.az], ['played', sortLabel.played]], sortOf(), k => { const m = sorts(); m[tab] = k; RW.lsSet('lib_sort', m); animate = false; draw(); }));
      const view = h('div.v-seg', { role: 'group', 'aria-label': T('library.view') },
        RW.btn('grid', { cls: mode === 'grid' ? 'on' : '', label: T('library.view_grid'), size: 18, on: { click: () => { mode = 'grid'; RW.lsSet('lib_view', mode); animate = false; draw(); } } }),
        RW.btn('rows', { cls: mode === 'list' ? 'on' : '', label: T('library.view_list'), size: 18, on: { click: () => { mode = 'list'; RW.lsSet('lib_view', mode); animate = false; draw(); } } }));
      setKids(tools, [sortBtn, view]);
      const box = h('div', { class: mode === 'grid' ? 'cards' : 'v-lrows' });
      let i = 0;
      const first = (n) => R(n, i++);
      if (tab === 'playlists') {
        const create = () => ui.newPlaylist().then(p => p && RW.go('#/playlist/' + p.id));
        if (mode === 'grid') {
          const cr = h('div', { class: 'card v-create', tabindex: 0, role: 'button', 'aria-label': T('library.create_playlist'), on: { click: create, keydown: e => { if (e.key === 'Enter') create(); } } },
            h('div.card-art', h('div.cover.v-create-art', { html: RW.icon('plus', 44) })), h('div.card-t', { text: T('library.create_playlist') }), h('div.card-s', { text: T('library.create_sub') }));
          const likedCard = h('div', { class: 'card v-liked', tabindex: 0, role: 'button', 'aria-label': T('nav.liked'), on: { click: () => RW.go('#/liked'), keydown: e => { if (e.key === 'Enter') RW.go('#/liked'); } } },
            h('div.card-art', h('div.cover.v-liked-cover', { html: RW.icon('heart-fill', 56) }), RW.btn('play', { cls: 'card-play', size: 22, label: T('common.play'), on: { click: e => { e.stopPropagation(); likedPlay(); } } })), h('div.card-t', { text: T('nav.liked') }), h('div.card-s', { text: likedSub() }));
          box.append(first(cr), first(likedCard));
          fillChunks(box, list, p => first(playlistCard(p)), 40, vctx);
        } else {
          box.append(first(lrow({ title: T('library.create_playlist'), sub: T('library.create_sub'), art: h('div.cover.v-create-art', { html: RW.icon('plus', 24) }), go: create, play: create })),
            first(lrow({ title: T('nav.liked'), sub: likedSub(), art: h('div.cover.v-liked-cover', { html: RW.icon('heart-fill', 24) }), go: () => RW.go('#/liked'), play: likedPlay })));
          fillChunks(box, list, p => first(lrow({ title: p.name, sub: typeLine('playlist'), art: ui.collage(p.songs.slice(0, 4), { size: 96 }), go: () => RW.go('#/playlist/' + p.id), play: () => { const l = P.playlistSongs(p.id); if (l.length) playSongs(l, playlistCtx(p), { shuffle: false }); else RW.go('#/playlist/' + p.id); }, menu: pos => collectionMenu(P.playlistSongs(p.id), playlistCtx(p), pos) })), 40, vctx);
        }
        setKids(content, box);
      } else if (!list.length) {
        setKids(content, ui.empty(tab === 'songs' ? 'note' : tab === 'artists' ? 'user' : 'disc', T('library.empty_' + tab), T('library.empty_text')));
      } else if (tab === 'artists') {
        if (mode === 'grid') fillChunks(box, list, a => first(artistCard(a)), 48, vctx);
        else fillChunks(box, list, a => first(lrow({ round: true, title: nameOf(a.name), sub: T('view.type_artist'), art: ui.cover(a.cover, { size: 96, cls: 'circle' }), go: () => RW.go(RW.artistHref(a.name)), play: () => playSongs(a.songs.slice().sort(byPlays), artistCtx(a), { shuffle: false }), menu: pos => collectionMenu(a.songs, artistCtx(a), pos) })), 48, vctx);
        setKids(content, box);
      } else if (tab === 'albums') {
        if (mode === 'grid') fillChunks(box, list, a => first(albumCard(a)), 48, vctx);
        else fillChunks(box, list, a => first(lrow({ title: a.name, sub: [nameOf(a.artist), a.year || ''].filter(Boolean).join(SEP), art: ui.cover(a.cover, { size: 96 }), go: () => RW.go(RW.albumHref(a.key)), play: () => playSongs(a.songs, albumCtx(a), { shuffle: false }), menu: pos => collectionMenu(a.songs, albumCtx(a), pos) })), 48, vctx);
        setKids(content, box);
      } else {
        const sc = { name: T('nav.songs'), href: '#/library/songs' }, ids = lib.ids(list);
        if (mode === 'grid') { fillChunks(box, list, s => songCard(s, ids, sc), 60, vctx); setKids(content, box); }
        else setKids(content, trackTable(list, { ctx: sc, queue: ids }));
      }
      animate = false;
    };
    setKids(el, h('div.v-library', head, h('div.v-lib-bar', tabs, tools), content));
    draw();
    refresher(vctx, draw, 350, ['lib:change', 'profile:change'], ['playlists', 'load', 'fav']);
  };

  /* ---------------------------------------------------------------- artist */
  V.artist = function (el, args, vctx) {
    const a = lib.artistByName(args[0] || '');
    if (!a) return notFound(el, vctx, 'user', T('artist.not_found'), T('artist.not_found_sub'));
    vctx.title(nameOf(a.name));
    const c = artistCtx(a);
    const popular = a.songs.slice().sort(byPlays);            // most played first, then the newest
    const popIds = lib.ids(popular);
    const albums = albumsOfArtist(a);
    const meta = [TN('n.songs', a.songs.length)];
    if (albums.length) meta.push(TN('n.albums', albums.length));
    meta.push(RW.fmtLong(lib.totalDur(a.songs)));
    const heroEl = hero({ kind: T('artist.kind'), title: nameOf(a.name), meta, bg: a.cover, cls: 'artist',
      actions: actionBar({ songs: () => popular, ctx: c, vctx, more: pos => collectionMenu(a.songs, c, pos) }) });
    const kids = []; let i = 0;

    // popular: five songs, "Show all" opens up to 25
    let all = false;
    const popBox = h('div.v-pop');
    const more = h('button', { type: 'button', class: 'link', text: T('common.see_all') });
    const drawPop = () => {
      const n = all ? 25 : 5;
      setKids(popBox, trackTable(popular.slice(0, n), { header: false, ctx: c, queue: popIds, decorate: playsTag }));
      more.textContent = all ? T('artist.show_less') : T('common.see_all');
      more.hidden = popular.length <= 5;
    };
    more.addEventListener('click', () => { all = !all; drawPop(); });
    drawPop();
    kids.push(rise(h('section.sec', h('div.sec-head', h('h2', { text: T('artist.popular') }), more), popBox), i++));

    if (albums.length) kids.push(rise(ui.shelf(T('artist.albums'), albums.map(al => albumCard(al, [al.year || ''].filter(Boolean).join(SEP)))), i++));
    if (a.songs.length > 5) {
      const list = a.songs.slice().sort((x, y) => (x.album || '').localeCompare(y.album || '') || (x.track || 999) - (y.track || 999) || byTitle(x, y));
      kids.push(rise(ui.section(T('artist.all_songs'), null, trackTable(list, { ctx: c, queue: lib.ids(list) })), i++));
    }
    // other artists that share songs with this one
    const co = new Map();
    a.songs.forEach(s => s.artists.forEach(n => { const k = RW.norm(n); if (k !== a.key) co.set(k, (co.get(k) || 0) + 1); }));
    const others = Array.from(co).map(e => [lib.artistMap.get(e[0]), e[1]]).filter(e => e[0]).sort((x, y) => y[1] - x[1]).slice(0, 14);
    if (others.length) kids.push(rise(ui.shelf(T('artist.appears_with'), others.map(e => artistCard(e[0], TN('artist.together', e[1])))), i++));

    const pg = heroPage(el, heroEl, kids);
    tint(pg, a.cover, vctx);
  };

  /* ---------------------------------------------------------------- album */
  V.album = function (el, args, vctx) {
    const al = lib.albumByKey(args[0] || '');
    if (!al) return notFound(el, vctx, 'disc', T('album.not_found'), T('album.not_found_sub'));
    vctx.title(al.name);
    const c = albumCtx(al), ids = lib.ids(al.songs);
    const artist = lib.artistByName(al.artist);
    const by = h('a', { class: 'v-by', href: RW.artistHref(al.artist) }, artist ? h('span.v-by-av', ui.cover(artist.cover, { size: 96, cls: 'circle' })) : null, h('b', { text: nameOf(al.artist) }));
    const meta = [by];
    if (al.year) meta.push(String(al.year));
    meta.push(TN('n.songs', al.songs.length) + ', ' + RW.fmtLong(lib.totalDur(al.songs)));
    const heroEl = hero({ kind: T('album.kind'), title: al.name, meta, art: ui.cover(al.cover, { size: 640, eager: true }), cls: 'album',
      actions: actionBar({ songs: () => al.songs, ctx: c, vctx, more: pos => collectionMenu(al.songs, c, pos, [{ label: T('song.go_artist'), icon: 'user', on: () => RW.go(RW.artistHref(al.artist)) }]) }) });
    const kids = [rise(h('section.sec', trackTable(al.songs, { ctx: c, queue: ids, decorate: playsTag })), 0)];
    const same = artist ? albumsOfArtist(artist).filter(x => x !== al) : [];
    if (same.length) kids.push(rise(ui.shelf(T('album.more_by', { artist: nameOf(al.artist) }), same.map(x => albumCard(x, [x.year || ''].filter(Boolean).join(SEP))), { label: T('common.see_all'), on: () => RW.go(RW.artistHref(al.artist)) }), 1));
    const pg = heroPage(el, heroEl, kids);
    tint(pg, al.cover, vctx);
  };

  /* ---------------------------------------------------------------- playlist */
  /** songs that may fit a playlist: same artists / genres as the songs in it, liked and played songs first (or what the search finds) */
  function suggestions(p, q, seed) {
    const have = new Set(p.songs);
    if (q) return lib.search(q, 80).songs.filter(s => !have.has(s.id)).slice(0, 12);
    const base = lib.pick(p.songs);
    const artists = new Set(base.flatMap(s => s.artists.map(RW.norm))), genres = new Set(base.map(s => s.genre).filter(Boolean));
    const r = seeded(seed);
    return lib.songs.filter(s => !have.has(s.id)).map(s => [(s.artists.some(n => artists.has(RW.norm(n))) ? 3 : 0) + (s.genre && genres.has(s.genre) ? 2 : 0) + (playsOf(s) ? 1 : 0) + (P.isFav(s.id) ? 1 : 0) + r() * 2.2, s])
      .sort((x, y) => y[0] - x[0]).slice(0, 8).map(x => x[1]);
  }
  /** a title that turns into an input when you click it (Enter saves, Esc cancels) */
  function editableTitle(p, save) {
    const t = h('h1', { class: 'v-hero-title v-edit', tabindex: 0, role: 'button', title: T('common.rename'), text: p.name });
    const edit = () => {
      const inp = h('input', { class: 'v-title-input', type: 'text', value: t.textContent, maxlength: 60, 'aria-label': T('common.rename') });
      let done = false;
      const finish = ok => { if (done) return; done = true; const v = inp.value.trim(); if (inp.parentNode) inp.replaceWith(t); if (ok && v && v !== t.textContent) save(v); };
      inp.addEventListener('keydown', e => { if (e.key === 'Enter') finish(true); else if (e.key === 'Escape') finish(false); });
      inp.addEventListener('blur', () => finish(true));
      t.replaceWith(inp); inp.focus(); inp.select();
    };
    t.addEventListener('click', edit);
    t.addEventListener('keydown', e => { if (e.key === 'Enter') edit(); });
    return { node: t, edit };
  }

  V.playlist = function (el, args, vctx) {
    const pid = args[0];
    let p = P.playlist(pid);
    if (!p) return notFound(el, vctx, 'playlist', T('playlist.not_found'), T('playlist.not_found_sub'));
    vctx.title(p.name);
    const c = playlistCtx(p);
    const songs = () => P.playlistSongs(pid);
    let gone = false;

    /* hero: collage, click-to-rename title, buttons */
    const title = editableTitle(p, name => P.renamePlaylist(pid, name));
    const del = async () => {
      const ok = await ui.confirm(T('playlist.delete_title'), T('playlist.delete_text', { name: p.name }), { ok: T('common.delete'), danger: true });
      if (!ok) return;
      const name = p.name; gone = true;
      await P.deletePlaylist(pid);
      ui.toast(T('playlist.deleted', { name }), 'trash');
      RW.go('#/library/playlists');
    };
    const actions = actionBar({ songs, ctx: c, vctx, like: false, more: null,
      extra: [RW.btn('edit', { cls: 'v-icon', label: T('common.rename'), size: 20, on: { click: title.edit } }), RW.btn('trash', { cls: 'v-icon danger', label: T('common.delete'), size: 20, on: { click: del } })] });
    const heroEl = hero({ kind: T('playlist.kind'), title: p.name, titleNode: title.node, meta: [userName(), ''], art: ui.collage(p.songs.slice(0, 4), { size: 256 }), cls: 'playlist', actions });
    const artBox = heroEl.querySelector('.v-hero-art'), metaBox = heroEl.querySelector('.v-hero-meta');
    const paintHero = () => {
      const l = songs();
      RW.clear(metaBox);
      metaBox.append(h('span', { text: userName() }), h('span.dot', { text: '·' }), h('span', { text: l.length ? TN('n.songs', l.length) + ', ' + RW.fmtLong(lib.totalDur(l)) : TN('n.songs', 0) }));
      setKids(artBox, ui.collage(p.songs.slice(0, 4), { size: 256 }));
      if (title.node.parentNode) title.node.textContent = p.name;
      vctx.title(p.name);
    };
    paintHero();

    /* the songs, drag to reorder */
    const listBox = h('div.v-pl-list');
    const paintList = () => {
      const known = []; p.songs.forEach((id, idx) => { const s = lib.song(id); if (s) known.push({ s, idx }); });   // idx = place in the saved list (it may hold songs that are gone)
      if (!known.length) { setKids(listBox, h('div.v-pl-empty', h('span.icw', { html: RW.icon('playlist', 26) }), h('div', h('b', { text: T('playlist.empty_title') }), h('p', { text: T('playlist.empty_text') })))); return; }
      const list = known.map(k => k.s);
      setKids(listBox, trackTable(list, { ctx: c, queue: lib.ids(list), reorder: true, playlistId: pid, onMove: (from, to) => { if (known[from] && known[to]) P.moveInPlaylist(pid, known[from].idx, known[to].idx); } }));
    };
    paintList();

    /* suggestions: a search field + songs with a + button */
    let seedN = 0, query = '';
    const fld = field({ placeholder: T('playlist.find_ph'), label: T('playlist.find_ph') });
    const sugList = h('div.v-sug-list');
    const sugRow = s => {
      const row = h('div', { class: 'v-sug', data: { id: s.id } });
      const add = RW.btn('plus', { cls: 'pill v-sug-add', text: T('playlist.add'), size: 16, label: T('playlist.add') + ': ' + s.title, on: { click: async () => {
        add.disabled = true;
        const n = await P.addToPlaylist(pid, s.id);
        ui.toast(n ? T('playlist.added', { name: p.name }) : T('playlist.already'), 'check');
      } } });
      const cv = h('button', { type: 'button', class: 'v-sug-cv', 'aria-label': T('common.play') + ': ' + s.title, on: { click: () => playOne(s, [s.id], c) } }, ui.cover(s.id, { size: 96 }), h('span.v-sug-pl', { html: RW.icon('play', 16) }));
      row.append(cv, h('div.v-sug-t', h('b', { text: s.title }), h('span', ui.artistLinks(s))), h('div.v-sug-alb', { text: s.album || '' }), add);
      return row;
    };
    const paintSug = () => {
      const list = suggestions(p, query, 'sug' + pid + seedN);
      RW.clear(sugList);
      if (!list.length) { sugList.appendChild(h('div.v-sug-none', { text: query ? T('playlist.find_none') : T('playlist.find_all') })); return; }
      list.forEach((s, i) => { const r = sugRow(s); r.style.setProperty('--i', i); r.classList.add('rise'); sugList.appendChild(r); });
    };
    paintSug();
    let t;
    fld.inp.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { query = fld.inp.value.trim(); paintSug(); }, 150); });
    const refresh = RW.btn('refresh', { cls: 'pill', text: T('playlist.refresh'), label: T('playlist.refresh'), size: 16, on: { click: () => { seedN++; query = ''; fld.inp.value = ''; fld.box.classList.remove('has'); paintSug(); } } });
    const panel = h('section', { class: 'v-suggest' }, h('div.v-sug-head', h('div', h('h2', { text: T('playlist.find') }), h('p.v-sub', { text: T('playlist.find_sub') })), refresh), fld.box, sugList);

    const pg = heroPage(el, heroEl, [rise(h('section.sec', listBox), 0), rise(panel, 1)]);
    const first = P.playlistSongs(pid)[0] || lib.songs[0];
    if (first) tint(pg, first.id, vctx); else tintHue(pg, hueOf(pid), vctx);

    /* follow the playlist: songs added / removed / moved / renamed (from anywhere) */
    const sync = RW.debounce(() => {
      if (gone) return;
      const np = P.playlist(pid);
      if (!np) { gone = true; RW.go('#/library/playlists'); return; }
      p = np;
      paintHero(); paintList();
      // suggestions that are in the playlist now fade out; a new batch comes when few are left
      sugList.querySelectorAll('.v-sug').forEach(r => { if (p.songs.includes(r.dataset.id)) { r.classList.add('out'); setTimeout(() => r.remove(), 260); } });
      setTimeout(() => { if (!vctx.destroyed && sugList.querySelectorAll('.v-sug').length < 3) paintSug(); }, 300);
    }, 30);
    vctx.on('profile:change', k => { if (k === 'playlists' || k === 'load') sync(); });
  };

  /* ---------------------------------------------------------------- collections: liked, recent, top, mix, genre (hero + play buttons + list) */
  function cssRgb(name) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(v);
    if (!m) return [31, 182, 122];
    let x = m[1]; if (x.length === 3) x = x.replace(/./g, '$&$&');
    return [parseInt(x.slice(0, 2), 16), parseInt(x.slice(2, 4), 16), parseInt(x.slice(4, 6), 16)];
  }
  /** o: {kind, title, desc, songs, ctx, art, cls, meta, like, empty:{icon,title,text,action}, decorate, after:[nodes], tintId | hue} */
  function collectionPage(el, vctx, o) {
    vctx.title(o.title);
    const songs = o.songs;
    const heroEl = hero({ kind: o.kind, title: o.title, desc: o.desc, art: o.art, cls: o.cls, meta: o.meta || [TN('n.songs', songs.length), RW.fmtLong(lib.totalDur(songs))],
      actions: songs.length ? actionBar({ songs: () => songs, ctx: o.ctx, vctx, like: o.like, more: pos => collectionMenu(songs, o.ctx, pos) }) : null });
    const kids = [];
    if (songs.length) kids.push(rise(h('section.sec', trackTable(songs, { ctx: o.ctx, queue: lib.ids(songs), decorate: o.decorate })), 0));
    else if (o.empty) kids.push(rise(ui.empty(o.empty.icon, o.empty.title, o.empty.text, o.empty.action), 0));
    (o.after || []).forEach((n, i) => kids.push(rise(n, i + 1)));
    const pg = heroPage(el, heroEl, kids);
    if (o.tintId) tint(pg, o.tintId, vctx); else tintHue(pg, o.hue == null ? hueOf(o.title) : o.hue, vctx);
    return pg;
  }

  /* ---------------------------------------------------------------- liked songs */
  V.liked = function (el, args, vctx) {
    const c = { name: T('nav.liked'), href: '#/liked' };
    let shown = new Set();
    let songs = P.liked();
    const art = h('div.cover.v-liked-cover', { html: RW.icon('heart-fill', 84) });
    const heroEl = hero({ kind: T('playlist.kind'), title: T('nav.liked'), art, cls: 'liked', meta: [userName(), ''],
      actions: actionBar({ songs: () => songs, ctx: c, vctx, like: false, more: pos => collectionMenu(songs, c, pos) }) });
    const metaBox = heroEl.querySelector('.v-hero-meta'), listBox = h('div.v-liked-list');
    const paint = () => {
      songs = P.liked();
      shown = new Set(songs.map(s => s.id));
      RW.clear(metaBox);
      metaBox.append(h('span', { text: userName() }), h('span.dot', { text: '·' }), h('span', { text: TN('n.songs', songs.length) + (songs.length ? ', ' + RW.fmtLong(lib.totalDur(songs)) : '') }));
      if (!songs.length) { setKids(listBox, ui.empty('heart', T('liked.empty'), T('liked.empty_text'), { label: T('liked.find'), on: () => RW.go('#/search') })); return; }
      setKids(listBox, trackTable(songs, { ctx: c, queue: lib.ids(songs) }));
    };
    paint();
    const pg = heroPage(el, heroEl, [rise(h('section.sec', listBox), 0)]);
    pg.style.setProperty('--hcc', 'color-mix(in srgb, var(--violet) 72%, var(--accent))');
    vctx.title(T('nav.liked')); vctx.ambient(cssRgb('--violet'));
    // a song liked elsewhere shows up at once; an unliked one stays until you leave (so a mis-click can be undone)
    const later = RW.debounce(() => { if (P.liked().some(s => !shown.has(s.id))) paint(); else { RW.clear(metaBox); metaBox.append(h('span', { text: userName() }), h('span.dot', { text: '·' }), h('span', { text: TN('n.songs', P.data.favorites.length) })); } }, 120);
    vctx.on('fav', later);
  };

  /* ---------------------------------------------------------------- recently played */
  V.recent = function (el, args, vctx) {
    const songs = P.recent(60);
    collectionPage(el, vctx, { kind: T('view.collection'), title: T('view.recent'), songs, ctx: { name: T('view.recent'), href: '#/recent' }, cls: 'recent', hue: hueOf('recent'),
      art: ui.collage(mixCover(songs), { size: 256 }), empty: { icon: 'clock', title: T('view.recent_empty'), text: T('view.recent_empty_text'), action: { label: T('liked.find'), on: () => RW.go('#/songs') } } });
  };

  /* ---------------------------------------------------------------- most played */
  V.top = function (el, args, vctx) {
    const songs = P.top(100).filter(s => playsOf(s) > 0);
    const total = songs.reduce((t, s) => t + playsOf(s), 0);
    collectionPage(el, vctx, { kind: T('view.collection'), title: T('view.top'), songs, ctx: { name: T('view.top'), href: '#/top' }, cls: 'top', hue: hueOf('top'), decorate: playsTag,
      meta: [TN('n.songs', songs.length), TN('view.plays', total)], art: ui.collage(mixCover(songs), { size: 256 }),
      empty: { icon: 'flame', title: T('view.top_empty'), text: T('view.top_empty_text'), action: { label: T('liked.find'), on: () => RW.go('#/songs') } } });
  };

  /* ---------------------------------------------------------------- a generated mix (Daily Mix, Discover ...) */
  V.mix = function (el, args, vctx) {
    const m = V.mixSongs(args[0] || '');
    if (!m) return notFound(el, vctx, 'sparkles', T('mix.not_found'), T('mix.not_found_sub'));
    const c = { name: m.title, href: hrefMix(args[0]) };
    collectionPage(el, vctx, { kind: T('mix.kind'), title: m.title, desc: m.subtitle, songs: m.songs, ctx: c, cls: 'mix', hue: hueOf(args[0]), art: ui.collage(m.mix.cover, { size: 256 }) });
  };

  /* ---------------------------------------------------------------- one genre */
  V.genre = function (el, args, vctx) {
    const want = RW.norm(args[0] || '');
    const g = lib.genres().find(x => RW.norm(x.name) === want);
    if (!g) return notFound(el, vctx, 'wave', T('genre.not_found'), T('genre.not_found_sub'));
    const songs = g.songs.slice().sort(byPlays);
    // artists that play this genre, the ones with most songs first
    const cnt = new Map();
    songs.forEach(s => s.artists.forEach(n => cnt.set(RW.norm(n), (cnt.get(RW.norm(n)) || 0) + 1)));
    const artists = Array.from(cnt).map(e => [lib.artistMap.get(e[0]), e[1]]).filter(e => e[0] && e[0].name !== UNKNOWN).sort((x, y) => y[1] - x[1]).slice(0, 16);
    const after = [];
    if (artists.length > 1) after.push(ui.shelf(T('genre.top_artists', { genre: g.name }), artists.map(e => artistCard(e[0]))));
    const page = collectionPage(el, vctx, { kind: T('genre.kind'), title: g.name, songs, ctx: { name: g.name, href: hrefGenre(g.name) }, cls: 'genre', hue: hueOf(g.name), art: ui.collage(mixCover(songs), { size: 256 }) });
    // artists first, then the songs
    const bodyEl = page.querySelector('.v-body');
    if (after.length) { const sec = rise(after[0], 0); bodyEl.insertBefore(sec, bodyEl.firstChild); }
  };

  /* ---------------------------------------------------------------- all songs: filter + sort */
  const SONG_SORTS = ['recent', 'az', 'artist', 'played'];
  V.songs = function (el, args, vctx) {
    vctx.title(T('nav.songs'));
    let sort = RW.lsGet('songs_sort', 'recent'); if (!SONG_SORTS.includes(sort)) sort = 'recent';
    let q = '', animate = true;
    const fld = field({ placeholder: T('view.filter_ph'), label: T('view.filter_ph'), cls: 'wide' });
    const chips = h('div.chips.v-chips'), listBox = h('div.v-songs-list');
    const sc = { name: T('nav.songs'), href: '#/songs' };
    const cmp = { recent: byAdded, az: byTitle, played: byPlays, artist: (a, b) => nameOf(a.artist).localeCompare(nameOf(b.artist)) || (a.album || '').localeCompare(b.album || '') || (a.track || 999) - (b.track || 999) || byTitle(a, b) };
    const draw = () => {
      const words = wordsOf(q);
      let list = lib.songs.filter(s => words.every(w => s.n.includes(w)));
      list = list.slice().sort(cmp[sort]);
      setKids(chips, SONG_SORTS.map(k => ui.chip(T('songs.sort_' + k), k === sort, () => { sort = k; RW.lsSet('songs_sort', k); animate = false; draw(); })));
      if (!list.length) { setKids(listBox, ui.empty('search', words.length ? T('search.no_results', { q }) : T('library.empty_songs'), words.length ? T('search.no_results_sub') : T('library.empty_text'))); return; }
      const t = trackTable(list, { ctx: sc, queue: lib.ids(list), decorate: words.length ? (row, s) => { const e = row.querySelector('.r-title'); RW.clear(e); e.appendChild(highlight(s.title, words)); } : null });
      if (animate) { t.classList.add('rise'); animate = false; }
      setKids(listBox, t);
    };
    let tm;
    fld.inp.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => { q = fld.inp.value.trim(); animate = false; draw(); }, 140); });
    setKids(el, h('div.v-songs', h('div.v-head', h('div.v-head-t', h('h1.page-title', { text: T('nav.songs') })), h('div.v-head-r', fld.box)), chips, listBox));
    draw();
    refresher(vctx, () => { animate = false; draw(); }, 600, ['lib:change']);
  };

  /* ---------------------------------------------------------------- queue */
  let queueTab = 'queue';
  V.queue = function (el, args, vctx) {
    vctx.title(T('nav.queue'));
    let drawn = false;
    const head = h('div.v-head'), tabs = h('div.chips.v-chips'), content = h('div.v-queue-body');

    const nowSection = (cur, R, i) => {
      const t = h('div.tracks.v-now', ui.songRow(cur, { index: PL.index, queue: [cur.id], ctx: PL.ctx }));
      return R(h('section.sec', h('div.sec-head', h('h2', { text: T('player.now') })), t), i);
    };
    const nextSection = (R, i) => {
      const base = PL.index + 1;
      const known = []; PL.queue.slice(base).forEach((id, off) => { const s = lib.song(id); if (s) known.push({ s, off }); });
      const from = PL.ctx && PL.ctx.name ? (PL.ctx.href ? h('a', { class: 'v-from', href: PL.ctx.href, text: T('queue.playing_from', { name: PL.ctx.name }) }) : h('span.v-from', { text: T('queue.playing_from', { name: PL.ctx.name }) })) : null;
      const clear = RW.btn('trash', { cls: 'pill v-act', text: T('queue.clear'), label: T('queue.clear'), size: 16, on: { click: () => { PL.clearUpcoming(); ui.toast(T('queue.cleared'), 'check'); } } });
      const top = h('div.sec-head.v-q-head', h('div', h('h2', { text: T('queue.next') }), from), known.length ? clear : null);
      if (!known.length) return R(h('section.sec', top, h('div.v-pl-empty', h('span.icw', { html: RW.icon('queue', 26) }), h('div', h('b', { text: T('queue.nothing_next') }), h('p', { text: T('queue.nothing_next_text') })))), i);
      const list = known.map(k => k.s);
      const tbl = trackTable(list, {
        ctx: PL.ctx, queue: lib.ids(list), reorder: true, extraCols: 1, cls: 'v-qtable',
        onMove: (f, t) => { if (known[f] && known[t]) PL.moveQueue(base + known[f].off, base + known[t].off); },
        decorate: (row, s, k) => {
          overridePlay(row, () => PL.playAt(base + known[k].off));
          row.appendChild(RW.btn('close', { cls: 'v-rm', label: T('queue.remove') + ': ' + s.title, size: 16, on: { click: e => { e.stopPropagation(); PL.removeAt(base + known[k].off); } } }));
        },
      });
      return R(h('section.sec', top, tbl), i);
    };
    const draw = () => {
      const R = (n, i) => (drawn ? n : rise(n, i));
      const cur = PL.song();
      setKids(head, [h('div.v-head-t', h('h1.page-title', { text: T('nav.queue') }), cur ? h('div.v-sub', { text: T('queue.n_next', { n: Math.max(0, PL.queue.length - PL.index - 1) }) }) : null)]);
      setKids(tabs, [['queue', T('nav.queue')], ['recent', T('view.recent')]].map(e => ui.chip(e[1], e[0] === queueTab, () => { queueTab = e[0]; drawn = true; draw(); })));
      const kids = [];
      if (queueTab === 'recent') {
        const rec = P.recent(50), c = { name: T('view.recent'), href: '#/recent' };
        kids.push(rec.length ? R(h('section.sec', trackTable(rec, { ctx: c, queue: lib.ids(rec) })), 0) : R(ui.empty('clock', T('view.recent_empty'), T('view.recent_empty_text')), 0));
      } else if (!cur) {
        kids.push(R(ui.empty('queue', T('queue.empty'), T('queue.empty_text'), { label: T('liked.find'), on: () => RW.go('#/songs') }), 0));
      } else { kids.push(nowSection(cur, R, 0)); kids.push(nextSection(R, 1)); }
      setKids(content, kids);
      drawn = true;
    };
    setKids(el, h('div.v-queue', head, tabs, content));
    draw();
    const later = RW.debounce(() => { if (!vctx.destroyed) draw(); }, 40);
    vctx.on('player:queue', later); vctx.on('player:track', later);
  };

  /* ---------------------------------------------------------------- listening now */
  async function copyText(text) {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* not allowed here (http): use the old way */ }
    const ta = h('textarea', { readonly: true, style: { position: 'fixed', left: '-9999px', top: '0' } }); ta.value = text;
    document.body.appendChild(ta); ta.select();
    let ok = false; try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    ta.remove();
    return ok;
  }
  const sinceText = sec => { sec = Math.max(0, Math.round(sec)); return sec < 60 ? T('time.now') : RW.fmtLong(sec); };

  V.listeners = function (el, args, vctx) {
    vctx.title(T('nav.listeners'));
    const address = location.origin;
    let list = RW.state.listeners || null, stamp = Date.now();
    const cards = new Map();                                     // uid -> card (updated in place: no flicker, equaliser keeps running)

    /* the card with the address */
    const copy = RW.btn('link', { cls: 'pill v-copy', text: T('listeners.copy'), label: T('listeners.copy'), size: 16 });
    copy.addEventListener('click', async () => {
      const ok = await copyText(address);
      ui.toast(ok ? T('listeners.copied') : address, ok ? 'check' : 'link');
      if (ok) { RW.setIcon(copy, 'check', 16); copy.insertAdjacentHTML('beforeend', '<span class="bt"></span>'); copy.lastChild.textContent = T('listeners.copied'); copy.classList.add('done'); setTimeout(() => { if (!vctx.destroyed) { RW.setIcon(copy, 'link', 16); copy.insertAdjacentHTML('beforeend', '<span class="bt"></span>'); copy.lastChild.textContent = T('listeners.copy'); copy.classList.remove('done'); } }, 1800); }
    });
    const share = h('section', { class: 'v-share' },
      h('div.v-share-ic', h('span.icw', { html: RW.icon('wifi', 28) }), h('i'), h('i')),
      h('div.v-share-txt', h('h2', { text: T('listeners.share_title') }), h('p', { text: T('listeners.share_text') }),
        h('div.v-addr-row', h('div.v-addr', h('small', { text: T('listeners.address') }), h('code', { text: address })), copy)));

    const grid = h('div.v-lgrid'), live = h('span.v-live'), sub = h('div.v-sub');

    const buildCard = uid => {
      const r = {};
      r.av = h('div.v-av'); r.name = h('b'); r.tag = h('span.v-you', { text: T('listeners.you'), hidden: true });
      r.cover = h('div.v-lcover'); r.title = h('div.v-lt'); r.artist = h('div.v-la'); r.eq = h('span.v-eq', h('i'), h('i'), h('i'), h('i'));
      r.state = h('div.v-lstate'); r.since = h('div.v-lsince');
      r.btn = RW.btn('play', { cls: 'pill v-along', text: T('listeners.listen_along'), label: T('listeners.listen_along'), size: 16 });
      const card = h('article', { class: 'v-lcard' },
        h('div.v-lcard-top', r.av, h('div.v-lwho', h('div.v-lname', r.name, r.tag), r.since)),
        h('div.v-lnow', r.cover, h('div.v-ltext', r.title, r.artist, r.state), r.eq), r.btn);
      card._r = r; card._uid = uid;
      return card;
    };
    const update = (card, l) => {
      const r = card._r, s = l.sid ? lib.song(l.sid) : null;
      card.classList.toggle('me', !!l.me); card.classList.toggle('on', !!(s && l.playing));
      card.style.setProperty('--h', hueOf(l.name || '?'));
      r.av.textContent = (l.name || '?').trim().slice(0, 1).toUpperCase();
      r.name.textContent = l.name || '?'; r.tag.hidden = !l.me;
      r.since.textContent = T('listeners.here_for', { time: sinceText(l.since + (Date.now() - stamp) / 1000) }); r.since.dataset.since = l.since;
      if (r.sid !== (s && s.id)) {
        r.sid = s && s.id;
        setKids(r.cover, s ? ui.cover(s.id, { size: 96 }) : h('span.icw', { html: RW.icon('note', 22) }));
      }
      r.title.textContent = s ? s.title : T('listeners.idle');
      r.artist.textContent = s ? (s.artist || T('common.unknown_artist')) : '';
      r.state.textContent = s ? (l.playing ? T('listeners.playing') : T('listeners.paused')) : '';
      r.state.className = 'v-lstate' + (s ? (l.playing ? ' playing' : ' paused') : '');
      r.eq.classList.toggle('paused', !(s && l.playing)); r.eq.hidden = !s;
      r.btn.hidden = !!l.me; r.btn.disabled = !s;
      r.btn.onclick = () => { if (s) { PL.playId(s.id, { name: T('listeners.along', { name: l.name }), href: '#/listeners' }); ui.toast(T('listeners.along', { name: l.name }), 'users'); } };
    };
    const paint = () => {
      if (!list) { setKids(grid, ui.skeletonCards(3)); return; }
      const sorted = list.slice().sort((a, b) => (b.me ? 1 : 0) - (a.me ? 1 : 0));
      const seen = new Set();
      if (grid.querySelector('.skel-card')) RW.clear(grid);
      sorted.forEach((l, i) => {
        seen.add(l.uid);
        let c = cards.get(l.uid);
        if (!c) { c = buildCard(l.uid); cards.set(l.uid, c); rise(c, i); }
        update(c, l);
        if (grid.children[i] !== c) grid.insertBefore(c, grid.children[i] || null);
      });
      cards.forEach((c, uid) => { if (!seen.has(uid)) { cards.delete(uid); c.classList.add('leaving'); setTimeout(() => c.remove(), 280); } });
      const others = list.filter(l => !l.me).length;
      sub.textContent = TN('listeners.n', list.length);
      live.hidden = !others;
      let lone = grid.parentNode && grid.parentNode.querySelector('.v-alone');
      if (!others) { if (!lone) grid.after(h('div.v-alone', h('span.icw', { html: RW.icon('users', 30) }), h('b', { text: T('listeners.alone_title') }), h('p', { text: T('listeners.alone_text') }))); }
      else if (lone) lone.remove();
    };

    setKids(el, h('div.v-listeners',
      h('div.v-head', h('div.v-head-t', h('h1.page-title', { text: T('listeners.title') }, live), sub)), share, grid));
    live.appendChild(h('i')); live.hidden = true;
    paint();

    /* fresh data now, then every 5 s while this page is open */
    const poll = async () => {
      try {
        const r = await RW.api.get('/api/listeners');
        if (vctx.destroyed) return;
        list = r.listeners; stamp = Date.now(); RW.state.listeners = list; RW.emit('listeners', list);
      } catch (e) { /* offline: keep the last list */ }
    };
    poll();
    vctx.on('listeners', l => { list = l; stamp = Date.now(); paint(); });
    const timer = setInterval(() => { if (vctx.destroyed) { clearInterval(timer); return; } if (document.hidden) return; poll(); }, 5000);
    const tick = setInterval(() => { if (vctx.destroyed) { clearInterval(tick); return; } if (list) cards.forEach((c, uid) => { const l = list.find(x => x.uid === uid); if (l) c._r.since.textContent = T('listeners.here_for', { time: sinceText(l.since + (Date.now() - stamp) / 1000) }); }); }, 15000);
  };

  /*__PAGES__*/
})();
