/* Rofpalys Web - song lists: rows, context menu, "add to playlist", heart button, play helpers (used by every page)
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   RW.ui.trackList(songs, {ctx, queue, numbered, header, playlistId, album, limit, onChange}) -> element
   RW.ui.songRow(song, {index, queue, ctx, playlistId, album})    RW.ui.songMenu(song, {x,y}|{anchor}, opts)    RW.ui.heart(id)
   RW.ui.playSongs(songs, {start, shuffle, ctx})                  RW.ui.pickPlaylist(ids)                       RW.ui.newPlaylist(ids)
   RW.ui.artistLinks(song) -> nodes                               RW.go('#/artist/Name')                         */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, lib = RW.lib, P = RW.profile;

  RW.go = hash => { if (location.hash === hash) RW.emit('route:again'); else location.hash = hash; };
  RW.artistHref = name => '#/artist/' + encodeURIComponent(name);
  RW.albumHref = key => '#/album/' + key;

  ui.artistLinks = (s) => {
    const names = s.artists.length ? s.artists : [];
    if (!names.length) return [document.createTextNode(RW.t('common.unknown_artist'))];
    const out = [];
    names.forEach((n, i) => {
      if (i) out.push(document.createTextNode(', '));
      out.push(h('a', { href: RW.artistHref(n), text: n, on: { click: e => e.stopPropagation() } }));
    });
    return out;
  };

  /** play songs (objects): ui.playSongs(list, {start: 0, shuffle: false, ctx: {name, href}}) */
  ui.playSongs = (songs, o) => {
    o = o || {};
    if (!songs || !songs.length) return;
    const P2 = RW.player;
    if (o.shuffle !== undefined && P2.shuffle !== !!o.shuffle) { P2.shuffle = !!o.shuffle; P.set('shuffle', P2.shuffle, true); RW.emit('player:mode'); }
    let start = o.start || 0;
    if (o.shuffle && o.start === undefined) start = Math.floor(Math.random() * songs.length);
    P2.playList(songs.map(s => s.id), start, o.ctx);
  };

  ui.heart = id => {
    const b = RW.btn('heart', { cls: 'r-heart', label: RW.t('song.like'), size: 18 });
    const sync = () => { const on = P.isFav(id); b.classList.toggle('on', on); RW.setIcon(b, on ? 'heart-fill' : 'heart', 18); b.title = on ? RW.t('song.unlike') : RW.t('song.like'); };
    sync();
    b.addEventListener('click', e => { e.stopPropagation(); const on = P.toggleFav(id); if (on) { b.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.5)' }, { transform: 'scale(1)' }], { duration: 320, easing: 'cubic-bezier(.2,.9,.3,1.4)' }); } sync(); });
    const off = RW.on('fav', (fid) => { if (!b.isConnected) { off(); return; } if (fid === id) sync(); });
    return b;
  };

  /* ---------------------------------------------------------------- playlists: choose / create */
  ui.newPlaylist = async ids => {
    const name = await ui.prompt(RW.t('playlist.new'), RW.t('playlist.default_name', { n: P.data.playlists.length + 1 }), { ok: RW.t('common.create') });
    if (name === null) return null;
    const p = await P.createPlaylist(name, ids || []);
    ui.toast(RW.t('playlist.created', { name: p.name }), 'check');
    return p;
  };
  ui.pickPlaylist = ids => {
    ids = Array.isArray(ids) ? ids : [ids];
    const list = h('div.pick-list');
    let m;
    const add = async p => { const n = await P.addToPlaylist(p.id, ids); m.close(); ui.toast(n ? RW.t('playlist.added', { name: p.name }) : RW.t('playlist.already'), 'check'); };
    list.appendChild(h('button', { type: 'button', class: 'pick-item new', on: { click: async () => { m.close(); await ui.newPlaylist(ids); } } },
      h('div.pick-ic', { html: RW.icon('plus', 22) }), h('div.pick-t', { text: RW.t('playlist.new') })));
    P.data.playlists.forEach(p => {
      list.appendChild(h('button', { type: 'button', class: 'pick-item', on: { click: () => add(p) } },
        h('div.pick-cv', ui.collage(p.songs.slice(0, 4), { size: 96 })), h('div.pick-t', h('b', { text: p.name }), h('span', { text: RW.tn('n.songs', p.songs.length) }))));
    });
    m = ui.modal({ title: RW.t('playlist.add_to'), body: list, cls: 'small', actions: [{ label: RW.t('common.cancel') }] });
    return m;
  };

  /* ---------------------------------------------------------------- the "..." menu of a song */
  ui.songMenu = (s, pos, o) => {
    o = o || {};
    const items = [
      { label: RW.t('song.play_next'), icon: 'queue', on: () => RW.player.addNext(s.id) },
      { label: RW.t('song.add_queue'), icon: 'plus', on: () => RW.player.addEnd(s.id) },
      { label: RW.t('song.add_playlist'), icon: 'playlist', on: () => ui.pickPlaylist(s.id) },
      { label: P.isFav(s.id) ? RW.t('song.unlike') : RW.t('song.like'), icon: P.isFav(s.id) ? 'heart-fill' : 'heart', on: () => P.toggleFav(s.id) },
    ];
    if (o.playlistId) items.push({ label: RW.t('playlist.remove_song'), icon: 'trash', danger: true, on: () => { P.removeFromPlaylist(o.playlistId, s.id); if (o.onChange) o.onChange(); } });
    items.push('-');
    if (s.artists.length === 1) items.push({ label: RW.t('song.go_artist'), icon: 'user', on: () => RW.go(RW.artistHref(s.artists[0])) });
    else if (s.artists.length > 1) items.push({ label: RW.t('song.go_artist'), icon: 'user', sub: s.artists.map(n => ({ label: n, icon: 'user', on: () => RW.go(RW.artistHref(n)) })) });
    if (s.album) { const al = lib.albums.find(a => a.songs.includes(s)); if (al) items.push({ label: RW.t('song.go_album'), icon: 'disc', on: () => RW.go(RW.albumHref(al.key)) }); }
    if (RW.state.info && RW.state.info.download) items.push({ label: RW.t('song.download'), icon: 'download', on: () => { const a = h('a', { href: RW.downloadUrl(s.id), download: '' }); document.body.appendChild(a); a.click(); a.remove(); } });
    pos = Object.assign({ title: s.title }, pos || {});
    return ui.menu(items, pos);
  };

  /* ---------------------------------------------------------------- rows */
  ui.songRow = (s, o) => {
    o = o || {};
    const ids = o.queue || [s.id];
    const row = h('div', { class: 'row', data: { id: s.id }, role: 'row', tabindex: 0 });
    const idx = h('div.r-idx', h('span.n', { text: o.index != null ? String(o.index + 1) : '' }), h('span.eqbars', h('i'), h('i'), h('i'), h('i')),
      h('button', { type: 'button', class: 'pb', 'aria-label': RW.t('common.play'), html: RW.icon('play', 18), on: { click: e => { e.stopPropagation(); playRow(); } } }));
    const art = h('div.r-main', ui.cover(s.id, { size: 96 }), h('div.r-text', h('div.r-title', { text: s.title }), h('div.r-sub', ui.artistLinks(s))));
    const alb = h('div.r-album');
    if (s.album) { const al = lib.albums.find(a => a.songs[0] && a.songs.includes(s)); alb.appendChild(al ? h('a', { href: RW.albumHref(al.key), text: s.album }) : document.createTextNode(s.album)); }
    const more = RW.btn('more', { cls: 'r-more', label: RW.t('common.more'), size: 18, on: { click: e => { e.stopPropagation(); ui.songMenu(s, { anchor: e.currentTarget, right: true }, o); } } });
    row.append(idx, art, alb, ui.heart(s.id), h('div.r-dur', { text: s.dur ? RW.fmt(s.dur) : '' }), more);
    function playRow() {
      const P2 = RW.player;
      if (P2.song() && P2.song().id === s.id && P2.queue.length) { P2.toggle(); return; }
      const start = o.index != null && ids[o.index] === s.id ? o.index : Math.max(0, ids.indexOf(s.id));
      P2.playList(ids, start, o.ctx);
    }
    row.addEventListener(RW.isTouch ? 'click' : 'dblclick', e => { if (e.target.closest('button,a')) return; playRow(); });
    row.addEventListener('click', e => { if (RW.isTouch || e.target.closest('button,a')) return; $$sel(row); });
    row.addEventListener('keydown', e => { if (e.key === 'Enter') playRow(); else if (e.key === ' ' && e.target === row) { e.preventDefault(); playRow(); } });
    row.addEventListener('contextmenu', e => { e.preventDefault(); ui.songMenu(s, { x: e.clientX, y: e.clientY }, o); });
    if (o.draggable) attachDrag(row, o);
    markRow(row);
    return row;
  };
  function $$sel(row) { RW.$$('.row.sel', row.parentNode).forEach(r => r.classList.remove('sel')); row.classList.add('sel'); }

  /** Draw a long list a piece at a time. The first `step` items come at once (in frames of `chunk`, so the page never freezes); the next piece comes when the person
      scrolls near the end. Thousands of songs therefore never put thousands of rows into a weak phone's memory (the page died of that).
      make(from, to) -> a DocumentFragment with the items from..to-1.   o: { chunk, step, alive() }   returns { all() } (draw everything now) */
  ui.progressive = (box, total, make, o) => {
    o = o || {};
    const lite = document.documentElement.classList.contains('lite');
    const chunk = o.chunk || 70, step = Math.max(chunk, o.step || (lite ? 160 : 320));
    let next = 0, upto = Math.min(step, total), io = null, pending = false;
    const sentinel = document.createElement('div'); sentinel.className = 'more-sentinel'; sentinel.setAttribute('aria-hidden', 'true');
    const alive = () => (o.alive ? o.alive() : (box.isConnected || next === 0));
    const pump = () => {
      pending = false;
      const end = Math.min(next + chunk, upto);
      if (end > next) { const frag = make(next, end); box.insertBefore(frag, sentinel.parentNode === box ? sentinel : null); next = end; }
      if (next < upto) { pending = true; requestAnimationFrame(() => { if (alive()) pump(); else pending = false; }); return; }
      if (next < total) {
        if (typeof IntersectionObserver === 'undefined') { upto = total; pump(); return; }          // no observer: everything, as before
        if (!sentinel.parentNode) box.appendChild(sentinel);
        if (!io) io = new IntersectionObserver(es => {
          if (!box.isConnected) { io.disconnect(); return; }
          if (es.some(e => e.isIntersecting) && !pending && next < total) { upto = Math.min(total, upto + step); io.unobserve(sentinel); pump(); }
        }, { rootMargin: '900px 0px' });
        io.observe(sentinel);
      } else { if (sentinel.parentNode) sentinel.remove(); if (io) io.disconnect(); }
    };
    pump();
    return { all() { upto = total; if (!pending) pump(); } };
  };

  /** a list of songs with the grey header (#, title, album, time) on wide screens */
  ui.trackList = (songs, o) => {
    o = o || {};
    const ids = o.queue || songs.map(s => s.id);
    const wrap = h('div.tracks', { role: 'table' });
    if (o.header !== false) wrap.appendChild(h('div.tr-head', h('div.t-idx', { text: '#' }), h('div', { text: RW.t('list.title') }), h('div.t-alb', { text: RW.t('list.album') }), h('span'), h('div.t-dur', { html: RW.icon('clock', 16) }), h('span')));
    const shown = o.limit ? songs.slice(0, o.limit) : songs;
    // long lists are drawn in pieces: the page opens at once and a huge library does not fill the memory
    ui.progressive(wrap, shown.length, (from, to) => {
      const frag = document.createDocumentFragment();
      for (let i = from; i < to; i++) {
        const idx = o.numbered === false ? null : i;
        frag.appendChild(ui.songRow(shown[i], { index: idx != null ? idx : i, queue: ids, ctx: o.ctx, playlistId: o.playlistId, draggable: o.reorder, onMove: o.onMove, onChange: o.onChange, listIndex: i }));
      }
      return frag;
    }, { chunk: 80 });
    if (o.numbered === false) wrap.classList.add('nonum');
    return wrap;
  };

  /* ---------------------------------------------------------------- drag to reorder (playlist, queue) */
  function attachDrag(row, o) {
    const grip = row.querySelector('.r-idx');
    row.draggable = !RW.isTouch;
    row.addEventListener('dragstart', e => { row.classList.add('dragging'); e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', String(o.listIndex)); });
    row.addEventListener('dragend', () => { row.classList.remove('dragging'); RW.$$('.drag-over').forEach(r => r.classList.remove('drag-over')); });
    row.addEventListener('dragover', e => { e.preventDefault(); row.classList.add('drag-over'); });
    row.addEventListener('dragleave', () => row.classList.remove('drag-over'));
    row.addEventListener('drop', e => { e.preventDefault(); row.classList.remove('drag-over'); const from = parseInt(e.dataTransfer.getData('text/plain'), 10); if (!isNaN(from) && o.onMove) o.onMove(from, o.listIndex); });
    void grip;
  }

  /* ---------------------------------------------------------------- "now playing" mark on every row */
  function markRow(row) {
    const s = RW.player.song(), on = !!s && row.dataset.id === s.id;
    row.classList.toggle('playing', on);
    const eq = row.querySelector('.eqbars'); if (eq) eq.classList.toggle('paused', !RW.player.playing);
    const pb = row.querySelector('.pb'); if (pb) RW.setIcon(pb, on && RW.player.playing ? 'pause' : 'play', 18);
  }
  const markAll = () => RW.$$('.row[data-id]').forEach(markRow);
  RW.on('player:track', markAll); RW.on('player:state', markAll);
  ui.markPlaying = markAll;
})();
