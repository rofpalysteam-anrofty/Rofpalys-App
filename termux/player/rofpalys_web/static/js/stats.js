/* Rofpalys Web - Statistics (listening time, library numbers, top songs and artists) and the "coming soon" page (Novel, Audiobooks, Premium)
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   RW.views.stats(el, args, ctx)   #/stats
   RW.views.soon(el, args, ctx)    #/soon/<novel|audiobooks|premium> */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui, P = RW.profile, lib = RW.lib, V = RW.views;
  const T = (k, v) => RW.t(k, v), TN = (k, n) => RW.tn(k, n);
  const UNKNOWN = '—';
  const SVGNS = 'http://www.w3.org/2000/svg';

  /** seconds -> "1 h 05 min" / "12 min" / "40 s" */
  const span = s => { s = Math.round(+s || 0); return s < 60 ? T('stats.sec', { n: s }) : RW.fmtLong(s); };

  /* ---------------------------------------------------------------- listening-time chart: one bar per day */
  function chart(days) {
    const W = 560, H = 150, pad = 22, bw = (W - pad * 2) / days.length, max = Math.max(60, ...days.map(d => d[1]));
    const svg = document.createElementNS(SVGNS, 'svg'); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.setAttribute('class', 'st-chart'); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', T('stats.chart'));
    days.forEach((d, i) => {
      const hh = Math.max(d[1] > 0 ? 3 : 1.5, (d[1] / max) * (H - 38)), x = pad + i * bw + bw * 0.16, w = bw * 0.68, y = H - 22 - hh;
      const r = document.createElementNS(SVGNS, 'rect'); r.setAttribute('x', x); r.setAttribute('y', y); r.setAttribute('width', w); r.setAttribute('height', hh); r.setAttribute('rx', Math.min(5, w / 2));
      r.setAttribute('class', 'st-bar' + (i === days.length - 1 ? ' today' : '') + (d[1] ? '' : ' zero'));
      const t = document.createElementNS(SVGNS, 'title'); t.textContent = d[0] + ' · ' + span(d[1]); r.appendChild(t); svg.appendChild(r);
      if (i % Math.ceil(days.length / 7) === 0 || i === days.length - 1) {
        const tx = document.createElementNS(SVGNS, 'text'); tx.setAttribute('x', x + w / 2); tx.setAttribute('y', H - 6); tx.setAttribute('text-anchor', 'middle'); tx.setAttribute('class', 'st-lab'); tx.textContent = String(d[2].getDate()); svg.appendChild(tx);
      }
    });
    return svg;
  }
  const big = (label, text, cls) => h('div', { class: 'st-big ' + (cls || '') }, h('span', { text: label }), h('b', { text }));
  const num = (label, n, icon) => h('div.st-num', h('span', { html: RW.icon(icon, 22) }), h('b', { text: String(n) }), h('em', { text: label }));

  V.stats = function (el, args, ctx) {
    ctx.title(T('drawer.stats'));
    const days = 14, page = h('div.v-stats');
    const draw = () => {
      RW.clear(page);
      const ls = P.listenStats(days), songs = lib.songs || [], artists = (lib.artists || []).filter(a => a.name !== UNKNOWN), albums = lib.albums || [];
      const plays = P.data.plays || {}, nPlays = Object.keys(plays).reduce((t, k) => t + (plays[k] || 0), 0);

      page.appendChild(h('div.v-head', h('div.v-head-t', h('h1.page-title', { text: T('drawer.stats') }), h('div.v-sub', { text: T('stats.sub') }))));
      /* listening time */
      page.appendChild(h('section.st-card.st-time',
        h('div.st-bigs', big(T('stats.today'), span(ls.today)), big(T('stats.week'), span(ls.week)), big(T('stats.total'), span(ls.total), 'acc')),
        h('div.st-cap', { text: T('stats.last_days', { n: days }) }), chart(ls.days),
        ls.total ? null : h('p.st-note', { text: T('stats.time_empty') })));
      /* the library */
      page.appendChild(h('section.st-card', h('h3.st-h', { text: T('stats.library') }),
        h('div.st-nums', num(T('stats.songs'), songs.length, 'note'), num(T('stats.artists'), artists.length, 'mic'), num(T('stats.albums'), albums.length, 'disc'), num(T('stats.length'), RW.fmtLong(lib.totalDur(songs)), 'clock'),
          num(T('stats.plays'), nPlays, 'play'), num(T('stats.liked'), (P.data.favorites || []).length, 'heart'), num(T('stats.playlists'), (P.data.playlists || []).length, 'playlist'))));
      /* top songs and artists */
      const top = P.top(5);
      const byArtist = new Map();
      Object.keys(plays).forEach(id => { const s = lib.song(id); if (!s) return; (s.artists || []).forEach(n => { if (n === UNKNOWN) return; const k = RW.norm(n); byArtist.set(k, (byArtist.get(k) || 0) + (plays[id] || 0)); }); });
      const topArtists = Array.from(byArtist).sort((a, b) => b[1] - a[1]).slice(0, 5).map(e => [lib.artistMap.get(e[0]), e[1]]).filter(e => e[0]);
      const col = (title, kids, empty) => h('section.st-card', h('h3.st-h', { text: title }), kids.length ? h('div.st-list', kids) : h('p.st-note', { text: empty }));
      const songRows = top.map((s, i) => h('button', { type: 'button', class: 'st-row', on: { click: () => RW.player.playList(top.map(x => x.id), i, { name: T('stats.top_songs'), href: '#/stats' }) } },
        h('i', { text: String(i + 1) }), ui.cover(s.id, { size: 96 }), h('div.st-rt', h('b', { text: s.title }), h('span', { text: (s.artists || []).join(', ') })), h('em', { text: TN('view.plays', plays[s.id] || 0) })));
      const artRows = topArtists.map((e, i) => h('button', { type: 'button', class: 'st-row', on: { click: () => RW.go(RW.artistHref(e[0].name)) } },
        h('i', { text: String(i + 1) }), ui.cover(e[0].cover, { size: 96, cls: 'circle' }), h('div.st-rt', h('b', { text: e[0].name })), h('em', { text: TN('view.plays', e[1]) })));
      page.appendChild(h('div.st-two', col(T('stats.top_songs'), songRows, T('stats.nothing')), col(T('stats.top_artists'), artRows, T('stats.nothing'))));
      page.appendChild(h('div.st-more', h('button', { type: 'button', class: 'btn pill', text: T('stats.more'), on: { click: () => RW.go('#/top') } })));
    };
    draw();
    el.appendChild(page);
    ctx.on('profile:change', k => { if (k === 'load') draw(); });
    const t = setInterval(() => { if (!ctx.destroyed && document.visibilityState === 'visible' && RW.player.playing) draw(); }, 30000);   // the numbers move while music plays
    ctx.cleanup(() => clearInterval(t));
  };

  /* ---------------------------------------------------------------- the part that is not built yet */
  const SOON = { novel: 1, audiobooks: 1, premium: 1 };
  V.soon = function (el, args, ctx) {
    const k = SOON[args[0]] ? args[0] : 'premium';
    ctx.title(T('soon.' + k));
    el.appendChild(h('div.v-soon', h('div.soon-logo', RW.logo(104, 'hero')), h('h1.page-title', { text: T('soon.' + k) }), h('p.soon-msg', { text: T('soon.msg') }),
      h('div.soon-actions', h('button', { type: 'button', class: 'btn pill', text: T('soon.back'), on: { click: () => RW.go('#/home') } }))));
  };
})();
