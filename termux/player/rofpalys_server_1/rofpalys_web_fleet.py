# -*- coding: utf-8 -*-
# Rofpalys Server - the two servers (phone A and phone B) that find each other, show their songs together and keep the accounts / profiles the same
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""Two phones, two servers, one music site.

    rofpalys server 1                      phone A   (rofpalys_server_1)
    rofpalys server 2                      phone B   (rofpalys_server_2, the 2nd / backup server)
    rofpalys server key                    the LINK KEY of this server (shown in the banner too)
    rofpalys server add ADDRESS [KEY]      put the address of the other server in this one (the key is only needed the first time)
    rofpalys server remove                 forget the other server

* BOTH servers are on  -> each one shows the songs of BOTH phones (the other phone's songs are streamed through the server you opened).
* ONE server is on     -> only the songs of that phone.
* A server that was off comes back  -> the two find each other again by themselves; when an address changed (a quick tunnel has a new address every run), run
  `rofpalys server add NEW-ADDRESS` on ONE of the phones: both learn both addresses (the key is not asked again - the two remember each other).
* Accounts (name, password hash) and profiles (favourites, playlists, settings) are copied between the two servers (newest change wins), so one login works on both.
  Chat is NOT copied: it stays on the server where it was written.

How the two trust each other: the first time, the LINK KEY (16 characters, shown in the banner of the server that is added) proves that you own both phones; it is never sent over the
network - both sides prove they know it, and a shared secret is derived from it. From then on every call between the servers carries an HMAC signature (shared secret + method +
path + time + body hash); a call without it, with a wrong one or an old one is refused. Without the key nobody can pair with a server. On plain http (same Wi-Fi) the copy of accounts
is not encrypted - over the https tunnel it is."""
import gzip
import hashlib
import hmac
import http.client
import json
import os
import re
import secrets
import socket
import ssl
import tempfile
import threading
import time
from urllib.parse import quote, urlencode, urlsplit

import rofpalys_web_config as CF
import rofpalys_web_role as RL

FILE = os.path.join(CF.CONFIG_DIR, "peers.json")
KEY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
URL_RE = re.compile(r"^https?://[A-Za-z0-9.\-]{1,200}(:\d{1,5})?$")
ID_RE = re.compile(r"^[0-9a-f]{12}$")
POLL_S = 8.0                                                 # how often the two servers look at each other
SKEW = 150                                                   # seconds of clock difference that are accepted on a signed call
MAX_JSON = 40 * 1024 * 1024
KINDS = ("stream", "cover", "lyrics", "convert", "download", "lyrtrans")


class PeerError(Exception):
    pass


# ---------------------------------------------------------------------------------------------------- small helpers
def new_key():
    s = "".join(secrets.choice(KEY_ALPHABET) for _ in range(16))
    return "-".join(s[i:i + 4] for i in range(0, 16, 4))


def norm_key(text):
    return re.sub(r"[\s\-_.]", "", str(text or "")).upper()


def clean_url(u):
    """https://name  |  http://ip:port  ->  without a trailing slash / path; '' when it is not an address."""
    u = str(u or "").strip()
    sp = urlsplit(u)
    if sp.scheme not in ("http", "https") or not sp.hostname:
        return ""
    out = "%s://%s%s" % (sp.scheme, sp.hostname.lower(), (":%d" % sp.port) if sp.port else "")
    return out if URL_RE.match(out) else ""


def split_address(text):
    """'https://x.trycloudflare.com#ABCD-EFGH-...'  ->  (url, key)   (the key may be missing)."""
    text = str(text or "").strip()
    url, _, key = text.partition("#")
    return clean_url(url), norm_key(key)


def _mac(secret, *parts):
    key = secret if isinstance(secret, bytes) else str(secret).encode("utf-8")
    return hmac.new(key, "\n".join(str(p) for p in parts).encode("utf-8"), hashlib.sha256).hexdigest()


def _atomic_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".peers-", dir=os.path.dirname(path))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    try:
        os.chmod(tmp, 0o600)                                 # the secret between the two servers: yours only
    except OSError:
        pass
    os.replace(tmp, path)


def _hash_map(*maps):
    h = hashlib.sha1()
    for m in maps:
        for k in sorted(m or {}):
            h.update(("%s=%s;" % (k, m[k])).encode("ascii", "replace"))
        h.update(b"|")
    return h.hexdigest()[:16]


class Fleet:
    """The other server: who it is, where it is, whether it answers, its songs. `app` may be None (the command line: rofpalys server add ...)."""

    def __init__(self, app=None, log=None, path=None):
        self.app = app
        self.log = log or (lambda *a: None)
        self.path = path or FILE
        self.lock = threading.RLock()
        self.data = {"v": 1, "id": "", "key": "", "peers": {}}
        self._mt = None
        self.rt = {}                                         # peer id -> runtime state (not saved)
        self.ver = 0                                         # grows whenever the songs / the online state of the other server change
        self._stop = threading.Event()
        self._wake = threading.Event()
        self.own_fn = lambda: ""                             # -> the address of THIS server (set by the server)
        self.version = ""
        self.pair_fails = []                                 # timestamps of wrong keys (slows a guess down)
        self.load()

    # ------------------------------------------------------------------------------------------ storage
    def _stamp(self):
        try:
            return os.stat(self.path).st_mtime_ns
        except OSError:
            return None

    def load(self):
        with self.lock:
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
            except (OSError, ValueError):
                raw = {}
            d = {"v": 1, "id": "", "key": "", "peers": {}}
            if isinstance(raw, dict):
                if isinstance(raw.get("id"), str) and ID_RE.match(raw["id"]):
                    d["id"] = raw["id"]
                if isinstance(raw.get("key"), str) and len(norm_key(raw["key"])) == 16:
                    d["key"] = raw["key"]
                for pid, p in (raw.get("peers") or {}).items() if isinstance(raw.get("peers"), dict) else []:
                    if ID_RE.match(str(pid)) and isinstance(p, dict) and re.fullmatch(r"[0-9a-f]{64}", str(p.get("secret", ""))):
                        d["peers"][pid] = {"name": str(p.get("name") or "")[:40], "role": int(p.get("role") or 0) if str(p.get("role") or "0").isdigit() else 0,
                                           "url": clean_url(p.get("url")), "secret": p["secret"], "added": bool(p.get("added")), "since": int(p.get("since") or 0)}
            changed = False
            if not d["id"]:
                d["id"], changed = secrets.token_hex(6), True
            if not d["key"]:
                d["key"], changed = new_key(), True
            self.data = d
            self._mt = self._stamp()
            if changed:
                self._save()

    def _save(self):
        try:
            _atomic_json(self.path, self.data)
            self._mt = self._stamp()
            return True
        except OSError as e:
            self.log("peers: could not save: %r" % (e,))
            return False

    def sync_file(self):
        """The command line (rofpalys server add) changed the file while we run."""
        if self._stamp() != self._mt:
            self.load()
            self.bump()
            self._wake.set()

    @property
    def id(self):
        return self.data["id"]

    @property
    def key(self):
        return self.data["key"]

    def new_link_key(self):
        with self.lock:
            self.data["key"] = new_key()
            self._save()
        return self.data["key"]

    def peers(self):
        with self.lock:
            return {k: dict(v) for k, v in self.data["peers"].items()}

    def bump(self):
        self.ver += 1

    # ------------------------------------------------------------------------------------------ signing
    def sign(self, secret, method, target, body=b""):
        ts = str(int(time.time()))
        return {"X-Rofpalys-Peer": self.id, "X-Rofpalys-Ts": ts, "X-Rofpalys-Sig": _mac(secret, method, target, ts, hashlib.sha256(body).hexdigest())}

    def verify(self, h):
        """A signed call from the other server -> (peer id, None) or (None, why)."""
        pid = (h.headers.get("X-Rofpalys-Peer") or "")
        ts = h.headers.get("X-Rofpalys-Ts") or ""
        sig = h.headers.get("X-Rofpalys-Sig") or ""
        with self.lock:
            peer = self.data["peers"].get(pid)
        if not peer or not ts.isdigit() or len(sig) != 64:
            return None, "unknown peer"
        if abs(time.time() - int(ts)) > SKEW:
            return None, "clock: the time of the two phones differs by more than %d s" % SKEW
        want = _mac(peer["secret"], h.command if h.command != "HEAD" else "GET", h.path, ts, hashlib.sha256(h._body or b"").hexdigest())
        if not hmac.compare_digest(want, sig):
            return None, "bad signature"
        return pid, None

    # ------------------------------------------------------------------------------------------ talking to the other server
    def _open(self, url, method, target, body=None, headers=None, secret=None, timeout=10):
        u = urlsplit(url)
        if u.scheme == "https":
            conn = http.client.HTTPSConnection(u.hostname, u.port or 443, timeout=timeout, context=ssl.create_default_context())
        else:
            conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=timeout)
        raw = b"" if body is None else json.dumps(body, separators=(",", ":")).encode("utf-8")
        hd = {"User-Agent": "RofpalysPeer/1", "Accept-Encoding": "gzip"}
        if body is not None:
            hd.update({"Content-Type": "application/json", "X-Rofpalys": "1"})
        if secret:
            hd.update(self.sign(secret, method, target, raw))
        hd.update(headers or {})
        try:
            conn.request(method, target, body=raw if body is not None else None, headers=hd)
            return conn, conn.getresponse()
        except Exception as e:
            conn.close()
            raise PeerError(str(e) or e.__class__.__name__)

    def _json(self, url, method, target, body=None, secret=None, timeout=10, headers=None):
        conn, resp = self._open(url, method, target, body, headers, secret, timeout)
        try:
            data = resp.read(MAX_JSON + 1)
            if len(data) > MAX_JSON:
                raise PeerError("answer too big")
            if resp.getheader("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
            try:
                obj = json.loads(data.decode("utf-8"))
            except ValueError:
                raise PeerError("not a rofpalys server (HTTP %d)" % resp.status)
            if resp.status != 200 or not isinstance(obj, dict) or not obj.get("ok"):
                raise PeerError(str(obj.get("error") if isinstance(obj, dict) else "") or "HTTP %d" % resp.status)
            return obj
        except (OSError, http.client.HTTPException) as e:
            raise PeerError(str(e) or e.__class__.__name__)
        finally:
            conn.close()

    def call(self, pid, method, target, body=None, timeout=10):
        with self.lock:
            peer = self.data["peers"].get(pid)
        if not peer or not peer.get("url"):
            raise PeerError("no address")
        return self._json(peer["url"], method, target, body, peer["secret"], timeout)

    # ------------------------------------------------------------------------------------------ pairing
    def hello(self, url, timeout=10):
        """Ask an address: is it a Rofpalys server, which one? (public information only)"""
        nonce = secrets.token_hex(8)
        info = self._json(url, "GET", "/peer/hello?from=%s&nonce=%s" % (self.id, nonce), timeout=timeout)
        info["_nonce"] = nonce
        return info

    def pair(self, url, key, own_url="", timeout=12):
        """The first time: address + link key of the OTHER server. -> (peer id, info). Raises PeerError with a reason that can be shown."""
        url = clean_url(url)
        k = norm_key(key)
        if not url:
            raise PeerError("that is not an address (like https://name.trycloudflare.com or http://192.168.1.5:8780)")
        info = self.hello(url, timeout)
        pid = str(info.get("id") or "")
        if not ID_RE.match(pid):
            raise PeerError("that address is not a Rofpalys server")
        if pid == self.id:
            raise PeerError("that is THIS server")
        if int(info.get("role") or 0) == RL.ROLE:
            raise PeerError("that is also a server %d: one of the two phones must run  rofpalys server %d" % (RL.ROLE, RL.OTHER_ROLE))
        with self.lock:
            known = self.data["peers"].get(pid)
        if known and not k:
            # already paired once: the other server proves that it still knows the shared secret (no key needed)
            want = _mac(known["secret"], "hello", pid, info["_nonce"])
            if not hmac.compare_digest(want, str(info.get("proof") or "")):
                raise PeerError("this address answers as the server we know, but it could not prove it - add it with its link key")
            self._set_peer(pid, url=url, name=info.get("name"), role=info.get("role"), added=True)
            # tell it our current address (a signed call)
            try:
                self._json(url, "GET", "/peer/state?u=" + quote(own_url, safe=""), secret=known["secret"], timeout=timeout)
            except PeerError:
                pass
            return pid, info
        if len(k) != 16:
            raise PeerError("this server is new to us: add its LINK KEY too (shown in its banner / rofpalys server key), like  rofpalys server add ADDRESS XXXX-XXXX-XXXX-XXXX")
        na = secrets.token_hex(16)
        body = {"id": self.id, "name": socket.gethostname()[:40], "role": RL.ROLE, "url": own_url, "na": na, "proof": _mac(k, "pair1", self.id, na)}
        res = self._json(url, "POST", "/peer/pair", body, timeout=timeout)
        nb = str(res.get("nb") or "")
        if str(res.get("id") or "") != pid or not hmac.compare_digest(_mac(k, "pair2", pid, na, nb), str(res.get("proof") or "")):
            raise PeerError("the other server could not prove that it knows the key")
        secret = _mac(k, "secret", na, nb)
        self._set_peer(pid, url=url, name=res.get("name") or info.get("name"), role=res.get("role") or info.get("role"), secret=secret, added=True)
        return pid, res

    def _set_peer(self, pid, url=None, name=None, role=None, secret=None, added=None):
        with self.lock:
            p = self.data["peers"].get(pid)
            if p is None:
                if not secret:
                    return False
                for old in list(self.data["peers"]):         # two servers only: a new partner replaces the old one
                    self.data["peers"].pop(old, None)
                    self.rt.pop(old, None)
                p = self.data["peers"][pid] = {"name": "", "role": 0, "url": "", "secret": secret, "added": False, "since": int(time.time())}
            if url is not None and clean_url(url):
                p["url"] = clean_url(url)
            if name:
                p["name"] = str(name)[:40]
            if str(role or "").isdigit():
                p["role"] = int(role)
            if secret:
                p["secret"] = secret
            if added is not None:
                p["added"] = bool(added) or p["added"]
            self._save()
        self.bump()
        self._wake.set()
        return True

    def remove(self):
        with self.lock:
            self.data["peers"].clear()
            self.rt.clear()
            self._save()
        self.bump()

    def accept_pair(self, body, ip=""):
        """The OTHER server pairs with us (it knows our link key). -> (code, json)"""
        now = time.time()
        with self.lock:
            self.pair_fails[:] = [t for t in self.pair_fails if now - t < 600]
            if len(self.pair_fails) >= 8:
                return 429, {"ok": False, "error": "too many wrong keys: wait a few minutes"}
        pid, na, proof = str(body.get("id") or ""), str(body.get("na") or ""), str(body.get("proof") or "")
        k = norm_key(self.key)
        if not ID_RE.match(pid) or not re.fullmatch(r"[0-9a-f]{32}", na) or not hmac.compare_digest(_mac(k, "pair1", pid, na), proof):
            with self.lock:
                self.pair_fails.append(now)
            time.sleep(1.0)
            return 403, {"ok": False, "error": "wrong key"}
        if pid == self.id:
            return 400, {"ok": False, "error": "that is this server"}
        if int(body.get("role") or 0) == RL.ROLE:
            return 400, {"ok": False, "error": "both are server %d" % RL.ROLE}
        nb = secrets.token_hex(16)
        secret = _mac(k, "secret", na, nb)
        self._set_peer(pid, url=clean_url(body.get("url")), name=str(body.get("name") or "")[:40], role=body.get("role"), secret=secret)
        self.log("paired with server %s (%s)" % (body.get("role"), str(body.get("name") or "")[:40]))
        return 200, {"ok": True, "id": self.id, "name": socket.gethostname()[:40], "role": RL.ROLE, "nb": nb, "proof": _mac(k, "pair2", self.id, na, nb), "url": self.own_fn()}

    # ------------------------------------------------------------------------------------------ the loop
    def start(self):
        threading.Thread(target=self._loop, name="web-fleet", daemon=True).start()

    def close(self):
        self._stop.set()
        self._wake.set()

    def kick(self):
        self._wake.set()

    def _loop(self):
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as e:                           # never kill the loop
                self.log("fleet: %r" % (e,))
            self._wake.wait(POLL_S)
            self._wake.clear()

    def tick(self):
        self.sync_file()
        for pid in list(self.peers()):
            self.poll(pid)

    def _rt(self, pid):
        return self.rt.setdefault(pid, {"alive": False, "fails": 0, "songs": [], "by_id": {}, "lver": None, "count": 0, "err": "", "since": 0, "last": 0})

    def poll(self, pid):
        """One look at the other server: alive? new songs? newer accounts / profiles?"""
        peer = self.peers().get(pid)
        rt = self._rt(pid)
        if not peer:
            return
        if not peer["url"]:
            rt["err"] = "no address yet"
            return
        own = self.own_fn()
        try:
            st = self.call(pid, "GET", "/peer/state" + (("?u=" + quote(own, safe="")) if own else ""), timeout=6)
            if st.get("id") != pid:
                raise PeerError("another server answers on that address")
        except PeerError as e:
            rt["err"] = str(e)
            rt["fails"] += 1
            if rt["alive"] and rt["fails"] >= 2:
                rt["alive"] = False
                rt["songs"], rt["by_id"], rt["lver"] = [], {}, None
                self.bump()
                self.log("the other server (%s) does not answer: only the songs of this phone are shown now" % (peer.get("name") or pid))
            return
        was = rt["alive"]
        rt.update(alive=True, fails=0, err="", last=time.time())
        if not was:
            rt["since"] = time.time()
            self.bump()
            self.log("the other server (%s) is online: its songs are shown together with ours" % (peer.get("name") or pid))
        if st.get("name") != peer.get("name") or st.get("role") != peer.get("role"):
            self._set_peer(pid, name=st.get("name"), role=st.get("role"))
        if rt["lver"] != st.get("lver") or not rt["by_id"] and st.get("count"):
            lib = self.call(pid, "GET", "/peer/library", timeout=30)
            songs = []
            role = int(lib.get("role") or peer.get("role") or 0)
            for s in lib.get("songs") or []:
                if isinstance(s, dict) and ID_RE.match(str(s.get("id", ""))):
                    s = dict(s)
                    s.pop("_path", None)
                    s["srv"] = role
                    songs.append(s)
            rt["songs"], rt["by_id"], rt["lver"], rt["count"] = songs, {s["id"]: s for s in songs}, st.get("lver"), len(songs)
            self.bump()
        rt["count"] = st.get("count", rt["count"])
        try:
            self.replicate(pid, st)
        except PeerError as e:
            self.log("copy accounts/profiles: %s" % e)

    def poll_now(self, seconds=5.0):
        """Used by the banner: look once, right now (the loop starts a moment later)."""
        t0 = time.time()
        for pid in list(self.peers()):
            if time.time() - t0 < seconds:
                try:
                    self.poll(pid)
                except Exception as e:
                    self.log("fleet: %r" % (e,))

    # ------------------------------------------------------------------------------------------ copying accounts / profiles
    def local_digest(self):
        a = self.app
        acc = a.accounts.digest() if a is not None and a.accounts is not None else {"acc": {}, "tomb": {}}
        prof = a.profiles.digest() if a is not None else {}
        return {"acc": acc["acc"], "tomb": acc["tomb"], "prof": prof}

    def local_hash(self):
        d = self.local_digest()
        return _hash_map(d["acc"], d["tomb"], d["prof"])

    def replicate(self, pid, st):
        a = self.app
        if a is None or st.get("sync") is None or st.get("sync") == self.local_hash():
            return
        for _ in range(6):                                   # big first copy: a few rounds
            dg = self.call(pid, "GET", "/peer/sync/digest", timeout=20)
            mine = self.local_digest()
            tomb = {k: int(v) for k, v in (dg.get("tomb") or {}).items() if ID_RE.match(k)}
            need_acc = [k for k, r in (dg.get("acc") or {}).items() if ID_RE.match(k) and int(r) > max(mine["acc"].get(k, 0), mine["tomb"].get(k, 0))][:100]
            need_prof = [k for k, r in (dg.get("prof") or {}).items() if ID_RE.match(k) and int(r) > mine["prof"].get(k, 0) and int(r) > mine["tomb"].get(k, 0)][:100]
            res = {}
            if need_acc or need_prof:
                res = self.call(pid, "POST", "/peer/sync/get", {"acc": need_acc, "prof": need_prof}, timeout=30)
            if a.accounts is not None:
                changed, deleted = a.accounts.apply_remote(res.get("acc") or {}, tomb)
                for aid in deleted:
                    a.profiles.forget(aid)
                    if a.chat is not None:
                        a.chat.forget(aid)
                if changed or deleted:
                    self.log("accounts copied from the other server: %d new/changed, %d deleted" % (len(changed), len(deleted)))
            dead = a.accounts.digest()["tomb"] if a.accounts is not None else {}
            n = 0
            for uid, rec in (res.get("prof") or {}).items():
                if ID_RE.match(uid) and dead.get(uid, 0) < int(rec.get("rev") or 0) and a.profiles.apply_remote(uid, rec):
                    n += 1
            if n:
                self.log("profiles copied from the other server: %d" % n)
            if len(need_acc) < 100 and len(need_prof) < 100:
                return

    # ------------------------------------------------------------------------------------------ what the server asks
    def alive(self):
        return [pid for pid in self.peers() if self.rt.get(pid, {}).get("alive")]

    def listing(self):
        """Songs of the other server (when it is online), each with srv = its number."""
        out = []
        for pid in self.alive():
            out += self.rt[pid]["songs"]
        return out

    def peer_count(self):
        return sum(len(self.rt[pid]["songs"]) for pid in self.alive())

    def song(self, sid):
        for pid in self.alive():
            s = self.rt[pid]["by_id"].get(sid)
            if s:
                return s
        return None

    def owner(self, sid):
        for pid in self.alive():
            if sid in self.rt[pid]["by_id"]:
                return pid
        return None

    def servers(self, own_url, local_count, public_only=False):
        """[{role, name, url, self, online, songs}]  for the page and for the apps (they remember both addresses and try the other when one does not answer)."""
        out = [{"role": RL.ROLE, "name": socket.gethostname()[:40], "url": own_url, "self": True, "online": True, "songs": local_count}]
        for pid, p in self.peers().items():
            rt = self._rt(pid)
            url = p["url"]
            if public_only and not url.startswith("https://"):
                url = ""
            out.append({"role": p["role"] or RL.OTHER_ROLE, "name": p["name"], "url": url, "self": False, "online": bool(rt["alive"]), "songs": rt.get("count", 0) if rt["alive"] else 0})
        return out

    def summary(self):
        """('none' | 'offline' | 'online', peer dict or None)"""
        ps = self.peers()
        if not ps:
            return "none", None
        pid, p = next(iter(ps.items()))
        return ("online" if self._rt(pid)["alive"] else "offline"), p

    # ------------------------------------------------------------------------------------------ proxy: a song that lives on the other phone
    def proxy(self, h, kind, sid, q):
        """Stream / cover / lyrics ... of a song of the other server through THIS server (Range works). True when it was answered."""
        pid = self.owner(sid)
        if not pid or kind not in KINDS:
            return False
        peer = self.peers().get(pid)
        target = "/peer/call/%s/%s" % (kind, sid) + (("?" + urlencode(q)) if q else "")
        fwd = {}
        for k in ("Range", "If-Range", "If-None-Match", "If-Modified-Since"):
            if h.headers.get(k):
                fwd[k] = h.headers[k]
        try:
            conn, resp = self._open(peer["url"], "GET" if h.command == "HEAD" else h.command, target, None, dict(fwd, **{"Accept-Encoding": "identity"}), peer["secret"], timeout=60)
        except PeerError:
            h.send_error_json(502, "the other server does not answer")
            return True
        try:
            h.send_response(resp.status)
            has_len = False
            for k in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges", "ETag", "Last-Modified", "Cache-Control", "Content-Disposition"):
                v = resp.getheader(k)
                if v:
                    h.send_header(k, v)
                    has_len = has_len or k == "Content-Length"
            if not has_len:
                h.close_connection = True
            h.end_headers()
            if h.command != "HEAD" and resp.status not in (204, 304):
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    h.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError, OSError, http.client.HTTPException):
            h.close_connection = True
        finally:
            conn.close()
        return True

    # ------------------------------------------------------------------------------------------ /peer/...   (called by the request handler)
    def handle(self, h, name, q):
        a = self.app
        try:
            if name == "hello" and h.command in ("GET", "HEAD"):
                out = {"ok": True, "app": "rofpalys", "id": self.id, "name": socket.gethostname()[:40], "role": RL.ROLE, "version": self.version}
                frm, nonce = q.get("from", ""), q.get("nonce", "")
                peer = self.peers().get(frm)
                if peer and re.fullmatch(r"[0-9a-f]{16}", nonce):
                    out["proof"] = _mac(peer["secret"], "hello", self.id, nonce)
                return h.send_json(out)
            if name == "pair" and h.command == "POST":
                body = h.read_json()
                if body is None:
                    return
                code, out = self.accept_pair(body, h.client_ip())
                return h.send_json(out, code)
            pid, why = self.verify(h)                        # everything below: only the other server, signed
            if not pid:
                return h.send_error_json(401, why or "peer")
            if name == "state":
                u = clean_url(q.get("u"))
                if u:
                    cur = self.peers().get(pid)
                    if cur and cur["url"] != u:
                        self.log("the other server has a new address: %s" % u)
                        self._set_peer(pid, url=u)
                        self._rt(pid)["fails"] = 0
                        self._wake.set()
                st = a.lib.status()
                return h.send_json({"ok": True, "id": self.id, "name": socket.gethostname()[:40], "role": RL.ROLE, "version": self.version, "lver": st["version"],
                                    "count": st["count"], "scanning": st["scanning"], "sync": self.local_hash()})
            if name == "library":
                body = json.dumps({"ok": True, "role": RL.ROLE, "songs": a.lib.listing()}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                if "gzip" in (h.headers.get("Accept-Encoding") or ""):
                    return h.send_bytes(200, gzip.compress(body, 5), "application/json; charset=utf-8", cache="no-store", gz=True)
                return h.send_bytes(200, body, "application/json; charset=utf-8")
            if name == "sync/digest":
                return h.send_json(dict(self.local_digest(), ok=True))
            if name == "sync/get" and h.command == "POST":
                body = h.read_json() or {}
                ids = [x for x in (body.get("acc") or [])[:200] if isinstance(x, str) and ID_RE.match(x)]
                uids = [x for x in (body.get("prof") or [])[:200] if isinstance(x, str) and ID_RE.match(x)]
                out = {"ok": True, "acc": a.accounts.export(ids) if a.accounts is not None else {}, "prof": {u: a.profiles.export(u) for u in uids}}
                out["prof"] = {u: r for u, r in out["prof"].items() if r}
                return h.send_json(out)
            mm = re.fullmatch(r"call/([a-z]+)/([0-9a-f]{12})", name)
            if mm and mm.group(1) in KINDS and h.command in ("GET", "HEAD"):
                if mm.group(1) == "lyrtrans":
                    return h.send_json(dict(a.lyrics.translated(mm.group(2), q.get("to", "")), ok=True))
                return h.song_call(mm.group(1), mm.group(2), q, local_only=True)
            return h.send_error_json(404, "unknown call")
        except PeerError as e:
            return h.send_error_json(502, str(e))

# END-OF-FILE rofpalys_web_fleet.py
