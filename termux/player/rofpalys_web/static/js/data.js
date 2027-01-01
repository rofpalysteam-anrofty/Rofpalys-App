/* Rofpalys Web - data: the library (songs, artists, albums, search) and the profile (favourites, playlists, history, settings)
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h;

  /* ================================================================ LIBRARY */
  const lib = RW.lib = {
    songs: [], byId: new Map(), artists: [], albums: [], artistMap: new Map(), albumMap: new Map(), status: {}, loaded: false, etag: '',
  };

  function build(songs) {
    lib.songs = songs;
    lib.byId = new Map();
    const artists = new Map(), albums = new Map();
    for (const s of songs) {
      s.n = RW.norm(s.title + ' ' + s.artist + ' ' + s.album);
      lib.byId.set(s.id, s);
      for (const a of (s.artists.length ? s.artists : ['—'])) {
        const key = RW.norm(a);
        let e = artists.get(key);
        if (!e) { e = { key, name: a, songs: [], albums: new Set(), cover: s.id }; artists.set(key, e); }
        e.songs.push(s);
        if (s.album) e.albums.add(RW.norm(s.album + '|' + (s.artists[0] || '')));
      }
      if (s.album) {
        const key = RW.norm(s.album + '|' + (s.artists[0] || ''));
        let al = albums.get(key);
        if (!al) { al = { key: encodeURIComponent(key), name: s.album, artist: s.artists[0] || s.artist || '', year: s.year || 0, songs: [], cover: s.id }; albums.set(key, al); }
        al.songs.push(s);
        if (s.year && !al.year) al.year = s.year;
      }
    }
    albums.forEach(al => al.songs.sort((a, b) => (a.track || 999) - (b.track || 999) || a.title.localeCompare(b.title)));
    lib.artists = Array.from(artists.values()).sort((a, b) => b.songs.length - a.songs.length || a.name.localeCompare(b.name));
    lib.albums = Array.from(albums.values()).sort((a, b) => a.name.localeCompare(b.name));
    lib.artistMap = new Map(lib.artists.map(a => [a.key, a]));
    lib.albumMap = new Map(lib.albums.map(a => [a.key, a]));
    lib.albumByKey = k => lib.albumMap.get(k) || lib.albumMap.get(encodeURIComponent(decodeURIComponent(k)));
    lib.artistByName = n => lib.artistMap.get(RW.norm(n));
  }
  lib.song = id => lib.byId.get(id);
  lib.ids = list => list.map(s => s.id);
  /** songs of a list of ids (unknown ids dropped) */
  lib.pick = ids => (ids || []).map(i => lib.byId.get(i)).filter(Boolean);

  lib.load = async function () {
    const r = await fetch('/api/library', { credentials: 'same-origin', cache: 'no-cache' });
    if (r.status === 401) { RW.emit('auth:lost'); throw new Error('login'); }
    if (r.status === 304) return false;
    const d = await r.json();
    lib.status = d.status || {};
    build(d.songs || []);
    lib.loaded = true;
    RW.emit('lib:change');
    return true;
  };
  /** while the phone is still scanning or reading tags, look again now and then (HTTP 304 costs nothing) */
  lib.watch = function () {
    clearTimeout(lib._t);
    const tick = async () => {
      try { const s = (await RW.api.get('/api/info')); RW.state.info = s; if (s.songs !== lib.songs.length || s.scanning || (lib.status.indexed < lib.status.count) || (s.libv != null && lib.status.version != null && s.libv !== lib.status.version)) await lib.load(); } catch (e) { /* offline: try again later */ }
      lib._t = setTimeout(tick, (RW.state.info && RW.state.info.scanning) || (lib.status.indexed < lib.status.count) ? 4000 : (RW.state.info && (RW.state.info.servers || []).length > 1 ? 10000 : 30000));   // two phones: look more often (the other one may have come or gone)
    };
    lib._t = setTimeout(tick, 3000);
  };

  /** Every time the page / the app is opened (and when it comes back after more than 5 minutes away) the phone looks for new songs: in the background, silently (no message, no notification). */
  lib.autoScan = function () {
    if (lib._auto) return;
    lib._auto = true;
    let last = 0, away = 0;
    const go = () => { if (Date.now() - last < 60000) return; last = Date.now(); RW.api.post('/api/rescan', { auto: true }).catch(() => { /* silent: there is nothing to tell */ }); };
    go();
    document.addEventListener('visibilitychange', () => { if (document.hidden) away = Date.now(); else if (away && Date.now() - away > 300000) { away = 0; go(); } });
  };

  /** search: every word must match; start of title/artist ranks first. -> {songs, artists, albums} */
  lib.search = function (q, limit) {
    const words = RW.norm(q).split(/\s+/).filter(Boolean);
    if (!words.length) return { songs: [], artists: [], albums: [] };
    const score = (text, extra) => {
      let sc = 0;
      for (const w of words) {
        const i = text.indexOf(w);
        if (i < 0) return -1;
        sc += i === 0 ? 6 : text[i - 1] === ' ' ? 4 : 1;
      }
      return sc + (extra || 0);
    };
    const songs = [];
    for (const s of lib.songs) {
      const sc = score(s.n, RW.norm(s.title).startsWith(words[0]) ? 3 : 0);
      if (sc >= 0) songs.push([sc, s]);
    }
    songs.sort((a, b) => b[0] - a[0] || a[1].title.localeCompare(b[1].title));
    const artists = lib.artists.map(a => [score(a.key), a]).filter(x => x[0] >= 0).sort((a, b) => b[0] - a[0]).map(x => x[1]);
    const albums = lib.albums.map(a => [score(RW.norm(a.name + ' ' + a.artist)), a]).filter(x => x[0] >= 0).sort((a, b) => b[0] - a[0]).map(x => x[1]);
    return { songs: songs.slice(0, limit || 200).map(x => x[1]), artists: artists.slice(0, 30), albums: albums.slice(0, 30) };
  };
  lib.shuffle = arr => { const a = arr.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  lib.totalDur = songs => songs.reduce((t, s) => t + (s.dur || 0), 0);
  lib.genres = () => { const m = new Map(); lib.songs.forEach(s => { if (s.genre) { const k = s.genre; (m.get(k) || m.set(k, []).get(k)).push(s); } }); return Array.from(m, ([name, songs]) => ({ name, songs })).sort((a, b) => b.songs.length - a.songs.length); };

  /* ================================================================ PROFILE */
  const P = RW.profile = {
    data: { favorites: [], playlists: [], recents: [], plays: {}, settings: {}, listen: { total: 0, days: {} } }, favSet: new Set(), loaded: false,
  };
  const DEFAULT_SETTINGS = { lang: '', theme: 'laut', disc: true, quality: 'orig', accent: 'auto', vis: 'bars', volume: 0.85, eq: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0], eqon: false, crossfade: 0, share: true, motion: true, shuffle: false, repeat: 'off', lyrics_size: 'm', lyrics_tr: '', lyrics_tr_ok: false };

  P.load = async function () {
    const r = await RW.api.get('/api/profile');
    P.data = r.profile;
    RW.state.user = { name: r.name, uid: r.uid };
    P.favSet = new Set(P.data.favorites);
    P.loaded = true;
    RW.emit('profile:change', 'load');
  };
  P.setting = k => (P.data.settings && k in P.data.settings) ? P.data.settings[k] : (RW.lsGet('s_' + k, DEFAULT_SETTINGS[k]));
  const flushSettings = RW.debounce(() => { const o = pending; pending = {}; if (Object.keys(o).length) RW.api.post('/api/profile/settings', o).catch(() => { }); }, 700);
  let pending = {};
  /** change a setting: applied at once, kept on the phone (profile) and in this browser (so the page starts right before the profile has arrived) */
  P.set = function (k, v, quiet) {
    P.data.settings = P.data.settings || {};
    P.data.settings[k] = v;
    RW.lsSet('s_' + k, v);
    pending[k] = v; flushSettings();
    if (!quiet) RW.emit('setting:' + k, v);
    RW.emit('profile:change', 'settings');
  };
  P.isFav = id => P.favSet.has(id);
  P.toggleFav = function (id, on) {
    on = on === undefined ? !P.favSet.has(id) : on;
    if (on) { P.favSet.add(id); P.data.favorites.unshift(id); } else { P.favSet.delete(id); P.data.favorites = P.data.favorites.filter(x => x !== id); }
    RW.emit('profile:change', 'fav'); RW.emit('fav', id, on);
    RW.api.post('/api/profile/fav', { id, on }).catch(() => { P.toggleFav(id, !on); });
    return on;
  };
  P.played = function (id) {
    const d = P.data;
    d.recents = [id].concat(d.recents.filter(x => x !== id)).slice(0, 60);
    d.plays[id] = (d.plays[id] || 0) + 1;
    RW.api.post('/api/profile/play', { id }).catch(() => { });
    RW.emit('profile:change', 'play');
  };
  /* listening time: the player adds the seconds that it really played; they are sent in small batches (the server keeps total + one number per day) */
  const dayKey = d => { d = d || new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  P.dayKey = dayKey;
  let lsec = 0;
  P.listened = function (sec) {
    if (!(sec > 0)) return;
    const li = P.data.listen = P.data.listen || { total: 0, days: {} }, k = dayKey();
    li.total = (li.total || 0) + sec; li.days[k] = (li.days[k] || 0) + sec; lsec += sec;
    if (lsec >= 30) P.flushListen();
  };
  P.flushListen = function () {
    let n = Math.round(lsec); if (n < 1) return;
    lsec = 0;
    while (n > 0) { const part = Math.min(n, 300); n -= part; RW.api.post('/api/profile/listen', { secs: part }).catch(() => { }); }
  };
  /** seconds listened: today / the last 7 days (incl. today) / all time + the last N days as [[key, sec]...] */
  P.listenStats = function (days) {
    const li = P.data.listen || { total: 0, days: {} }, now = new Date(), out = [];
    for (let i = (days || 14) - 1; i >= 0; i--) { const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i); const k = dayKey(d); out.push([k, li.days[k] || 0, d]); }
    const week = out.slice(-7).reduce((t, e) => t + e[1], 0);
    return { today: (li.days[dayKey()] || 0), week, total: li.total || 0, days: out, since: Object.keys(li.days).sort()[0] || '' };
  };
  P.playlist = pid => P.data.playlists.find(p => p.id === pid);
  P.createPlaylist = async function (name, songs) {
    const r = await RW.api.post('/api/profile/pl_create', { name, songs: songs || [] });
    P.data.playlists.unshift(r.playlist);
    RW.emit('profile:change', 'playlists');
    return r.playlist;
  };
  P.renamePlaylist = async function (pid, name) {
    const p = P.playlist(pid); if (!p || !name) return;
    p.name = name; RW.emit('profile:change', 'playlists');
    await RW.api.post('/api/profile/pl_rename', { pid, name });
  };
  P.deletePlaylist = async function (pid) {
    P.data.playlists = P.data.playlists.filter(p => p.id !== pid);
    RW.emit('profile:change', 'playlists');
    await RW.api.post('/api/profile/pl_delete', { pid });
  };
  P.addToPlaylist = async function (pid, ids) {
    const p = P.playlist(pid); if (!p) return 0;
    ids = (Array.isArray(ids) ? ids : [ids]).filter(i => !p.songs.includes(i));
    if (!ids.length) return 0;
    p.songs.push(...ids); RW.emit('profile:change', 'playlists');
    await RW.api.post('/api/profile/pl_add', { pid, ids });
    return ids.length;
  };
  P.removeFromPlaylist = async function (pid, id) {
    const p = P.playlist(pid); if (!p) return;
    p.songs = p.songs.filter(s => s !== id); RW.emit('profile:change', 'playlists');
    await RW.api.post('/api/profile/pl_remove', { pid, id });
  };
  P.moveInPlaylist = async function (pid, from, to) {
    const p = P.playlist(pid); if (!p) return;
    p.songs.splice(to, 0, p.songs.splice(from, 1)[0]); RW.emit('profile:change', 'playlists');
    await RW.api.post('/api/profile/pl_move', { pid, from, to });
  };
  /** most played songs of this profile (objects), recently played (objects), liked (objects) */
  P.top = n => Object.entries(P.data.plays).sort((a, b) => b[1] - a[1]).map(e => lib.song(e[0])).filter(Boolean).slice(0, n || 20);
  P.recent = n => lib.pick(P.data.recents).slice(0, n || 20);
  P.liked = () => lib.pick(P.data.favorites);
  P.playlistSongs = pid => { const p = P.playlist(pid); return p ? lib.pick(p.songs) : []; };
  RW.DEFAULT_SETTINGS = DEFAULT_SETTINGS;
})();
