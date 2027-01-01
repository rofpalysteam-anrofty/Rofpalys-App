/* Rofpalys Web - guard: a safety net that does not need the rest of the app (it is loaded first, and it is small on purpose)
   1. a script error or a failed promise is written down (the Android app keeps a notebook: Settings > "Problems"); a few harmless kinds are ignored
   2. many errors in a short time = the page is in a bad state: a small bar offers "Reload" (never a blank screen with no way out)
   3. a watchdog: if the page has not shown anything 15 seconds after it started (a script did not load, the server answered with an error page),
      a card with "Reload" / "Change server" / "Light mode" replaces the empty screen
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later */
(function () {
  'use strict';
  const de = document.documentElement;
  const TX = {
    en: { bar: 'Something is not working right.', reload: 'Reload', title: 'Rofpalys did not start', body: 'The page could not be shown. Reload it, or start in light mode.', light: 'Light mode', change: 'Change server' },
    id: { bar: 'Ada yang tidak berjalan dengan benar.', reload: 'Muat ulang', title: 'Rofpalys belum bisa dibuka', body: 'Halaman belum bisa tampil. Muat ulang, atau mulai dengan mode ringan.', light: 'Mode ringan', change: 'Ganti server' },
    zh: { bar: '出了点问题。', reload: '重新加载', title: 'Rofpalys 未能启动', body: '页面无法显示。请重新加载，或使用轻量模式启动。', light: '轻量模式', change: '更换服务器' },
    de: { bar: 'Etwas funktioniert nicht richtig.', reload: 'Neu laden', title: 'Rofpalys wurde nicht gestartet', body: 'Die Seite konnte nicht angezeigt werden. Neu laden oder im Leichtmodus starten.', light: 'Leichtmodus', change: 'Server wechseln' },
    ja: { bar: 'うまく動いていません。', reload: '再読み込み', title: 'Rofpalys を開始できませんでした', body: 'ページを表示できませんでした。再読み込みするか、軽量モードで開始してください。', light: '軽量モード', change: 'サーバーを変更' },
    ru: { bar: 'Что-то работает неправильно.', reload: 'Обновить', title: 'Rofpalys не запустился', body: 'Не удалось показать страницу. Обновите её или запустите в лёгком режиме.', light: 'Лёгкий режим', change: 'Сменить сервер' },
  };
  const lang = () => {
    let l = '';
    try { l = (localStorage.getItem('rfp_lang') || '').replace(/"/g, ''); } catch (e) { /* no storage */ }
    l = (l || navigator.language || 'en').slice(0, 2).toLowerCase();
    return TX[l] || TX.en;
  };
  const native = msg => { try { if (window.RofpalysApp && window.RofpalysApp.logProblem) window.RofpalysApp.logProblem(msg); } catch (e) { /* no bridge */ } };

  /* ---- 1. write it down; ignore what is harmless */
  const IGNORE = /ResizeObserver|AbortError|Script error\.?$|NetworkError|Failed to fetch|Load failed|operation was aborted|play\(\) request was interrupted|NotAllowedError|The user aborted|Non-Error promise rejection/i;
  const seen = Object.create(null); let recent = [], barAt = 0;
  function note(kind, ev) {
    const r = ev && ev.reason;
    const msg = String((ev && ev.message) || (r && r.message) || r || '').slice(0, 200);
    if (!msg || IGNORE.test(msg)) return;
    const where = ev && ev.filename ? ' @' + String(ev.filename).split('/').pop() + ':' + ev.lineno : '';
    const key = kind + msg + where; seen[key] = (seen[key] || 0) + 1;
    if (seen[key] === 1 || seen[key] === 10 || seen[key] === 100) native(kind + ': ' + msg + where + (seen[key] > 1 ? ' (x' + seen[key] + ')' : ''));
    try { console.error('[RW guard]', kind, msg + where); } catch (e) { /* no console */ }
    const now = Date.now(); recent = recent.filter(t => now - t < 20000); recent.push(now);
    if (recent.length >= 8 && now - barAt > 120000) { barAt = now; bar(); }                 // 8 errors in 20 s, at most one bar in 2 minutes
  }
  addEventListener('error', ev => note('error', ev));
  addEventListener('unhandledrejection', ev => note('promise', ev));

  /* ---- 2. the small bar */
  function bar() {
    if (!document.body || document.getElementById('rw-guard-bar')) return;
    const t = lang(), d = document.createElement('div'); d.id = 'rw-guard-bar'; d.setAttribute('role', 'alert');
    d.style.cssText = 'position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:99999;display:flex;align-items:center;gap:12px;justify-content:space-between;padding:10px 12px 10px 16px;border-radius:14px;background:#143f47;color:#eef3ec;font:600 14px system-ui,sans-serif;box-shadow:0 8px 30px rgba(0,0,0,.5)';
    const s = document.createElement('span'); s.textContent = t.bar;
    const b = document.createElement('button'); b.type = 'button'; b.textContent = t.reload; b.style.cssText = 'border:0;border-radius:999px;padding:9px 16px;background:#ffb32a;color:#1c1200;font:700 14px system-ui,sans-serif';
    b.onclick = () => location.reload();
    const x = document.createElement('button'); x.type = 'button'; x.textContent = '×'; x.setAttribute('aria-label', 'Close'); x.style.cssText = 'border:0;background:none;color:inherit;font:400 22px/1 system-ui,sans-serif;padding:4px 8px';
    x.onclick = () => d.remove();
    d.append(s, b, x); document.body.appendChild(d);
    setTimeout(() => d.remove(), 20000);
  }

  /* ---- 3. the watchdog: nothing on the screen after 15 s */
  function started() { const a = document.getElementById('app'); return !!(window.RW && a && a.childElementCount > 0); }
  function rescue() {
    if (started() || document.getElementById('rw-guard-card')) return;
    const t = lang(), a = document.getElementById('app') || document.body, c = document.createElement('div'); c.id = 'rw-guard-card';
    c.style.cssText = 'position:fixed;inset:0;z-index:99998;display:grid;place-content:center;gap:14px;padding:28px;text-align:center;background:#0b2a30;color:#eef3ec;font:500 15px/1.5 system-ui,sans-serif';
    const btn = (txt, primary, fn) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = txt; b.onclick = fn; b.style.cssText = 'border:0;border-radius:999px;padding:12px 22px;font:700 15px system-ui,sans-serif;' + (primary ? 'background:#ffb32a;color:#1c1200' : 'background:#194853;color:#eef3ec'); return b; };
    const h = document.createElement('div'); h.textContent = t.title; h.style.cssText = 'font:800 22px system-ui,sans-serif';
    const p = document.createElement('div'); p.textContent = t.body; p.style.cssText = 'max-width:30em;opacity:.8';
    const row = document.createElement('div'); row.style.cssText = 'display:flex;gap:10px;flex-wrap:wrap;justify-content:center';
    row.appendChild(btn(t.reload, true, () => location.reload()));
    row.appendChild(btn(t.light, false, () => { try { localStorage.setItem('rfp_lite', 'true'); } catch (e) { /* no storage */ } location.reload(); }));
    if (window.RofpalysApp && window.RofpalysApp.changeServer) row.appendChild(btn(t.change, false, () => { try { window.RofpalysApp.changeServer(); } catch (e) { /* no bridge */ } }));
    c.append(h, p, row); a.appendChild(c);
    native('the page showed nothing 15 s after it started');
  }
  setTimeout(rescue, 15000);
  window.RWGuard = { note: (kind, msg) => note(kind, { message: String(msg) }), started };
})();
