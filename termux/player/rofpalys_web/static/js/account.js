/* Rofpalys Web - accounts (Gmail / phone number + password), the "App Rofpalys" download page, the "server is not connected" screen and the bridge to the Android / Windows app
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Accounts are always on (the server tells it in /api/session: accounts, apk, apps).
   The "server is not connected" screen works always: it asks /app/ping, which is open and has no secrets. */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui;
  const T = (k, v) => RW.t(k, v);

  /* ================================================================ where does this page run?  (browser / Android app / Windows app) */
  const env = RW.appenv = { inApp: false, kind: '', shell: '', canChange: false };
  (function detect() {
    let kind = '', shell = '';
    try {
      const m = /RofpalysApp\/[\d.]+ \((android|windows)\)/.exec(navigator.userAgent);
      if (m) kind = m[1];
      const q = new URLSearchParams(location.search), a = q.get('app');
      if (a === 'windows' || a === 'android') {
        kind = a;
        const s = q.get('shell') || '';
        if (/^http:\/\/127\.0\.0\.1:\d{2,5}\/[\w\-./]*$/.test(s)) shell = s;
        try { sessionStorage.setItem('rfp_app', JSON.stringify({ kind, shell })); } catch (e) { /* private window */ }
      } else if (!kind) {                                                    // a reload inside the app window: the address bar has no ?app= any more
        try { const st = JSON.parse(sessionStorage.getItem('rfp_app') || 'null'); if (st && (st.kind === 'windows' || st.kind === 'android')) { kind = st.kind; shell = st.shell || ''; } } catch (e) { /* none */ }
      }
      if (q.has('app') || q.has('shell')) { q.delete('app'); q.delete('shell'); history.replaceState(null, '', location.pathname + (q.toString() ? '?' + q : '') + location.hash); }
    } catch (e) { /* old browser: stays a browser */ }
    env.kind = kind; env.shell = shell; env.inApp = !!kind;
    env.canChange = !!(shell || (window.RofpalysApp && window.RofpalysApp.changeServer));
  })();
  /** back to the connect screen of the app (to type another server address) */
  RW.appChangeServer = function () {
    try {
      if (window.RofpalysApp && window.RofpalysApp.changeServer) { window.RofpalysApp.changeServer(); return true; }
      if (env.shell) { location.href = env.shell + '#change'; return true; }
    } catch (e) { /* nothing to do */ }
    return false;
  };
  /** the server does not answer: let the app ask again - the shell tries every address it knows (phone A, phone B) and opens the one that answers */
  RW.appReconnect = function () {
    try {
      if (window.RofpalysApp && window.RofpalysApp.reconnect) { window.RofpalysApp.reconnect(); return true; }
      if (env.shell) { location.href = env.shell + '#retry'; return true; }
    } catch (e) { /* nothing to do */ }
    return false;
  };
  const sInfo = () => RW.state.session || {};
  RW.refreshSession = async function () { try { RW.state.session = await RW.api.get('/api/session'); } catch (e) { /* the old value stays */ } return RW.state.session; };

  /* ================================================================ the server is not connected */
  const srv = RW.srv = { down: false };
  let overlay = null, retryTimer = null, probing = false, reloadWhenBack = false;
  async function ping(ms) {
    const ac = 'AbortController' in window ? new AbortController() : null;
    const to = setTimeout(() => { if (ac) ac.abort(); }, ms || 6000);
    try {
      const r = await fetch('/app/ping', { cache: 'no-store', credentials: 'omit', signal: ac ? ac.signal : undefined });
      const j = await r.json();
      return !!(r.ok && j && j.app === 'rofpalys');                          // a tunnel without a server behind it answers 5xx / html: that is "down" too
    } catch (e) { return false; } finally { clearTimeout(to); }
  }
  srv.ping = ping;
  function hide(announce) {
    srv.down = false; clearTimeout(retryTimer); retryTimer = null;
    if (overlay) { const o = overlay; overlay = null; o.classList.remove('in'); setTimeout(() => o.remove(), 240); }
    if (announce) { ui.toast(T('srv.back'), 'wifi'); RW.emit('srv:back'); }
  }
  function schedule() {
    clearTimeout(retryTimer);
    retryTimer = setTimeout(async () => {
      if (!overlay) return;
      setState(true);
      if (await ping(5000)) { if (reloadWhenBack) { location.reload(); return; } hide(true); return; }
      setState(false); schedule();
    }, 4000);
  }
  let stateEl = null;
  function setState(busy) { if (stateEl) { stateEl.classList.toggle('busy', !!busy); stateEl.lastChild.textContent = T('srv.retrying'); } }
  /** show the screen. opts.reload: reload the page when the server is back (used when the page itself could not start) */
  srv.show = function (opts) {
    if (opts && opts.reload) reloadWhenBack = true;
    srv.down = true;
    if (overlay) return;
    stateEl = h('div.srv-state', h('i.srv-dot'), h('span', { text: T('srv.retrying') }));
    const retry = h('button', { type: 'button', class: 'btn pill primary', text: T('srv.retry'), on: { click: async () => {
      setState(true); retry.disabled = true;
      const ok = await ping(5000); retry.disabled = false;
      if (ok) { if (reloadWhenBack) location.reload(); else hide(true); } else { setState(false); schedule(); }
    } } });
    const acts = h('div.srv-actions', retry);
    if (env.canChange) acts.appendChild(h('button', { type: 'button', class: 'btn pill', text: T('srv.change'), on: { click: () => RW.appChangeServer() } }));
    const card = h('div.srv-card', RW.logo(84, 'hero'), h('div.srv-ic', { html: RW.icon('plug', 30) }),
      h('h2', { text: T('srv.title') }), h('p', { text: T('srv.body') }), stateEl, acts);
    overlay = h('div.srv-lost.login', { role: 'alertdialog', 'aria-modal': 'true', 'aria-label': T('srv.title') }, h('i.blob.b1'), h('i.blob.b2'), h('i.blob.b3'), card);
    document.body.appendChild(overlay);
    requestAnimationFrame(() => overlay && overlay.classList.add('in'));
    try { RW.player && RW.player.pause && RW.player.pause(); } catch (e) { /* nothing plays */ }
    setState(false); schedule();
    RW.applyLook && RW.applyLook();
    if (env.inApp) setTimeout(() => { if (overlay && srv.down) RW.appReconnect(); }, 9000);          // the app: try the other server too (two phones)
  };
  /** two failed pings in a row (1.5 s apart) = down. A single dropped request does not show the screen. */
  srv.check = async function () {
    if (probing || overlay) return;
    probing = true;
    try {
      if (await ping(5000)) { return; }
      await RW.sleep(1500);
      if (!(await ping(5000))) srv.show();
    } finally { probing = false; }
  };
  RW.on('net:error', () => srv.check());
  setInterval(() => { if (!document.hidden) srv.check(); }, 12000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) srv.check(); });
  addEventListener('offline', () => srv.check());

  /* ================================================================ native bridge (Android app / Windows app) */
  const nat = RW.native = {
    /** the Android app shows a media notification: it needs the title / artist / state */
    send(o) { try { if (window.RofpalysApp && window.RofpalysApp.nowPlaying) window.RofpalysApp.nowPlaying(JSON.stringify(o)); } catch (e) { /* no bridge */ } },
  };
  /** the notification buttons of the Android app call this */
  window.RofpalysNative = { cmd(c) { const P = RW.player; if (!P) return; if (c === 'toggle') P.toggle(); else if (c === 'play') { if (!P.playing) P.toggle(); } else if (c === 'pause') { if (P.playing) P.toggle(); } else if (c === 'next') P.next(); else if (c === 'prev') P.prev(); else if (/^seek:\d{1,6}(\.\d)?$/.test(c)) P.seek(parseFloat(c.slice(5))); } };
  (function wireNative() {
    if (!(window.RofpalysApp && window.RofpalysApp.nowPlaying)) return;
    let last = '', artFor = '', lastPos = 0, lastAt = 0;
    /** the cover of the song as a small jpeg (base64) for the notification; '' when the song has none */
    const cover = id => new Promise(res => {
      const img = new Image();
      img.onload = () => { try { const c = document.createElement('canvas'); c.width = c.height = 256; c.getContext('2d').drawImage(img, 0, 0, 256, 256); res(c.toDataURL('image/jpeg', 0.82).split(',')[1] || ''); } catch (e) { res(''); } };
      img.onerror = () => res('');
      img.src = RW.coverUrl(id, 256);
    });
    const info = () => {
      const P = RW.player; if (!P) return null; const s = P.song && P.song();
      return { id: s ? s.id : '', title: s ? s.title : '', artist: s ? (s.artist || '') : '', playing: !!P.playing, dur: s && s.dur ? s.dur : 0, pos: Math.round(P.now() * 10) / 10 };
    };
    const push = force => {
      const o = info(); if (!o) return;
      const k = JSON.stringify([o.id, o.title, o.artist, o.playing, o.dur]);
      if (k === last && force !== true) return;
      last = k; lastPos = o.pos; lastAt = Date.now(); nat.send(o);
      if (o.id && o.id !== artFor) { artFor = o.id; cover(o.id).then(b => { const n = info(); if (b && n && n.id === o.id) nat.send(Object.assign(n, { art: b })); }); }
    };
    RW.on('player:track', () => push()); RW.on('player:state', () => push(true)); RW.on('player:queue', () => push());
    /** a jump of the playing place (the bar was dragged, or the notification bar): tell the app, which moves its own bar by itself the rest of the time */
    RW.on('player:time', () => {
      const P = RW.player; if (!P || !P.playing && !lastAt) return;
      const want = lastPos + (P.playing ? (Date.now() - lastAt) / 1000 : 0);
      if (Math.abs(P.now() - want) > 2) push(true);
    });
  })();

  /* ================================================================ sign in / create account */
  const ERR = { bad: 'login.err_bad', exists: 'login.err_exists', ident: 'login.err_ident', email: 'login.err_ident', phone: 'login.err_ident', pw_short: 'login.err_pw_short', pw_weak: 'login.err_pw_weak', pw_long: 'login.err_pw_long', closed: 'login.err_closed', full: 'login.err_full', too_many: 'login.err_many' };
  RW.acct = {};
  RW.acct.errText = (ex, fallback) => {
    if (ex && ex.status === 0) return T('login.offline');
    const code = ex && ex.data && ex.data.error;
    return ERR[code] ? T(ERR[code]) : (fallback || T('login.offline'));
  };
  /** a password field with a show / hide eye */
  RW.acct.pwField = (o) => {
    const inp = h('input', { class: 'input', type: 'password', autocomplete: o.auto || 'current-password', maxlength: 128, placeholder: o.placeholder || '', 'aria-label': o.label || T('login.password'), spellcheck: 'false', autocapitalize: 'none' });
    const eye = h('button', { type: 'button', class: 'pw-eye', title: T('login.show'), 'aria-label': T('login.show'), html: RW.icon('eye', 18) });
    eye.addEventListener('click', () => {
      const show = inp.type === 'password'; inp.type = show ? 'text' : 'password';
      eye.innerHTML = RW.icon(show ? 'eyeoff' : 'eye', 18); eye.title = eye.ariaLabel = T(show ? 'login.hide' : 'login.show'); inp.focus();
    });
    return { el: h('div.pw', inp, eye), input: inp };
  };

  /** the swirl, coloured by the theme (white / dark -> Rofpalys green); a mask of logo-mark.svg */
  RW.logo = (size, cls) => h('span', { class: 'logo-wrap ' + (cls || ''), 'aria-hidden': 'true', style: size ? 'width:' + size + 'px;height:' + size + 'px' : '' }, h('i.logo-mark'));

  /** One form: mode 'in' (sign in) or 'up' (free registration). ctx = { session, done(name), shake(), forgot(ident) } -> { el, focus() } */
  function authForm(mode, ctx) {
    const up = mode === 'up', S = ctx.session || {};
    let kind = RW.lsGet('auth_kind', 'email') === 'phone' ? 'phone' : 'email';
    const name = up ? h('input', { class: 'input', type: 'text', maxlength: 24, autocomplete: 'nickname', value: RW.lsGet('name', ''), placeholder: T('login.name_ph'), 'aria-label': T('login.name_acc') }) : null;
    const ident = h('input', { class: 'input', type: 'text', autocomplete: 'username', autocapitalize: 'none', spellcheck: 'false', maxlength: 120 });
    const idLabel = h('label', { text: '' });
    const pw = RW.acct.pwField({ auto: up ? 'new-password' : 'current-password', placeholder: up ? T('login.password_ph') : '' });
    const remember = up ? null : h('input', { type: 'checkbox', id: 'auth-rem', checked: true });
    const err = h('div.err', { role: 'alert' });
    const go = h('button', { type: 'submit', class: 'btn primary pill', text: T(up ? 'auth.continue' : 'auth.signin_btn') });
    const chip = k => h('button', { type: 'button', class: 'chip-k', data: { k }, 'aria-pressed': 'false', on: { click: () => setKind(k, true) } }, h('span', { html: RW.icon(k === 'phone' ? 'phone' : 'mail', 16) }), h('span', { text: T(k === 'phone' ? 'auth.phone' : 'auth.email') }));
    const chips = h('div.chip-row', chip('email'), chip('phone'));
    function setKind(k, focus) {
      kind = k; RW.lsSet('auth_kind', k); err.textContent = '';
      ident.type = k === 'phone' ? 'tel' : 'email'; ident.inputMode = k === 'phone' ? 'tel' : 'email';
      ident.placeholder = T(k === 'phone' ? 'auth.phone_ph' : 'auth.email_ph'); ident.setAttribute('aria-label', T(k === 'phone' ? 'auth.phone' : 'auth.email'));
      idLabel.textContent = T(k === 'phone' ? 'auth.phone' : 'auth.email');
      Array.from(chips.children).forEach(b => { const on = b.dataset.k === k; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      if (focus) ident.focus();
    }
    const forgot = up ? null : h('button', { type: 'button', class: 'link auth-forgot', text: T('auth.forgot'), on: { click: () => ctx.forgot && ctx.forgot(ident.value.trim()) } });
    const form = h('form.pane', { autocomplete: 'on', novalidate: true, data: { pane: mode } },
      h('div.chip-lead', { text: T(up ? 'auth.or_up' : 'auth.or_in') }), chips,
      idLabel, ident,
      h('label', { text: T('login.password') }), pw.el,
      up ? [h('label', { text: T('auth.name_opt') }), name] : null,
      up ? h('p.auth-keep', { text: T('auth.keep') }) : null,
      up ? null : h('div.auth-row', h('label.check', { for: 'auth-rem' }, remember, h('span', { text: T('auth.remember') })), forgot),
      go, err);
    setKind(kind, false);
    let wait = 0, timer = null, busy = false;
    const bad = key => { err.textContent = key.startsWith('login.') || key.startsWith('auth.') ? T(key) : key; ctx.shake && ctx.shake(); };
    const tick = () => { clearTimeout(timer); if (wait > 0) { err.textContent = T('login.wait', { n: wait }); go.disabled = true; wait--; timer = setTimeout(tick, 1000); } else { go.disabled = false; err.textContent = ''; } };
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (busy || go.disabled) return;
      const id = ident.value.trim(), p = pw.input.value;
      if (!id || (kind === 'email') !== id.includes('@')) { bad(kind === 'email' ? 'auth.err_email' : 'auth.err_phone'); ident.focus(); return; }
      if (!p) { bad(up ? 'login.err_pw_short' : 'login.err_bad'); pw.input.focus(); return; }
      if (up && p.length < 8) { bad('login.err_pw_short'); pw.input.focus(); return; }
      busy = true; go.disabled = true; err.textContent = '';
      try {
        const body = up ? { name: name.value, ident: id, password: p, lang: RW.i18n.lang } : { ident: id, password: p, remember: !!remember.checked };
        const r = await RW.api.post(up ? '/api/account/register' : '/api/account/login', body);
        pw.input.value = ''; clearTimeout(timer);
        /* the server sent (or queued) the message "your account is now connected to this Gmail / phone number": say so only when it really did */
        if (up && (r.notice === 'email' || r.notice === 'sms') && r.account) setTimeout(() => ui.toast(T(r.notice === 'sms' ? 'auth.notice_sms' : 'auth.notice_email', { to: r.account.shown }), 'check', 9000), 600);
        ctx.done(r.name);
      } catch (ex) {
        busy = false; go.disabled = false;
        if (ex.status === 429 && ex.data && ex.data.error === 'wait') { wait = ex.data.wait || 30; tick(); }
        else { bad(RW.acct.errText(ex)); if (ex.status === 401) pw.input.select(); }
      }
      busy = false;
    });
    return { el: form, focus: () => setTimeout(() => (ident.value ? (up && name && !name.value ? name : pw.input) : ident).focus(), 60) };
  }

  /** "Forgot password?" = the backup: a 6-digit code goes to the Gmail (or the phone number) of the account, and with that code the person chooses a new password.
      Steps in one dialog: ask (address) -> code (code + new password). When the server cannot send mail yet, the old way is shown: the owner resets it with one command. */
  function forgotDialog(ident, ctx) {
    const body = h('div.set-dlg.rec');
    const m = ui.modal({ title: T('auth.forgot_t'), cls: 'small', body, sticky: true });
    let target = '', tmr = null, again = 0;
    const msg = h('div.err', { role: 'alert' });
    const fail = (ex, fallback) => {
      if (ex && ex.status === 429 && ex.data && ex.data.error === 'wait') msg.textContent = T('login.wait', { n: ex.data.wait || 30 });
      else if (ex && ex.data && ex.data.error === 'bad_code') msg.textContent = T('auth.rec_bad');
      else if (ex && ex.data && ex.data.error === 'limit') msg.textContent = T('login.wait', { n: 60 });
      else if (ex && ex.data && (ex.data.error === 'email' || ex.data.error === 'ident')) msg.textContent = T('auth.err_email');
      else if (ex && ex.data && ex.data.error === 'phone') msg.textContent = T('auth.err_phone');
      else msg.textContent = RW.acct.errText(ex, fallback);
      ctx.shake && ctx.shake();
    };
    const close = h('button', { type: 'button', class: 'btn txt', text: T('common.close'), on: { click: () => { clearInterval(tmr); m.close(); } } });
    const owner = () => {                                         // the server cannot send codes: the owner resets it on the phone
      clearInterval(tmr);
      const cmd = (sInfo().cmd || 'rofpalys server 1') + ' account reset ' + (target || 'name@gmail.com');
      body.replaceChildren(h('p', { text: T('auth.rec_nochannel') }), h('pre.auth-cmd', { text: cmd }), h('p.set-hint', { text: T('auth.forgot_n') }),
        h('div.modal-actions', h('button', { type: 'button', class: 'btn txt', text: T('app.copy'), on: { click: () => copyTextQuiet(cmd) } }), h('button', { type: 'button', class: 'btn txt primary', text: T('common.close'), on: { click: () => m.close() } })));
    };
    function stepAsk() {
      clearInterval(tmr); msg.textContent = '';
      const id = h('input', { class: 'input', type: 'text', autocomplete: 'username', autocapitalize: 'none', spellcheck: 'false', maxlength: 120, value: ident || '', placeholder: T('auth.email_ph'), 'aria-label': T('auth.email') });
      const send = h('button', { type: 'submit', class: 'btn txt primary', text: T('auth.rec_send') });
      const form = h('form', { novalidate: true, on: { submit: async e => {
        e.preventDefault(); if (send.disabled) return;
        target = id.value.trim(); msg.textContent = '';
        if (!target) { id.focus(); return; }
        send.disabled = true;
        try { const r = await RW.api.post('/api/account/forgot', { ident: target }); stepCode(r); }
        catch (ex) { send.disabled = false; if (ex.status === 503 && ex.data && ex.data.error === 'no_channel') owner(); else fail(ex); }
      } } }, h('p', { text: T('auth.rec_ask') }), id, msg, h('div.modal-actions', close, send));
      body.replaceChildren(form);
      setTimeout(() => id.focus(), 60);
    }
    function stepCode(r) {
      msg.textContent = '';
      const code = h('input', { class: 'input rec-code', type: 'text', inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: 6, placeholder: '••••••', 'aria-label': T('auth.rec_code'), spellcheck: 'false' });
      code.addEventListener('input', () => { code.value = code.value.replace(/\D/g, '').slice(0, 6); });
      const pw = RW.acct.pwField({ auto: 'new-password', placeholder: T('login.password_ph'), label: T('auth.rec_newpw') });
      const set = h('button', { type: 'submit', class: 'btn txt primary', text: T('auth.rec_set') });
      const resend = h('button', { type: 'button', class: 'link rec-again', text: T('auth.rec_again') });
      const left = () => { if (again > 0) { resend.disabled = true; resend.textContent = T('auth.rec_again_in', { n: again }); } else { resend.disabled = false; resend.textContent = T('auth.rec_again'); clearInterval(tmr); } };
      again = 45; left(); clearInterval(tmr); tmr = setInterval(() => { again--; left(); }, 1000);
      resend.addEventListener('click', async () => {
        if (again > 0) return;
        try { const n = await RW.api.post('/api/account/forgot', { ident: target }); msg.textContent = ''; ui.toast(T('auth.rec_sent', { to: n.to, min: n.minutes }), 'check', 6000); again = 45; left(); clearInterval(tmr); tmr = setInterval(() => { again--; left(); }, 1000); }
        catch (ex) { fail(ex); }
      });
      const form = h('form', { novalidate: true, on: { submit: async e => {
        e.preventDefault(); if (set.disabled) return;
        if (code.value.length !== 6) { msg.textContent = T('auth.rec_bad'); code.focus(); return; }
        if (!pw.input.value) { pw.input.focus(); return; }
        set.disabled = true; msg.textContent = '';
        try {
          const ok = await RW.api.post('/api/account/reset', { ident: target, code: code.value, password: pw.input.value });
          clearInterval(tmr); pw.input.value = ''; m.close(); ui.toast(T('auth.rec_done'), 'check', 6000); ctx.done(ok.name);
        } catch (ex) { set.disabled = false; fail(ex); if (ex.data && ex.data.error === 'bad_code') code.select(); }
      } } },
        h('p', { text: T('auth.rec_sent', { to: r.to, min: r.minutes || 10 }) }), h('p.set-hint', { text: T('auth.rec_spam') }),
        h('label', { text: T('auth.rec_code') }), code, h('label', { text: T('auth.rec_newpw') }), pw.el, msg, h('div.rec-more', resend),
        h('div.modal-actions', close, set));
      body.replaceChildren(form);
      setTimeout(() => code.focus(), 60);
    }
    stepAsk();
  }
  async function copyTextQuiet(txt) { try { await navigator.clipboard.writeText(txt); ui.toast(T('app.copied'), 'check'); } catch (e) { /* no clipboard */ } }

  /** The sign-in screens: welcome -> Free Registration | Sign in with Account (an e-mail address or a phone number + password; there is no access code).
      ctx = { session, reason, done(name), shake() } -> element */
  RW.acct.flow = function (ctx) {
    const S = ctx.session || {}, box = h('div.auth');
    const canUp = S.signup !== 'closed';
    const cur = { name: '' }, forms = {};
    const fctx = { session: S, done: ctx.done, shake: ctx.shake, forgot: id => forgotDialog(id, fctx) };
    const back = to => h('button', { type: 'button', class: 'auth-back', 'aria-label': T('common.back'), html: RW.icon('chev-left', 22), on: { click: () => show(to) } });
    const link = (q, label, to) => h('p.auth-switch', h('span', { text: q + ' ' }), h('button', { type: 'button', class: 'link', text: label, on: { click: () => show(to) } }));
    const screens = {
      welcome: () => {
        const el = h('div.auth-screen.welcome', RW.logo(112, 'hero'), h('h1', { text: 'Rofpalys' }), h('p.tag', { text: 'Music · Connect · Enjoy' }));
        const acts = h('div.auth-acts');
        if (canUp) acts.appendChild(h('button', { type: 'button', class: 'btn primary pill', text: T('auth.register'), on: { click: () => show('up') } }));
        acts.appendChild(h('button', { type: 'button', class: 'btn pill' + (canUp ? '' : ' primary'), text: T('auth.signin_acc'), on: { click: () => show('in') } }));
        el.appendChild(acts);
        if (!canUp) el.appendChild(h('p.hint', { text: T('login.err_closed') }));
        return el;
      },
      up: () => { forms.up = forms.up || authForm('up', fctx); return h('div.auth-screen', back('welcome'), h('h2', { text: T('auth.create_title') }), h('p.sub', { text: T('auth.create_sub') }), forms.up.el, link(T('auth.have'), T('auth.signin_link'), 'in')); },
      in: () => { forms.in = forms.in || authForm('in', fctx); return h('div.auth-screen', back('welcome'), h('h2', { text: T('auth.signin_title') }), h('p.sub', { text: T('login.acc_hint') }), forms.in.el, canUp ? link(T('auth.no_acc'), T('auth.create_link'), 'up') : null); },
    };
    function show(name) {
      cur.name = name; RW.clear(box);
      box.appendChild(screens[name]());
      box.dataset.screen = name;
      if (name !== 'welcome') { const f = forms[name] && forms[name].focus; if (f) f(); }
      const sc = box.closest('.login'); if (sc) sc.scrollTop = 0;
    }
    show(ctx.reason === 'expired' ? 'in' : 'welcome');
    box.show = show;
    return box;
  }
  RW.acct.pane = null;

  /* ================================================================ App Rofpalys: download panel (modal on the login screen, page #/app when signed in) */
  let installEvent = null;
  addEventListener('beforeinstallprompt', e => { e.preventDefault(); installEvent = e; RW.emit('pwa:ready'); });
  addEventListener('appinstalled', () => { installEvent = null; });
  const mb = n => n < 1048576 ? Math.max(1, Math.round(n / 1024)) + ' KB' : T('app.size', { n: (n / 1048576).toFixed(n >= 10485760 ? 0 : 1) });
  const copyText = async (txt, btn) => {
    let ok = false;
    try { await navigator.clipboard.writeText(txt); ok = true; } catch (e) {
      try { const t = h('textarea', { style: 'position:fixed;opacity:0', value: txt }); document.body.appendChild(t); t.select(); ok = document.execCommand('copy'); t.remove(); } catch (e2) { /* no clipboard */ }
    }
    if (ok) ui.toast(T('app.copied'), 'check');
    return ok;
  };
  /* The download place lives ONLY here, on the web page. The apps (APK / Windows) never show it. The files are not on the phone: a button goes straight to the GitHub release of the owner
     (https://github.com/USER/REPO/releases/latest/download/...), so nobody has to open GitHub: the browser starts the download, Android offers to install the file when it is done. */
  RW.acct.appPanel = function () {
    const S = sInfo(), apps = S.apps || {}, dl = S.downloads || {}, url = S.server_url || location.origin;
    const isAndroid = /Android/i.test(navigator.userAgent);
    const wrap = h('div.app-panel');
    const kindCard = (kind, icon, tk, dk, getKey, extra) => {
      const gh = dl.repo && dl[kind] ? dl[kind] : null, local = apps[kind];            // GitHub first; a file the owner put on this phone by hand is the fallback
      const href = gh ? gh.url : (local ? '/app/get/' + kind : '');
      const c = h('div.app-card' + (href ? '' : '.na'), h('div.app-ic', { html: RW.icon(icon, 26) }), h('div.app-tx', h('b', { text: T(tk) }), h('span', { text: T(dk) })));
      const acts = h('div.app-act');
      if (href) {
        acts.appendChild(h('a', { class: 'btn pill primary', href, rel: 'noopener', 'data-kind': kind, ...(gh ? {} : { download: local.name }) }, h('span', { html: RW.icon('download', 18) }), h('span', { text: T(getKey) })));
        if (extra) acts.appendChild(extra);
        c.querySelector('.app-tx').appendChild(h('small', { class: 'app-meta', text: gh ? gh.name + ' · ' + T('app.from_github') : local.name + ' · ' + mb(local.size) + ' · SHA-256 ' + local.sha256.slice(0, 12) + '…' }));
      } else acts.appendChild(h('span', { class: 'set-tag warn', text: T('app.not_yet') }));
      c.appendChild(acts);
      if (!href) c.querySelector('.app-tx').appendChild(h('small', { class: 'app-meta', text: T('app.not_yet_d') }));
      return c;
    };
    const open = isAndroid ? h('a', { class: 'btn pill', href: 'rofpalys://connect?u=' + encodeURIComponent(url) }, h('span', { html: RW.icon('link', 18) }), h('span', { text: T('app.open_in_app') })) : null;
    wrap.appendChild(kindCard('android', 'android', 'app.android', 'app.android_d', 'app.get_apk', open));
    wrap.appendChild(kindCard('windows', 'monitor', 'app.windows', 'app.windows_d', 'app.get_win'));

    /* Termux with a desktop: installed with git from the same GitHub */
    const tm = dl.termux;
    const cmd = (label, text) => h('div.app-cmd', h('label', { text: label }), h('div.app-srv-row', h('div.app-addr', { tabindex: 0, text }),
      h('button', { type: 'button', class: 'btn pill', on: { click: () => copyText(text) } }, h('span', { html: RW.icon('copy', 18) }), h('span', { text: T('app.copy') }))));
    const tc = h('div.app-card.app-termux' + (tm ? '' : '.na'), h('div.app-ic', { html: RW.icon('monitor', 26) }),
      h('div.app-tx', h('b', { text: T('app.termux') }), h('span', { text: T('app.termux_d') }), tm ? '' : h('small', { class: 'app-meta', text: T('app.not_yet_d') })));
    if (!tm) tc.appendChild(h('div.app-act', h('span', { class: 'set-tag warn', text: T('app.not_yet') })));
    else tc.appendChild(h('div.app-cmds', cmd(T('app.termux_install'), tm.all), cmd(T('app.termux_update'), tm.update)));
    wrap.appendChild(tc);

    /* install from the browser (a PWA): needs https (the tunnel) */
    const pwa = h('div.app-card', h('div.app-ic', { html: RW.icon('phone', 26) }), h('div.app-tx', h('b', { text: T('app.install_pwa') }), h('span', { text: T('app.install_pwa_d') })));
    const pwaAct = h('div.app-act'), pwaHelp = h('small', { class: 'app-meta', text: T('app.pwa_help') });
    pwa.querySelector('.app-tx').appendChild(pwaHelp);
    const paint = () => {
      RW.clear(pwaAct); pwaHelp.hidden = !!installEvent;
      if (installEvent) pwaAct.appendChild(h('button', { type: 'button', class: 'btn pill', on: { click: async () => { try { installEvent.prompt(); await installEvent.userChoice; } catch (e) { /* closed */ } installEvent = null; paint(); } } }, h('span', { html: RW.icon('plus', 18) }), h('span', { text: T('app.install_pwa') })));
    };
    pwa.appendChild(pwaAct); paint();
    if (location.protocol === 'https:' || location.hostname === 'localhost') wrap.appendChild(pwa);

    /* server address(es) + steps: with two phones both addresses are shown (the app keeps both and uses the other when one does not answer) */
    const list = [{ role: 0, url }].concat((S.servers || []).filter(x => !x.self && x.url).map(x => ({ role: x.role, url: x.url })));
    const mine = (S.servers || []).find(x => x.self);
    if (mine && mine.role) list[0].role = mine.role;
    const srvBox = h('div.app-srv');
    list.forEach(x => {
      srvBox.appendChild(h('label', { text: list.length > 1 && x.role ? T('app.server_n', { n: x.role }) : T('app.server') }));
      srvBox.appendChild(h('div.app-srv-row', h('div.app-addr', { tabindex: 0, 'aria-label': T('app.server'), text: x.url }), h('button', { type: 'button', class: 'btn pill', on: { click: () => copyText(x.url) } }, h('span', { html: RW.icon('copy', 18) }), h('span', { text: T('app.copy') }))));
    });
    wrap.appendChild(srvBox);
    wrap.appendChild(h('div.app-steps', h('h4', { text: T('app.steps') }), h('ol', h('li', { text: T('app.step1') }), h('li', { text: T('app.step2') }), h('li', { text: T('app.step3') }))));
    return wrap;
  };
  /** the modal used on the login screen */
  RW.acct.appModal = () => RW.appenv.inApp ? null : ui.modal({ title: T('app.title'), cls: 'app-modal', body: h('div', h('p.app-sub', { text: T('app.sub') }), RW.acct.appPanel()), actions: [{ label: T('common.close'), primary: true }] });

  /** the page  #/app  (signed in) */
  RW.views.app = function (el) {
    if (RW.appenv.inApp) { RW.go('#/'); return; }                                // the apps have NO download place: downloads exist only on the web page
    const S = sInfo();
    const head = h('header.page-head', h('h1.page-title', { text: T('app.title') }), h('p', { text: T('app.sub') }));
    if (!S.apk) { el.append(head, ui.empty('info', T('app.not_yet'), T('app.not_yet_d'))); return; }
    el.append(h('div.page.app-page', head, RW.acct.appPanel()));
    RW.on('pwa:ready', () => { if (el.isConnected && location.hash.startsWith('#/app')) RW.emit('route:again'); });
  };

  /* ================================================================ settings: the account card */
  RW.acct.settingsCard = function (me, card, row, T2) {
    const S = sInfo(), acc = S.account;
    const who = h('div.set-l.who', h('div.avatar.big', { text: (me.name || '?').slice(0, 1) }), h('div', h('b', { text: me.name || '' }),
      h('span', { text: acc ? T('acct.signed_as') + ' ' + T(acc.kind === 'phone' ? 'acct.kind_phone' : 'acct.kind_email') + ' · ' + acc.shown : T('settings.account_d') })));
    const out = h('button', { type: 'button', class: 'btn pill danger', on: { click: () => RW.logout() } }, h('span', { html: RW.icon('logout', 18) }), h('span', { text: T('menu.logout') }));
    const rows = [h('div.set-row', who, h('div.set-r', out))];
    if (acc) {
      const btn = (icon, label, fn, cls) => h('button', { type: 'button', class: 'btn pill ' + (cls || ''), on: { click: fn } }, h('span', { html: RW.icon(icon, 18) }), h('span', { text: label }));
      rows.push(row(T('login.name_acc'), T('acct.synced'), btn('edit', T('acct.rename'), () => renameDialog(me))));
      rows.push(row(T('login.password'), '••••••••', btn('lock', T('acct.pw_change'), passwordDialog)));
      rows.push(row(T('acct.delete'), T('acct.delete_d'), btn('trash', T('acct.delete'), deleteDialog, 'danger')));
    }
    return rows;
  };
  async function renameDialog(me) {
    const v = await ui.prompt(T('acct.rename'), me.name || '', { max: 24, placeholder: T('login.name_acc') });
    if (!v) return;
    try {
      const r = await RW.api.post('/api/account/name', { name: v });
      if (r && r.name) { me.name = r.name; if (RW.state.user) RW.state.user.name = r.name; RW.lsSet('name', r.name); if (RW.state.session && RW.state.session.account) RW.state.session.account.name = r.name; ui.toast(r.name, 'check'); RW.emit('route:again'); }
    } catch (e) { ui.toast(RW.acct.errText(e, T('common.error')), 'info'); }
  }
  function passwordDialog() {
    const old = RW.acct.pwField({ auto: 'current-password', label: T('acct.pw_old') }), nw = RW.acct.pwField({ auto: 'new-password', label: T('acct.pw_new'), placeholder: T('login.password_ph') });
    const err = h('div.err.mini', { role: 'alert' });
    const body = h('div.set-dlg', h('label', { text: T('acct.pw_old') }), old.el, h('label', { text: T('acct.pw_new') }), nw.el, err);
    ui.modal({ title: T('acct.pw_change'), body, cls: 'small', actions: [{ label: T('common.cancel') }, { label: T('common.save'), primary: true, on: async () => {
      err.textContent = '';
      if (nw.input.value.length < 8) { err.textContent = T('login.err_pw_short'); return false; }
      try { await RW.api.post('/api/account/password', { old: old.input.value, new: nw.input.value }); ui.toast(T('acct.pw_done'), 'check'); }
      catch (e) { err.textContent = e.data && e.data.error === 'bad' ? T('acct.pw_wrong') : e.status === 429 ? T('login.wait', { n: (e.data && e.data.wait) || 30 }) : RW.acct.errText(e); return false; }
    } }] });
  }
  function deleteDialog() {
    const pw = RW.acct.pwField({ auto: 'current-password', label: T('acct.delete_pw') });
    const err = h('div.err.mini', { role: 'alert' });
    const body = h('div.set-dlg', h('p', { text: T('acct.delete_d') }), h('label', { text: T('acct.delete_pw') }), pw.el, err);
    ui.modal({ title: T('acct.delete'), body, cls: 'small', actions: [{ label: T('common.cancel') }, { label: T('acct.delete'), primary: true, danger: true, on: async () => {
      err.textContent = '';
      if (!pw.input.value) { err.textContent = T('acct.pw_wrong'); return false; }
      try { await RW.api.post('/api/account/delete', { password: pw.input.value }); }
      catch (e) { err.textContent = e.data && e.data.error === 'bad' ? T('acct.pw_wrong') : e.status === 429 ? T('login.wait', { n: (e.data && e.data.wait) || 30 }) : RW.acct.errText(e); return false; }
      ui.toast(T('acct.deleted'), 'trash');
      await RW.logout(true);
    } }] });
  }
})();
