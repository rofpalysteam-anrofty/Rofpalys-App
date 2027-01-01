# -*- coding: utf-8 -*-
# Rofpalys Web - the web server (runs on the phone) and its command line: rofpalys web
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""A music server that lives on your phone.   rofpalys server 1   starts it (phone A uses "server 1", phone B uses "server 2"). People open its address in a browser (or in the Rofpalys
app), sign in with an ACCOUNT (an e-mail address or a phone number + a password; there is no access code), pick a song, and the sound is streamed from the phone to that browser -
the same idea as Spotify Web, only the "server" is your own phone and the songs are your own files. With TWO phones the two servers find each other and show the songs of both.

    rofpalys server 1             start (this phone only: http://127.0.0.1:8780)
    rofpalys server 1 --lan       also reachable from the same Wi-Fi / hotspot
    rofpalys server 1 --tunnel    give it a public https address (cloudflared / ngrok / your own, see: link)
    rofpalys server 1 link ...    a FIXED public address: it stays the same when the server is off and on again (ngrok / Cloudflare / your own)
    rofpalys server 1 link web ... a SEPARATE address for the web page (browsers); then the address of "link" is only for the apps (Android / Windows)
    rofpalys server 1 add ADDRESS [KEY]   put the address of the other server in this one (the key of the other server only the first time)
    rofpalys server 1 key [new]   the link key of THIS server (the other phone needs it once) / make a new one
    rofpalys server 1 servers     the two servers and whether they see each other        |  remove: forget the other server
    rofpalys server 1 github USER/REPO   your GitHub: the download buttons of the web page go to its releases (the apps are built there)
    rofpalys server 1 publish ... the NEW address of every start goes into server.json of your GitHub by itself; the apps read it and find the server again: token | check | now | off
    rofpalys server 1 notify ...  the message "your account is now connected to this Gmail / phone number" (e-mail through your Gmail, SMS through this phone)
    rofpalys server 1 account list | add | reset | delete    the accounts (the owner makes / resets / removes them)
    rofpalys server 1 users ...   the private register "User account" (e-mail / phone, name, IP, time of sign-up), locked with 3 passwords: setup | list | show | delete | passwords
    rofpalys server 1 update [check]   load the newest files of YOUR GitHub into this server (no new APK; nobody signs out); in the app: Settings > About > Update
    rofpalys server 1 status | stop    is it running / stop it

Safe by default: only this phone, nothing without an account, the login cookie is signed + HttpOnly + SameSite=Strict, wrong passwords are slowed down, the web never sees file paths
(songs have short ids), POST needs a custom header (no cross-site forms), the Host header is checked (DNS rebinding), a strict Content-Security-Policy, no CDN, no tracking.
The two servers talk only with signed calls (rofpalys_web_fleet.py). Standard library only (Python 3.8+); ffmpeg is used when it is there (covers, tags, wma/ape/alac and "data saver" quality)."""
import gzip
import hashlib
import json
import mimetypes
import os
import posixpath
import re
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
WEB_ROOT = os.path.join(os.path.dirname(HERE), "rofpalys_web")      # the web folder (the page itself) sits next to the server folders
STATIC = os.path.join(WEB_ROOT, "static")


def _bootstrap_path():
    """Run on its own (python3 rofpalys_web_server.py): find the Rofpalys module files (rofpalys_library.py ...) next to / above this folder."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    try:
        import rofpalys_library                              # noqa: F401  (already importable: the launcher set the path)
        return
    except Exception:
        pass
    cur = os.path.dirname(HERE)
    cands = [os.environ.get("ROFPALYS_HOME")]
    for _ in range(3):
        cands.append(cur)
        try:
            cands += [os.path.join(cur, d) for d in sorted(os.listdir(cur))]
        except OSError:
            pass
        cur = os.path.dirname(cur)
    cands += [os.path.expanduser("~/.local/share/rofpalys"), os.path.join(os.environ.get("PREFIX", "/usr"), "lib", "rofpalys")]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "rofpalys_library.py")) and c not in sys.path:
            sys.path.append(c)


_bootstrap_path()
import rofpalys_web_accounts as AC                           # noqa: E402
import rofpalys_web_apps as AP                               # noqa: E402
import rofpalys_web_auth as AU                               # noqa: E402
import rofpalys_web_chat as CH                               # noqa: E402
import rofpalys_web_config as CF                             # noqa: E402
import rofpalys_web_downloads as DL                          # noqa: E402
import rofpalys_web_fleet as FL                              # noqa: E402
import rofpalys_web_library as LB                            # noqa: E402
import rofpalys_web_notify as NT                             # noqa: E402
import rofpalys_web_lyrics as LR                             # noqa: E402
import rofpalys_web_profile as PR                            # noqa: E402
import rofpalys_web_publish as PB                            # noqa: E402
import rofpalys_web_role as RL                               # noqa: E402
import rofpalys_web_update as UP                             # noqa: E402
import rofpalys_web_vault as VT                              # noqa: E402
import rofpalys_web_stream as ST                             # noqa: E402

try:
    VERSION = os.environ.get("ROFPALYS_VERSION") or "5.21.0"
except Exception:                                            # pragma: no cover
    VERSION = "5.21.0"
ID_RE = re.compile(r"^[0-9a-f]{12}$")
CMD = RL.COMMAND                                             # "rofpalys server 1" / "rofpalys server 2": what the texts tell the owner to type
MAX_BODY = 64 * 1024
TEXT_TYPES = ("text/", "application/javascript", "application/json", "image/svg+xml", "application/manifest+json")
TYPES = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8", ".mjs": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon",
         ".webmanifest": "application/manifest+json", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8", ".map": "application/json"}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; font-src 'self'; "
       "worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
LOOPBACK = ("127.0.0.1", "::1", "::ffff:127.0.0.1")
PIDFILE = os.path.join(CF.CONFIG_DIR, "web.pid")


_print = print


def print(*args, **kw):                                      # noqa: A001   (every text for the owner names this server's own command)
    _print(*[a.replace("rofpalys web", CMD) if isinstance(a, str) else a for a in args], **kw)


def log(msg):
    sys.stderr.write("%s  %s\n" % (time.strftime("%H:%M:%S"), msg))
    sys.stderr.flush()


class App:
    """Everything the request handlers share."""

    def __init__(self, cfg, folders=(), verbose=False, apk=True):
        self.cfg = cfg
        self.verbose = verbose
        self.apk = True                                      # since 5.18 the accounts, the /app calls and the download place are always on ("+apk" is accepted and does nothing)
        self.auth = AU.Auth(cfg)
        self.accounts = AC.Accounts(cfg, log)
        self.chat = CH.Chat(self.accounts, log)
        self.notify = NT.Notifier(log)
        self.vault = VT.Vault(log)                           # the private register "User account": the server can only WRITE to it (rofpalys_web_vault.py)
        self.auth.accounts = self.accounts
        self.lib = LB.Library(folders, log)
        self.lyrics = LR.Lyrics(self.lib, log)
        self.stream = ST.Streamer(cfg, CF.CACHE_WEB, log)
        self.fleet = FL.Fleet(self, log)                     # the OTHER server (phone B / phone A): who, where, its songs
        self.fleet.version = VERSION
        self.fleet.own_fn = self.own_url
        self.profiles = PR.Profiles(self.lib, log, known=lambda sid: self.fleet.song(sid) is not None)
        self.presence = PR.Presence()
        self.allow_hosts = set(cfg.get("allow_hosts", []))
        self.started = time.time()
        self.static_cache = {}
        self.lib_cache = (None, b"", "")
        self.rescan_t = 0.0
        self.lock = threading.Lock()
        self.restart = False                                 # "Update now" / the command  update : the server restarts itself with the new files
        self.srv = None
        self.public_url = ""                                 # the SERVER address (the apps use it)
        self.web_url = (cfg.get("weblink") or {}).get("url") or ""             # the WEB address (browsers); a quick one is only known when its tunnel is up
        self.web_host = (urlsplit(self.web_url).hostname or "").lower()       # "" = one address for both
        if self.web_host:
            self.allow_hosts.add(self.web_host)
        self.publisher = PB.Publisher(RL.ROLE, lambda: DL.info(self.cfg).get("repo", ""), log)   # writes the address into server.json of the GitHub (rofpalys server N publish)
        self.port = cfg.get("port", CF.DEFAULT_PORT)
        self.lan = False
        self.hits = 0

    def start(self):
        self.lib.start()
        self.fleet.start()

    def request_restart(self):
        """Stop serving in a moment (the answer to the page goes out first); cmd_start then starts the same command line again."""
        self.restart = True

        def go():
            time.sleep(1.5)
            if self.srv is not None:
                self.srv.shutdown()
        threading.Thread(target=go, name="web-restart", daemon=True).start()

    def own_url(self):
        """The address the OTHER server can use to reach this one: the public (tunnel / --public-url) address, else the Wi-Fi address; '' when only this phone can open it."""
        if self.public_url:
            return self.public_url
        if self.lan:
            ips = lan_addresses()
            if ips:
                return "http://%s:%d" % (ips[0], self.port)
        return ""

    # ---- the songs of BOTH phones (when the other server is online) - the page sees one library
    def song(self, sid):
        return self.lib.song(sid) or self.fleet.song(sid)

    def merged_status(self):
        st = self.lib.status()
        n = self.fleet.peer_count()
        st["version"] = st["version"] + self.fleet.ver
        st["count"] += n
        st["indexed"] += n
        st["servers"] = 1 + len(self.fleet.alive())
        return st

    def merged_listing(self):
        return self.lib.listing() + self.fleet.listing()

    def close(self):
        self.fleet.close()
        self.lyrics.close()
        self.lib.close()
        self.profiles.close()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "RofpalysWeb"
    sys_version = ""
    timeout = 60
    app = None                                               # set by make_server()

    # ------------------------------------------------------------------ plumbing
    def log_message(self, fmt, *args):
        if self.app.verbose:
            log("%s %s" % (self.client_ip(), fmt % args))

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        if getattr(self, "_html", False):
            self.send_header("Content-Security-Policy", CSP)
        if getattr(self, "_app_cookie", False):
            self._app_cookie = False
            self.send_header("Set-Cookie", "rfp_app=1; Path=/; Max-Age=31536000; SameSite=Lax; HttpOnly" + ("; Secure" if self.is_https() else ""))
        super().end_headers()

    # ------------------------------------------------------------------ web address / server address
    def host_role(self):
        """With a separate web address ("link web"): "web" = the host of the web page, "app" = any other public name of this server (the apps' address), "any" = this phone / the Wi-Fi (everything works).
        Without a web address every host is "any" (one address for both, as before)."""
        wh = self.app.web_host
        if not wh:
            return "any"
        h = (self.headers.get("Host") or "").strip().lower()
        h = h[1:h.find("]")] if h.startswith("[") and "]" in h else (h.rsplit(":", 1)[0] if h.count(":") == 1 else h)
        if h == wh:
            return "web"
        return "app" if h in self.app.allow_hosts else "any"

    def app_client(self):
        """Is this the Rofpalys app (the Android WebView says RofpalysApp/x.y in its user agent; the shells add ?app=android|windows; the Windows window remembers it with a cookie)?
        This is a courtesy, not security: it only decides whether a BROWSER sees the app page or the short "this address is for the app" page."""
        if "RofpalysApp/" in (self.headers.get("User-Agent") or ""):
            return True
        if parse_qs(urlsplit(self.path).query).get("app", [""])[0] in ("android", "windows"):
            return True
        return "rfp_app=1" in (self.headers.get("Cookie") or "")

    def landing(self):
        """What a browser gets at the SERVER address: a few words and a way to the web address / the app downloads."""
        web = self.app.web_url or ""
        lang = "id" if (self.headers.get("Accept-Language") or "").lower().startswith("id") else "en"
        t = {"en": ("This address is for the Rofpalys app", "It is the address of a Rofpalys server: the Android and Windows apps connect straight to it. To listen in a browser, use the web address.",
                    "Open Rofpalys Web", "Get the app"),
             "id": ("Alamat ini untuk app Rofpalys", "Ini alamat server Rofpalys: app Android dan Windows langsung tersambung ke sini. Untuk mendengarkan lewat browser, pakai alamat web.",
                    "Buka Rofpalys Web", "Unduh app")}[lang]
        esc = lambda x: x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")   # noqa: E731
        btn = ('<a class="b p" href="%s/">%s</a><a class="b" href="%s/#/app">%s</a>' % (esc(web), t[2], esc(web), t[3])) if web else ""
        page = ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
                '<meta name="theme-color" content="#070812"><title>Rofpalys</title><style>'
                'html,body{height:100%%;margin:0;background:#070812;color:#eef0ff;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}'
                'body{display:grid;place-items:center;padding:16px;box-sizing:border-box;background:radial-gradient(60%% 50%% at 25%% 20%%,#2b3a8a99,transparent 70%%),radial-gradient(50%% 50%% at 80%% 80%%,#6a2a8a77,transparent 70%%),#070812}'
                'main{max-width:420px;padding:32px 28px;border-radius:32px;background:rgba(20,22,38,.6);border:1px solid rgba(255,255,255,.12);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);text-align:center}'
                'i{display:block;width:56px;height:56px;margin:0 auto 18px;border-radius:50%%;background:conic-gradient(from 200deg,#8aa4ff,#b48aff,#2ad18c,#8aa4ff)}'
                'h1{font-size:22px;margin:0 0 10px}p{margin:0 0 22px;color:#b9bedc}'
                '.b{display:block;margin:10px 0 0;padding:13px 18px;border-radius:999px;color:#eef0ff;text-decoration:none;border:1px solid rgba(255,255,255,.18)}'
                '.p{background:#8aa4ff;color:#070a1c;border-color:transparent;font-weight:600}'
                '</style></head><body><main><i></i><h1>%s</h1><p>%s</p>%s</main></body></html>') % (lang, esc(t[0]), esc(t[1]), btn)
        self.send_bytes(200, page.encode("utf-8"), "text/html; charset=utf-8", {"X-Robots-Tag": "noindex"})

    def send_error(self, code, message=None, explain=None):
        self.send_error_json(code, message or "error")

    def peer_is_local(self):
        return self.client_address[0] in LOOPBACK

    def client_ip(self):
        ip = self.client_address[0]
        if ip in LOOPBACK:                                   # behind a tunnel on this phone: the tunnel knows the real address
            cf = self.headers.get("CF-Connecting-IP")
            if cf and len(cf) < 64:
                return cf.strip()
            xf = self.headers.get("X-Forwarded-For")
            if xf and len(xf) < 400:
                return xf.split(",")[-1].strip()[:64]
        return ip

    def is_https(self):
        return self.peer_is_local() and (self.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower() == "https")

    def body_out(self, data):
        if self.command != "HEAD":
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError):
                self.close_connection = True

    def send_bytes(self, code, data, ctype, extra=None, cache="no-store", gz=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        if gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.body_out(data)

    def send_json(self, obj, code=200, extra=None):
        self.send_bytes(code, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), "application/json; charset=utf-8", extra)

    def send_error_json(self, code, message):
        try:
            self.send_json({"ok": False, "error": str(message).replace("rofpalys web", CMD)}, code)
        except Exception:
            self.close_connection = True

    def wants_gzip(self):
        return "gzip" in (self.headers.get("Accept-Encoding") or "")

    # ------------------------------------------------------------------ entry points
    def do_GET(self):
        self.route()

    do_HEAD = do_GET

    def do_POST(self):
        self.route()

    def do_PUT(self):
        self.send_error_json(405, "method not allowed")

    do_DELETE = do_PATCH = do_PUT

    def do_OPTIONS(self):
        """The CORS preflight of the apps: only /app/* answers it (the app shell asks /app/ping with the header ngrok-skip-browser-warning)."""
        if urlsplit(self.path).path.startswith("/app/") and AU.host_ok(self.headers.get("Host"), self.app.allow_hosts):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "ngrok-skip-browser-warning, content-type")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Access-Control-Max-Age", "600")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_error_json(405, "method not allowed")

    def route(self):
        try:
            self.app.hits += 1
            self._html = False
            self._body = b""
            sp = urlsplit(self.path)
            path, q = sp.path, {k: v[0] for k, v in parse_qs(sp.query, keep_blank_values=True).items()}
            if not AU.host_ok(self.headers.get("Host"), self.app.allow_hosts):
                return self.send_error_json(421, "unknown host name (rofpalys web --allow-host NAME)")
            if self.command == "POST":
                if not self.post_ok() or not self.read_body():
                    self.close_connection = True             # the body (if any) was not read: do not reuse this connection
                    return
            role = self.host_role()
            if role == "web" and (path.startswith("/peer/") or path in ("/app/ping", "/app/ping/")):
                return self.send_error_json(404, "this is the web address of Rofpalys: the app and the other server use the server address")
            if path.startswith("/peer/"):                    # the other server (signed calls)
                return self.app.fleet.handle(self, path[6:], q)
            if path.startswith("/api/"):
                return self.api(path[5:], q)
            if path.startswith("/app/"):
                return self.app_call(path[5:], q)
            if self.command not in ("GET", "HEAD"):
                return self.send_error_json(405, "method not allowed")
            return self.static(path)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True
        except Exception as e:                               # a bug must not kill the server
            log("error %s: %r" % (self.path[:80], e))
            try:
                self.send_error_json(500, "server error")
            except Exception:
                self.close_connection = True

    def post_ok(self):
        if self.headers.get("X-Rofpalys") != "1" or not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
            self.send_error_json(403, "bad request")
            return False
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc.lower() != (self.headers.get("Host") or "").lower():
            self.send_error_json(403, "bad origin")
            return False
        return True

    def read_body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > MAX_BODY:
            self.send_error_json(413, "too big")
            return False
        self._body = self.rfile.read(n) if n else b""
        return True

    def read_json(self):
        raw = self._body
        try:
            d = json.loads(raw.decode("utf-8")) if raw else {}
            return d if isinstance(d, dict) else {}
        except (ValueError, UnicodeDecodeError):
            self.send_error_json(400, "bad json")
            return None

    def user(self):
        """(display name, user id) of the logged-in listener, or (None, None). self.kind is "account"."""
        self.kind = None
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == AU.COOKIE:
                s = self.app.auth.read_session(v, self.app.accounts)
                if s:
                    self.kind = s[2]
                    return s[0], s[1]
        return None, None

    # ------------------------------------------------------------------ static files (the page itself: public, it holds no secret)
    def static(self, path):
        rel = posixpath.normpath(unquote(path)).lstrip("/")
        if rel in ("", "."):
            rel = "index.html"
        if ".." in rel.split("/") or "\x00" in rel or "\\" in rel:
            return self.send_error_json(404, "not found")
        full = os.path.realpath(os.path.join(STATIC, rel))
        root = os.path.realpath(STATIC)
        if not (full == root or full.startswith(root + os.sep)) or not os.path.isfile(full):
            if "." not in posixpath.basename(rel):           # a page address of the app (/artist/x): the app decides
                full = os.path.join(root, "index.html")
            else:
                return self.send_error_json(404, "not found")
        ext = os.path.splitext(full)[1].lower()
        ctype = TYPES.get(ext) or mimetypes.guess_type(full)[0] or "application/octet-stream"
        if os.path.basename(full) == "index.html" and self.host_role() == "app":      # the SERVER address: the page is for the app, a browser is sent to the web address
            if not self.app_client():
                return self.landing()
            if "rfp_app=1" not in (self.headers.get("Cookie") or ""):
                self._app_cookie = True                      # the Windows window has no ?app= after a reload: remember it
        try:
            st = os.stat(full)
        except OSError:
            return self.send_error_json(404, "not found")
        ent = self.app.static_cache.get(full)
        if not ent or ent[0] != st.st_mtime or ent[1] != st.st_size:
            with open(full, "rb") as f:
                raw = f.read()
            gz = gzip.compress(raw, 6) if (ctype.startswith(TEXT_TYPES) and len(raw) > 512) else None
            ent = (st.st_mtime, st.st_size, raw, gz, '"%s"' % hashlib.sha1(raw).hexdigest()[:16])
            self.app.static_cache[full] = ent
        _, _, raw, gz, etag = ent
        self._html = ext == ".html"
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        use_gz = gz is not None and self.wants_gzip()
        self.send_bytes(200, gz if use_gz else raw, ctype, {"ETag": etag, "Service-Worker-Allowed": "/"} if ext == ".js" else {"ETag": etag}, cache="no-cache", gz=use_gz)

    # ------------------------------------------------------------------ API
    def api(self, name, q):
        a = self.app
        m = self.command
        # --- open calls (no login yet)
        if name == "session" and m in ("GET", "HEAD"):
            nm, uid = self.user()
            out = {"ok": bool(nm), "name": nm, "version": VERSION, "host": socket.gethostname()[:40], "apk": a.apk, "cmd": CMD}
            if a.apk:
                out.update({"accounts": True, "signup": a.cfg["signup"], "kind": self.kind, "apps": AP.info(), "server_url": self.base_url(), "downloads": DL.info(a.cfg), "role": RL.ROLE,
                        "recovery": {"email": bool(a.notify.plan("email")), "sms": bool(a.notify.plan("phone"))},
                        "servers": [x for x in a.fleet.servers(a.own_url(), 0, public_only=True) if x["url"] or x["self"]]})
                if nm and self.kind == "account":
                    out["account"] = a.accounts.public(uid)
            return self.send_json(out)
        if name in ("account/register", "account/login") and m == "POST":
            return self.account_open(name[8:])
        if name in ("account/forgot", "account/reset") and m == "POST" and a.apk:
            return self.account_recover(name[8:])
        # --- everything else needs the login
        nm, uid = self.user()
        if not nm:
            return self.send_error_json(401, "login needed")
        if name.startswith("account/") and a.apk:
            return self.account_call(name[8:], nm, uid, m)
        if name.startswith("update/"):
            return self.update_call(name[7:], q, uid, m)
        if name.startswith("chat/"):
            return self.chat_call(name[5:], q, nm, uid, m)
        if name == "logout" and m == "POST":
            a.presence.leave(uid)
            return self.send_json({"ok": True}, extra={"Set-Cookie": a.auth.cookie_header("", self.is_https(), clear=True)})
        if m == "POST":
            return self.api_post(name, nm, uid)
        if name == "library":
            return self.library()
        if name == "info":
            ms = a.merged_status()
            return self.send_json({"ok": True, "version": VERSION, "host": socket.gethostname()[:40], "songs": ms["count"], "libv": ms["version"], "scanning": a.lib.state["scanning"], "role": RL.ROLE, "servers": a.fleet.servers(a.own_url(), a.lib.status()["count"]),
                                   "stream": a.stream.info(), "download": bool(a.cfg["allow_download"]), "listeners": a.presence.count(), "uptime": int(time.time() - a.started),
                                   "lyrics": a.lyrics.available, "tags": a.lib.state["tags"], "https": self.is_https(),
                                   "apk": a.apk, "apps": AP.info() if a.apk else {}, "server_url": self.base_url() if a.apk else ""})
        if name == "profile":
            return self.send_json({"ok": True, "name": nm, "uid": uid, "profile": a.profiles.get(uid, nm)})
        if name == "lyrtrans":
            sid = q.get("sid", "")
            if ID_RE.match(sid) and not a.lib.song(sid) and a.fleet.proxy(self, "lyrtrans", sid, {"to": q.get("to", "")}):
                return
            return self.send_json(dict(a.lyrics.translated(sid, q.get("to", "")) if ID_RE.match(sid) else {"state": "none"}, ok=True))
        if name == "listeners":
            out = []
            for e in a.presence.listing(uid):
                s = a.song(e["sid"]) if e["sid"] else None
                e["title"], e["artist"] = (s["title"], s["artist"]) if s else ("", "")
                out.append(e)
            return self.send_json({"ok": True, "listeners": out})
        mm = re.match(r"^(stream|cover|lyrics|convert|download)/([0-9a-f]{12})$", name)
        if mm:
            return self.song_call(mm.group(1), mm.group(2), q)
        return self.send_error_json(404, "unknown call")

    # ------------------------------------------------------------------ app mode: accounts, ping, downloads
    def base_url(self):
        """The address the visitor used (https behind a tunnel), or the public address given with --public-url."""
        a = self.app
        if a.public_url:
            return a.public_url
        host = (self.headers.get("Host") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9.\-\[\]:]{1,200}", host):
            return ""
        return ("https://" if self.is_https() else "http://") + host

    def account_open(self, op):
        """sign up / sign in with e-mail (Gmail ...) or a phone number + password."""
        a, ip = self.app, self.client_ip()
        wait = a.auth.wait_seconds(ip)
        if wait:
            return self.send_json({"ok": False, "error": "wait", "wait": wait}, 429, {"Retry-After": str(wait)})
        d = self.read_json()
        if d is None:
            return
        ident, pw = str(d.get("ident", ""))[:120], str(d.get("password", ""))[:AC.MAX_PW + 1]
        if op == "login":
            res = a.accounts.login(ident, pw)
            if res[0] is None:
                if res[1] == "wait":
                    return self.send_json({"ok": False, "error": "wait", "wait": res[2]}, 429, {"Retry-After": str(res[2])})
                a.auth.fail(ip)
                time.sleep(0.4)
                return self.send_json({"ok": False, "error": "bad"}, 401)
            acc = res[0]
            a.auth.ok(ip)
            log("account: sign-in %s from %s" % (acc["id"], ip))
        else:
            mode = a.cfg["signup"]
            if mode == "closed":
                return self.send_json({"ok": False, "error": "closed"}, 403)
            acc, err = a.accounts.register(ident, pw, d.get("name"), ip, AU.clean_name)
            if acc is None:
                return self.send_json({"ok": False, "error": err}, 429 if err == "too_many" else 400)
            lang = str(d.get("lang") or "")[:5]
            notice = a.notify.connected(acc["kind"], acc["ident"], acc["name"], lang if lang in NT.LANGS else "en", self.base_url() if self.base_url().startswith("https://") else "")
            a.vault.add({"t": "reg", "id": acc["id"], "kind": acc["kind"], "ident": acc["ident"], "name": acc["name"], "ip": ip, "ua": self.headers.get("User-Agent", "")[:160], "lang": lang[:5], "how": "sign-up"})
        remember = d.get("remember") is not False                 # "Remember me" (default: yes); unticked = one day, session cookie
        tok = a.auth.make_account_token(acc["id"], acc.get("epoch", 1), remember)
        out = {"ok": True, "name": acc["name"], "account": a.accounts.public(acc["id"], acc)}
        if op == "register":
            out["notice"] = notice                           # "email" | "sms" | "" (nothing is set up) | "limit": what the page may say about the message
        self.send_json(out, extra={"Set-Cookie": a.auth.cookie_header(tok, self.is_https(), remember=remember)})

    def account_recover(self, op):
        """Backup for a forgotten password. forgot {ident}: a 6-digit code goes to the e-mail (Gmail ...) or the phone number of the account.
        reset {ident, code, password}: the right code + a new password -> the password is changed and this device is signed in. The answer to "forgot" never tells whether the account exists."""
        a, ip = self.app, self.client_ip()
        wait = a.auth.wait_seconds(ip)
        if wait:
            return self.send_json({"ok": False, "error": "wait", "wait": wait}, 429, {"Retry-After": str(wait)})
        d = self.read_json()
        if d is None:
            return
        ident = str(d.get("ident", ""))[:120]
        if op == "forgot":
            r = a.accounts.recovery_code(ident, ip)
            if r.get("err"):
                return self.send_json({"ok": False, "error": r["err"]}, 429 if r["err"] == "limit" else 400)
            if not a.notify.plan(r["kind"]):
                return self.send_json({"ok": False, "error": "no_channel", "kind": r["kind"]}, 503)      # the owner has not set up the mail / SMS: the page says what to do
            how = a.notify.plan(r["kind"])
            if r["code"]:
                sent = a.notify.code(r["kind"], r["canon"], r["name"], r["code"], AC.CODE_TTL // 60)
                log("account: recovery code %s to %s" % (sent or "not sent", NT.mask(r["canon"])))
            return self.send_json({"ok": True, "how": how, "to": AC.mask(r["kind"], r["canon"]), "minutes": AC.CODE_TTL // 60})
        acc, err = a.accounts.recovery_reset(ident, str(d.get("code", ""))[:16], str(d.get("password", ""))[:AC.MAX_PW + 1])
        if acc is None:
            if err == "bad_code":
                a.auth.fail(ip)
                time.sleep(0.4)
            return self.send_json({"ok": False, "error": err}, 401 if err == "bad_code" else 400)
        a.auth.ok(ip)
        log("account: password reset with a code for %s from %s" % (acc["id"], ip))
        a.notify.changed(acc["kind"], acc["ident"], acc["name"])
        a.vault.add({"t": "pw", "id": acc["id"], "ip": self.client_ip(), "how": "new password with the e-mailed code"})
        tok = a.auth.make_account_token(acc["id"], acc["epoch"])                                   # signed in on this device, every other one has to sign in again
        self.send_json({"ok": True, "name": acc["name"], "account": a.accounts.public(acc["id"], acc)}, extra={"Set-Cookie": a.auth.cookie_header(tok, self.is_https())})

    def account_call(self, op, nm, uid, m):
        a = self.app
        if self.kind != "account":
            return self.send_error_json(403, "this needs an account login")
        if op == "me" and m in ("GET", "HEAD"):
            return self.send_json({"ok": True, "account": a.accounts.public(uid)})
        if m != "POST":
            return self.send_error_json(405, "method not allowed")
        d = self.read_json()
        if d is None:
            return
        if op == "name":
            new = a.accounts.rename(uid, d.get("name"), AU.clean_name)
            return self.send_json({"ok": bool(new), "name": new})
        if op == "newcode":                                  # a new ID code for Rofpalys Chat (the old one stops working)
            code = a.accounts.new_code(uid)
            return self.send_json({"ok": bool(code), "code": code or ""})
        wait = a.auth.wait_seconds(self.client_ip())
        if wait:
            return self.send_json({"ok": False, "error": "wait", "wait": wait}, 429, {"Retry-After": str(wait)})
        if op == "password":
            err = a.accounts.change_password(uid, str(d.get("old", ""))[:AC.MAX_PW + 1], str(d.get("new", ""))[:AC.MAX_PW + 1])
            if err == "bad":
                a.auth.fail(self.client_ip())
            if err:
                return self.send_json({"ok": False, "error": err}, 401 if err == "bad" else 400)
            a.vault.add({"t": "pw", "id": uid, "ip": self.client_ip(), "how": "changed in the app"})
            acc = a.accounts.get(uid)
            tok = a.auth.make_account_token(uid, acc["epoch"])   # this device stays signed in, every other one has to sign in again
            return self.send_json({"ok": True}, extra={"Set-Cookie": a.auth.cookie_header(tok, self.is_https())})
        if op == "delete":
            gone = dict(a.accounts.get(uid) or {})
            err = a.accounts.delete(uid, str(d.get("password", ""))[:AC.MAX_PW + 1])
            if err == "bad":
                a.auth.fail(self.client_ip())
            if err:
                return self.send_json({"ok": False, "error": err}, 401 if err == "bad" else 400)
            if gone:                                         # the register forgets this person at the owner's next look; the person gets "your account was deleted"
                a.vault.add({"t": "del", "id": uid, "by": "you"})
                a.notify.deleted(gone.get("kind"), gone.get("ident"), gone.get("name"), "you")
            a.presence.leave(uid)
            a.profiles.forget(uid)
            if a.chat:
                a.chat.forget(uid)
            return self.send_json({"ok": True}, extra={"Set-Cookie": a.auth.cookie_header("", self.is_https(), clear=True)})
        return self.send_error_json(404, "unknown call")

    def update_call(self, op, q, uid, m):
        """/api/update/status (everybody who is signed in) and /api/update/apply (an admin only: rofpalys server N account admin NAME)."""
        a = self.app
        repo = DL.info(a.cfg).get("repo", "")
        admin = self.kind == "account" and a.accounts.is_admin(uid)
        if op == "status" and m in ("GET", "HEAD"):
            out = UP.status(repo, VERSION, q.get("force") == "1")
            mm = re.search(r"RofpalysApp/(\d+\.\d+\.\d+) \((android|windows)\)", self.headers.get("User-Agent") or "")
            kind, av = (mm.group(2), mm.group(1)) if mm else ("", "")
            out.update({"ok": True, "admin": admin, "repo": repo, "restarting": a.restart, "done": UP.snapshot()["done"],
                        "app": {"kind": kind, "version": av, "native": UP.NATIVE, "need": bool(kind == "android" and UP.vt(av) < UP.vt(UP.NATIVE)),
                                "url": (DL.info(a.cfg).get("android") or {}).get("url", "") if repo else ""}})
            return self.send_json(out)
        if op == "apply" and m == "POST":
            if self.read_json() is None:
                return
            if not admin:
                return self.send_json({"ok": False, "error": "owner_only"}, 403)
            if not repo:
                return self.send_json({"ok": False, "error": "no_repo"}, 400)
            if UP.snapshot()["working"] or a.restart:
                return self.send_json({"ok": True, "started": False})

            def work():
                res = UP.apply(repo, VERSION, os.path.dirname(HERE), log)
                if res.get("ok"):
                    a.request_restart()
            threading.Thread(target=work, name="web-update", daemon=True).start()
            return self.send_json({"ok": True, "started": True})
        return self.send_error_json(404, "unknown call")

    def chat_call(self, op, q, nm, uid, m):
        """Rofpalys Chat (accounts only): GET overview | thread/<id>, POST send | friend | addcode (ID code) | reply | unfriend | group | invite | leave | playlist."""
        a = self.app
        if not a.chat or self.kind != "account":
            return self.send_error_json(403, "Rofpalys Chat needs an account")
        online = {e["uid"] for e in a.presence.listing()}
        online.add(uid)                                            # you are online while you ask
        if m in ("GET", "HEAD"):
            if op == "overview":
                return self.send_json(a.chat.overview(uid, online))
            if op == "vault":
                return self.send_json(dict(a.chat.vault_get(uid), ok=True))
            if op == "keys":
                return self.send_json(dict(a.chat.keys_for(uid, [x for x in q.get("uids", "").split(",") if re.fullmatch(r"[0-9a-f]{12}", x)]), ok=True))
            mm = re.fullmatch(r"thread/([0-9a-z]{12})", op)
            if mm:
                ok, res = a.chat.thread(uid, mm.group(1), q.get("after", "0"), online)
                return self.send_json(res) if ok else self.send_json({"ok": False, "error": res}, 404)
            return self.send_error_json(404, "unknown call")
        if m != "POST":
            return self.send_error_json(405, "method not allowed")
        d = self.read_json()
        if d is None:
            return
        s = lambda k: d.get(k) if isinstance(d.get(k), str) else ""                  # noqa: E731
        if op == "send":
            ok, res = a.chat.send(uid, s("tid"), s("to"), d.get("env"))
        elif op == "vault":
            ok, res = a.chat.vault_set(uid, s("pub"), d.get("vault"), d.get("replace") is True)
        elif op == "friend":
            ok, res = a.chat.friend_request(uid, s("uid"))
        elif op == "addcode":
            ok, res = a.chat.friend_by_code(uid, s("code")[:40])
        elif op == "reply":
            ok, res = a.chat.invite_reply(uid, s("id"), d.get("accept") is True)
        elif op == "unfriend":
            ok, res = a.chat.unfriend(uid, s("uid"))
        elif op == "group":
            ok, res = a.chat.group_create(uid, d.get("name"), d.get("members"))
        elif op == "invite":
            ok, res = a.chat.group_invite(uid, s("tid"), s("uid"))
        elif op == "leave":
            ok, res = a.chat.leave(uid, s("tid"))
        elif op == "playlist":
            ok, res = a.chat.playlist(uid, s("tid"), s("sid"), s("op"), lambda sid: bool(a.song(sid)))
        else:
            return self.send_error_json(404, "unknown call")
        if ok:
            return self.send_json(dict(res, ok=True))
        return self.send_json({"ok": False, "error": res}, 429 if res == "slow" else 404 if res == "nocode" else 400)

    def app_call(self, name, q):
        """/app/ping (the apps ask it: "is this a Rofpalys server in app mode?"), /app/get/android|windows (the downloads). Open: no login, no secrets."""
        a = self.app
        cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Private-Network": "true", "Cross-Origin-Resource-Policy": "cross-origin"}
        if self.command not in ("GET", "HEAD"):
            return self.send_error_json(405, "method not allowed")
        if name == "ping":
            return self.send_json({"ok": True, "app": "rofpalys", "apk": a.apk, "accounts": a.apk, "version": VERSION, "host": socket.gethostname()[:40], "time": int(time.time()),
                                   "role": RL.ROLE, "servers": [x for x in a.fleet.servers(a.own_url(), 0, public_only=True) if x["url"]]}, 200,
                                  dict(cors, **{"Cache-Control": "no-store"}))
        mm = re.fullmatch(r"get/(android|windows)", name)
        if not mm:
            return self.send_error_json(404, "unknown call")
        kind = mm.group(1)
        path = AP.find(kind)
        dl = DL.info(a.cfg)
        if not path and dl.get("repo"):                      # the usual way: the download is on the GitHub of the owner (the page links there directly; this is for old links)
            self.send_response(302)
            self.send_header("Location", dl[kind]["url"])
            self.send_header("Content-Length", "0")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            return
        if not path:
            return self.send_error_json(404, "no download place yet: rofpalys web github USER/REPO")
        fname, ctype = AP.KINDS[kind]
        log("download: %s by %s" % (fname, self.client_ip()))
        if kind == "windows":
            data = AP.personalised_zip(path, self.base_url())
            if data:
                return self.send_bytes(200, data, ctype, {"Content-Disposition": "attachment; filename=\"%s\"" % fname}, cache="no-store")
        return ST.send_file(self, path, ctype, head=self.command == "HEAD", download_name=fname, cache="no-cache")

    def library(self):
        a = self.app
        st = a.merged_status()
        etag = 'W/"%d-%d"' % (st["version"], st["count"])
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        with a.lock:
            if a.lib_cache[0] != etag:
                body = json.dumps({"ok": True, "status": st, "songs": a.merged_listing()}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                a.lib_cache = (etag, body, gzip.compress(body, 5))
            _, body, gz = a.lib_cache
        use_gz = self.wants_gzip()
        self.send_bytes(200, gz if use_gz else body, "application/json; charset=utf-8", {"ETag": etag}, cache="no-cache", gz=use_gz)

    def song_call(self, kind, sid, q, local_only=False):
        a = self.app
        song, path = a.lib.song(sid), a.lib.path_of(sid)
        if not song and not local_only and a.fleet.proxy(self, kind, sid, q):      # a song of the other phone: through the other server
            return
        if not song or not path:
            return self.send_error_json(404, "unknown song")
        if kind == "stream":
            return a.stream.serve(self, sid, song, path, q.get("q", "orig"), q.get("wait") == "1", head=self.command == "HEAD")
        if kind == "cover":
            try:
                size = int(q.get("s", "256"))
            except ValueError:
                size = 256
            p = a.lib.cover(sid, size)
            if not p:
                return self.send_error_json(404, "no cover")
            return ST.send_file(self, p, "image/jpeg", head=self.command == "HEAD", cache="private, max-age=86400")
        if kind == "lyrics":
            return self.send_json(dict(a.lyrics.get(sid), ok=True, id=sid))
        if kind == "convert":
            kbps = ST.QUALITY.get(q.get("q", "high"), 256)
            return self.send_json(dict(a.stream.status(sid, path, kbps), ok=True))
        if kind == "download":
            if not a.cfg["allow_download"]:
                return self.send_error_json(403, "downloads are off (rofpalys web --allow-download)")
            nm = ((song["artist"] + " - ") if song["artist"] else "") + song["title"] + "." + song["ext"]
            return ST.send_file(self, path, ST.MIME.get(song["ext"], "application/octet-stream"), head=self.command == "HEAD", download_name=nm)
        return self.send_error_json(404, "unknown call")

    def api_post(self, name, nm, uid):
        a = self.app
        d = self.read_json()
        if d is None:
            return
        if name.startswith("profile/"):
            op = name[8:]
            if op not in ("fav", "play", "listen", "settings", "pl_create", "pl_rename", "pl_delete", "pl_add", "pl_remove", "pl_move"):
                return self.send_error_json(404, "unknown call")
            ok, res = a.profiles.apply(uid, nm, op, d)
            if not ok:
                return self.send_error_json(400, res)
            out = {"ok": True}
            if op == "pl_create":
                out["playlist"] = res["playlists"][0]
            return self.send_json(out)
        if name == "presence":
            prof = a.profiles.get(uid, nm)
            a.presence.beat(uid, nm, d.get("sid"), d.get("playing"), d.get("pos"), share=prof["settings"].get("share", True))
            return self.send_json({"ok": True, "listeners": a.presence.count()})
        if name == "rescan":                                 # the page asks silently every time it is opened ("auto"): at most one look per 2 minutes, however many people open it
            if time.time() - a.rescan_t < (120 if d.get("auto") is True else 20):
                return self.send_json({"ok": d.get("auto") is True, "error": "wait"}, 200 if d.get("auto") is True else 429)      # silent asks are never an error
            a.rescan_t = time.time()
            if not a.lib.state["scanning"]:
                threading.Thread(target=a.lib.rescan, name="web-rescan", daemon=True).start()
            return self.send_json({"ok": True})
        return self.send_error_json(404, "unknown call")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64

    def handle_error(self, request, client_address):          # a closed connection is not worth a traceback
        et = sys.exc_info()[0]
        if et and issubclass(et, (ConnectionError, TimeoutError, BrokenPipeError)):
            return
        log("connection error from %s: %r" % (client_address[0], sys.exc_info()[1]))


def make_server(app, host, port):
    class H(Handler):
        pass
    H.app = app
    return Server((host, port), H)


# ====================================================================== command line
C = {"r": "\033[0m", "b": "\033[1m", "d": "\033[2m", "c": "\033[38;5;51m", "m": "\033[38;5;201m", "g": "\033[38;5;83m", "y": "\033[38;5;220m", "e": "\033[38;5;203m"}


def col(k, s):
    return (C[k] + s + C["r"]) if sys.stdout.isatty() and not os.environ.get("NO_COLOR") else s


def lan_addresses():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("10.255.255.255", 1))
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr", "show"], capture_output=True, text=True, timeout=3).stdout
        for m in re.finditer(r"inet (\d+\.\d+\.\d+\.\d+)/", out):
            ips.append(m.group(1))
    except Exception:
        pass
    try:
        for ai in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.append(ai[4][0])
    except OSError:
        pass
    seen, out = set(), []
    for ip in ips:
        if ip not in seen and not ip.startswith("127.") and not ip.startswith("169.254."):
            seen.add(ip)
            out.append(ip)
    return out


def usage():
    return (__doc__.split("Safe by default")[0].strip().replace("rofpalys server 1", CMD) + "\n\n"
            "  options:  --port N        port (default %d, kept in web.json)\n"
            "            --lan           listen on every network of this phone (Wi-Fi / hotspot) - an account is still needed\n"
            "            --tunnel        open a public https address and show it: the fixed one of  link  (ngrok / Cloudflare / own), else a quick cloudflared / localhost.run one\n"
            "            --allow-host N  accept this web name too (your own domain / tunnel); can be repeated\n"
            "            --allow-download   show a download button (off by default)\n"
            "            --signup MODE   who may create an account: open (anybody: free registration, default) | closed (only the owner:  account add )\n"
            "            --max-accounts N  at most N accounts (default 100)\n"
            "            --public-url U  the fixed public address of this server (when you have one), shown to the apps\n"
            "            --folder DIR    also serve this folder (can be repeated)\n"
            "            --max-streams N  open song streams at the same time (default 24)\n"
            "            --daemon        run in the background (log: web.log in the cache folder)\n"
            "            --verbose       log every request\n" % CF.DEFAULT_PORT)


def parse_args(argv):
    o = {"cmd": "start", "port": None, "lan": None, "tunnel": False, "hosts": [], "download": None, "folders": [], "daemon": False, "verbose": False, "streams": None,
         "wake": True, "help": False, "apk": False, "signup": None, "max_accounts": None, "public_url": "", "rest": [], "yes": False, "argv": list(argv)}
    i = 0
    args = list(argv)
    if args and not args[0].startswith(("-", "+")):
        o["cmd"] = args.pop(0)
    while i < len(args):
        a = args[i]
        nxt = args[i + 1] if i + 1 < len(args) else None

        def need():
            if nxt is None:
                raise SystemExit("%s needs a value" % a)
            return nxt
        if a in ("-h", "--help"):
            o["help"] = True
        elif a == "--port":
            o["port"] = int(need())
            i += 1
        elif a == "--lan":
            o["lan"] = True
        elif a in ("--local", "--no-lan"):
            o["lan"] = False
        elif a == "--tunnel":
            o["tunnel"] = True
        elif a in ("+apk", "--apk", "+app", "--app"):
            o["apk"] = True                                  # accepted for the old commands; the app mode is always on now
        elif a == "--signup":
            if need() not in ("open", "closed"):
                raise SystemExit("--signup needs: open or closed")
            o["signup"] = nxt
            i += 1
        elif a == "--max-accounts":
            o["max_accounts"] = int(need())
            i += 1
        elif a == "--public-url":
            u = need().strip().rstrip("/")
            if not re.fullmatch(r"https?://[A-Za-z0-9.\-]{1,200}(:\d{1,5})?", u):
                raise SystemExit("--public-url needs an address like https://music.example.com")
            o["public_url"] = u
            i += 1
        elif a == "--allow-host":
            o["hosts"].append(need().lower())
            i += 1
        elif a == "--allow-download":
            o["download"] = True
        elif a == "--folder":
            o["folders"].append(need())
            i += 1
        elif a == "--max-streams":
            o["streams"] = int(need())
            i += 1
        elif a == "--daemon":
            o["daemon"] = True
        elif a == "--verbose":
            o["verbose"] = True
        elif a == "--no-wake-lock":
            o["wake"] = False
        elif o["cmd"] in ("account", "notify", "link", "users") and a in ("-y", "--yes"):
            o["yes"] = True
        elif o["cmd"] in ("account", "add", "key", "github", "servers", "remove", "forget", "notify", "link", "users", "update", "publish") and not a.startswith("-"):
            o["rest"].append(a)
        else:
            raise SystemExit("unknown option: %s   (rofpalys web --help)" % a)
        i += 1
    return o


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def read_pid():
    try:
        with open(PIDFILE, "r") as f:
            d = json.load(f)
        if _pid_alive(int(d["pid"])):
            return d
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def write_pid(port, lan, apk=False, url="", started=None):
    try:
        os.makedirs(os.path.dirname(PIDFILE), exist_ok=True)
        with open(PIDFILE, "w") as f:
            json.dump({"pid": os.getpid(), "port": port, "lan": lan, "apk": bool(apk), "started": started or int(time.time()), "role": RL.ROLE, "url": url}, f)
    except OSError:
        pass


def ngrok_web_config():
    """The ngrok settings of the account that owns the WEB address (a second ngrok account: the free plan has one fixed domain per account)."""
    return os.path.join(CF.WEB_DIR, "private", "ngrok_web.yml")


def start_tunnel(port, app, link=None, primary=True):
    """A public https address that points at this phone. Returns (process, url or '').
    link = {"mode": "quick" | "ngrok" | "cloudflare" | "own", "url": ..., "token": ...} (see  rofpalys server N link):
      ngrok       ngrok http --domain=YOUR-STATIC-DOMAIN   (the free account has one fixed domain)      -> the same address every time
      cloudflare  cloudflared tunnel run  with your tunnel token (a named tunnel + a hostname of yours) -> the same address every time
      quick       cloudflared (a *.trycloudflare.com address) or ssh -R localhost.run: a NEW address every start
    primary=False: this is the WEB address (link web): it is only added to the accepted host names; the SERVER address (app.public_url) stays as it is.
                   (a quick web address is learned here: app.web_url / app.web_host are set as soon as its tunnel says the address)"""
    import shutil
    from collections import deque
    link = link or {}
    mode, fixed, env, ready = link.get("mode") or "quick", link.get("url") or "", None, None
    if mode == "ngrok" and fixed:
        if not shutil.which("ngrok"):
            print("ngrok is not installed: download the ARM64 build from https://ngrok.com/download , unpack it and put the file  ngrok  in $PREFIX/bin  (then:  ngrok config add-authtoken TOKEN ).")
            return None, ""
        host = urlsplit(fixed).hostname
        dom = "--url=https://" + host                       # ngrok 3.x: --url ; the old flag --domain is deprecated
        try:
            hp = subprocess.run(["ngrok", "http", "--help"], capture_output=True, text=True, timeout=15)
            if "--url" not in (hp.stdout or "") + (hp.stderr or ""):
                dom = "--domain=" + host                      # an old ngrok that has no --url yet
        except (OSError, subprocess.SubprocessError):
            pass
        cmd = ["ngrok", "http", dom, "--log=stdout", "--log-format=logfmt", str(port)]
        if not primary and os.path.isfile(ngrok_web_config()):
            cmd[3:3] = ["--config", ngrok_web_config()]       # the other ngrok account (its own authtoken): only this file, not the default one
        ready = "started tunnel"
        pat = re.compile(re.escape(fixed), re.I)
    elif mode == "cloudflare" and fixed and link.get("token"):
        if not shutil.which("cloudflared"):
            print("cloudflared is not installed (Termux: pkg install cloudflared).")
            return None, ""
        cmd = ["cloudflared", "tunnel", "--no-autoupdate", "run"]
        env = dict(os.environ, TUNNEL_TOKEN=link["token"])          # in the environment, not on the command line (ps would show it)
        ready = "Registered tunnel connection"
        pat = None
    elif shutil.which("cloudflared"):
        cmd = ["cloudflared", "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:%d" % port]
        pat = re.compile(r"https://(?!api\.)[a-z0-9\-]+\.trycloudflare\.com")
    elif shutil.which("ssh"):
        cmd = ["ssh", "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=30", "-R", "80:127.0.0.1:%d" % port, "nokey@localhost.run"]
        pat = re.compile(r"https://[a-z0-9\-]+\.lhr\.life")
    else:
        return None, ""
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
    except OSError:
        return None, ""
    found, tail = {"url": ""}, deque(maxlen=6)

    def reader():
        for line in p.stdout:
            tail.append(line.rstrip()[:200])
            if found["url"]:
                continue
            if ready:
                if ready in line:
                    found["url"] = fixed
            else:
                m = pat.search(line)
                if m:
                    found["url"] = m.group(0)
            if found["url"]:
                app.allow_hosts.add(urlsplit(found["url"]).hostname.lower())
                if primary:
                    app.public_url = found["url"]
                else:
                    app.web_url, app.web_host = found["url"], urlsplit(found["url"]).hostname.lower()
    threading.Thread(target=reader, name="web-tunnel", daemon=True).start()
    t0 = time.time()
    while time.time() - t0 < 30 and not found["url"] and p.poll() is None:
        time.sleep(0.2)
    if not found["url"] and ready and p.poll() is None:      # still starting: the fixed address is known anyway
        found["url"] = fixed
        app.allow_hosts.add(urlsplit(fixed).hostname.lower())
        if primary:
            app.public_url = fixed
        else:
            app.web_url, app.web_host = fixed, urlsplit(fixed).hostname.lower()
    if p.poll() is not None and not found["url"]:
        for t in list(tail)[-4:]:
            print("  tunnel: " + t)
        return None, ""
    return p, found["url"]


def banner(app, host, port, cfg, tunnel_url, tunnel_cmd, web_url=""):
    fl = app.fleet
    state, peer = fl.summary()
    print()
    print(col("m", "  Rofpalys Web and Rofpalys App") + col("d", "   v%s   %s (phone %s)" % (VERSION, RL.NAME, RL.PHONE)))
    print(col("d", "  " + "-" * 56))
    print("  " + col("b", "Open :       ") + col("c", "http://127.0.0.1:%d" % port) + col("d", "   (this phone)"))
    if host == "0.0.0.0":
        for ip in lan_addresses()[:4]:
            print("             : " + col("c", "http://%s:%d" % (ip, port)) + col("d", "   (same Wi-Fi / hotspot)"))
    if tunnel_url:
        lk = cfg.get("link") or {}
        what = "SERVER address, for the apps" if web_url else "public, https"
        print("             : " + col("g", tunnel_url) + col("d", "   (%s%s)" % (what, "; FIXED: it is the same every time" if lk.get("mode") in ("ngrok", "cloudflare", "own") and lk.get("url") == tunnel_url else "; a quick address: new every start - see  link  for a fixed one")))
    elif tunnel_cmd:
        print("             : " + col("y", "no tunnel started (install cloudflared:  pkg install cloudflared   - or set a fixed address:  rofpalys web link )"))
    if web_url:
        print("             : " + col("g", web_url) + col("d", "   (WEB address, for browsers; a browser at the server address is sent here)"))
    print("  " + col("b", "Web mode :   ") + col("g", "On") + col("d", "   (the page: songs, player, download place of the apps)"))
    print("  " + col("b", "App mode :   ") + col("g", "On") + col("d", "   sign in with an account (e-mail / phone + password); sign-up %s" % {"open": "is FREE (--signup closed to change)", "closed": "is CLOSED (rofpalys web account add NAME)"}[cfg["signup"]]))
    ns = NT.status()
    if ns["email"] or ns["sms"]:
        print("  " + col("b", "Notice :     ") + col("g", "On") + col("d", "   \"account connected\" message: %s" % ", ".join(x for x in ((("e-mail from " + ns["email"]) if ns["email"] else ""), ("SMS from this phone" if ns["sms"] else "")) if x)))
    else:
        print("  " + col("b", "Notice :     ") + col("y", "Off") + col("d", "   no \"account connected\" message is sent:  rofpalys web notify email YOU@gmail.com   |   rofpalys web notify sms on"))
    if VT.Vault().ready():
        print("  " + col("b", "User account: ") + col("g", "On") + col("d", "   private register of sign-ups (locked with 3 passwords; this server can only write to it):  %s users" % CMD))
    else:
        print("  " + col("b", "User account: ") + col("y", "Off") + col("d", "   no private register of sign-ups yet:  %s users setup   (you choose 3 passwords)" % CMD))
    repo = DL.info(cfg).get("repo", "")
    if tunnel_url.startswith("https://"):
        if repo and PB.get_token():
            print("  " + col("b", "Publish :    ") + col("g", "On") + col("d", "   the address goes into server.json of GitHub %s by itself: the apps read it and find this server again" % repo))
        else:
            print("  " + col("b", "Publish :    ") + col("y", "Off") + col("d", "   the apps cannot find a NEW address by themselves:  %s github USER/REPO   and   %s publish token" % (CMD, CMD)))
    added = peer["url"] if peer and peer.get("added") and peer.get("url") else "_"
    print("  " + col("b", "Add server : ") + (col("c", added) if added != "_" else col("d", "_")))
    if RL.ROLE == 1:
        if state == "online":
            print("  " + col("g", col("b", "There are now 2 rofpalys servers activated !")))
        elif state == "offline":
            print("  " + col("y", "The other server (%s) is not answering now: only the songs of this phone are shown. When it is back they are shown together again." % (peer.get("name") or "server 2")))
        else:
            print("  " + col("d", "Only this server is activated. Phone B:  rofpalys server 2  -  then here:  rofpalys server 1 add ADDRESS-OF-PHONE-B  KEY-OF-PHONE-B"))
    else:
        print("  " + col("g", "This server has been designated as a 2nd server, or backup server."))
        if state == "online":
            print("  " + col("g", col("b", "Server 1 is online too: 2 rofpalys servers activated !")))
        elif state == "offline":
            print("  " + col("y", "Server 1 (%s) is not answering now: only the songs of this phone are shown." % (peer.get("name") or "phone A")))
    if state != "none" and not (peer.get("added") and peer.get("url")):
        print("  " + col("b", "Other server: ") + col("d", "%s  (%s)" % (peer.get("url") or "address not known yet", "online" if state == "online" else "not answering")))
    print("  " + col("b", "Link key :    ") + col("y", fl.key) + col("d", "   (the other phone needs it ONCE:  %s add ADDRESS-OF-THIS-SERVER %s)" % (CMD, fl.key)))
    if app.apk:
        base = tunnel_url or app.public_url or "http://127.0.0.1:%d" % port
        dl = DL.info(cfg)
        print("  " + col("b", "App link :    ") + col("c", "rofpalys://connect?u=" + base) + col("d", "   (opens the Android app on this address)"))
        if dl.get("repo"):
            print("  " + col("b", "Downloads :   ") + col("g", "github.com/" + dl["repo"]) + col("d", "   (the web page's download buttons go to its releases) -> %s/#/app" % base))
        else:
            print("  " + col("b", "Downloads :   ") + col("y", "your GitHub is not set") + col("d", "   rofpalys web github USER/REPO   (the repository made from the folder rofpalys_app)"))
    if host != "0.0.0.0" and not tunnel_url:
        print(col("d", "  Only this phone can open it. Other people: rofpalys web --lan (same Wi-Fi) or --tunnel (anywhere)."))
    t0 = time.time()
    while time.time() - t0 < 2.0 and app.lib.status()["count"] == 0 and app.lib.state["scanning"] is not False:
        time.sleep(0.1)
    own = app.lib.status()["count"]
    print(col("d", "  Stop: Ctrl+C.   Songs of this phone so far: %d%s%s" % (own, " (still scanning)" if app.lib.state["scanning"] else "",
                                                                       ("   +  %d of the other phone" % fl.peer_count()) if state == "online" else "")))
    print()


def _fresh_password():
    """A readable one-time password: three groups of four (no look-alike letters), e.g. kd7m-p2xw-9hqa."""
    alpha = "abcdefghjkmnpqrstuvwxyz23456789"
    return "-".join("".join(secrets.choice(alpha) for _ in range(4)) for _ in range(3))


def cmd_account(o):
    """rofpalys web account list | reset NAME [PASSWORD] | delete NAME  - for the owner of the phone. This server cannot send e-mail or SMS, so "forgot password" ends here."""
    cfg = CF.load()
    acc = AC.Accounts(cfg)
    rest = o["rest"]
    sub = rest[0] if rest else "list"
    if sub in ("list", "ls"):
        rows = acc.listing()
        if not rows:
            print("No accounts yet.  (People sign up on the web page / in the app, or you make one:  rofpalys web account add E-MAIL-or-PHONE )")
            return 0
        print("%-14s  %-30s  %-11s  %-16s  %s" % ("name", "e-mail / phone", "ID code", "created", "last sign-in"))
        for r in rows:
            f = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else "-"      # noqa: E731
            cd = r.get("code") or ""
            print("%-14s  %-30s  %-11s  %-16s  %s%s" % (str(r["name"])[:14], str(r["ident"])[:30], "%s %s %s" % (cd[:3], cd[3:6], cd[6:]) if cd else "-", f(r["created"]), f(r["last"]), "   [admin]" if r.get("admin") else ""))
        print("\n%d account(s) in %s   (ID code = what a friend types to add that person in Rofpalys Chat;  admin = may press \"Update now\" in the app:  account admin NAME)" % (len(rows), acc.path))
        return 0
    if sub == "admin" and len(rest) >= 2:
        aid = acc.find(rest[1])
        if not aid:
            print("No account found for: %s   (rofpalys web account list)" % rest[1])
            return 1
        on = not (len(rest) > 2 and rest[2].lower() in ("off", "no", "remove"))
        acc.set_admin(aid, on)
        print("%s (%s) %s." % (acc.get(aid)["name"], acc.get(aid)["ident"], "is an ADMIN now: this person can press \"Update now\" (Settings > About) - the server then loads the newest files from your GitHub and restarts" if on else "is no admin any more"))
        return 0
    if sub in ("add", "new", "create") and len(rest) >= 2:
        pw = rest[2] if len(rest) > 2 else _fresh_password()
        made, err = acc.register(rest[1], pw, rest[3] if len(rest) > 3 else None, "owner", AU.clean_name)
        if made is None:
            why = {"ident": "not an e-mail address or phone number", "email": "not a valid e-mail address", "phone": "not a valid phone number", "exists": "that account exists already",
                   "full": "the maximum number of accounts is reached (--max-accounts N)", "too_many": "too many new accounts in the last hour"}.get(err, "the password is not accepted (8+ characters, not an easy one): " + str(err))
            print("Could not make the account: %s" % why)
            return 1
        print("Account made: %s (%s)" % (made["name"], made["ident"]))
        VT.Vault().add({"t": "reg", "id": made["id"], "kind": made["kind"], "ident": made["ident"], "name": made["name"], "ip": "", "ua": "", "how": "made by the owner (command)"}, wait=True)
        if len(rest) <= 2:
            print("Password: %s    (tell it to that person; they can change it in Settings > Account)" % pw)
        return 0
    if sub in ("reset", "delete", "rm") and len(rest) >= 2:
        aid = acc.find(rest[1])
        if not aid:
            print("No account found for: %s   (rofpalys web account list)" % rest[1])
            return 1
        rec = acc.get(aid)
        if sub == "reset":
            pw = rest[2] if len(rest) > 2 else _fresh_password()
            err = acc.admin_reset(aid, pw)
            if err:
                print("That password is not accepted (%s): 8+ characters, not an easy one, not the e-mail." % err)
                return 1
            VT.Vault().add({"t": "pw", "id": aid, "ip": "", "how": "new password made by the owner (command)"}, wait=True)
            print("New password for %s (%s):  %s" % (rec["name"], rec["ident"], pw))
            print("Tell it to that person. Every device of that account was signed out; the person can change the password in Settings > Account.")
            return 0
        if not o["yes"]:
            try:
                ok = input("Delete the account of %s (%s) and its favourites / playlists? Type  yes : " % (rec["name"], rec["ident"])).strip().lower() == "yes"
            except EOFError:
                ok = False
            if not ok:
                print("Nothing was deleted.")
                return 1
        acc.admin_delete(aid)
        print("Deleted: %s (%s)" % (rec["name"], rec["ident"]))
        _after_delete(dict(rec), aid)
        return 0
    print("usage:  rofpalys web account list | admin NAME [off]\n        rofpalys web account add E-MAIL-or-PHONE [PASSWORD] [NAME]   (the owner makes an account; without a password one is made for you)\n        rofpalys web account reset NAME-or-E-MAIL-or-PHONE [NEW-PASSWORD]   (without a password one is made for you)\n        rofpalys web account delete NAME-or-E-MAIL-or-PHONE [--yes]")
    return 2


def _after_delete(rec, aid, vault_key=None):
    """The owner deleted an account (command): the mark in the private register (+ the record erased when we hold the key) and the e-mail "your account was deleted"."""
    vt = VT.Vault()
    vt.add({"t": "del", "id": aid, "by": "owner"}, wait=True)
    if vault_key:
        try:
            vt.compact(vault_key)
        except Exception as ex:
            print("(the register could not be cleaned now: %s - it is cleaned the next time you open it)" % ex)
    kind = rec.get("kind") or ("email" if "@" in str(rec.get("ident")) else "phone")
    subj, body = NT.compose_deleted(kind, rec.get("name"), "owner")
    how, ok, why = NT.notice_now(kind, rec.get("ident"), subj, body)
    if ok:
        print("Message sent (%s): \"your account was deleted\"  ->  %s" % (how, NT.mask(rec.get("ident"))))
    else:
        print("No \"account deleted\" message was sent: %s" % why)


def _fmt_t(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(t))) if t else "-"


def _vault_open(vt):
    """Ask for the three passwords -> the private key, or None (a wrong one waits a moment: nobody can try fast)."""
    if not vt.ready():
        print("There is no private register yet.  Make it once:  %s users setup   (you choose 3 passwords)" % CMD)
        return None
    print("The private register is locked with three passwords (typing is hidden).")
    try:
        return vt.open_key(VT.ask_passwords())
    except VT.VaultError as ex:
        time.sleep(2)
        print("Not opened: %s" % ex)
        return None
    except (EOFError, KeyboardInterrupt):
        print("")
        return None


def cmd_users(o):
    """rofpalys server 1 users [setup | list | show NAME | delete NAME | passwords]  - the private register "User account" (e-mail / phone, name, IP address, time ...), locked with 3 passwords."""
    rest = o["rest"]
    sub = rest[0] if rest else "list"
    vt = VT.Vault()
    acc = AC.Accounts(CF.load())
    if sub == "setup":
        if vt.ready():
            print("The register is set up already.  Change the passwords:  %s users passwords   |   look inside:  %s users" % (CMD, CMD))
            return 1
        print("You are making the private register \"User account\" (the file %s).\n"
              "It holds, for every account: e-mail or phone number, name, IP address, browser / app, the time of sign-up and of password changes.\n"
              "It is locked with THREE passwords you choose now (at least %d characters, all different). Rules:\n"
              "  - write them on paper or in a password manager - NOT in a chat, NOT in a file on this phone; nobody can open the register without all three, not even Rofpalys;\n"
              "  - this server can only WRITE to the register, never read it; the web page and the apps never see it;\n"
              "  - passwords of the people are not in it (they cannot be read by anybody)." % (vt.file, VT.MIN_PASS))
        try:
            pws = VT.ask_passwords(confirm=True)
            why = VT.check_new_passwords(pws)
            if why:
                print("Not made: %s" % why)
                return 1
            n = vt.setup(pws, existing=[{k: r[k] for k in ("id", "kind", "ident", "name", "created")} for r in acc.listing()])
        except VT.VaultError as ex:
            print("Not made: %s" % ex)
            return 1
        except (EOFError, KeyboardInterrupt):
            print("")
            return 1
        print("Done. The register is on from now on (no restart needed).%s\n  register : %s\n  key      : %s   <- keep a copy of this file somewhere safe (it is locked, a copy is safe)" %
              ((" %d account(s) that already existed were added (without IP address)." % n) if n else "", vt.file, vt.keyf))
        return 0
    if sub == "passwords":
        if not vt.ready():
            print("There is no private register yet:  %s users setup" % CMD)
            return 1
        print("Old passwords:")
        try:
            old = VT.ask_passwords()
            vt.open_key(old)
            print("New passwords (typed twice):")
            vt.change_passwords(old, VT.ask_passwords(confirm=True))
        except VT.VaultError as ex:
            time.sleep(2)
            print("Not changed: %s" % ex)
            return 1
        except (EOFError, KeyboardInterrupt):
            print("")
            return 1
        print("The three passwords were changed.")
        return 0
    if sub in ("list", "ls", "show", "delete", "rm"):
        sk = _vault_open(vt)
        if sk is None:
            return 1
        removed = vt.compact(sk)
        state, _gone = vt.state(sk)
        live = {r["id"]: r for r in acc.listing()}
        if sub in ("list", "ls"):
            if not live and not state:
                print("No accounts yet.")
                return 0
            print("%-14s  %-28s  %-16s  %-16s  %s" % ("name", "e-mail / phone", "signed up", "IP address", "via"))
            for aid, r in sorted(live.items(), key=lambda kv: kv[1]["created"]):
                st = state.get(aid) or {}
                reg = st.get("reg") or {}
                print("%-14s  %-28s  %-16s  %-16s  %s%s" % (str(r["name"])[:14], str(r["ident"])[:28], _fmt_t(reg.get("at") or r["created"]), str(reg.get("ip") or "-")[:16],
                                                          (str(reg.get("how") or "no record here (other phone / by hand)"))[:40], ("   +%d change(s)" % len(st.get("log", []))) if st.get("log") else ""))
            ghost = [a for a in state if a not in live]
            if ghost:
                print("\n%d record(s) of accounts that no longer exist here (deleted on the other phone?):  %s users delete NAME   removes them" % (len(ghost), CMD))
            if vt.bad:
                print("(%d line(s) of the file could not be opened and were skipped)" % vt.bad)
            print("\n%d account(s).  Details: %s users show NAME   |   remove: %s users delete NAME" % (len(live), CMD, CMD))
            return 0
        if len(rest) < 2:
            print("usage:  %s users %s NAME-or-E-MAIL-or-PHONE" % (CMD, sub))
            return 2
        aid = acc.find(rest[1])
        if not aid:
            aid = next((k for k, v in state.items() if (v.get("reg") or {}).get("ident") == rest[1].strip().lower()), None)
        if not aid:
            print("No account found for: %s   (%s users)" % (rest[1], CMD))
            return 1
        r, st = live.get(aid), state.get(aid) or {"reg": None, "log": []}
        reg = st.get("reg") or {}
        if sub == "show":
            print("account : %s   (%s)" % ((r or reg).get("name"), aid))
            print("%s : %s" % ("e-mail" if (r or reg).get("kind") == "email" else "phone ", (r or reg).get("ident")))
            print("exists  : %s" % ("yes" if r else "no (only the record is left)"))
            print("signed up: %s   IP %s   via %s   language %s" % (_fmt_t(reg.get("at") or (r or {}).get("created")), reg.get("ip") or "-", reg.get("how") or "-", reg.get("lang") or "-"))
            print("browser : %s" % (reg.get("ua") or "-"))
            for ev in st.get("log", []):
                print("  %s   %s   IP %s" % (_fmt_t(ev.get("at")), ev.get("how") or ev.get("t"), ev.get("ip") or "-"))
            return 0
        who = (r or reg)
        if not o["yes"]:
            try:
                ok = input("Delete the account of %s (%s), its favourites / playlists AND its record, and e-mail the person \"your account was deleted\"? Type  yes : " % (who.get("name"), who.get("ident"))).strip().lower() == "yes"
            except EOFError:
                ok = False
            if not ok:
                print("Nothing was deleted.")
                return 1
        if r:
            acc.admin_delete(aid)
            print("Deleted: %s (%s)" % (r["name"], r["ident"]))
            _after_delete(dict(r), aid, vault_key=sk)
        else:
            vt.add({"t": "del", "id": aid, "by": "owner"}, wait=True)
            vt.compact(sk)
            print("The old record was erased (the account itself was gone already).")
        return 0
    print("usage:  %s users setup                   make the private register (you choose 3 passwords)\n"
          "        %s users [list]                  who signed up (asks the 3 passwords)\n"
          "        %s users show NAME               everything the register holds about one account\n"
          "        %s users delete NAME             delete the account + its record, and e-mail \"your account was deleted\"\n"
          "        %s users passwords               change the 3 passwords" % ((CMD,) * 5))
    return 2


def _running_url():
    d = read_pid()
    return str((d or {}).get("url") or "")


def _kick_running():
    d = read_pid()
    if d and hasattr(signal, "SIGUSR2"):
        try:
            os.kill(int(d["pid"]), signal.SIGUSR2)           # the running server reads the new partner at once
        except OSError:
            pass


def _is_host(t):
    return bool(re.fullmatch(r"[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+(:\d{1,5})?", t))


def cmd_notify(o):
    """rofpalys server N notify [email ADDRESS [APP-PASSWORD] [SMTP-HOST[:PORT]] | sms on|off | test E-MAIL-or-PHONE | off]
    The message "your account is now connected to this Gmail / phone number" that is sent when somebody makes an account."""
    rest = o["rest"]
    sub = rest[0] if rest else "status"
    c = NT.load()
    if sub in ("status", "show"):
        st = NT.status()
        print("The message \"your account is now connected to this e-mail address / phone number\", sent when somebody makes an account:")
        print("  e-mail : %s" % (("ON  - from %s through %s:%s   (sign-up notice + \"Forgot password?\" codes, always in English)" % (st["email"], st["host"], st["port"])) if st["email"] else "off   ->  %s notify email   (sender: %s; it asks for the Gmail app password)   or   %s notify email YOU@gmail.com" % (CMD, NT.DEFAULT_SENDER, CMD)))
        print("  SMS    : %s" % (("ON  - through the SIM of this phone (Termux:API)%s" % ("" if st["sms_tool"] else "   !! termux-sms-send is missing: pkg install termux-api  +  the Termux:API app")) if st["sms"] else "off   ->  %s notify sms on" % CMD))
        print("  test   : %s notify test E-MAIL-or-PHONE        |   all off: %s notify off" % (CMD, CMD))
        return 0
    if sub == "off":
        NT.save(NT._clean(None))
        print("No message is sent any more (the e-mail login was removed from this phone).")
        return 0
    if sub == "email":
        if len(rest) == 1:
            rest = rest + [NT.DEFAULT_SENDER]               # no address: the Gmail of the Rofpalys team sends the mails for now
            print("No address given: using %s as the sender (the Rofpalys team Gmail)." % NT.DEFAULT_SENDER)
        if len(rest) < 2 or "@" not in rest[1]:
            print("usage:  %s notify email YOU@gmail.com [APP-PASSWORD] [SMTP-HOST[:PORT]]\n   Gmail: switch on 2-step verification, then make an \"app password\" (myaccount.google.com/apppasswords) and use it here - NOT your Gmail password.\n   Other mail: give the SMTP server too, e.g.  me@example.com PASSWORD smtp.example.com:465" % CMD)
            return 2
        user, args = rest[1].strip(), rest[2:]
        host = ""
        if args and _is_host(args[-1]):
            host, args = args.pop(), args
        pw = "".join(args).replace(" ", "")
        dom = user.rsplit("@", 1)[1].lower()
        if not host:
            if dom in ("gmail.com", "googlemail.com"):
                host = "smtp.gmail.com:587"
            else:
                print("Give the SMTP server of that mail too, e.g.:  %s notify email %s PASSWORD smtp.%s:587" % (CMD, user, dom))
                return 2
        if not pw:
            import getpass
            try:
                pw = getpass.getpass("App password for %s (not shown): " % user).replace(" ", "")
            except (EOFError, KeyboardInterrupt):
                pw = ""
        if not pw:
            print("No password: nothing was saved.")
            return 1
        port = 587
        if ":" in host:
            host, _, ps = host.partition(":")
            port = int(ps)
        c["email"] = {"host": host, "port": port, "user": user, "password": pw, "from": user, "security": "none" if (host == "localhost" or host.startswith("127.")) else ("ssl" if port == 465 else "starttls")}
        if not NT.save(c):
            print("Could not save the settings.")
            return 1
        ok, why = NT.check_login(c)
        print("Saved (readable by you only).  Login test: %s" % ("OK - %s accepted the login." % host if ok else "FAILED - %s" % why))
        if not ok:
            print("Nothing is lost: fix it and run the same command again. Messages are only sent when the login works.")
        print("A running server uses it at once. Try it:  %s notify test SOMEONE@gmail.com" % CMD)
        return 0 if ok else 1
    if sub == "sms":
        want = (rest[1].lower() if len(rest) > 1 else "")
        if want not in ("on", "off"):
            print("usage:  %s notify sms on | off      (SMS go out through the SIM of THIS phone with Termux:API; every SMS is paid by that SIM, at most %d a day)" % (CMD, NT.SMS_PER_DAY))
            return 2
        if want == "on" and not shutil_which("termux-sms-send"):
            print("termux-sms-send is missing. In Termux:  pkg install termux-api  and install the Termux:API app (F-Droid), then allow it the SMS permission.")
            return 1
        c["sms"]["on"] = want == "on"
        NT.save(c)
        print("SMS notices are %s." % ("ON: a new account made with a phone number gets one SMS from this phone" if c["sms"]["on"] else "off"))
        return 0
    if sub == "test" and len(rest) >= 2:
        target = rest[1]
        if "@" in target:
            subj, body = NT.compose("email", "en", "Test", target, "")
            ok, why = NT.send_email(c, target, subj, body)
        else:
            num = re.sub(r"[\s().\-]", "", target)
            ok, why = NT.send_sms(num, NT.compose("phone", "en", "Test", num, "")[1])
        print("Test message to %s: %s" % (target, "sent" if ok else "FAILED - " + why))
        return 0 if ok else 1
    print("usage:  %s notify [status | email ADDRESS [APP-PASSWORD] [HOST] | sms on|off | test TARGET | off]" % CMD)
    return 2


def shutil_which(x):
    import shutil
    return shutil.which(x)


def _write_ngrok_web_config(token):
    """The authtoken of the ngrok account that owns the WEB domain: its own file (0600, in a private folder), used only for that tunnel."""
    p = ngrok_web_config()
    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
    try:
        os.chmod(os.path.dirname(p), 0o700)
    except OSError:
        pass
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write('version: "3"\nagent:\n  authtoken: %s\n' % token)
    os.chmod(p, 0o600)


def cmd_link_web(cfg, rest):
    """rofpalys server N link web [ngrok DOMAIN | cloudflare HOSTNAME [TUNNEL-TOKEN] | own https://ADDRESS | off]
    A SEPARATE address for the web page (browsers). Then  link  is the SERVER address that only the apps (Android / Windows) use."""
    cur = cfg.get("weblink") or {}
    srv = cfg.get("link") or {}
    if not rest:
        if cur.get("mode") == "quick":
            print("WEB address (browsers): a QUICK one - a second Cloudflare address, new every start (it is written into server.json of your GitHub with the server address).")
            print("SERVER address (the apps): %s" % (srv.get("url") or "a quick one too, new every start"))
            print("Change it:")
        elif cur.get("url"):
            print("WEB address (browsers): %s   (%s)" % (cur["url"], cur["mode"]))
            print("SERVER address (the apps): %s" % (srv.get("url") or "a quick address, new every start - make it fixed with:  %s link ngrok|cloudflare|own ..." % CMD))
            print("A browser that opens the server address is sent to the web address; the apps and the other phone only use the server address.")
            print("Change it:")
        else:
            print("No separate web address: ONE public address (the one of  link ) serves both the web page and the apps.")
            print("A separate WEB address (for browsers) lets the apps use their own SERVER address (the one of  link ):")
        print("  %s link web quick                   a second Cloudflare quick address (no account, new every start; with  publish  the apps still find the server)" % CMD)
        print("  %s link web ngrok DOMAIN            a second ngrok DOMAIN (the free plan has ONE domain per ngrok account: use another ngrok account; the authtoken is asked, not shown)" % CMD)
        print("  %s link web cloudflare HOSTNAME [TUNNEL-TOKEN]   a 2nd hostname of the SAME Cloudflare tunnel (no token), or its own tunnel (token)" % CMD)
        print("  %s link web own https://ADDRESS     you run the tunnel / proxy yourself" % CMD)
        print("  %s link web off                     one address again" % CMD)
        return 0
    mode = rest[0].lower()
    if mode == "quick":
        cfg["weblink"] = {"mode": "quick", "url": "", "token": ""}
        CF.save(cfg)
        try:
            os.remove(ngrok_web_config())
        except OSError:
            pass
        print("WEB address: a quick Cloudflare address (a second tunnel, new every start). The address of  link  (also quick unless you made it fixed) is the SERVER address for the apps.")
        print("Both addresses are new every time the server starts. So that the apps still find the server: %s github USER/REPO   and   %s publish token" % (CMD, CMD))
        print("Start it:  %s --tunnel      (needs cloudflared:  pkg install cloudflared)" % CMD)
        if read_pid():
            print("The server that is running keeps its old addresses until you restart it:  %s stop  and start again." % CMD)
        return 0
    if mode in ("off", "none", "remove"):
        cfg["weblink"] = {"mode": "", "url": "", "token": ""}
        CF.save(cfg)
        try:
            os.remove(ngrok_web_config())
        except OSError:
            pass
        print("No separate web address any more: the address of  link  serves the web page and the apps again.")
        return 0
    if mode not in ("ngrok", "cloudflare", "own") or len(rest) < 2:
        print("usage:  %s link web quick  |  ngrok DOMAIN  |  cloudflare HOSTNAME [TUNNEL-TOKEN]  |  own https://ADDRESS  |  off" % CMD)
        return 2
    host = re.sub(r"^https?://", "", rest[1].strip().lower()).strip("/")
    if not re.fullmatch(r"[a-z0-9.\-]{3,190}", host) or "." not in host:
        print("That is not a web name: %s   (like  my-web.ngrok-free.dev )" % rest[1])
        return 2
    if host == urlsplit(srv.get("url") or "").hostname:
        print("That is the SERVER address already (link). The web address must be a different name.")
        return 2
    token = ""
    if mode == "ngrok":
        tok = rest[2] if len(rest) > 2 else ""
        if not tok:
            import getpass
            try:
                tok = getpass.getpass("ngrok authtoken of the account that owns %s (not shown; Enter = use the ngrok account of this phone): " % host)
            except (EOFError, KeyboardInterrupt):
                tok = ""
        tok = tok.strip()
        if tok:
            if not re.fullmatch(r"[A-Za-z0-9_\-]{20,200}", tok):
                print("That is not an ngrok authtoken. Nothing was saved.")
                return 1
            _write_ngrok_web_config(tok)
            print("ngrok authtoken of the web account: saved (readable by you only, used only for the web address).")
        else:
            try:
                os.remove(ngrok_web_config())
            except OSError:
                pass
            print("No separate token: the same ngrok account as the server address (it needs TWO domains - the free plan has one).")
    if mode == "cloudflare" and len(rest) > 2:
        token = rest[2].strip()
        if not re.fullmatch(r"[A-Za-z0-9_\-=.]{20,600}", token):
            print("That is not a tunnel token. Nothing was saved.")
            return 1
    cfg["weblink"] = {"mode": mode, "url": "https://" + host, "token": token}
    if host not in cfg["allow_hosts"]:
        cfg["allow_hosts"].append(host)
    CF.save(cfg)
    print("WEB address saved: https://%s   (%s)" % (host, mode))
    print("From now on: https://%s = the web page for browsers.  The address of  link  = the SERVER address for the apps (a browser there is sent to the web address)." % host)
    if not srv.get("url"):
        print("!! The server address is still a quick one (new every start). Make it fixed too:  %s link ngrok|cloudflare|own ..." % CMD)
    if mode == "ngrok":
        print("ngrok FREE: every account has 1 GB per month and 20,000 requests per month - the web address and the server address each count on THEIR account.")
    if mode == "cloudflare":
        print("In the Cloudflare dashboard %s needs a public hostname %s -> http://localhost:%d" % ("that tunnel" if token else "the tunnel of the server address", host, cfg["port"]))
    if mode == "own":
        print("Point your own proxy / tunnel at http://127.0.0.1:%d ." % cfg["port"])
    print("Start it:  %s --tunnel" % CMD)
    if read_pid():
        print("The server that is running keeps its old addresses until you restart it:  %s stop  and start again." % CMD)
    return 0


def cmd_link(o):
    """rofpalys server N link [quick | ngrok DOMAIN [AUTHTOKEN] | cloudflare HOSTNAME [TUNNEL-TOKEN] | own https://ADDRESS | web ...]
    A FIXED public address: the same after the server was off and on again.  link web ...: a separate address for the web page (this one is then for the apps)."""
    cfg = CF.load()
    rest = o["rest"]
    cur = cfg.get("link") or {}
    if rest and rest[0].lower() == "web":
        return cmd_link_web(cfg, rest[1:])
    if not rest:
        m = cur.get("mode", "quick")
        if m == "quick" or not cur.get("url"):
            print("Public address: QUICK - %s --tunnel gives a new address every time the server starts." % CMD)
            print("A FIXED address (the same when the server was off and on again) - pick one:")
        else:
            print("Public address: %s   (%s, fixed)   start it with:  %s --tunnel" % (cur["url"], m, CMD))
            print("Change it:")
        print("  %s link ngrok YOUR-DOMAIN.ngrok-free.dev [AUTHTOKEN] ngrok account: the domain shown at dashboard.ngrok.com > Domains (free: 1 GB/month, 1 domain per account)" % CMD)
        print("  %s link cloudflare HOSTNAME [TUNNEL-TOKEN]           a Cloudflare tunnel + a hostname of your own domain (Zero Trust > Tunnels)" % CMD)
        print("  %s link own https://ADDRESS                          you run the tunnel / proxy yourself (Tailscale Funnel, a router, a server); this only tells the apps the address" % CMD)
        print("  %s link quick                                        back to a new address every start" % CMD)
        print("  %s link web ...                                      a SEPARATE address for browsers: this one is then only for the apps (see: %s link web)" % (CMD, CMD))
        print("Each phone has its OWN fixed address (phone A and phone B: two addresses); the app keeps both and uses the one that answers.")
        wl = cfg.get("weblink") or {}
        if wl.get("url"):
            print("WEB address (browsers): %s   (%s)" % (wl["url"], wl["mode"]))
        return 0
    mode = rest[0].lower()
    if mode in ("quick", "off", "none"):
        cfg["link"] = {"mode": "quick", "url": "", "token": ""}
        CF.save(cfg)
        print("Back to a quick address (new every start).")
        return 0
    if mode not in ("ngrok", "cloudflare", "own") or len(rest) < 2:
        print("usage:  %s link ngrok DOMAIN [AUTHTOKEN]  |  cloudflare HOSTNAME [TUNNEL-TOKEN]  |  own https://ADDRESS  |  quick" % CMD)
        return 2
    host = re.sub(r"^https?://", "", rest[1].strip().lower()).strip("/")
    if not re.fullmatch(r"[a-z0-9.\-]{3,190}", host) or "." not in host:
        print("That is not a web name: %s   (like  my-music.ngrok-free.dev )" % rest[1])
        return 2
    url = "https://" + host
    token = ""
    if mode == "ngrok" and len(rest) > 2:
        if shutil_which("ngrok"):
            try:
                r = subprocess.run(["ngrok", "config", "add-authtoken", rest[2]], capture_output=True, text=True, timeout=30)
                print("ngrok authtoken: %s" % ("saved in the ngrok config" if r.returncode == 0 else "NOT saved (%s)" % (r.stderr or r.stdout).strip()[:100]))
            except (OSError, subprocess.SubprocessError):
                print("ngrok authtoken: could not run ngrok.")
        else:
            print("ngrok is not installed yet (ARM64 build: https://ngrok.com/download ); run later:  ngrok config add-authtoken TOKEN")
    if mode == "cloudflare":
        token = rest[2] if len(rest) > 2 else ""
        if not token:
            import getpass
            try:
                token = getpass.getpass("Tunnel token (from the Cloudflare dashboard, not shown): ")
            except (EOFError, KeyboardInterrupt):
                token = ""
        token = token.strip()
        if not re.fullmatch(r"[A-Za-z0-9_\-=.]{20,600}", token):
            print("That is not a tunnel token (a long text from Cloudflare > Zero Trust > Networks > Tunnels). Nothing was saved.")
            return 1
    cfg["link"] = {"mode": mode, "url": url, "token": token}
    if host not in cfg["allow_hosts"]:
        cfg["allow_hosts"].append(host)
    CF.save(cfg)
    print("Fixed address saved: %s   (%s)" % (url, mode))
    print("For the apps (so nobody has to type a server name): put it in the file  server.json  of your GitHub repository:   {\"servers\": [\"%s\"]}\n"
          "   (or in the repository variable ROFPALYS_SERVERS), push, and the next APK / Windows build has this address built in.\n"
          "   Want browsers on ANOTHER address?  %s link web ...   (then this one is only for the apps)" % (url, CMD))
    if mode == "ngrok":
        print("ngrok FREE plan: 1 GB data per month, 20,000 requests per month, ONE domain per ngrok account (phone A and phone B need two ngrok accounts),\n"
              "and a one-time 'Visit Site' page in the browser (again every 7 days). Music uses 1 GB quickly: when it is used up the address stops answering until next month.")
    if mode == "cloudflare":
        print("In the Cloudflare dashboard that tunnel needs a public hostname %s  ->  service  http://localhost:%d" % (host, cfg["port"]))
    if mode == "own":
        print("Start your own tunnel / proxy to  http://127.0.0.1:%d ; the server uses this address as soon as it runs (no --tunnel needed)." % cfg["port"])
    else:
        print("Start it:  %s --tunnel      (the address is %s every time)" % (CMD, url))
    if read_pid():
        print("The server that is running keeps its old address until you restart it:  %s stop  and start again." % CMD)
    return 0


def cmd_add(o):
    """rofpalys server N add ADDRESS [KEY]"""
    rest = o["rest"]
    if not rest:
        print("usage:  %s add ADDRESS-OF-THE-OTHER-SERVER [ITS-LINK-KEY]\n        (the key is only needed the first time: it is in the banner of the other server, or:  %s key )" % (CMD, RL.OTHER_COMMAND))
        return 2
    url, key = FL.split_address(rest[0])
    if len(rest) > 1:
        key = FL.norm_key(rest[1]) or key
    fl = FL.Fleet(None, log=lambda m: None)
    try:
        pid, info = fl.pair(url, key, _running_url())
    except FL.PeerError as e:
        print("Could not add that server: %s" % e)
        return 1
    p = fl.peers().get(pid, {})
    print("Added: server %s (%s) at %s" % (p.get("role") or "?", p.get("name") or pid, p.get("url")))
    print("The two servers know each other now (the other one also knows this one). Keep both running: the songs of both phones are shown together.")
    if not _running_url():
        print("This server is not running or has no public address yet: start it (%s --tunnel) - it tells the other one its address by itself." % CMD)
    _kick_running()
    return 0


def cmd_key(o):
    fl = FL.Fleet(None, log=lambda m: None)
    if o["rest"] and o["rest"][0] == "new":
        print("New link key: %s   (servers that are paired already keep working; only a NEW pairing needs it)" % fl.new_link_key())
        _kick_running()
    else:
        print("Link key of %s: %s" % (RL.NAME, fl.key))
        print("On the other phone:   %s add ADDRESS-OF-THIS-SERVER %s" % (RL.OTHER_COMMAND, fl.key))
    return 0


def cmd_servers(o):
    fl = FL.Fleet(None, log=lambda m: None)
    run = read_pid()
    print("This server : %s (phone %s)  %s" % (RL.NAME, RL.PHONE, "running" if run else "not running"))
    if run and run.get("url"):
        print("   address  : %s" % run["url"])
    ps = fl.peers()
    if not ps:
        print("Other server: none yet.   %s add ADDRESS KEY" % CMD)
        return 0
    for pid, p in ps.items():
        try:
            st = fl.call(pid, "GET", "/peer/state", timeout=6) if p["url"] else None
            seen = "ONLINE (%d songs)" % st["count"] if st and st.get("id") == pid else "not answering"
        except FL.PeerError as e:
            seen = "not answering (%s)" % e
        print("Other server: server %s (%s)  %s" % (p["role"] or "?", p["name"] or pid, seen))
        print("   address  : %s" % (p["url"] or "not known yet"))
    return 0


def cmd_remove(o):
    FL.Fleet(None, log=lambda m: None).remove()
    print("The other server is forgotten. Accounts and profiles that were copied stay here.")
    _kick_running()
    return 0


def cmd_github(o):
    cfg = CF.load()
    if not o["rest"]:
        cur = DL.parse_repo(cfg.get("github") or DL.settings(cfg)["github"])
        if cur:
            print("Your GitHub: %s   (the web page's download buttons go to  https://github.com/%s/releases/latest )" % (cur, cur))
        else:
            print("Your GitHub is not set.   %s github USER/REPO     (the repository made from the folder rofpalys_app)" % CMD)
        return 0
    if o["rest"][0] in ("off", "none", "clear"):
        cfg["github"] = ""
        CF.save(cfg)
        _kick_running()
        print("Cleared (the file rofpalys_web/downloads.json may still name one).")
        return 0
    repo = DL.parse_repo(o["rest"][0])
    if not repo:
        print("That is not a GitHub repository. Write it like  USER/REPO  or  https://github.com/USER/REPO")
        return 2
    cfg["github"] = repo
    CF.save(cfg)
    _kick_running()
    inf = DL.info(cfg)
    print("Saved. The download buttons of the web page now go to:\n  Android : %s\n  Windows : %s\n  Termux  : %s" % (inf["android"]["url"], inf["windows"]["url"], inf["termux"]["all"]))
    print("(They work after the workflow of that repository made its first release.  See rofpalys_app/docs/SETUP.md)")
    return 0


def cmd_publish(o):
    """rofpalys server N publish [token | check | now | off]   the address of this server -> server.json of your GitHub (the apps read it)"""
    cfg = CF.load()
    rest = o["rest"]
    sub = rest[0].lower() if rest else "status"
    repo = DL.info(cfg).get("repo", "")
    if sub == "token":
        import getpass
        if len(rest) > 1:
            print("Do not write the token after the command (the terminal would keep it in its history). It is asked now - it is not shown:")
        try:
            tok = getpass.getpass("GitHub token (not shown): ")
        except (EOFError, KeyboardInterrupt):
            print("\nNothing was saved.")
            return 1
        err = PB.set_token(tok)
        if err:
            print(err + " Nothing was saved.")
            return 1
        print("Token saved (in a file that only you can read; it is never printed or sent anywhere but api.github.com).")
        if not repo:
            print("Next: your repository:   %s github USER/REPO" % CMD)
        else:
            print("The repository is %s. Does GitHub let this token write there? Look:  %s publish check" % (repo, CMD))
            print("Then start the server with --tunnel: its address is published by itself.")
        _kick_running()                                      # a running server publishes at once
        return 0
    if sub in ("off", "forget", "clear"):
        print("Token removed: nothing is published any more." if PB.clear_token() else "There was no token.")
        return 0
    tok = PB.get_token()
    if sub == "check":
        if not repo or not tok:
            print("Not ready:%s%s" % ("  no repository (%s github USER/REPO)" % CMD if not repo else "", "  no token (%s publish token)" % CMD if not tok else ""))
            return 1
        print("Looking at the token (nothing is changed on GitHub) ...")
        ok, lines = PB.check(repo, tok, RL.ROLE)
        print("\n".join(lines))
        return 0 if ok else 1
    if sub == "now":
        if not repo or not tok:
            print("Not ready:%s%s" % ("  no repository (%s github USER/REPO)" % CMD if not repo else "", "  no token (%s publish token)" % CMD if not tok else ""))
            return 1
        d = read_pid()
        if not d:
            print("The server is not running. Start it with --tunnel: it publishes its address by itself.")
            return 1
        if not str(d.get("url") or "").startswith("https://"):
            print("The running server has no public https address (started without --tunnel?).")
            return 1
        t0 = int(time.time())
        _kick_running()
        for _ in range(60):
            time.sleep(0.5)
            st = PB.last_status()
            if st.get("t", 0) >= t0:
                print(("OK: " if st.get("ok") else "NOT published: ") + str(st.get("msg")))
                return 0 if st.get("ok") else 1
        print("No answer yet (GitHub is slow?). Look in a minute:  %s publish" % CMD)
        return 1
    if sub not in ("status", "show"):
        print("usage:  %s publish [token | check | now | off]" % CMD)
        return 2
    print("GitHub repository : %s" % (repo or "not set   (%s github USER/REPO)" % CMD))
    print("GitHub token      : %s" % ("saved (not shown)" if tok else "not set   (%s publish token)" % CMD))
    st = PB.last_status()
    if st:
        print("Last time         : %s - %s" % (time.strftime("%Y-%m-%d %H:%M", time.localtime(st.get("t", 0))), ("OK: " if st.get("ok") else "NOT published: ") + str(st.get("msg"))))
    if repo:
        rem = PB.read_remote(repo, tok)
        if rem is None:
            print("On GitHub now     : (could not read server.json of %s)" % repo)
        else:
            print("On GitHub now     : servers = %s   web = %s   (the apps read this)" % (", ".join(rem.get("servers") or []) or "-", rem.get("web") or "-"))
    d = read_pid()
    print("This server now   : %s" % (d.get("url") if d and d.get("url") else ("running, no public address" if d else "not running")))
    return 0


def cmd_status():
    d = read_pid()
    if not d:
        print("rofpalys web is not running.   Start: rofpalys web --lan")
        return 1
    print("rofpalys web is running (pid %d, port %d, %s%s, since %s)." % (d["pid"], d["port"], "LAN" if d.get("lan") else "this phone only", "",
                                                                       time.strftime("%H:%M", time.localtime(d.get("started", 0)))))
    if d.get("url"):
        print("address: %s" % d["url"])
    cmd_servers({"rest": []})
    return 0


def cmd_stop():
    d = read_pid()
    if not d:
        print("rofpalys web is not running.")
        return 0
    try:
        os.kill(int(d["pid"]), signal.SIGTERM)
    except OSError as e:
        print("could not stop it: %s" % e)
        return 1
    for _ in range(30):
        time.sleep(0.1)
        if not _pid_alive(int(d["pid"])):
            break
    print("rofpalys web stopped.")
    return 0


def wake_lock(on):
    import shutil
    exe = shutil.which("termux-wake-lock" if on else "termux-wake-unlock")
    if exe:
        try:
            subprocess.run([exe], timeout=5, capture_output=True)
        except Exception:
            pass
    return bool(exe)


def cmd_start(o):
    cfg = CF.load()
    changed = False
    if o["port"]:
        if not 1024 <= o["port"] <= 65500:
            raise SystemExit("the port must be between 1024 and 65500")
        cfg["port"], changed = o["port"], True
    if o["lan"] is not None and o["lan"] != cfg["lan"]:
        cfg["lan"], changed = o["lan"], True
    if o["download"] is not None and o["download"] != cfg["allow_download"]:
        cfg["allow_download"], changed = o["download"], True
    for h in o["hosts"]:
        if re.fullmatch(r"[a-z0-9.\-]{1,200}", h) and h not in cfg["allow_hosts"]:
            cfg["allow_hosts"].append(h)
            changed = True
    if o["streams"]:
        cfg["max_streams"], changed = max(1, min(200, o["streams"])), True
    if o["signup"] and o["signup"] != cfg["signup"]:
        cfg["signup"], changed = o["signup"], True
    if o["max_accounts"]:
        cfg["max_accounts"], changed = max(1, min(5000, o["max_accounts"])), True
    if o["public_url"]:
        hn = urlsplit(o["public_url"]).hostname.lower()
        if hn not in cfg["allow_hosts"]:
            cfg["allow_hosts"].append(hn)
            changed = True
    if changed:
        CF.save(cfg)
    if read_pid():
        print("rofpalys web is already running (rofpalys web status / rofpalys web stop).")
        return 1
    if o["daemon"]:
        args = [a for a in o["argv"] if a not in ("--daemon", "start", "run", "serve")]
        logf = os.path.join(CF.CACHE_DIR, "web.log")
        os.makedirs(CF.CACHE_DIR, exist_ok=True)
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(p for p in sys.path if p), PYTHONUNBUFFERED="1", NO_COLOR="1")
        with open(logf, "a") as lf:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "start"] + args, stdin=subprocess.DEVNULL, stdout=lf, stderr=lf,
                             start_new_session=True, env=env)
        for _ in range(50):
            time.sleep(0.2)
            if read_pid():
                break
        print("rofpalys web runs in the background (log: %s).   Stop: rofpalys web stop" % (logf,))
        return 0
    host = "0.0.0.0" if cfg["lan"] or o["lan"] else "127.0.0.1"
    app = App(cfg, o["folders"], o["verbose"])
    app.public_url = o["public_url"]
    lk = cfg.get("link") or {}
    if not app.public_url and lk.get("mode") == "own" and lk.get("url"):      # your own tunnel / proxy: the address is fixed, you start the tunnel yourself
        app.public_url = lk["url"]
        app.allow_hosts.add(urlsplit(lk["url"]).hostname.lower())
    app.lan = host == "0.0.0.0"
    app.port = cfg["port"]
    try:
        srv = make_server(app, host, cfg["port"])
    except OSError as e:
        raise SystemExit("cannot listen on %s:%d - %s   (another program uses the port? try --port %d)" % (host, cfg["port"], e.strerror or e, cfg["port"] + 1))
    app.srv = srv
    app.start()
    woke = wake_lock(True) if o["wake"] else False
    t_start = int(time.time())
    write_pid(cfg["port"], host == "0.0.0.0", o["apk"], app.own_url(), t_start)
    tproc, turl = (None, "")
    wproc, wurl = (None, "")
    wl = cfg.get("weblink") or {}
    jobs = {}                                                # the tunnels start at the same time (a quick address needs a few seconds each)
    if wl.get("url") or wl.get("mode") == "quick":           # a SEPARATE web address: own tunnel (ngrok: a second account; quick: a second quick address; Cloudflare: the same tunnel can carry it), or your own proxy
        if o["tunnel"] and wl["mode"] in ("ngrok", "quick"):
            jobs["web"] = (wl, False)
        elif o["tunnel"] and wl["mode"] == "cloudflare" and wl.get("token"):
            jobs["web"] = (wl, False)
        else:
            wurl = wl.get("url", "")                         # cloudflare without its own token: a second hostname of the SAME tunnel; own: your proxy
    if o["tunnel"]:
        jobs["srv"] = (cfg.get("link"), True)
    elif app.public_url:
        turl = app.public_url
    found = {}

    def _go(name, link, primary):
        found[name] = start_tunnel(cfg["port"], app, link, primary=primary)
    ths = [threading.Thread(target=_go, args=(n,) + jb, name="tunnel-" + n, daemon=True) for n, jb in jobs.items()]
    for t in ths:
        t.start()
    for t in ths:
        t.join(75)
    if "web" in found:
        wproc, wurl = found["web"]
    if "srv" in found:
        tproc, turl = found["srv"]
    if wl.get("mode") == "quick" and not wurl:               # the quick web address did not come up: one address serves everything, as before
        app.web_url, app.web_host = "", ""
    write_pid(cfg["port"], host == "0.0.0.0", o["apk"], app.own_url(), t_start)       # now with the public address (the command  add  reads it)
    app.fleet.kick()                                         # tell the other server our (new) address
    app.fleet.poll_now(5.0)                                  # look once before the banner says "2 servers" or not
    banner(app, host, cfg["port"], cfg, turl, o["tunnel"], wurl)

    def publish_kick():                                      # the (new) address -> server.json of the GitHub (in the background; tries again while the phone has no internet yet)
        if app.public_url.startswith("https://") and app.publisher.configured():
            return app.publisher.kick(app.public_url, app.web_url)
        return False
    if publish_kick():
        log("GitHub: publishing the address ...")
    if woke:
        print(col("d", "  Wake lock is on: Android keeps the server alive while the screen is off."))

    def stop(*_):
        raise KeyboardInterrupt

    def fleet_changed(*_):                                   # "rofpalys server N add / github ..." while the server runs
        try:
            cfg["github"] = CF.load()["github"]
        except Exception as e:
            log("config reload failed: %r" % (e,))
        app.fleet.sync_file()
        app.fleet.kick()
        publish_kick()                                       # "rofpalys server N publish now / token"
    try:
        signal.signal(signal.SIGTERM, stop)
        if hasattr(signal, "SIGUSR2"):
            signal.signal(signal.SIGUSR2, fleet_changed)
        if hasattr(signal, "SIGUSR1"):
            signal.signal(signal.SIGUSR1, lambda *_: app.request_restart())      # "rofpalys server N update" while the server runs
    except (ValueError, OSError):
        pass
    try:
        srv.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        print("\nStopping...")
        try:
            srv.server_close()
        except Exception:
            pass
        app.close()
        for pr in (tproc, wproc):
            if pr:
                try:
                    pr.terminate()
                except Exception:
                    pass
        if woke:
            wake_lock(False)
        try:
            os.remove(PIDFILE)
        except OSError:
            pass
    if app.restart:                                          # the update loaded new files: the same command line again (the tunnels were closed above)
        print("Restarting with the new files ...")
        time.sleep(2.5 if (tproc or wproc) else 0.5)
        argv_now = list(getattr(sys, "orig_argv", None) or ([sys.executable] + sys.argv))
        try:
            os.execvp(argv_now[0], argv_now)
        except OSError:
            try:
                os.execv(sys.executable, [sys.executable] + sys.argv)
            except OSError as e:
                print("Could not restart by itself (%s): start it again:  %s --tunnel" % (e, CMD))
    return 0


def cmd_update(o):
    """rofpalys server N update [check]   load the newest files of YOUR GitHub (the same as "Update now" in the app)"""
    cfg = CF.load()
    repo = DL.info(cfg).get("repo", "")
    if not repo:
        print("Your GitHub is not set:  %s github USER/REPO   (the repository you made from the folder rofpalys_app)" % CMD)
        return 1
    st = UP.status(repo, VERSION, True)
    why = {"no_repo": "no GitHub set", "network": "GitHub does not answer (no internet?)", "not_found": "the file VERSION was not found in %s (is the repository public and does it have the file VERSION?)" % repo}
    if st["error"]:
        print("Could not look at %s: %s" % (repo, why.get(st["error"], st["error"])))
        return 1
    print("This server: %s    newest on GitHub (%s): %s" % (VERSION, repo, st["latest"]))
    if o["rest"][:1] == ["check"]:
        print("A new version is ready.  Load it:  %s update" % CMD if st["state"] == "new" else "Up to date.")
        return 0
    res = UP.apply(repo, VERSION, os.path.dirname(HERE), lambda m: print("  " + m))
    if res.get("error") == "same":
        print("Nothing to load: the files here are the same as on GitHub.")
        return 0
    if not res.get("ok"):
        print("Not updated (%s): the files here were not changed (or were put back)." % {"network": "download failed", "bad_zip": "that is not a Rofpalys repository", "too_big": "too big", "bad_code": "a file did not pass the check",
                                                                                        "write": "a file could not be written", "busy": "another update is running"}.get(res.get("error"), res.get("error")))
        return 1
    print("Updated: %d file(s) (the old ones are in %s)." % (res["changed"], res["backup"]))
    d = read_pid()
    if d and hasattr(signal, "SIGUSR1"):
        try:
            os.kill(int(d["pid"]), signal.SIGUSR1)
            print("The running server restarts itself now (everybody stays signed in).")
            return 0
        except OSError:
            pass
    print("Start it again to use the new files:  %s --tunnel" % CMD)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        o = parse_args(argv)
    except ValueError:
        print("a number was expected   (rofpalys web --help)")
        return 2
    except SystemExit as e:
        print(e)
        return 2
    if o["help"] or o["cmd"] in ("help",):
        print(usage())
        return 0
    cmd = o["cmd"]
    if cmd in ("start", "run", "serve"):
        return cmd_start(o)
    if cmd == "pin":
        print("There is no access code any more (5.18): people sign in with an account (e-mail or phone + password).\nThe owner makes accounts with:  %s account add NAME-or-E-MAIL-or-PHONE" % CMD)
        return 0
    if cmd == "update":
        return cmd_update(o)
    if cmd == "notify":
        return cmd_notify(o)
    if cmd == "link":
        return cmd_link(o)
    if cmd == "account":
        return cmd_account(o)
    if cmd in ("users", "register"):
        return cmd_users(o)
    if cmd == "add":
        return cmd_add(o)
    if cmd == "key":
        return cmd_key(o)
    if cmd in ("servers", "peers"):
        return cmd_servers(o)
    if cmd in ("remove", "forget"):
        return cmd_remove(o)
    if cmd == "github":
        return cmd_github(o)
    if cmd == "publish":
        return cmd_publish(o)
    if cmd == "status":
        return cmd_status()
    if cmd == "stop":
        return cmd_stop()
    print("unknown: %s\n\n%s" % (cmd, usage()))
    return 2


if __name__ == "__main__":
    sys.exit(main())

# END-OF-FILE rofpalys_web_server.py
