/* Rofpalys Web - service worker: the page (html/css/js/icons) is kept for the installed app: fresh from the phone when it answers, the saved copy when it does not; music and the library are never cached here (always from the phone). */
const CACHE = 'rofpalys-web-v14';
const SHELL = ['/', '/css/base.css', '/css/shell.css', '/css/views.css', '/css/nowplaying.css', '/css/settings.css', '/css/account.css', '/css/chat.css', '/css/studio.css', '/css/aurora.css', '/css/laut.css', '/css/perf.css', '/js/guard.js', '/js/core.js', '/js/data.js', '/js/player.js', '/js/rows.js', '/js/views.js', '/js/nowplaying.js', '/js/settings.js', '/js/account.js', '/js/fx-worklet.js', '/js/fx.js', '/js/studio.js', '/js/stats.js', '/js/chatcrypto.js', '/js/chat.js', '/js/update.js', '/js/aurora.js', '/js/app.js', '/img/icon.svg', '/manifest.webmanifest', '/img/logo-mark.svg'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).catch(() => { })); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin || u.pathname.startsWith('/api/') || u.pathname.startsWith('/app/')) return;      // the network only: music, covers, lyrics, library, /app/ping, the app downloads
  e.respondWith(caches.open(CACHE).then(async c => {
    const hit = await c.match(e.request, { ignoreSearch: false });
    // network first (a new version of the page is never mixed with old scripts); when the phone does not answer within 3.5 s, the saved copy opens the page
    const net = fetch(e.request).then(r => { if (r && r.ok) c.put(e.request, r.clone()); return r; });
    if (!hit) return net;
    return Promise.race([net.catch(() => hit), new Promise(res => setTimeout(() => res(hit), 3500))]);
  }));
});
