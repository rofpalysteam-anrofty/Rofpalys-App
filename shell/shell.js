/* Rofpalys app shell - the first screen of the Android and Windows app.
   It asks the server  GET <server>/app/ping  ; when the server answers (and runs with  rofpalys server 1 --tunnel)  the app opens the Rofpalys Web page of that server,
   otherwise it tells that the server is not connected. With two phones (two servers) the app keeps BOTH addresses and uses the one that answers: when the server it was on does not
   answer, it asks the other. The addresses are kept by the app itself (Windows: config.json, Android: SharedPreferences). The app has NO download place: downloads exist only on the web page.
   NEW ADDRESS EVERY START (Cloudflare quick tunnel): the server writes its address into server.json of the GitHub repository (rofpalys server 1 publish); this app has only the NAME of that
   repository built in (RofpalysDefaults.repo) and reads the newest address from it when it opens, and again every few seconds while it has no server (the button "Update"). So an app that
   was downloaded long ago still finds the server after it was off and on again. Typed addresses (the person's own choice) are never replaced by GitHub.
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const LANGS = { en: 'English', id: 'Bahasa Indonesia', zh: '中文', de: 'Deutsch', ja: '日本語', ru: 'Русский' };
  const D = {
    en: { builtin: 'Use the built-in server', check: 'Connecting to the server…', ctitle: 'Connect to your Rofpalys server', csub: 'Type the address that the owner of the phone gives you. It starts with https:// (or http:// on the same Wi-Fi). You may type two (phone A and phone B), separated by a space.', ph: 'https://…trycloudflare.com', paste: 'Paste', connect: 'Connect', cancel: 'Cancel', bad: 'That does not look like a server address.',
      otitle: 'Sorry, the server is not connected.', obody: 'Rofpalys is still in DEV development. For now, Rofpalys uses a phone as its server: Rofpalys runs on a phone and is being built on a phone. Please try again later. Enjoy!', retrying: 'Trying to reconnect…', retry: 'Try again', change: 'Change server',
      ntitle: 'The server is on, but not for the app', nbody: 'The owner has to start the server with the app option:', version: 'App version',
      update: 'Update', uphint: 'The server may have moved to a new address. Press Update: the app reads the newest address from GitHub and connects by itself.', updated: 'New server address found. Connecting…', gh_at: 'Address on GitHub, updated:', gh_none: 'GitHub has no server address yet. Is the server running?', gh_fail: 'Could not read GitHub (is the internet on?).' },
    id: { builtin: 'Pakai server bawaan', check: 'Menyambung ke server…', ctitle: 'Hubungkan ke server Rofpalys-mu', csub: 'Ketik alamat yang diberikan pemilik HP. Diawali https:// (atau http:// di Wi-Fi yang sama). Boleh dua alamat (HP A dan HP B), dipisah spasi.', ph: 'https://…trycloudflare.com', paste: 'Tempel', connect: 'Hubungkan', cancel: 'Batal', bad: 'Ini tidak terlihat seperti alamat server.',
      otitle: 'Maaf, server tidak terhubung.', obody: 'Rofpalys masih dalam pengembangan (DEV). Untuk saat ini Rofpalys memakai HP sebagai servernya: Rofpalys berjalan di HP dan dibangun di HP. Coba lagi nanti. Selamat menikmati!', retrying: 'Mencoba menyambung lagi…', retry: 'Coba lagi', change: 'Ganti server',
      ntitle: 'Server aktif, tetapi bukan untuk aplikasi', nbody: 'Pemilik harus menyalakan server dengan opsi aplikasi:', version: 'Versi aplikasi',
      update: 'Update', uphint: 'Server mungkin pindah ke alamat baru. Tekan Update: app mengambil alamat terbaru dari GitHub lalu menyambung sendiri.', updated: 'Alamat server baru ditemukan. Menyambung…', gh_at: 'Alamat di GitHub, diperbarui:', gh_none: 'GitHub belum punya alamat server. Servernya sudah dihidupkan?', gh_fail: 'GitHub tidak terbaca (internet mati?).' },
    zh: { builtin: '使用内置服务器', check: '正在连接服务器…', ctitle: '连接到你的 Rofpalys 服务器', csub: '输入手机主人给你的地址。它以 https:// 开头（同一 Wi-Fi 下可用 http://）。可以输入两个地址（手机 A 和手机 B），用空格分隔。', ph: 'https://…trycloudflare.com', paste: '粘贴', connect: '连接', cancel: '取消', bad: '这看起来不是服务器地址。',
      otitle: '抱歉，服务器未连接。', obody: 'Rofpalys 仍在开发（DEV）中。目前 Rofpalys 用一部手机当服务器：Rofpalys 运行在手机上，也是在手机上开发的。请稍后再试。祝你愉快！', retrying: '正在尝试重新连接…', retry: '重试', change: '更换服务器',
      ntitle: '服务器已开启，但不支持应用', nbody: '主人需要用应用选项启动服务器：', version: '应用版本',
      update: '更新', uphint: '服务器可能换了新地址。点击“更新”：应用会从 GitHub 读取最新地址并自动连接。', updated: '找到新的服务器地址，正在连接…', gh_at: 'GitHub 上的地址，更新于：', gh_none: 'GitHub 上还没有服务器地址。服务器已启动了吗？', gh_fail: '无法读取 GitHub（网络已开启吗？）。' },
    de: { builtin: 'Eingebauten Server nutzen', check: 'Verbindung zum Server …', ctitle: 'Mit deinem Rofpalys-Server verbinden', csub: 'Gib die Adresse ein, die dir der Besitzer des Handys gibt. Sie beginnt mit https:// (oder http:// im selben WLAN). Du kannst zwei Adressen eingeben (Handy A und Handy B), durch Leerzeichen getrennt.', ph: 'https://…trycloudflare.com', paste: 'Einfügen', connect: 'Verbinden', cancel: 'Abbrechen', bad: 'Das sieht nicht nach einer Serveradresse aus.',
      otitle: 'Entschuldigung, der Server ist nicht verbunden.', obody: 'Rofpalys befindet sich noch in der Entwicklung (DEV). Im Moment dient ein Handy als Server: Rofpalys läuft auf einem Handy und wird auf einem Handy entwickelt. Bitte versuche es später erneut. Viel Spaß!', retrying: 'Verbindung wird erneut versucht …', retry: 'Erneut versuchen', change: 'Server wechseln',
      ntitle: 'Der Server läuft, aber nicht für die App', nbody: 'Der Besitzer muss den Server mit der App-Option starten:', version: 'App-Version',
      update: 'Aktualisieren', uphint: 'Der Server hat vielleicht eine neue Adresse. Tippe auf Aktualisieren: Die App liest die neueste Adresse von GitHub und verbindet sich selbst.', updated: 'Neue Serveradresse gefunden. Verbinde …', gh_at: 'Adresse auf GitHub, aktualisiert:', gh_none: 'GitHub hat noch keine Serveradresse. Läuft der Server?', gh_fail: 'GitHub konnte nicht gelesen werden (Internet an?).' },
    ja: { builtin: '内蔵サーバーを使う', check: 'サーバーに接続しています…', ctitle: 'Rofpalys サーバーに接続', csub: 'スマホの持ち主から教えてもらったアドレスを入力してください。https:// で始まります（同じ Wi-Fi なら http://）。2つ入力できます（スマホ A とスマホ B）。スペースで区切ります。', ph: 'https://…trycloudflare.com', paste: '貼り付け', connect: '接続', cancel: 'キャンセル', bad: 'サーバーのアドレスに見えません。',
      otitle: '申し訳ありません、サーバーに接続されていません。', obody: 'Rofpalys はまだ開発（DEV）中です。現在は1台のスマホをサーバーとして使っています。Rofpalys はスマホ上で動き、スマホ上で作られています。後でもう一度お試しください。お楽しみください！', retrying: '再接続を試みています…', retry: '再試行', change: 'サーバーを変更',
      ntitle: 'サーバーは動いていますが、アプリ用ではありません', nbody: 'オーナーはアプリ用オプションでサーバーを起動する必要があります：', version: 'アプリのバージョン',
      update: '更新', uphint: 'サーバーのアドレスが変わった可能性があります。「更新」を押すと、アプリが GitHub から最新のアドレスを読み取り、自動で接続します。', updated: '新しいサーバーアドレスが見つかりました。接続中…', gh_at: 'GitHub 上のアドレス、更新日時：', gh_none: 'GitHub にはまだサーバーのアドレスがありません。サーバーは起動していますか？', gh_fail: 'GitHub を読み取れませんでした（インターネットは有効ですか？）。' },
    ru: { builtin: 'Использовать встроенный сервер', check: 'Подключение к серверу…', ctitle: 'Подключение к вашему серверу Rofpalys', csub: 'Введите адрес, который вам дал владелец телефона. Он начинается с https:// (или http:// в одной сети Wi-Fi). Можно ввести два адреса (телефон A и телефон B) через пробел.', ph: 'https://…trycloudflare.com', paste: 'Вставить', connect: 'Подключить', cancel: 'Отмена', bad: 'Это не похоже на адрес сервера.',
      otitle: 'Извините, сервер не подключён.', obody: 'Rofpalys всё ещё в разработке (DEV). Сейчас сервером служит телефон: Rofpalys работает на телефоне и создаётся на телефоне. Попробуйте позже. Приятного прослушивания!', retrying: 'Пытаюсь подключиться снова…', retry: 'Повторить', change: 'Сменить сервер',
      ntitle: 'Сервер работает, но не для приложения', nbody: 'Владелец должен запустить сервер с параметром для приложения:', version: 'Версия приложения',
      update: 'Обновить', uphint: 'Возможно, сервер сменил адрес. Нажмите «Обновить»: приложение прочитает новый адрес с GitHub и подключится само.', updated: 'Найден новый адрес сервера. Подключение…', gh_at: 'Адрес на GitHub, обновлён:', gh_none: 'На GitHub пока нет адреса сервера. Сервер запущен?', gh_fail: 'Не удалось прочитать GitHub (есть интернет?).' },
  };

  /* ---------------------------------------------------------------- where the settings live */
  const droid = !!(window.RofpalysApp && window.RofpalysApp.getConfig);
  const store = { kind: droid ? 'android' : 'windows', token: '', version: '', dev: false };
  const MAXS = 4;
  async function readConfig() {
    if (droid) { try { const j = JSON.parse(window.RofpalysApp.getConfig()); store.version = j.version || ''; return j; } catch (e) { return {}; } }
    try {
      const r = await fetch('local/config', { cache: 'no-store' });
      if (r.ok) { const j = await r.json(); store.token = j.token || ''; store.version = j.version || ''; return j; }
    } catch (e) { /* not the Windows app: a browser (testing) */ }
    store.dev = true;
    try { return JSON.parse(localStorage.getItem('rofpalys_app') || '{}'); } catch (e) { return {}; }
  }
  async function writeConfig(o) {
    if (droid) { try { window.RofpalysApp.setConfig(JSON.stringify(o)); } catch (e) { /* ignore */ } return; }
    if (!store.dev) {
      try { await fetch('local/config', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Rofpalys-Shell': store.token }, body: JSON.stringify(o) }); } catch (e) { /* ignore */ }
      return;
    }
    try { localStorage.setItem('rofpalys_app', JSON.stringify(o)); } catch (e) { /* ignore */ }
  }

  /* ---------------------------------------------------------------- the server address */
  const PRIVATE = /^(localhost|.*\.local|127\.\d+\.\d+\.\d+|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+|\[?[0-9a-f:]+\]?)$/i;
  /** "abc.trycloudflare.com", "https://abc.trycloudflare.com/x?y", "192.168.1.5:8787", "rofpalys://connect?u=..." -> "https://abc.trycloudflare.com" | "" */
  function normalize(text) {
    let t = String(text || '').trim();
    if (!t) return '';
    const m = /^rofpalys:\/\/connect\?(?:.*&)?u=([^&\s]+)/i.exec(t);
    if (m) { try { t = decodeURIComponent(m[1]); } catch (e) { return ''; } }
    t = t.replace(/^["'<(\s]+|["'>).,;\s]+$/g, '');
    if (/\s/.test(t)) return '';
    if (!/^[a-z][a-z0-9+.-]*:\/\//i.test(t)) {
      const host = t.split(/[/?#]/)[0].replace(/:\d+$/, '');
      t = (PRIVATE.test(host) ? 'http://' : 'https://') + t;
    }
    let u; try { u = new URL(t); } catch (e) { return ''; }
    if (u.protocol !== 'http:' && u.protocol !== 'https:') return '';
    if (!u.hostname || !/^[a-z0-9.\-\[\]:]+$/i.test(u.hostname) || (u.hostname.indexOf('.') < 0 && !/^(localhost|\[.*\])$/i.test(u.hostname))) return '';
    return u.origin;
  }

  /** "a.trycloudflare.com  b.trycloudflare.com" (spaces, commas, lines) -> ["https://a...", "https://b..."] (valid ones, no duplicates, at most 4) */
  function parseMany(text) {
    const out = [];
    String(text || '').split(/[\s,;]+/).forEach(part => { const u = normalize(part); if (u && out.indexOf(u) < 0 && out.length < MAXS) out.push(u); });
    return out;
  }

  /** the address(es) built into this app (server.json of the repository, written into defaults.js when the app is built): nobody has to type a server name */
  const builtin = parseMany(((window.RofpalysDefaults && window.RofpalysDefaults.servers) || []).join(' '));
  /** the GitHub repository (USER/REPO) whose server.json holds the newest server address (written by the server itself) */
  const REPO_RE = /^[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9._-]{1,100}$/;
  const repo = (() => { const r = String((window.RofpalysDefaults && window.RofpalysDefaults.repo) || '').trim(); return REPO_RE.test(r) ? r : ''; })();

  /* ---------------------------------------------------------------- state */
  let cfg = {}, lang = 'en', server = '', servers = [], timer = null, runId = 0;
  /** the server the app is on first, then the others */
  const candidates = () => { const out = []; [server].concat(servers).forEach(u => { if (u && out.indexOf(u) < 0) out.push(u); }); return out.slice(0, MAXS); };
  /** GitHub is asked for the address unless the person typed an address herself */
  const useGh = () => !!repo && !cfg.custom;
  let gh = { ok: false, servers: [], web: '', updated: '', t: 0 };
  const T = k => (D[lang] && D[lang][k]) || D.en[k] || k;
  function paintText() {
    document.documentElement.lang = lang;
    const set = (id, k) => { $(id).textContent = T(k); };
    set('t-check', 'check'); set('t-ctitle', 'ctitle'); set('t-csub', 'csub'); set('b-paste', 'paste'); set('b-connect', 'connect'); set('b-cancel', 'cancel');
    set('b-builtin', 'builtin'); $('b-builtin').hidden = !(builtin.length || repo) || !cfg.custom;
    set('t-otitle', 'otitle'); set('t-obody', 'obody'); set('t-retrying', 'retrying'); set('b-retry', useGh() ? 'update' : 'retry'); set('b-change', 'change');
    set('t-uphint', 'uphint'); $('t-uphint').hidden = !useGh();
    $('t-ghline').textContent = ghText(); $('t-ghline').hidden = !$('t-ghline').textContent;
    set('t-ntitle', 'ntitle'); set('t-nbody', 'nbody'); set('b-nretry', 'retry'); set('b-nchange', 'change');
    $('in-url').placeholder = T('ph');
    $('ver').textContent = store.version ? T('version') + ' ' + store.version : '';
    Array.from($('lang').children).forEach(b => b.classList.toggle('on', b.dataset.l === lang));
    const all = candidates().join('\n'); $('t-addr').textContent = all; $('t-naddr').textContent = all;
  }
  function ghText() {
    if (!useGh() || !gh.t) return '';
    if (!gh.ok && !gh.servers.length) return T('gh_fail');
    if (!gh.servers.length) return T('gh_none');
    let at = gh.updated; try { const d = new Date(gh.updated); if (!isNaN(d.getTime())) at = d.toLocaleString(); } catch (e) { /* keep the raw text */ }
    return T('gh_at') + ' ' + (at || '?');
  }
  function show(id) { ['s-check', 's-connect', 's-off', 's-noapp'].forEach(s => { $(s).hidden = s !== id; }); }

  /** the first try is a plain request; for ngrok (its free plan answers browser requests with a warning page) it is asked again with the header that skips that page */
  async function ping(url, ms) {
    for (const skip of /ngrok/i.test(url) ? [false, true] : [false]) {
      const ac = typeof AbortController === 'function' ? new AbortController() : null;
      const to = setTimeout(() => { if (ac) ac.abort(); }, ms || 7000);
      try {
        const opt = { cache: 'no-store', credentials: 'omit', signal: ac ? ac.signal : undefined };
        if (skip) opt.headers = { 'ngrok-skip-browser-warning': '1' };
        const r = await fetch(url + '/app/ping', opt);
        const j = await r.json();
        if (r.ok && j && j.app === 'rofpalys') return j;
      } catch (e) { /* try again with the header */ } finally { clearTimeout(to); }
    }
    return null;
  }
  /** the server tells the address of the other phone too (public https ones only): keep them */
  function learn(j) {
    (Array.isArray(j.servers) ? j.servers : []).forEach(x => { const u = x && typeof x.url === 'string' ? normalize(x.url) : ''; if (u && u.indexOf('https://') === 0 && u !== server && servers.indexOf(u) < 0 && servers.length < MAXS - 1) servers.push(u); });
  }
  function openServer() {
    const shell = store.kind === 'windows' && !store.dev ? '&shell=' + encodeURIComponent(location.origin + '/') : '';
    location.replace(server + '/?app=' + store.kind + shell);
  }
  /* ---------------------------------------------------------------- the newest address, from GitHub */
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  async function getJson(url, ms) {
    const ac = typeof AbortController === 'function' ? new AbortController() : null;
    const to = setTimeout(() => { if (ac) ac.abort(); }, ms || 7000);
    try { const r = await fetch(url, { cache: 'no-store', credentials: 'omit', signal: ac ? ac.signal : undefined }); if (!r.ok) return null; return await r.json(); } catch (e) { return null; } finally { clearTimeout(to); }
  }
  /** server.json -> { servers: [https addresses], web, updated } | null.  Only https addresses are taken (a public file must never point the app into a local network). */
  function parsePointer(j) {
    if (!j || typeof j !== 'object') return null;
    const list = [];
    const add = x => { const u = typeof x === 'string' ? normalize(x) : ''; if (u && u.indexOf('https://') === 0 && list.indexOf(u) < 0 && list.length < MAXS) list.push(u); };
    (Array.isArray(j.servers) ? j.servers : []).forEach(add);
    const web = typeof j.web === 'string' ? normalize(j.web) : '';
    const stamp = [j.updated_1, j.updated_2, j.updated].filter(x => typeof x === 'string' && x.length < 40).sort().pop() || '';
    return { servers: list, web: web.indexOf('https://') === 0 ? web : '', updated: stamp };
  }
  /** the same file through the GitHub API (always fresh; the file comes base64-coded) */
  function fromApi(j) {
    try { const bin = atob(String(j.content || '').replace(/\s+/g, '')); const txt = typeof TextDecoder === 'function' ? new TextDecoder().decode(Uint8Array.from(bin, c => c.charCodeAt(0))) : bin; return JSON.parse(txt); } catch (e) { return null; }
  }
  /** raw.githubusercontent.com (a changing ?t= makes it skip its 5 minute cache); when that does not answer, the API. both = the person pressed Update: ask both and take the newer */
  async function pullPointer(both) {
    if (!repo) return gh;
    if (!both && gh.ok && Date.now() - gh.t < 4000) return gh;
    const raw = () => getJson('https://raw.githubusercontent.com/' + repo + '/HEAD/server.json?t=' + Date.now(), 7000);
    const api = async () => { const j = await getJson('https://api.github.com/repos/' + repo + '/contents/server.json', 7000); return j ? fromApi(j) : null; };
    let a = null, b = null;
    if (both) { [a, b] = await Promise.all([raw(), api()]); } else { a = await raw(); if (!parsePointer(a)) b = await api(); }
    const pa = parsePointer(a), pb = parsePointer(b);
    const best = pa && pb ? (pb.updated > pa.updated ? pb : pa) : (pa || pb);
    gh = best ? Object.assign({ ok: true, t: Date.now() }, best) : { ok: false, servers: gh.servers, web: gh.web, updated: gh.updated, t: Date.now() };
    return gh;
  }
  /** manual = the person pressed Update */
  async function check(first, manual) {
    clearTimeout(timer); const my = ++runId;
    if (first) { show('s-check'); paintText(); }
    $('d-off').classList.add('busy');
    const prev = normalize(cfg.server || '');
    let fresh = null;
    if (useGh()) { fresh = await pullPointer(!!manual); if (my !== runId) return; }
    const list = [];                                                 // GitHub's address(es) first, then what the app knew, then what was built in
    const add = u => { if (u && list.indexOf(u) < 0 && list.length < 6) list.push(u); };
    if (fresh) fresh.servers.forEach(add);
    candidates().forEach(add);
    if (!cfg.custom) builtin.forEach(add);
    const res = await Promise.all(list.map(u => ping(u, list.length > 1 ? 5000 : 7000)));      // all at once: a dead address does not make the others wait
    if (my !== runId) return;
    let noapp = '';
    for (let i = 0; i < list.length; i++) {
      const j = res[i], u = list[i];
      if (j && j.apk) {
        const viaGh = !!(fresh && fresh.ok && fresh.servers.indexOf(u) >= 0);
        const changed = !!(viaGh && prev && prev !== u);
        server = u; servers = viaGh ? fresh.servers.filter(x => x !== u) : servers.filter(x => x !== u);   // GitHub is the truth: the old quick addresses are forgotten
        learn(j); await save();
        if (changed) { show('s-check'); $('t-check').textContent = T('updated'); await sleep(1100); if (my !== runId) return; $('t-check').textContent = T('check'); }
        openServer(); return;
      }
      if (j && !j.apk && !noapp) noapp = u;
    }
    if (noapp) { server = noapp; show('s-noapp'); paintText(); timer = setTimeout(() => check(false), 6000); return; }
    show('s-off'); paintText(); $('d-off').classList.remove('busy');
    timer = setTimeout(() => check(false), useGh() ? 7000 : 5000);
  }
  function connectScreen(canCancel) {
    clearTimeout(timer); runId++;
    show('s-connect'); paintText();
    $('in-url').value = candidates().join(' '); $('e-connect').textContent = ''; $('b-cancel').hidden = !canCancel;
    setTimeout(() => { try { $('in-url').focus(); $('in-url').select(); } catch (e) { /* ignore */ } }, 80);
  }
  async function save() { servers = servers.filter(u => u !== server); cfg = Object.assign({}, cfg, { server, servers, lang }); await writeConfig(cfg); }

  /* ---------------------------------------------------------------- wiring */
  $('f-connect').addEventListener('submit', async e => {
    e.preventDefault();
    const many = parseMany($('in-url').value);
    if (!many.length) { $('e-connect').textContent = T('bad'); return; }
    cfg.custom = true;                                             // typed by the person: it wins over the built-in address
    server = many[0]; servers = many.slice(1); await save(); check(true);
  });
  $('b-builtin').addEventListener('click', async () => { cfg.custom = false; server = builtin[0] || ''; servers = builtin.slice(1); await save(); check(true); });
  $('b-paste').addEventListener('click', async () => {
    let t = '';
    try { t = await navigator.clipboard.readText(); } catch (e) { /* no permission: the user pastes with the keyboard */ }
    if (t) { const m = parseMany(t); $('in-url').value = m.length ? m.join(' ') : t.trim(); $('e-connect').textContent = ''; }
    $('in-url').focus();
  });
  $('b-cancel').addEventListener('click', () => { if (server) check(true); });
  $('b-retry').addEventListener('click', () => { $('d-off').classList.add('busy'); check(false, true); });
  $('b-nretry').addEventListener('click', () => check(true, true));
  $('b-change').addEventListener('click', () => connectScreen(!!server));
  $('b-nchange').addEventListener('click', () => connectScreen(!!server));
  Object.keys(LANGS).forEach(l => $('lang').appendChild(Object.assign(document.createElement('button'), { type: 'button', textContent: LANGS[l], onclick: async () => { lang = l; paintText(); await save(); } })));
  Array.from($('lang').children).forEach((b, i) => { b.dataset.l = Object.keys(LANGS)[i]; });

  (async function boot() {
    cfg = await readConfig();
    lang = LANGS[cfg.lang] ? cfg.lang : 'en';                        // English by default
    server = normalize(cfg.server || '');
    servers = parseMany(Array.isArray(cfg.servers) ? cfg.servers.join(' ') : '').filter(u => u !== server);
    if (builtin.length && !cfg.custom && !repo) {                    // no GitHub to ask: the built-in address(es) first; what the server taught us (the other phone) after them
      const learned = servers.concat(server ? [server] : []).filter(u => builtin.indexOf(u) < 0);
      server = builtin[0]; servers = builtin.slice(1).concat(learned).slice(0, MAXS - 1);
    }
    const h = location.hash || '';
    const link = /^#connect=(.+)$/.exec(h);
    if (link) { let v = ''; try { v = normalize(decodeURIComponent(link[1])); } catch (e) { /* bad link */ } if (v) { cfg.custom = true; server = v; await save(); } history.replaceState(null, '', location.pathname); check(true); return; }
    if (h === '#retry' && (server || useGh())) { history.replaceState(null, '', location.pathname); check(true); return; }
    if (h === '#change' || (!server && !useGh() && !builtin.length)) { history.replaceState(null, '', location.pathname); connectScreen(!!server); return; }
    check(true);
  })();
  window.RofpalysShell = { normalize, parseMany, parsePointer };
})();
