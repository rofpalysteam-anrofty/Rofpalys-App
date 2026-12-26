/* Rofpalys Web - Update (Settings > About): the newest features from the GitHub of the owner, without installing a new app and without signing out.
   The server does the work (server/rofpalys_web_update.py): it loads the new files, checks them and restarts itself; this page waits and reloads.
   Everybody can look; only an admin of the server (rofpalys server N account admin NAME) can press "Update now". Texts are always put in with textContent. */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h;
  const T = (k, v) => RW.t(k, v);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const ERRS = ['no_repo', 'network', 'not_found', 'bad_zip', 'bad_code', 'too_big', 'write', 'busy', 'owner_only'];
  const errText = c => ERRS.includes(c) ? T(c === 'owner_only' ? 'upd.owner_only' : 'upd.err_' + c) : T('upd.unknown');

  async function reloadNow() {
    try { const ks = await caches.keys(); await Promise.all(ks.map(k => caches.delete(k))); } catch (e) { /* no cache: fine */ }
    location.reload();
  }

  /** the row for Settings > About: row(title, text, control, cls) is the row builder of settings.js */
  RW.updateRow = function (row) {
    const text = h('p.upd-t'), note = h('p.upd-n'), btns = h('div.upd-b');
    const box = h('div.upd', text, note, btns);
    let st = null, busy = false;
    const say = (msg, bad) => { text.textContent = msg; text.classList.toggle('bad', !!bad); };
    const btn = (label, fn, primary) => h('button', { type: 'button', class: 'btn pill' + (primary ? ' primary' : ''), text: label, on: { click: fn } });

    function paint() {
      RW.clear(btns); note.textContent = '';
      if (!st) return;
      const stale = !!(st.current && RW.version && st.current !== RW.version);        // the server is newer than this page: a reload is enough
      if (st.error) say(errText(st.error), true);
      else if (st.state === 'new') say(T('upd.new', { latest: st.latest, v: st.current }));
      else if (st.state === 'same') say(T('upd.same', { v: st.current }));
      else say(T('upd.unknown'));
      if (st.state === 'new' && st.admin) btns.appendChild(btn(T('upd.now'), apply, true));
      if (st.state === 'new' && !st.admin) note.textContent = T('upd.owner_only');
      if (stale) { note.textContent = T('upd.stale'); btns.appendChild(btn(T('upd.reload'), reloadNow, true)); }
      if (st.app && st.app.need) {
        note.textContent = (note.textContent ? note.textContent + ' ' : '') + T('upd.app_new', { v: st.app.native });
        if (st.app.url) btns.appendChild(btn(T('upd.app_get'), () => window.open(st.app.url, '_blank', 'noopener')));
      }
      btns.appendChild(btn(T('upd.check'), () => load(true)));
    }

    async function load(force) {
      if (busy) return;
      say(T('upd.checking')); RW.clear(btns);
      try { st = await RW.api.get('/api/update/status' + (force ? '?force=1' : '')); } catch (e) { st = { error: 'network' }; }
      paint();
    }

    async function apply() {
      busy = true; RW.clear(btns); note.textContent = ''; say(T('upd.working'));
      try {
        const r = await RW.api.post('/api/update/apply', {});
        if (!r.ok) throw Object.assign(new Error('apply'), { data: r });
      } catch (e) { busy = false; st = Object.assign({}, st, { error: (e.data && e.data.error) || 'network' }); paint(); return; }
      let wentDown = false;
      const t0 = Date.now();
      while (Date.now() - t0 < 240000) {
        await sleep(1500);
        let s;
        try { s = await RW.api.get('/api/update/status'); } catch (e) { wentDown = true; say(T('upd.restarting')); continue; }
        if (wentDown || (s.current && st.current && s.current !== st.current)) { reloadNow(); return; }           // the server is back with the new files
        if (s.restarting) { say(T('upd.restarting')); continue; }
        if (s.working) { say(T('upd.working')); continue; }
        if (s.fail) { busy = false; st = Object.assign({}, s, { error: s.fail }); paint(); return; }
        if (!s.done) { busy = false; st = s; paint(); say(T('upd.nothing')); return; }
      }
      busy = false; st = Object.assign({}, st, { error: 'network' }); paint();
    }

    load(false);
    return row(T('upd.title'), T('upd.d'), box, 'col');
  };
})();
