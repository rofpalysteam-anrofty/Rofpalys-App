# -*- coding: utf-8 -*-
# Rofpalys Web - access: account login cookie, slow-down for wrong guesses, host check
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""Nothing of the library is served without a login, and the only login is an ACCOUNT (an e-mail address or a phone number + a password; there is no access code any more).
After a correct password the browser / the app gets a cookie that is SIGNED with the secret of the server (HMAC-SHA256): HttpOnly (a script cannot read it), SameSite=Strict
(another web site cannot use it), valid for N days, and worthless once the account is deleted or its password was changed or reset by the owner (the "epoch" of the account).
A client that guesses wrong too often is slowed down (5 tries per minute per address, and a global brake for many addresses). The Host header must be an address, localhost,
or a name you allowed (DNS rebinding)."""
import base64
import hashlib
import hmac
import ipaddress
import json
import re
import threading
import time

import rofpalys_web_config as CF

COOKIE = "rfp_s"
FAILS, WINDOW = 5, 60.0                                      # wrong passwords per address per minute
GLOBAL_FAILS, GLOBAL_WINDOW = 60, 600.0                      # wrong passwords from everywhere in 10 minutes -> every login waits
NAME_RE = re.compile(r"[^\w .\-]", re.U)


def clean_name(name):
    """A display name: letters, digits, space, dot, dash, underscore; 1..24 characters; never empty."""
    n = NAME_RE.sub("", str(name or "")).strip()[:24].strip()
    return n or "Guest"


def user_id(name):
    """Stable id of a profile name (the same name on another phone is the same profile)."""
    return hashlib.sha1(("rofpalys-user:" + name.lower()).encode("utf-8")).hexdigest()[:12]


def host_ok(host, allow=()):
    """True for an IP address, localhost or a name in `allow`; False for any other web name."""
    if not host:
        return True
    h = host.strip()
    if h.startswith("["):
        h = h[1:h.find("]")] if "]" in h else h
    else:
        h = h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    h = h.lower()
    if h == "localhost" or h in allow:
        return True
    try:
        ipaddress.ip_address(h)
        return True
    except ValueError:
        return False


class Auth:
    def __init__(self, cfg):
        self.cfg = cfg
        self.lock = threading.Lock()
        self.fails = {}
        self.gfails = []
        self.accounts = None                                 # set by the server

    def wait_seconds(self, ip):
        """0 when this address may try; else how many seconds it must wait."""
        now = time.time()
        with self.lock:
            self.gfails = [t for t in self.gfails if now - t < GLOBAL_WINDOW]
            if len(self.gfails) >= GLOBAL_FAILS:
                return int(GLOBAL_WINDOW - (now - self.gfails[0])) + 1
            f = self.fails.get(ip)
            if not f:
                return 0
            if now - f[1] > WINDOW:
                self.fails.pop(ip, None)
                return 0
            return int(WINDOW - (now - f[1])) + 1 if f[0] >= FAILS else 0

    def fail(self, ip):
        now = time.time()
        with self.lock:
            f = self.fails.get(ip)
            if not f or now - f[1] > WINDOW:
                self.fails[ip] = [1, now]
            else:
                f[0] += 1
            self.gfails.append(now)
            if len(self.fails) > 500:
                for k in sorted(self.fails, key=lambda k: self.fails[k][1])[:250]:
                    self.fails.pop(k, None)

    def ok(self, ip):
        with self.lock:
            self.fails.pop(ip, None)

    # ---- login of an ACCOUNT: v2.<json>.<signature>, signed with its own secret, bound to the epoch of the account
    def _asig(self, body):
        return hmac.new(bytes.fromhex(self.cfg["acc_secret"]), body.encode("utf-8"), hashlib.sha256).hexdigest()[:40]

    def make_account_token(self, aid, epoch, remember=True):
        """remember = False ("Remember me" not ticked): the sign-in lasts one day at most and the cookie is a session cookie (gone when the browser / app closes)."""
        exp = int(time.time()) + (int(self.cfg["session_days"]) if remember else 1) * 86400
        raw = json.dumps({"a": aid, "e": int(epoch), "x": exp}, separators=(",", ":")).encode("ascii")
        body = "v2." + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
        return body + "." + self._asig(body)

    def read_session(self, token, accounts=None):
        """-> (display name, user id, "account") or None. A login only counts while the account still exists and still has that epoch."""
        t = str(token)
        if t.startswith("v2."):
            try:
                _v, b, sig = t.split(".")
                if accounts is None or not hmac.compare_digest(sig.encode("ascii"), self._asig("v2." + b).encode("ascii")):
                    return None
                d = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)).decode("ascii"))
                if int(d["x"]) < time.time():
                    return None
                acc = accounts.session(d["a"], d["e"])
                return (acc["name"], d["a"], "account") if acc else None
            except Exception:
                return None
        return None                                          # the old access-code cookies (before 5.18) are no longer accepted

    def cookie_header(self, token, secure=False, clear=False, remember=True):
        days = int(self.cfg["session_days"])
        parts = ["%s=%s" % (COOKIE, "" if clear else token), "Path=/", "HttpOnly", "SameSite=Strict"]
        if clear or remember:
            parts.append("Max-Age=%d" % (0 if clear else days * 86400))
        if secure:
            parts.append("Secure")
        return "; ".join(parts)

# END-OF-FILE rofpalys_web_auth.py
