/* Rofpalys Web - Rofpalys Chat (ID code, friends, invitations, direct messages, groups with a shared playlist) and the profile drawer
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
   Chat only exists for ACCOUNTS (always on since 5.18). The server is /api/chat/*  (server/rofpalys_web_chat.py). Texts are always put in with textContent. */
(function () {
  'use strict';
  const RW = window.RW, h = RW.h, ui = RW.ui;
  const T = (k, v) => RW.t(k, v);
  const sInfo = () => RW.state.session || {};
  const enabled = () => !!(RW.state.user && sInfo().accounts && sInfo().kind === 'account');
  const hue = id => RW.hueOf(id || '?');
  const avatar = (name, uid, cls) => { const a = h('div', { class: 'ch-av ' + (cls || ''), text: (name || '?').trim().slice(0, 1).toUpperCase() }); a.style.setProperty('--h', hue(uid || name)); return a; };
  const time = ts => { const d = new Date(ts * 1000), now = new Date(); const same = d.toDateString() === now.toDateString(); return same ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : d.toLocaleDateString([], { day: 'numeric', month: 'short' }); };
  const SYS = { 'created the group': 'chat.sys_created', joined: 'chat.sys_joined', left: 'chat.sys_left' };
  const sysText = m => T(SYS[m.t] || 'chat.sys_joined');
  const cc = RW.cc;
  const myId = () => RW.state.session.account.id;

  /* the words of a locked message: opened here, in this browser; the server only ever has the locked bytes */
  const plain = new Map();
  async function open(tid, m) {
    const key = tid + ':' + m.id;
    if (plain.has(key)) return plain.get(key);
    let v;
    try { v = await cc.decrypt(tid, m); } catch (e) { const s = String((e && e.message) || e); v = { err: s.startsWith('changed:') ? 'changed' : s === 'notforme' ? 'before' : 'fail' }; }
    if (typeof v === 'string' || v.err !== 'changed') plain.set(key, v);
    if (plain.size > 3000) plain.clear();
    return v;
  }
  const shown = v => (typeof v === 'string' ? v : T(v.err === 'changed' ? 'chat.msg_changed' : v.err === 'before' ? 'chat.msg_before' : 'chat.msg_fail'));
  const lockedNote = () => '🔒 ' + T('chat.locked_msg');
  const errText = ex => { const c = ex && ex.data && ex.data.error; return c === 'bad' ? T('chat.err_generic') : c === 'slow' ? T('chat.err_slow') : c === 'full' ? T('chat.err_full') : c === 'not_friends' ? T('chat.err_friends') : c === 'nocode' ? T('chat.err_nocode') : T('chat.err_generic'); };

  /* ================================================================ state + badge */
  const chat = RW.chat = { data: null, enabled, unread: 0, invites: 0 };
  let lastUnread = 0, busy = false, lastAt = 0;
  function paintBadges() { const n = chat.unread + chat.invites; document.querySelectorAll('.cbadge').forEach(b => { b.hidden = !n; b.textContent = n > 99 ? '99+' : n; }); }
  chat.refresh = async function (force) {
    if (!enabled() || busy || document.hidden) return chat.data;
    if (!force && Date.now() - lastAt < 4000) return chat.data;
    busy = true;
    try {
      const r = await RW.api.get('/api/chat/overview');
      lastAt = Date.now(); chat.data = r; chat.unread = r.unread; chat.invites = r.invites.length;
      if (r.unread > lastUnread && !/^#\/chat\/t\//.test(location.hash)) {
        const c = r.convs.find(x => x.unread && x.last && !x.last.sys);
        if (c && lastUnread !== -1) ui.toast(T('chat.new_msg', { name: c.type === 'group' ? c.title : (c.last.n || c.title) }), 'chat');
      }
      lastUnread = r.unread; paintBadges(); RW.emit('chat:data', r);
    } catch (e) { /* offline */ } finally { busy = false; }
    return chat.data;
  };
  chat.reset = () => { chat.data = null; chat.unread = chat.invites = 0; lastUnread = -1; lastAt = 0; };
  setInterval(() => { if (enabled()) chat.refresh(); }, 15000);
  RW.on('route', () => { if (enabled()) chat.refresh(); });
  RW.on('session', () => { chat.reset(); });
  const api = {
    get: p => RW.api.get('/api/chat/' + p),
    post: (op, body) => RW.api.post('/api/chat/' + op, body || {}),
  };
  chat.api = api;

  /* ================================================================ small parts */
  const row = (lead, title, sub, trail, on) => {
    const r = h(on ? 'button.ch-row' : 'div.ch-row', on ? { type: 'button', on: { click: on } } : null, lead, h('div.ch-rt', h('b', { text: title }), sub ? h('span', { text: sub }) : null), trail || null);
    return r;
  };
  const chev = () => h('span.ch-chev', { html: RW.icon('chev-right', 18) });
  const dot = on => h('i', { class: 'ch-dot' + (on ? ' on' : ''), title: on ? T('chat.online') : '' });
  const pageHead = (title, back, extra) => h('header.ch-head', back ? RW.btn('chev-left', { cls: 'ch-back', label: T('common.back'), size: 22, on: { click: () => (typeof back === 'string' ? RW.go(back) : history.back()) } }) : null, h('h1.page-title', { text: title }), extra || null);
  const emptyBox = (icon, t, d, act) => ui.empty(icon, t, d, act);
  const needAccount = el => { el.appendChild(h('div.v-chat', emptyBox('chat', T('chat.need_acc_t'), T('chat.need_acc_d'), { label: T('menu.logout'), on: () => RW.logout() }))); };

  /* ================================================================ add contact / create group popups */
  /** The ID code: 9 digits, one per account. A friend types it to add you - nobody can look through a list of members. */
  const grp = c => String(c || '').replace(/^(\d{3})(\d{3})(\d{3})$/, '$1 $2 $3');
  function codeCard() {
    const acc = sInfo().account || {};
    const num = h('b.ch-code', { text: grp(acc.code) || '---' });
    const copy = h('button', { type: 'button', class: 'btn pill ch-btn', on: { click: async () => {
      try { await navigator.clipboard.writeText(String(acc.code || '')); ui.toast(T('chat.id_copied'), 'check'); } catch (e) { const t = h('textarea', { value: String(acc.code || '') }); document.body.appendChild(t); t.select(); try { document.execCommand('copy'); ui.toast(T('chat.id_copied'), 'check'); } catch (e2) { /* the number is on the screen */ } t.remove(); }
    } } }, h('span', { html: RW.icon('copy', 15) }), h('span', { text: ' ' + T('chat.id_copy') }));
    const renew = h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.id_new'), on: { click: async () => {
      if (!await ui.confirm(T('chat.id_new'), T('chat.id_new_q'), { ok: T('chat.id_new') })) return;
      try { const r = await RW.api.post('/api/account/newcode', {}); if (r.ok) { acc.code = r.code; num.textContent = grp(r.code); ui.toast(T('chat.id_new_done'), 'check'); } } catch (e) { ui.toast(errText(e), 'info'); }
    } } });
    return h('div.ch-idcard', h('span.ch-id-l', { text: T('chat.id_title') }), num, h('p.ch-note', { text: T('chat.id_d') }), h('div.ch-id-act', copy, renew));
  }
  function addForm(done) {
    const inp = h('input', { class: 'input ch-codein', type: 'text', inputmode: 'numeric', autocomplete: 'off', maxlength: 11, placeholder: T('chat.add_code_ph'), 'aria-label': T('chat.add_by_code') });
    const msg = h('p.ch-note.ch-msg', { 'aria-live': 'polite' });
    const go = h('button', { type: 'button', class: 'btn pill primary', text: T('chat.add_go') });
    inp.addEventListener('input', () => { inp.value = inp.value.replace(/\D/g, '').slice(0, 9).replace(/(\d{3})(?=\d)/g, '$1 '); msg.textContent = ''; });
    const send = async () => {
      const code = inp.value.replace(/\D/g, '');
      if (code.length !== 9) { msg.textContent = T('chat.err_nocode'); return; }
      go.disabled = true;
      try {
        const r = await api.post('addcode', { code });
        ui.toast(T(r.rel === 'friend' ? 'chat.add_friend' : 'chat.add_sent', { name: r.name }), 'check');
        inp.value = ''; msg.textContent = '';
        chat.refresh(true);
        if (done) done(r);
      } catch (e) { msg.textContent = errText(e); }
      go.disabled = false;
    };
    go.addEventListener('click', send);
    inp.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); send(); } });
    return h('div.ch-add', h('label.ch-lab', { text: T('chat.add_by_code') }), h('div.ch-add-row', inp, go), msg);
  }
  function membersPicker(onDone) {
    const m = ui.modal({ title: T('chat.pop_add'), cls: 'ch-modal', body: h('div', addForm(() => m.close()), codeCard()), actions: [{ label: T('common.close'), primary: true, on: () => { if (onDone) onDone(); } }] });
    return m;
  }

  function groupDialog(onDone) {
    const name = h('input', { class: 'input', type: 'text', maxlength: 30, placeholder: T('chat.group_name'), 'aria-label': T('chat.group_name') });
    const picked = new Set(), list = h('div.ch-list');
    const friends = (chat.data && chat.data.friends) || [];
    if (!friends.length) list.appendChild(h('p.ch-note', { text: T('chat.no_friends_d') }));
    friends.forEach(f => {
      const cb = h('input', { type: 'checkbox', 'aria-label': f.name });
      cb.addEventListener('change', () => { if (cb.checked) picked.add(f.uid); else picked.delete(f.uid); });
      list.appendChild(h('label.ch-row.pick', h('div.ch-lead', avatar(f.name, f.uid), dot(f.online)), h('div.ch-rt', h('b', { text: f.name })), cb));
    });
    const err = h('div.err.mini', { role: 'alert' });
    ui.modal({ title: T('chat.pop_group'), cls: 'ch-modal', body: h('div', name, h('label.ch-lab', { text: T('chat.group_pick') }), list, err), actions: [{ label: T('common.cancel') }, { label: T('chat.group_create'), primary: true, on: async () => {
      if (!name.value.trim()) { err.textContent = T('chat.group_name'); name.focus(); return false; }
      try { const r = await api.post('group', { name: name.value, members: Array.from(picked) }); chat.refresh(true); RW.go('#/chat/t/' + r.tid); if (onDone) onDone(r); } catch (e) { err.textContent = errText(e); return false; }
    } }] });
  }

  /** the round chat button -> "Add Contact | Create Group | Connect with Rofpalys chat friends ..." */
  function popup() {
    const body = h('div.ch-pop',
      h('button', { type: 'button', class: 'ch-pop-i', on: { click: () => { close(); membersPicker(); } } }, h('span.ch-pop-ic', { html: RW.icon('userplus', 22) }), h('b', { text: T('chat.pop_add') })),
      h('button', { type: 'button', class: 'ch-pop-i', on: { click: () => { close(); groupDialog(); } } }, h('span.ch-pop-ic', { html: RW.icon('users', 22) }), h('b', { text: T('chat.pop_group') })),
      h('p.ch-note', { text: T('chat.pop_text') }));
    const m = ui.modal({ title: T('chat.title'), cls: 'ch-modal small', body, actions: [{ label: T('chat.pop_connect'), primary: true, on: () => { RW.go('#/chat/members'); } }] });
    const close = () => m.close();
  }

  /* ================================================================ #/chat  - the start page */
  function home(el, args, ctx) {
    const q = h('input', { class: 'input ch-search', type: 'search', placeholder: T('chat.search'), 'aria-label': T('chat.search') });
    const rows = h('div.ch-rows'), convs = h('div.ch-list');
    const fab = h('button', { type: 'button', class: 'ch-fab', 'aria-label': T('chat.fab'), title: T('chat.fab'), html: RW.icon('chat', 26), on: { click: popup } });
    const paint = () => {
      const d = chat.data; if (!d) return;
      const gp = d.groups.filter(g => g.songs).length || d.groups.length;
      RW.clear(rows);
      rows.append(
        row(h('span.ch-ic', { html: RW.icon('playlist', 20) }), T('chat.group_playlist'), d.groups.length ? T('chat.n_groups', { n: d.groups.length }) : '', chev(), () => RW.go('#/chat/playlists')),
        row(h('span.ch-ic', { html: RW.icon('users', 20) }), T('chat.friends'), d.friends.length ? String(d.friends.length) : '', chev(), () => RW.go('#/chat/friends')),
        row(h('span.ch-ic', { html: RW.icon('userplus', 20) }), T('chat.pop_add'), grp((sInfo().account || {}).code), chev(), () => RW.go('#/chat/members')),
        row(h('span.ch-ic', { html: RW.icon('mail', 20) }), T('chat.invitations'), '', d.invites.length ? h('span.ch-count', { text: String(d.invites.length) }) : chev(), () => RW.go('#/chat/invites')));
      void gp;
      const f = RW.norm(q.value);
      const list = d.convs.filter(c => !f || RW.norm(c.title).includes(f));
      RW.clear(convs);
      if (!list.length) { convs.appendChild(h('div.ch-empty', h('span', { html: RW.icon('chat', 34) }), h('b', { text: T('chat.empty_t') }), h('p', { text: T('chat.empty_d') }))); return; }
      list.forEach(c => {
        const who = c.last && c.type === 'group' && !c.last.sys && c.last.n ? c.last.n + ': ' : '';
        const r = row(avatar(c.title, c.tid, c.type === 'group' ? 'grp' : ''), c.title, c.last ? (c.last.sys ? who + sysText(c.last) : who + lockedNote()) : T('chat.no_msgs'),
          h('div.ch-meta', c.last ? h('em', { text: time(c.last.ts) }) : null, c.unread ? h('span.ch-count', { text: String(c.unread) }) : null), () => RW.go('#/chat/t/' + c.tid));
        convs.appendChild(r);
        if (c.last && !c.last.sys) { const sp = r.querySelector('.ch-rt span'); open(c.tid, c.last).then(v => { if (sp.isConnected) sp.textContent = who + shown(v); }); }
      });
    };
    q.addEventListener('input', paint);
    el.appendChild(h('div.v-chat', pageHead(T('chat.title')), h('p.ch-sub', { text: T('chat.sub') }), q, rows, h('h2.ch-h2', { text: T('chat.messages') }), convs, fab));
    if (chat.data) paint(); else { rows.appendChild(ui.skeletonCards ? ui.skeletonCards(1) : h('p')); }
    ctx.on('chat:data', paint);
    chat.refresh(true);
  }

  /* ================================================================ members / friends / invitations / group playlists */
  function membersPage(el, args, ctx) {
    el.appendChild(h('div.v-chat', pageHead(T('chat.pop_add'), '#/chat'), addForm(r => { if (r && r.rel === 'friend') RW.go('#/chat/friends'); }), codeCard()));
    chat.refresh(true);
  }
  function friendsPage(el, args, ctx) {
    const list = h('div.ch-list');
    const paint = () => {
      const d = chat.data; if (!d) return;
      RW.clear(list);
      if (!d.friends.length) { list.appendChild(emptyBox('users', T('chat.no_friends'), T('chat.no_friends_d'), { label: T('chat.pop_add'), on: () => RW.go('#/chat/members') })); return; }
      d.friends.forEach(f => list.appendChild(row(h('div.ch-lead', avatar(f.name, f.uid), dot(f.online)), f.name, f.online ? T('chat.online') : '',
        h('div.ch-acts', h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.message'), on: { click: () => RW.go('#/chat/t/' + f.tid) } }),
          RW.btn('more-v', { cls: 'ch-more', label: T('chat.remove'), size: 18, on: { click: e => ui.menu([{ label: T('chat.remove'), icon: 'trash', danger: true, on: async () => { if (await ui.confirm(T('chat.remove_q', { name: f.name }))) { try { await api.post('unfriend', { uid: f.uid }); } catch (x) { /* */ } chat.refresh(true); } } }], { anchor: e.currentTarget, right: true }) } })))));
    };
    el.appendChild(h('div.v-chat', pageHead(T('chat.friends'), '#/chat'), list));
    paint(); ctx.on('chat:data', paint); chat.refresh(true);
  }
  function invitesPage(el, args, ctx) {
    const list = h('div.ch-list');
    const paint = () => {
      const d = chat.data; if (!d) return;
      RW.clear(list);
      if (!d.invites.length) { list.appendChild(emptyBox('mail', T('chat.no_invites'), T('chat.no_invites_d'))); return; }
      d.invites.forEach(i => {
        const reply = async accept => { try { await api.post('reply', { id: i.id, accept }); if (accept) ui.toast(T(i.type === 'group' ? 'chat.joined' : 'chat.friend_added'), 'check'); } catch (e) { ui.toast(errText(e), 'info'); } await chat.refresh(true); };
        list.appendChild(row(avatar(i.from.name, i.from.uid), i.type === 'group' ? T('chat.inv_group', { name: i.from.name, group: i.group }) : T('chat.inv_friend', { name: i.from.name }), RW.ago(Date.now() / 1000 - i.ts),
          h('div.ch-acts', h('button', { type: 'button', class: 'btn pill primary ch-btn', text: T('chat.accept'), on: { click: () => reply(true) } }), h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.decline'), on: { click: () => reply(false) } }))));
      });
    };
    el.appendChild(h('div.v-chat', pageHead(T('chat.invitations'), '#/chat'), list));
    paint(); ctx.on('chat:data', paint); chat.refresh(true);
  }
  function playlistsPage(el, args, ctx) {
    const list = h('div.ch-list');
    const paint = () => {
      const d = chat.data; if (!d) return;
      RW.clear(list);
      if (!d.groups.length) { list.appendChild(emptyBox('playlist', T('chat.no_groups'), T('chat.no_groups_d'), { label: T('chat.pop_group'), on: () => groupDialog() })); return; }
      d.groups.forEach(g => list.appendChild(row(avatar(g.title, g.tid, 'grp'), g.title, T('chat.n_songs', { n: g.songs }) + ' · ' + T('chat.n_members', { n: g.members }), chev(), () => RW.go('#/chat/g/' + g.tid))));
    };
    el.appendChild(h('div.v-chat', pageHead(T('chat.group_playlist'), '#/chat'), list));
    paint(); ctx.on('chat:data', paint); chat.refresh(true);
  }

  /* ================================================================ one group's shared playlist: #/chat/g/<id> */
  async function groupPage(el, args, ctx) {
    const tid = args[1], list = h('div.ch-list'), head = h('div');
    el.appendChild(h('div.v-chat', head, list));
    let th = null;
    const load = async () => { try { const r = await api.get('thread/' + tid + '?after=999999999'); th = r.thread; } catch (e) { RW.go('#/chat/playlists'); return false; } return !ctx.destroyed; };
    const paint = () => {
      RW.clear(head); RW.clear(list);
      const ids = th.songs.filter(id => RW.lib.song(id));
      head.appendChild(pageHead(th.name, '#/chat/playlists', h('div.ch-acts',
        h('button', { type: 'button', class: 'btn pill primary ch-btn', text: T('common.play'), disabled: !ids.length, on: { click: () => RW.player.playList(ids, 0, { name: th.name, href: '#/chat/g/' + tid }) } }),
        h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.add_songs'), on: { click: () => songPicker(th, async () => { if (await load()) paint(); }) } }),
        h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.title'), on: { click: () => RW.go('#/chat/t/' + tid) } }))));
      if (!ids.length) { list.appendChild(emptyBox('note', T('chat.playlist_empty'), T('chat.playlist_empty_d'))); return; }
      ids.forEach((id, i) => { const s = RW.lib.song(id); list.appendChild(row(h('div.ch-cover', ui.cover(id, { size: 96 })), s.title, s.artist || T('common.unknown_artist'),
        RW.btn('close', { cls: 'ch-more', label: T('common.remove'), size: 18, on: { click: async e => { e.stopPropagation(); try { await api.post('playlist', { tid, sid: id, op: 'remove' }); } catch (x) { /* */ } if (await load()) paint(); } } }),
        () => RW.player.playList(ids, i, { name: th.name, href: '#/chat/g/' + tid }))); });
    };
    if (await load()) paint();
  }
  function songPicker(th, done) {
    const q = h('input', { class: 'input', type: 'search', placeholder: T('chat.add_song_search'), 'aria-label': T('chat.add_song_search') }), list = h('div.ch-list');
    const have = new Set(th.songs);
    const paint = () => {
      const w = RW.norm(q.value).split(' ').filter(Boolean);
      const hits = RW.lib.songs.filter(s => !have.has(s.id) && w.every(x => s.n.includes(x))).slice(0, 30);
      RW.clear(list);
      hits.forEach(s => { const add = h('button', { type: 'button', class: 'btn pill primary ch-btn', text: T('chat.add') }); add.addEventListener('click', async () => { add.disabled = true; try { await api.post('playlist', { tid: th.tid, sid: s.id, op: 'add' }); have.add(s.id); add.textContent = '✓'; } catch (e) { add.disabled = false; ui.toast(errText(e), 'info'); } });
        list.appendChild(row(h('div.ch-cover', ui.cover(s.id, { size: 96 })), s.title, s.artist || '', add)); });
    };
    q.addEventListener('input', RW.debounce ? RW.debounce(paint, 150) : paint);
    ui.modal({ title: T('chat.add_songs'), cls: 'ch-modal', body: h('div', q, list), actions: [{ label: T('common.close'), primary: true, on: () => done && done() }] });
    paint();
  }

  /* ================================================================ a conversation: #/chat/t/<id> */
  function threadPage(el, args, ctx) {
    const tid = args[1];
    document.body.classList.add('in-thread');
    ctx.cleanup(() => document.body.classList.remove('in-thread'));
    const title = h('b', { text: '…' }), subt = h('span'), msgs = h('div.ch-msgs', { role: 'log', 'aria-live': 'polite' });
    const text = h('textarea', { class: 'ch-text', rows: 1, maxlength: 1000, placeholder: T('chat.type_here'), 'aria-label': T('chat.type_here'), enterkeyhint: 'send' });
    const send = h('button', { type: 'submit', class: 'ch-send', 'aria-label': T('chat.send'), title: T('chat.send'), html: RW.icon('send', 20) });
    const info = RW.btn('more-v', { cls: 'ch-more', label: T('chat.group_info'), size: 22, on: { click: () => groupInfo() } }); info.hidden = true;
    const lockB = RW.btn('lock', { cls: 'ch-more ch-lock', label: T('chat.security'), size: 20, on: { click: () => securityDialog() } });
    const head = h('header.ch-thead', RW.btn('chev-left', { cls: 'ch-back', label: T('common.back'), size: 22, on: { click: () => RW.go('#/chat') } }), h('div.ch-tt', title, subt), lockB, info);
    const banner = h('div.ch-banner', { hidden: true, role: 'alert' });
    const form = h('form.ch-compose', { autocomplete: 'off' }, text, send);
    el.appendChild(h('div.v-chat.thread', head, banner, msgs, form));
    let th = null, last = 0, polling = false, hello = false;
    const seenIds = new Set();
    const els = () => document.getElementById('main');
    const nearBottom = () => { const m = els(); return !m || m.scrollHeight - m.scrollTop - m.clientHeight < 140; };
    const peopleIds = () => Array.from(new Set([myId()].concat((th ? th.members : []).map(m => m.uid))));
    const nameOf = uid => (th && (th.members.find(m => m.uid === uid) || {}).name) || T('chat.deleted');

    async function add(list) {
      if (!list.length) return;
      const opened = await Promise.all(list.map(m => (m.sys ? null : open(tid, m))));       // the words are unlocked here
      if (ctx.destroyed) return;
      const stick = nearBottom();
      list.forEach((m, i) => {
        if (seenIds.has(m.id)) return; seenIds.add(m.id); last = Math.max(last, m.id);
        const mine = m.u === myId();
        if (m.sys) { msgs.appendChild(h('div.ch-sys', { text: (m.n ? m.n + ' ' : '') + sysText(m) })); return; }
        const v = opened[i], bad = typeof v !== 'string';
        const showName = th && th.type === 'group' && !mine;
        msgs.appendChild(h('div', { class: 'ch-msg' + (mine ? ' mine' : '') + (bad ? ' bad' : '') }, showName ? h('i', { text: m.n || T('chat.deleted') }) : null, h('p', { text: (bad ? '🔒 ' : '') + shown(v) }), h('em', { text: time(m.ts) })));
      });
      if (stick) requestAnimationFrame(() => { const mm = els(); if (mm) mm.scrollTop = mm.scrollHeight; });
    }
    async function checkKeys() {
      const others = peopleIds().filter(u => u !== myId());
      if (!others.length) { banner.hidden = true; return; }
      let ks; try { ks = await cc.keys(others); } catch (e) { return; }
      if (ctx.destroyed) return;
      const ch = others.filter(u => ks[u].changed), none = others.filter(u => ks[u].none);
      RW.clear(banner);
      if (ch.length) {
        banner.hidden = false; banner.classList.add('warn');
        banner.append(h('span', { text: '⚠ ' + T('chat.key_changed', { name: ch.map(nameOf).join(', ') }) }), h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.key_accept'), on: { click: async () => { for (const u of ch) await cc.accept(u); poll(false); checkKeys(); } } }), h('button', { type: 'button', class: 'btn pill ch-btn', text: T('chat.security'), on: { click: securityDialog } }));
      } else if (none.length && th.type === 'dm') {
        banner.hidden = false; banner.classList.remove('warn');
        banner.append(h('span', { text: T('chat.no_key', { name: none.map(nameOf).join(', ') }) }));
      } else banner.hidden = true;
    }
    const poll = async first => {
      if (polling || ctx.destroyed) return; polling = true;
      try {
        const r = await api.get('thread/' + tid + '?after=' + last);
        if (ctx.destroyed) return;
        th = r.thread; title.textContent = th.name; subt.textContent = th.type === 'group' ? T('chat.n_members', { n: th.members.length }) : (th.members.find(m => m.uid !== myId() && m.online) ? T('chat.online') : '');
        info.hidden = th.type !== 'group';
        await add(r.msgs);
        if (first) await checkKeys();
        if (first && !r.msgs.length && !hello) { hello = true; msgs.appendChild(h('div.ch-sys.hello', { text: T('chat.say_hi') })); }
        if (first) { const mm = els(); if (mm) mm.scrollTop = mm.scrollHeight; }
      } catch (e) { if (e && e.status === 404) RW.go('#/chat'); } finally { polling = false; }
    };
    const timer = setInterval(() => { if (!document.hidden) poll(false); }, 3000);
    const timer2 = setInterval(() => { if (!document.hidden && th) checkKeys(); }, 30000);
    ctx.cleanup(() => { clearInterval(timer); clearInterval(timer2); chat.refresh(true); });
    const grow = () => { text.style.height = 'auto'; text.style.height = Math.min(120, text.scrollHeight) + 'px'; };
    text.addEventListener('input', grow);
    text.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } });
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const v = text.value.trim(); if (!v || send.disabled || !th) return;
      send.disabled = true;
      try {
        /* lock the words for everybody in this chat who has a key; people without a key (never opened Rofpalys Chat) are named, never silently skipped in a direct chat */
        const ids = peopleIds(), ks = await cc.keys(ids.filter(u => u !== myId()));
        const ch = ids.filter(u => ks[u] && ks[u].changed);
        if (ch.length) { ui.toast(T('chat.key_changed', { name: ch.map(nameOf).join(', ') }), 'info'); checkKeys(); send.disabled = false; return; }
        const to = ids.filter(u => u === myId() || (ks[u] && !ks[u].none));
        const lost = ids.filter(u => !to.includes(u));
        if (th.type === 'dm' && lost.length) { ui.toast(T('chat.no_key', { name: lost.map(nameOf).join(', ') }), 'info'); send.disabled = false; return; }
        const env = await cc.encrypt(tid, v, to);
        await api.post('send', { tid, env });
        if (lost.length) ui.toast(T('chat.no_key_some', { name: lost.map(nameOf).join(', ') }), 'info');
        text.value = ''; grow(); await poll(false); const mm = els(); if (mm) mm.scrollTop = mm.scrollHeight;
      } catch (ex) { ui.toast(ex && ex.data ? errText(ex) : T('chat.err_generic'), 'info'); }
      send.disabled = false; text.focus();
    });

    /* the safety number: the same six groups of digits on both screens = nobody replaced a key */
    async function securityDialog() {
      if (!th) return;
      const others = th.members.filter(m => m.uid !== myId());
      const ks = await cc.keys(others.map(m => m.uid));
      const body = h('div.ch-info', h('p', { text: T('chat.security_d') }));
      for (const m of others) {
        const k = ks[m.uid];
        body.appendChild(h('div.ch-safe', h('b', { text: m.name }), k && k.pub ? h('code', { text: await cc.safety(m.uid, k.pub) }) : h('span', { text: T('chat.no_key', { name: m.name }) }), k && k.changed ? h('em', { text: '⚠ ' + T('chat.key_changed', { name: m.name }) }) : null));
      }
      ui.modal({ title: T('chat.security'), cls: 'ch-modal', body, actions: [{ label: T('common.close'), primary: true }] });
    }
    function groupInfo() {
      if (!th) return;
      const me = myId();
      const body = h('div.ch-info', h('div.ch-list', th.members.map(m => row(h('div.ch-lead', avatar(m.name, m.uid), dot(m.online)), m.name + (m.uid === th.owner ? ' ★' : ''), m.uid === me ? T('listeners.you') : ''))));
      const acts = [
        { label: T('chat.invite_friend'), on: () => { inviteFriend(); } },
        { label: T('chat.group_playlist'), on: () => { RW.go('#/chat/g/' + tid); } },
        { label: T('chat.leave'), on: async () => { if (!(await ui.confirm(T('chat.leave_q')))) return false; try { await api.post('leave', { tid }); } catch (x) { /* */ } chat.refresh(true); RW.go('#/chat'); } },
        { label: T('common.close'), primary: true }];
      ui.modal({ title: th.name, cls: 'ch-modal', body, actions: acts });
    }
    function inviteFriend() {
      const have = new Set(th.members.map(m => m.uid));
      const fr = ((chat.data && chat.data.friends) || []).filter(f => !have.has(f.uid));
      const list = h('div.ch-list');
      if (!fr.length) list.appendChild(h('p.ch-note', { text: T('chat.no_friends_d') }));
      fr.forEach(f => { const b = h('button', { type: 'button', class: 'btn pill primary ch-btn', text: T('chat.add') }); b.addEventListener('click', async () => { b.disabled = true; try { await api.post('invite', { tid, uid: f.uid }); b.textContent = T('chat.requested'); } catch (e) { b.disabled = false; ui.toast(errText(e), 'info'); } });
        list.appendChild(row(h('div.ch-lead', avatar(f.name, f.uid), dot(f.online)), f.name, '', b)); });
      ui.modal({ title: T('chat.invite_friend'), cls: 'ch-modal', body: list, actions: [{ label: T('common.close'), primary: true }] });
    }
    poll(true);
    setTimeout(() => text.focus({ preventScroll: true }), 250);
  }

  /* ================================================================ the vault screen: create it (first time) / open it (new device) / why it is closed */
  let okAt = 0;
  function vaultScreen(el, ctx, st, then, replace) {
    const uid = myId();
    const box = h('div.v-chat', pageHead(T('chat.title'), '#/home'));
    const card = h('div.ch-vault');
    box.appendChild(card);
    RW.clear(el); el.appendChild(box);
    const err = h('div.err', { role: 'alert' });
    const finish = () => { okAt = Date.now(); RW.emit('route:again'); };
    if (st.s === 'nosecure' || st.s === 'error') {
      card.append(h('div.ch-vault-ic', { html: RW.icon('lock', 40) }), h('h2', { text: T(st.s === 'error' ? 'chat.vault_err_t' : 'chat.nosecure_t') }), h('p', { text: T(st.s === 'error' ? 'chat.vault_err_d' : 'chat.nosecure_d') }));
      if (st.s === 'error') card.appendChild(h('button', { type: 'button', class: 'btn pill primary', text: T('common.retry'), on: { click: () => RW.emit('route:again') } }));
      return;
    }
    const setup = st.s === 'setup';
    const p1 = RW.acct.pwField({ auto: setup ? 'new-password' : 'current-password', placeholder: T('chat.vault_pass') });
    const p2 = setup ? RW.acct.pwField({ auto: 'new-password', placeholder: T('chat.vault_pass2') }) : null;
    const go = h('button', { type: 'submit', class: 'btn pill primary', text: T(setup ? 'chat.vault_create' : 'chat.vault_unlock') });
    const form = h('form.pane', { novalidate: true, autocomplete: 'off' }, h('label', { text: T('chat.vault_pass') }), p1.el, setup ? [h('label', { text: T('chat.vault_pass2') }), p2.el] : null, go, err);
    form.addEventListener('submit', async e => {
      e.preventDefault(); if (go.disabled) return;
      const a = p1.input.value;
      if (setup && a.length < 8) { err.textContent = T('chat.vault_short'); p1.input.focus(); return; }
      if (setup && a !== p2.input.value) { err.textContent = T('chat.vault_mismatch'); p2.input.focus(); return; }
      go.disabled = true; err.textContent = '';
      try {
        if (setup) await cc.setup(uid, a, replace);
        else if (!(await cc.unlock(uid, a, st.vault))) { err.textContent = T('chat.vault_wrong'); go.disabled = false; p1.input.select(); return; }
      } catch (ex) { err.textContent = T('chat.err_generic'); go.disabled = false; return; }
      p1.input.value = ''; if (p2) p2.input.value = '';
      finish();
    });
    card.append(h('div.ch-vault-ic', { html: RW.icon('lock', 40) }), h('h2', { text: T(setup ? 'chat.vault_setup_t' : 'chat.vault_unlock_t') }), h('p', { text: T(setup ? 'chat.vault_setup_d' : 'chat.vault_unlock_d') }), form);
    if (setup) card.appendChild(h('p.ch-note', { text: T('chat.vault_warn') }));
    else card.appendChild(h('button', { type: 'button', class: 'link ch-reset', text: T('chat.vault_forgot'), on: { click: async () => {
      if (!(await ui.confirm(T('chat.vault_reset_t'), T('chat.vault_reset_d'), { ok: T('chat.vault_reset_ok'), danger: true }))) return;
      vaultScreen(el, ctx, { s: 'setup' }, then, true);                                  // new keys: the old messages can not be opened any more
    } } }));
    setTimeout(() => p1.input.focus(), 80);
  }

  /* ================================================================ the route */
  RW.views.chat = function (el, args, ctx) {
    ctx.title(T('chat.title'));
    if (!enabled()) { needAccount(el); return; }
    const path = (args[0] || '').split('/');
    const page = path[0] === 't' && /^[0-9a-z]{12}$/.test(path[1] || '') ? threadPage : path[0] === 'g' && /^[0-9a-z]{12}$/.test(path[1] || '') ? groupPage
      : { members: membersPage, friends: friendsPage, invites: invitesPage, playlists: playlistsPage }[path[0]] || home;
    const run = () => page(el, path, ctx);
    if (cc.me && cc.me.uid === myId() && Date.now() - okAt < 60000) return run();         // the key is open here (checked against the server a minute ago)
    return cc.state(myId()).then(st => { if (ctx.destroyed) return; if (st.s === 'ready') { okAt = Date.now(); return run(); } vaultScreen(el, ctx, st, run); });
  };
  chat.reset = (old => () => { old(); okAt = 0; plain.clear(); })(chat.reset);

  /* ================================================================ the profile drawer (the avatar, top left on the phone) */
  let drawer = null;
  RW.drawer = {
    open() {
      if (drawer) return;
      const S = sInfo(), acc = S.account, me = RW.state.user || {}, name = me.name || '?';
      const back = h('div.drawer-back'), box = h('aside.drawer', { role: 'dialog', 'aria-modal': 'true', 'aria-label': T('menu.account') });
      const close = () => { if (!drawer) return; const d = drawer; drawer = null; d.back.classList.remove('in'); d.box.classList.remove('in'); document.removeEventListener('keydown', onKey, true); setTimeout(() => { d.back.remove(); d.box.remove(); }, 260); };
      const onKey = e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } };
      const go = fn => () => { close(); setTimeout(fn, 120); };
      const item = (icon, label, fn, cls) => h('button', { type: 'button', class: 'dr-item ' + (cls || ''), on: { click: go(fn) } }, h('span', { html: RW.icon(icon, 22) }), h('b', { text: label }));
      const who = h('button', { type: 'button', class: 'dr-who', on: { click: go(() => RW.go('#/settings')) } }, avatar(name, acc ? acc.id : name, 'big'),
        h('div', h('b', { text: name }), h('span', { text: acc ? acc.shown : '' }), h('em', { text: T('drawer.profile') })));
      const circles = h('div.dr-circles',
        h('button', { type: 'button', class: 'dr-circle', on: { click: go(() => RW.go('#/listeners')) } }, h('span', { html: RW.icon('activity', 24) }), h('b', { text: T('drawer.activities') })));
      const card = enabled() ? h('button', { type: 'button', class: 'dr-chat', on: { click: go(() => RW.go('#/chat')) } }, h('span.dr-chat-ic', { html: RW.icon('chat', 26) }), h('div', h('b', { text: T('chat.title') }), h('span', { text: T('chat.sub') })), h('span.cbadge', { hidden: true })) : null;
      box.append(h('div.dr-top', who, RW.btn('close', { cls: 'dr-x', label: T('common.close'), size: 20, on: { click: close } })), circles, card,
        h('div.dr-list',
          item('userplus', T('drawer.add_account'), () => RW.logout()),
          item('chart', T('drawer.stats'), () => RW.go('#/stats')),
          item('clock', T('drawer.recent'), () => RW.go('#/recent')),
          item('mixer', T('studio.title'), () => RW.go('#/studio')),
          ...(sInfo().apk && !(RW.appenv && RW.appenv.inApp) ? [item('phone', T('app.nav'), () => RW.go('#/app'))] : []),
          item('download', T('upd.title'), () => RW.go('#/settings/about')),
          item('info', T('drawer.about'), () => about()),
          item('settings', T('drawer.settings'), () => RW.go('#/settings'))),
        h('button', { type: 'button', class: 'dr-out', on: { click: go(() => RW.logout()) } }, h('span', { html: RW.icon('logout', 20) }), h('b', { text: T('menu.logout') })));
      back.addEventListener('pointerdown', close);
      drawer = { back, box };
      document.body.append(back, box);
      document.addEventListener('keydown', onKey, true);
      let x0 = null; box.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, { passive: true });
      box.addEventListener('touchend', e => { if (x0 != null && x0 - e.changedTouches[0].clientX > 60) close(); x0 = null; }, { passive: true });
      requestAnimationFrame(() => { back.classList.add('in'); box.classList.add('in'); const f = box.querySelector('.dr-who'); if (f) f.focus({ preventScroll: true }); });
      paintBadges();
    },
  };
  function about() {
    ui.modal({ title: T('drawer.about'), cls: 'small', body: h('div.about', RW.logo(96, 'hero'), h('h2', { text: 'Rofpalys' }), h('p.tag', { text: 'Music · Connect · Enjoy' }), h('p', { text: T('drawer.about_text', { v: RW.version || '' }) })), actions: [{ label: T('common.close'), primary: true }] });
  }
})();
