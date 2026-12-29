# -*- coding: utf-8 -*-
# Rofpalys Server - "Publish": put the (new) public address of this server into the file server.json of YOUR GitHub repository
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""Why: a quick Cloudflare address (https://something.trycloudflare.com) is NEW every time the server starts. The apps (Android / Windows) must find the new one by themselves.
So every time the server starts it writes its address into  server.json  of your GitHub repository (a normal commit, made through the GitHub API), and the apps
read that file (https://raw.githubusercontent.com/USER/REPO/HEAD/server.json) when they open, and again when they lose the server (the button "Update").
Nothing is rebuilt: the APK is built once, it only knows WHERE to look (the repository), and the address is looked up at run time.

    rofpalys server N github USER/REPO     which repository (the same one as for the download buttons and the in-app Update)
    rofpalys server N publish token        the GitHub token that may write to it - YOU type it in Termux (not shown, kept in a file that only you can read)
    rofpalys server N publish              what is set up, what was published last, what GitHub shows now
    rofpalys server N publish check        look at the token (nothing is changed): whose it is, may it write there - and if not, why (GitHub's own words)
    rofpalys server N publish now          publish the address of the running server again (after a bad network / after the token was set)
    rofpalys server N publish off          forget the token (nothing is published any more)

The token: GitHub > Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate: Repository access = ONLY that one repository,
Permissions > Repository permissions > Contents = Read and write. Nothing else. (A classic token with the scope "repo" works too, but it can do much more.)
The token is never put on a command line, never printed, never sent anywhere except api.github.com.

What is written (server.json):  "server_1": "https://....", "server_2": "https://....", "servers": [both, in order], "web": "https://.... (browsers)", "updated_1": "2026-12-28T06:50:00Z"
A commit that changes nothing is not made (a fixed address that did not change). The commit message contains [skip ci] so that GitHub does not build the apps again for it.
Standard library only."""
import base64
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

try:
    import rofpalys_web_config as CF
except Exception:                                            # pragma: no cover - only when this file is used on its own
    CF = None

API = "https://api.github.com"
FILE = "server.json"
UA = "RofpalysPublish/1"
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9_\-]{20,255}$")
URL_RE = re.compile(r"^https://[A-Za-z0-9.\-]{3,190}$")
RETRY_WAIT = (0, 6, 15, 30, 60, 120, 240)                   # seconds before each try: a phone that has just started is often not online for a few seconds
NOTE = ("The address(es) of the Rofpalys server(s). The servers write \"server_1\" / \"server_2\" / \"servers\" / \"web\" / \"updated_N\" here by themselves "
        "(rofpalys server 1 publish); the Android and Windows apps read this file to find the server. \"repo\" = this repository (the apps look here). "
        "Do not put anything secret in this file: it is public.")


def api_base():
    """https://api.github.com - only the tests may point it to http://127.0.0.1:PORT (an environment variable that is ignored for any other address)."""
    t = os.environ.get("ROFPALYS_GITHUB_API", "")
    return t.rstrip("/") if re.match(r"^http://(127\.0\.0\.1|localhost):\d{2,5}$", t.rstrip("/")) else API


def _private_dir():
    d = os.path.join(CF.WEB_DIR, "private")
    os.makedirs(d, mode=0o700, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def token_file():
    return os.path.join(CF.WEB_DIR, "private", "github_token")


def status_file():
    return os.path.join(CF.CACHE_DIR, "publish.json")


def get_token():
    """The token ('' = none). The file (readable by you only) wins over the environment variable ROFPALYS_GITHUB_TOKEN."""
    for src in ("file", "env"):
        t = ""
        if src == "file":
            try:
                with open(token_file(), "r", encoding="utf-8") as f:
                    t = f.read().strip()
            except OSError:
                t = ""
        else:
            t = os.environ.get("ROFPALYS_GITHUB_TOKEN", "").strip()
        if TOKEN_RE.match(t):
            return t
    return ""


def set_token(tok):
    """Keep the token (0600). Returns '' when it was saved, else the reason."""
    tok = (tok or "").strip()
    if not TOKEN_RE.match(tok):
        return "That does not look like a GitHub token (a long text like github_pat_... or ghp_...)."
    try:
        _private_dir()
        fd = os.open(token_file(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(tok + "\n")
        os.chmod(token_file(), 0o600)
    except OSError as e:
        return "The token could not be saved (%s)." % (e.strerror or e)
    return ""


def clear_token():
    try:
        os.remove(token_file())
        return True
    except OSError:
        return False


def _call(method, url, token, body=None, timeout=25):
    """-> (http status, parsed json or None, response headers (lower case names)). status 0 = no answer (network). The token only goes in the Authorization header."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "User-Agent": UA, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    hdr = {}
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw, code = r.read(2 << 20), r.status
            hdr = {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        try:
            raw, code = e.read(1 << 20), e.code
        except Exception:
            raw, code = b"", e.code
        try:
            hdr = {k.lower(): v for k, v in e.headers.items()}
        except Exception:
            hdr = {}
    except (urllib.error.URLError, OSError, ValueError):
        return 0, None, {}
    try:
        return code, json.loads(raw.decode("utf-8")) if raw else None, hdr
    except (ValueError, UnicodeDecodeError):
        return code, None, hdr


def gh_message(res):
    """GitHub's own reason (the field "message" of its answer), one short line - public text, it never holds the token."""
    m = res.get("message") if isinstance(res, dict) else ""
    return "".join(c if c.isprintable() else " " for c in re.sub(r"\s+", " ", str(m or "")))[:160].strip()


def is_limit(st, res, hdr):
    """True when GitHub says "too many requests" (wait and try again) - not when it says "you may not"."""
    if st == 429:
        return True
    if st != 403:
        return False
    m = gh_message(res).lower()
    return hdr.get("x-ratelimit-remaining") == "0" or "retry-after" in hdr or "rate limit" in m or "abuse" in m


def explain(st, res, hdr, repo, role):
    """An HTTP answer that is not a success -> (what to tell the owner, whether trying again later can help)."""
    msg = gh_message(res)
    if st == 0:
        return "no answer from GitHub (no internet?)", True
    if is_limit(st, res, hdr):
        return "GitHub is limiting the requests for now (%s) - it tries again by itself" % (msg or "HTTP %d" % st), True
    if st >= 500:
        return "GitHub has a problem now (HTTP %d)" % st, True
    if st == 401:
        return "GitHub does not accept the token (wrong, expired or revoked): make a new one and run  rofpalys server %d publish token" % role, False
    if st == 403:
        return ("GitHub refuses the write to %s: \"%s\" - this token has no permission to write there. "
                "Look why:  rofpalys server %d publish check" % (repo, msg or "no reason given", role)), False
    if st == 404:
        return "GitHub does not find %s (is the name right? does the token have access to that repository?)  Look why:  rofpalys server %d publish check" % (repo, role), False
    return "GitHub answered HTTP %d%s" % (st, (": " + msg) if msg else ""), False


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def merge(existing, role, server_url, web_url=""):
    """The new content of server.json. Keys that this module does not know stay as they are."""
    d = dict(existing) if isinstance(existing, dict) else {}
    d["note"] = NOTE
    d["server_%d" % role] = server_url
    d["updated_%d" % role] = _now()
    if web_url:
        d["web"] = web_url
    elif role == 1:
        d["web"] = ""
    d["servers"] = [d[k] for k in ("server_1", "server_2") if isinstance(d.get(k), str) and URL_RE.match(d.get(k) or "")][:4]
    return d


def _same(a, b):
    keys = ("server_1", "server_2", "servers", "web", "repo")
    return all((a or {}).get(k) == (b or {}).get(k) for k in keys)


def publish_full(repo, token, role, server_url, web_url=""):
    """Write the address into server.json of the repository.  -> (ok, text, retry)  (text = what to tell the owner; retry = trying later can help)"""
    if not REPO_RE.match(repo or ""):
        return False, "No GitHub repository is set:  rofpalys server %d github USER/REPO" % role, False
    if not token:
        return False, "No GitHub token yet:  rofpalys server %d publish token" % role, False
    if not URL_RE.match(server_url or ""):
        return False, "The server has no public https address yet (start it with --tunnel).", False
    url = "%s/repos/%s/contents/%s" % (api_base(), repo, FILE)
    for _ in range(3):                                       # a conflict (somebody changed the file between our look and our write): look again
        st, cur, hdr = _call("GET", url, token)
        sha, existing = None, {}
        if st == 200 and isinstance(cur, dict):
            sha = cur.get("sha")
            try:
                existing = json.loads(base64.b64decode(cur.get("content") or "").decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                existing = {}                                # the file is broken: it is written new
        elif st == 404:
            pass                                             # no file yet: it is made below (when the repository itself is not found, the write says so)
        else:
            txt, retry = explain(st, cur, hdr, repo, role)
            return False, txt, retry
        new = merge(existing, role, server_url, web_url)
        new.setdefault("repo", repo)
        if sha and _same(existing, new):
            return True, "already up to date (%s)" % server_url, False
        body = {"message": "server %d address: %s [skip ci]" % (role, server_url.split("//", 1)[1]),
                "content": base64.b64encode((json.dumps(new, indent=2, ensure_ascii=False) + "\n").encode("utf-8")).decode("ascii")}
        if sha:
            body["sha"] = sha
        st, res, hdr = _call("PUT", url, token, body)
        if st in (200, 201):
            return True, "published in %s/%s: %s" % (repo, FILE, server_url), False
        if st in (409, 422):
            time.sleep(1.0)
            continue
        txt, retry = explain(st, res, hdr, repo, role)
        return False, txt, retry
    return False, "GitHub kept refusing the write (conflict): try again with  rofpalys server %d publish now" % role, True


def publish(repo, token, role, server_url, web_url=""):
    """-> (ok, text)"""
    return publish_full(repo, token, role, server_url, web_url)[:2]


def check(repo, token, role):
    """Look at the token WITHOUT changing anything: whose is it, may it write to the repository, and if not - why.  -> (ok, [lines])
    The write permission is tried with a write that GitHub must refuse in any case (a wrong file version number): permission is checked
    first, so "conflict" (409) means "you may write" and "forbidden" (403) means "you may not". Nothing is changed in the repository."""
    out = []
    if not REPO_RE.match(repo or ""):
        return False, ["No GitHub repository is set:  rofpalys server %d github USER/REPO" % role]
    if not token:
        return False, ["No GitHub token yet:  rofpalys server %d publish token" % role]
    base = api_base()
    kind = "fine-grained token" if token.startswith("github_pat_") else "classic token" if token.startswith(("ghp_", "gho_")) else "token"
    out.append("Token            : %s (saved; never shown)" % kind)
    st, me, hdr = _call("GET", base + "/user", token)
    if st == 0:
        return False, out + ["No answer from GitHub (no internet?)"]
    if st == 401:
        return False, out + ["GitHub does not accept the token (wrong, expired or revoked): make a new one and run  rofpalys server %d publish token" % role]
    login = str(me.get("login") or "") if st == 200 and isinstance(me, dict) else ""
    out.append("GitHub account   : %s" % (login or "(not readable: HTTP %d)" % st))
    scopes = hdr.get("x-oauth-scopes")                       # only classic tokens have this
    owner = repo.split("/")[0]
    st, rp, _ = _call("GET", "%s/repos/%s" % (base, repo), token)
    if st == 404:
        return False, out + ["Repository       : %s is not found (wrong name, or the token has no access to it)" % repo,
                             "What to do       : check the name (rofpalys server %d github USER/REPO) and the token's 'Repository access'." % role]
    if st != 200 or not isinstance(rp, dict):
        txt, _r = explain(st, rp, {}, repo, role)
        return False, out + ["Repository       : " + txt]
    owner = str((rp.get("owner") or {}).get("login") or owner)
    out.append("Repository       : %s (%s, owner %s)" % (repo, "private" if rp.get("private") else "public", owner))
    st, cur, _ = _call("GET", "%s/repos/%s/contents/%s" % (base, repo, FILE), token)
    if not (st == 200 and isinstance(cur, dict) and cur.get("sha") and cur.get("content")):
        out.append("Write access     : not tried (there is no %s in the repository yet - the first publish makes it)" % FILE)
        return True, out
    body = {"message": "Rofpalys permission check (nothing is written)", "content": str(cur.get("content")).replace("\n", ""), "sha": "0" * 40}
    st, res, h = _call("PUT", "%s/repos/%s/contents/%s" % (base, repo, FILE), token, body)
    if st in (200, 201, 409, 422):
        out.append("Write access     : YES - %s may write to %s. Start the server with --tunnel, or:  rofpalys server %d publish now" % (login or "this token", repo, role))
        return True, out
    if st == 0:
        return False, out + ["Write access     : no answer from GitHub (no internet?)"]
    if is_limit(st, res, h) or st >= 500 or st not in (401, 403):
        txt, _r = explain(st, res, h, repo, role)
        return False, out + ["Write access     : not known - " + txt]
    out.append("Write access     : NO - GitHub says: \"%s\" (HTTP %d)" % (gh_message(res) or "no reason given", st))
    need = h.get("x-accepted-github-permissions")
    if need:
        out.append("GitHub needs     : %s" % need[:120])
    if login and owner and login.lower() != owner.lower():
        out += ["What to do       : this token belongs to the GitHub account '%s', but the repository belongs to '%s'." % (login, owner),
                "                   Make the token while you are logged in to GitHub as '%s' (or give '%s' Write access to the repository)." % (owner, login)]
    elif kind == "classic token":
        out += ["What to do       : a classic token needs the scope 'repo'%s." % ((" (this one has: %s)" % (scopes or "none")) if scopes is not None else ""),
                "                   Or make a fine-grained token (see below) - it is safer."]
    else:
        out += ["What to do       : open the token on GitHub (Settings > Developer settings > Personal access tokens > Fine-grained tokens) and check:",
                "                   - Resource owner = %s" % (owner or "your account"),
                "                   - Repository access = 'Only select repositories' + %s   (NOT 'Public repositories (read-only)')" % repo.split("/", 1)[1],
                "                   - Permissions > Repository permissions > Contents = Read and write",
                "                   (when a token cannot be changed: make a new one, then  rofpalys server %d publish token )" % role]
    return False, out


def read_remote(repo, token=""):
    """What server.json of the repository holds now (through the API, the same file the apps read) -> dict or None"""
    if not REPO_RE.match(repo or ""):
        return None
    req = urllib.request.Request("%s/repos/%s/contents/%s" % (api_base(), repo, FILE), headers={
        "User-Agent": UA, "Accept": "application/vnd.github.raw+json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.loads(r.read(1 << 20).decode("utf-8"))
        return j if isinstance(j, dict) else None
    except (urllib.error.URLError, OSError, ValueError):
        return None


def last_status():
    try:
        with open(status_file(), "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_status(d):
    try:
        os.makedirs(os.path.dirname(status_file()), exist_ok=True)
        with open(status_file(), "w", encoding="utf-8") as f:
            json.dump(d, f)
    except OSError:
        pass


class Publisher:
    """Runs in the background of the server: publishes the address (and tries again while the network is not there yet)."""

    def __init__(self, role, repo_fn, log):
        self.role, self.repo_fn, self.log = role, repo_fn, log
        self.lock = threading.Lock()
        self.job = None                                      # (server_url, web_url) wanted
        self.running = False
        self.gen = 0

    def configured(self):
        return bool(self.repo_fn() and get_token())

    def kick(self, server_url, web_url=""):
        """Publish this address (a newer call replaces an older one that is still waiting)."""
        if not server_url or not URL_RE.match(server_url):
            return False
        with self.lock:
            self.job, self.gen = (server_url, web_url if URL_RE.match(web_url or "") else ""), self.gen + 1
            if self.running:
                return True
            self.running = True
        threading.Thread(target=self._run, name="web-publish", daemon=True).start()
        return True

    def _run(self):
        try:
            tries = 0
            while True:
                with self.lock:
                    job, gen = self.job, self.gen
                    if job is None:
                        self.running = False
                        return
                wait = RETRY_WAIT[tries] if tries < len(RETRY_WAIT) else 0
                if wait:
                    time.sleep(wait)
                with self.lock:
                    if gen != self.gen:                      # a newer address came while we waited: that one first
                        tries = 0
                        continue
                repo, tok = self.repo_fn(), get_token()
                ok, msg, retry = publish_full(repo, tok, self.role, job[0], job[1])
                _save_status({"t": int(time.time()), "ok": ok, "msg": msg, "repo": repo, "server": job[0], "web": job[1]})
                self.log(("GitHub: " if ok else "GitHub: NOT published - ") + msg)
                retry = retry and not ok
                with self.lock:
                    if gen != self.gen:
                        tries = 0
                        continue
                    if not retry:
                        self.job, self.running = None, False
                        return
                tries += 1
                if tries >= len(RETRY_WAIT):
                    self.log("GitHub: gave up for now. When the phone is online again:  rofpalys server %d publish now" % self.role)
                    with self.lock:
                        self.job, self.running = None, False
                    return
        except Exception as e:                               # never take the server down
            self.log("GitHub: publish stopped (%r)" % (e,))
            with self.lock:
                self.job, self.running = None, False


# END-OF-FILE rofpalys_web_publish.py
