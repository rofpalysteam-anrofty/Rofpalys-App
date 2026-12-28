# -*- coding: utf-8 -*-
# Rofpalys Web - settings of the web server (port, network, signing secret, fixed link)
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""web.json (in the Rofpalys config folder, readable by you only) keeps what must survive a restart: the port, the secret that signs the
login cookies, the extra web names that may be used (a tunnel), the fixed public link (SERVER address, for the apps), the optional separate
web link (WEB address, for browsers) and the switches. (There is no access code any more: people get in with an account.) Everything else is decided by the command line of this run (rofpalys web --help)."""
import json
import os
import re
import secrets
import tempfile

try:
    import rofpalys_library as lib
    CONFIG_DIR, CACHE_DIR = lib.CONFIG_DIR, lib.CACHE_DIR
except Exception:                                            # the server can also run on its own (tests)
    _H = os.path.expanduser("~")
    CONFIG_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(_H, ".config"), "rofpalys")
    CACHE_DIR = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(_H, ".cache"), "rofpalys")

DEFAULT_PORT = 8780
LINK_MODES = ("quick", "ngrok", "cloudflare", "tailscale", "own")   # how --tunnel gets its public address (quick = a new address every start)
WEB_DIR = os.path.join(CONFIG_DIR, "web")                    # profiles live here
CACHE_WEB = os.path.join(CACHE_DIR, "web")                   # covers, converted songs, tag index
CFG_FILE = os.path.join(CONFIG_DIR, "web.json")
DEFAULTS = {"port": DEFAULT_PORT, "lan": False, "allow_hosts": [], "allow_download": False, "max_streams": 24, "max_converts": 2,
            "convert_cache_mb": 600, "session_days": 30, "signup": "open", "max_accounts": 100, "country_code": "62", "acc_secret": "", "github": "", "link": {"mode": "quick", "url": "", "token": ""}, "weblink": {"mode": "", "url": "", "token": ""}}


def load():
    d = dict(DEFAULTS)
    d["link"], d["weblink"], d["allow_hosts"] = dict(DEFAULTS["link"]), dict(DEFAULTS["weblink"]), []
    try:
        with open(CFG_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            if isinstance(raw.get("port"), int) and 1024 <= raw["port"] <= 65500:
                d["port"] = raw["port"]
            for k in ("lan", "allow_download"):
                d[k] = bool(raw.get(k, d[k]))
            hosts = raw.get("allow_hosts")
            if isinstance(hosts, list):
                d["allow_hosts"] = [h.lower() for h in hosts if isinstance(h, str) and re.fullmatch(r"[A-Za-z0-9.\-]{1,200}", h)][:20]
            if raw.get("signup") in ("open", "closed"):
                d["signup"] = raw["signup"]
            elif raw.get("signup") == "code":                # the access code is gone (5.18): "code" becomes "closed" - the owner opens it again with --signup open
                d["signup"] = "closed"
            if isinstance(raw.get("country_code"), str) and re.fullmatch(r"\d{1,4}", raw["country_code"]):
                d["country_code"] = raw["country_code"]
            if isinstance(raw.get("acc_secret"), str) and re.fullmatch(r"[0-9a-f]{64}", raw["acc_secret"]):
                d["acc_secret"] = raw["acc_secret"]
            lk = raw.get("link")
            if isinstance(lk, dict) and lk.get("mode") in LINK_MODES:
                url = str(lk.get("url") or "")[:200]
                tok = str(lk.get("token") or "")[:600]
                if (not url or re.fullmatch(r"https://[A-Za-z0-9.\-]{3,190}", url)) and re.fullmatch(r"[A-Za-z0-9_\-=.]{0,600}", tok):
                    d["link"] = {"mode": lk["mode"], "url": url.lower(), "token": tok}
            wl = raw.get("weblink")                          # the address of the WEB page (browsers); "link" is the SERVER address (the apps) - see  rofpalys server N link web
            if isinstance(wl, dict) and wl.get("mode") == "quick":      # a second quick address (new every start): nothing is kept, it is learned when the tunnel is up
                d["weblink"] = {"mode": "quick", "url": "", "token": ""}
            elif isinstance(wl, dict) and wl.get("mode") in ("ngrok", "cloudflare", "own"):
                url = str(wl.get("url") or "")[:200]
                tok = str(wl.get("token") or "")[:600]
                if re.fullmatch(r"https://[A-Za-z0-9.\-]{3,190}", url) and re.fullmatch(r"[A-Za-z0-9_\-=.]{0,600}", tok):
                    d["weblink"] = {"mode": wl["mode"], "url": url.lower(), "token": tok}
            if isinstance(raw.get("github"), str) and re.fullmatch(r"[A-Za-z0-9._/\-]{0,140}", raw["github"]):
                d["github"] = raw["github"]
            for k, lo, hi in (("max_streams", 1, 200), ("max_converts", 1, 8), ("convert_cache_mb", 50, 20000), ("session_days", 1, 365), ("max_accounts", 1, 5000)):
                if isinstance(raw.get(k), int) and lo <= raw[k] <= hi:
                    d[k] = raw[k]
    except (OSError, ValueError, TypeError):
        pass
    changed = False
    if not d["acc_secret"]:                                  # signs the logins of ACCOUNTS
        d["acc_secret"], changed = secrets.token_hex(32), True
    if changed:
        save(d)
    return d


def save(d):
    try:
        os.makedirs(os.path.dirname(CFG_FILE), exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".web-", dir=os.path.dirname(CFG_FILE))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, sort_keys=True)
        try:
            os.chmod(tmp, 0o600)                             # the signing secret and the link token: yours only
        except OSError:
            pass
        os.replace(tmp, CFG_FILE)
        return True
    except OSError:
        return False


# END-OF-FILE rofpalys_web_config.py
