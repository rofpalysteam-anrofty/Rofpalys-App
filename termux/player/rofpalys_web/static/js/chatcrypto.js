/* Rofpalys Web - the lock of Rofpalys Chat: end-to-end encryption with the browser's own Web Crypto (no library, nothing downloaded)
   Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later

   HOW IT WORKS (the words never leave your device unlocked)
   * Every account has ONE key pair (ECDH P-256). The public half is on the server (everybody may know it). The private half is created on your device and goes to the server
     only inside a VAULT: PBKDF2-SHA256 (600 000 rounds) of your vault passphrase -> AES-256-GCM. The server can not open the vault: it does not know the passphrase.
     A second device downloads the vault and opens it with the same passphrase. After that the key sits in this browser's IndexedDB as a key that can not be exported.
   * One message: a fresh random message key K locks the words (AES-256-GCM, bound to the chat and the sender). K is then locked once per person in the chat (and once for the
     sender, so the sender's other devices can read it too): a fresh ephemeral key + the sender's own key agree on a secret with each person's public key (ECDH, HKDF-SHA256),
     and that secret locks K (AES-256-GCM). Using the sender's own key as well means the server can not forge a message in someone's name.
   * The server stores and passes on only: iv, locked words, locked keys. It sees who writes to whom and when, and the size - never the words.
   * Public keys are pinned on first sight (TOFU). When a friend's key changes later (a reset, or somebody in the middle), the page says so and asks you before it trusts the new key.
     "Safety number": both of you can compare six groups of digits on two screens to be sure that nobody replaced a key.
   NOT included on purpose (kept simple): forward secrecy per message, deleting messages on other devices, hiding who talks to whom. The server owner can see the metadata.
   Web Crypto exists only on a secure page: https (the tunnel) or http://localhost / 127.0.0.1. On plain http over Wi-Fi (--lan) the chat says so and stays closed. */
(function () {
  'use strict';
  const RW = window.RW;
  const subtle = (window.crypto && window.crypto.subtle) || null;
  const enc = new TextEncoder(), dec = new TextDecoder();
  const ITER = 600000;
  const EC = { name: 'ECDH', namedCurve: 'P-256' };

  const b64 = u8 => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
  const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const rand = n => crypto.getRandomValues(new Uint8Array(n));
  const cat = (a, b) => { const o = new Uint8Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
  const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);

  /* ---- a tiny key-value store in IndexedDB (the unlocked key, the pinned public keys); in memory only when IndexedDB is not allowed */
  const mem = new Map();
  let dbp = null;
  const db = () => dbp || (dbp = new Promise((res, rej) => { try { const r = indexedDB.open('rofpalys-chat', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); } catch (e) { rej(e); } }));
  const kv = {
    async get(k) { try { const d = await db(); return await new Promise((res, rej) => { const q = d.transaction('kv').objectStore('kv').get(k); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); }); } catch (e) { return mem.get(k); } },
    async set(k, v) { mem.set(k, v); try { const d = await db(); await new Promise((res, rej) => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').put(v, k); t.oncomplete = res; t.onerror = () => rej(t.error); }); } catch (e) { /* memory only */ } },
    async del(k) { mem.delete(k); try { const d = await db(); await new Promise((res, rej) => { const t = d.transaction('kv', 'readwrite'); t.objectStore('kv').delete(k); t.oncomplete = res; t.onerror = () => rej(t.error); }); } catch (e) { /* */ } },
  };

  const cc = RW.cc = { available: !!subtle, me: null, peers: new Map() };

  const importPub = raw => subtle.importKey('raw', raw, EC, true, []);
  const dh = async (priv, pub) => new Uint8Array(await subtle.deriveBits({ name: 'ECDH', public: pub }, priv, 256));
  async function hkdf(ikm, info) {
    const k = await subtle.importKey('raw', ikm, 'HKDF', false, ['deriveKey']);
    return subtle.deriveKey({ name: 'HKDF', hash: 'SHA-256', salt: new Uint8Array(32), info: enc.encode(info) }, k, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  }
  async function passKey(pass, salt, iter) {
    const base = await subtle.importKey('raw', enc.encode(String(pass).normalize('NFKC')), 'PBKDF2', false, ['deriveKey']);
    return subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: iter }, base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  }
  const pubFromJwk = j => { const x = unb64(j.x.replace(/-/g, '+').replace(/_/g, '/') + '=='.slice(0, (4 - j.x.length % 4) % 4)), y = unb64(j.y.replace(/-/g, '+').replace(/_/g, '/') + '=='.slice(0, (4 - j.y.length % 4) % 4)); return cat(new Uint8Array([4]), cat(x, y)); };

  /* ---- the state of MY key on this device: 'nosecure' | 'setup' (no vault on the server yet) | 'locked' (a vault exists, not opened here) | 'ready' */
  cc.state = async function (uid) {
    if (!subtle) return { s: 'nosecure' };
    let r; try { r = await RW.api.get('/api/chat/vault'); } catch (e) { return { s: 'error' }; }
    const v = r.vault;
    if (!v) { await kv.del('key:' + uid); cc.me = null; return { s: 'setup' }; }
    const loc = await kv.get('key:' + uid);
    if (loc && loc.pub === v.pub && loc.priv) {
      cc.me = { uid, priv: loc.priv, pub: unb64(loc.pub), pubB64: loc.pub, kv: v.kv };
      cc.me.pubKey = await importPub(cc.me.pub);
      return { s: 'ready' };
    }
    cc.me = null;
    return { s: 'locked', vault: v };
  };

  async function lockWith(pass, pkcs8) {
    const salt = rand(16), iv = rand(12), key = await passKey(pass, salt, ITER);
    const ct = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv }, key, pkcs8));
    return { v: 1, kdf: 'PBKDF2-SHA256', iter: ITER, salt: b64(salt), iv: b64(iv), ct: b64(ct) };
  }
  async function keep(uid, pkcs8, pubB64, kvn) {
    const priv = await subtle.importKey('pkcs8', pkcs8, EC, false, ['deriveBits']);      // from here on: a key that can not be exported
    await kv.set('key:' + uid, { priv, pub: pubB64 });
    cc.me = { uid, priv, pub: unb64(pubB64), pubB64, kv: kvn };
    cc.me.pubKey = await importPub(cc.me.pub);
  }
  /** first time (or a reset: replace = true): make the key pair, lock the private half with the passphrase, give the vault + the public key to the server */
  cc.setup = async function (uid, pass, replace) {
    const kp = await subtle.generateKey(EC, true, ['deriveBits']);
    const pub = b64(new Uint8Array(await subtle.exportKey('raw', kp.publicKey)));
    const pkcs8 = new Uint8Array(await subtle.exportKey('pkcs8', kp.privateKey));
    const vault = await lockWith(pass, pkcs8);
    const r = await RW.api.post('/api/chat/vault', { pub, vault, replace: !!replace });
    await keep(uid, pkcs8, pub, r.kv || 1);
    cc.peers.clear();
  };
  /** a new device / after signing out: open the vault from the server with the passphrase -> true | false (wrong passphrase) */
  cc.unlock = async function (uid, pass, rec) {
    const v = rec.vault;
    let pkcs8;
    try { pkcs8 = new Uint8Array(await subtle.decrypt({ name: 'AES-GCM', iv: unb64(v.iv) }, await passKey(pass, unb64(v.salt), v.iter), unb64(v.ct))); } catch (e) { return false; }
    const tmp = await subtle.importKey('pkcs8', pkcs8, EC, true, ['deriveBits']);
    if (b64(pubFromJwk(await subtle.exportKey('jwk', tmp))) !== rec.pub) return false;    // the vault and the public key on the server must belong together
    await keep(uid, pkcs8, rec.pub, rec.kv);
    cc.peers.clear();
    return true;
  };
  /** signing out: this device forgets the key (the vault stays on the server) */
  cc.forget = async function () {
    cc.me = null; cc.peers.clear();
    try { const d = await db(); await new Promise(res => { const t = d.transaction('kv', 'readwrite'); const st = t.objectStore('kv'); st.openCursor().onsuccess = e => { const c = e.target.result; if (c) { if (String(c.key).startsWith('key:')) c.delete(); c.continue(); } }; t.oncomplete = res; t.onerror = res; }); } catch (e) { /* */ }
    Array.from(mem.keys()).filter(k => k.startsWith('key:')).forEach(k => mem.delete(k));
  };

  /* ---- other people's public keys: pinned the first time, a change is reported */
  cc.keys = async function (uids, fresh) {
    const need = Array.from(new Set(uids)).filter(u => u && (fresh || !(cc.peers.has(u) && Date.now() - cc.peers.get(u).at < 60000)));
    if (need.length) {
      const r = await RW.api.get('/api/chat/keys?uids=' + need.join(','));
      for (const u of need) {
        const k = r.keys[u];
        if (!k) { cc.peers.set(u, { at: Date.now(), none: true }); continue; }
        const pin = await kv.get('pin:' + u);
        const e = { at: Date.now(), pub: k.pub, kv: k.kv, changed: false };
        if (!pin) await kv.set('pin:' + u, { pub: k.pub }); else if (pin.pub !== k.pub) e.changed = true;
        if (!e.changed) e.key = await importPub(unb64(k.pub));
        cc.peers.set(u, e);
      }
    }
    return uids.reduce((o, u) => { o[u] = cc.peers.get(u) || { none: true }; return o; }, {});
  };
  /** the person decided to trust the new key of this friend */
  cc.accept = async function (uid) { const e = cc.peers.get(uid); if (e && e.pub) { await kv.set('pin:' + uid, { pub: e.pub }); cc.peers.delete(uid); } };
  /** six groups of five digits: the same for both people of a pair, different when any key was replaced */
  cc.safety = async function (uid, otherPubB64) {
    const a = cc.me.pubB64, b = otherPubB64, pair = a < b ? a + '|' + b : b + '|' + a;
    const h = new Uint8Array(await subtle.digest('SHA-256', enc.encode('rofpalys-safety-v1|' + pair)));
    const out = [];
    for (let i = 0; i < 6; i++) out.push(String(((h[i * 4] << 24 | h[i * 4 + 1] << 16 | h[i * 4 + 2] << 8 | h[i * 4 + 3]) >>> 0) % 100000).padStart(5, '0'));
    return out.join(' ');
  };

  /* ---- one message */
  const aadOf = (tid, sender) => enc.encode('rofpalys-chat-v1|msg|' + tid + '|' + sender);
  const infoOf = (tid, sender, rcpt) => 'rofpalys-chat-v1|wrap|' + tid + '|' + sender + '|' + rcpt;
  /** text -> the locked envelope for the people in uids (my own id must be among them). Throws 'nokey:<id>' / 'changed:<id>' when someone can not be written to. */
  cc.encrypt = async function (tid, text, uids) {
    const me = cc.me; if (!me) throw new Error('locked');
    const peers = await cc.keys(uids.filter(u => u !== me.uid), true);   // never write to a key that is up to a minute old
    const rc = [{ uid: me.uid, pub: me.pubKey }];
    for (const u of uids) { if (u === me.uid) continue; const p = peers[u]; if (p.none) throw new Error('nokey:' + u); if (p.changed) throw new Error('changed:' + u); rc.push({ uid: u, pub: p.key }); }
    const K = rand(32), iv = rand(12), aad = aadOf(tid, me.uid);
    const mk = await subtle.importKey('raw', K, 'AES-GCM', false, ['encrypt']);
    const ct = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv, additionalData: aad }, mk, enc.encode(text)));
    const keys = {};
    for (const r of rc) {
      const eph = await subtle.generateKey(EC, true, ['deriveBits']);
      const epk = new Uint8Array(await subtle.exportKey('raw', eph.publicKey));
      const secret = cat(await dh(eph.privateKey, r.pub), await dh(me.priv, r.pub));
      const wk = await hkdf(secret, infoOf(tid, me.uid, r.uid)), iv2 = rand(12);
      const w = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv: iv2, additionalData: aad }, wk, K));
      keys[r.uid] = { epk: b64(epk), iv: b64(iv2), wk: b64(w) };
    }
    return { v: 1, iv: b64(iv), ct: b64(ct), keys };
  };
  /** a message as the server gives it ({u: sender, env: {iv, ct, k}}) -> the words. Throws when it is not for me, forged, or from a changed key. */
  cc.decrypt = async function (tid, m) {
    const me = cc.me; if (!me) throw new Error('locked');
    if (!m.env || !m.env.k) throw new Error('notforme');
    let spub;
    if (m.u === me.uid) spub = me.pubKey;
    else { const p = (await cc.keys([m.u]))[m.u]; if (p.none) throw new Error('nokey:' + m.u); if (p.changed) throw new Error('changed:' + m.u); spub = p.key; }
    const k = m.env.k, epk = await importPub(unb64(k.epk));
    const secret = cat(await dh(me.priv, epk), await dh(me.priv, spub));
    const wk = await hkdf(secret, infoOf(tid, m.u, me.uid)), aad = aadOf(tid, m.u);
    const K = new Uint8Array(await subtle.decrypt({ name: 'AES-GCM', iv: unb64(k.iv), additionalData: aad }, wk, unb64(k.wk)));
    const mk = await subtle.importKey('raw', K, 'AES-GCM', false, ['decrypt']);
    return dec.decode(await subtle.decrypt({ name: 'AES-GCM', iv: unb64(m.env.iv), additionalData: aad }, mk, unb64(m.env.ct)));
  };
})();
