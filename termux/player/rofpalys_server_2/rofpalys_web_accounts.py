# -*- coding: utf-8 -*-
# Rofpalys Web - accounts for the app (Gmail / e-mail or phone number + password)
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""Accounts: the only way in (there is no access code).

* An account is an e-mail address (Gmail or any other) OR a phone number, a password and a display name. Everything is kept on THIS phone in
  ~/.config/rofpalys/web/accounts.json (readable by you only). Nothing goes to Google or to anybody else.
* The password is never stored: only a salted scrypt hash (PBKDF2-SHA256 where scrypt is missing). Wrong passwords are slowed down per account and per address.
* The id of an account is also the id of its PROFILE (favourites, playlists, history, settings): the same account on the phone app, the Windows app and the browser
  shows the same data - that is the "sync".
* The address / number is NOT verified: the server only sends a notice "your account is now connected to this e-mail / phone number" (rofpalys_web_notify.py, when the
  owner set it up); nobody has to answer it. Sign-up is FREE by default (--signup open: anybody who has the address of your server can create an account);
  --signup closed stops new accounts (the owner makes them:  account add). "Forgot password" cannot send a reset link either:
  YOU reset it on the phone:  rofpalys web account reset NAME  (list = who has an account, add = make one, delete = remove one).
* Gmail dots and +tags do not make a second account (a.b+x@gmail.com is ab@gmail.com).
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time

import rofpalys_web_config as CF

FILE = os.path.join(CF.WEB_DIR, "accounts.json")
EMAIL_RE = re.compile(r"^[a-z0-9._%+\-]{1,64}@(?:[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}$")
GMAIL = ("gmail.com", "googlemail.com")
WEAK = {"password", "password1", "12345678", "123456789", "1234567890", "qwertyui", "qwertyuiop", "iloveyou", "11111111", "00000000", "abcd1234", "rofpalys", "rofpalys1"}
MIN_PW, MAX_PW = 8, 128
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1
LOGIN_FAILS = 5                                              # wrong passwords per account before it waits
REG_PER_HOUR = 6                                             # new accounts per address and hour
CODE_TTL = 600                                               # a recovery code ("forgot password") works for 10 minutes ...
CODE_TRIES = 5                                               # ... and for 5 wrong guesses
CODE_GAP = 45                                                # seconds between two codes for one account
CODES_PER_HOUR = 5                                           # codes per account and hour
ID_CODE_RE = re.compile(r"^[1-9][0-9]{8}$")                  # the ID code of an account: 9 digits (shown 482 913 756) - what a friend types to add this person in Rofpalys Chat
CODE_ASKS_PER_HOUR = 12                                      # "forgot password" asks per IP address and hour (whether the account exists or not)


def norm_ident(text, cc="62"):
    """What the person typed -> ("email"|"phone", canonical form), or (None, reason)."""
    t = str(text or "").strip()
    if not t or len(t) > 120:
        return None, "ident"
    if "@" in t:
        e = t.lower().replace(" ", "")
        if not EMAIL_RE.match(e):
            return None, "email"
        local, dom = e.rsplit("@", 1)
        if dom in GMAIL:                                     # Gmail ignores dots and +tags
            local = local.split("+", 1)[0].replace(".", "")
            dom = "gmail.com"
            if not local:
                return None, "email"
        return "email", local + "@" + dom
    s = re.sub(r"[\s().\-]", "", t)
    if not re.fullmatch(r"\+?\d{6,17}", s):
        return None, "phone"
    if s.startswith("+"):
        digits = s[1:]
    elif s.startswith("00"):
        digits = s[2:]
    elif s.startswith("0"):
        digits = re.sub(r"\D", "", str(cc) or "62") + s[1:]
    else:
        digits = s
    if not 8 <= len(digits) <= 15 or digits.startswith("0"):
        return None, "phone"
    return "phone", "+" + digits


def mask(kind, ident):
    """For the screen: a***@gmail.com  /  +62 ••••••6789"""
    if kind == "email":
        local, dom = ident.rsplit("@", 1)
        return local[:1] + "***@" + dom
    return ident[:3] + " " + "•" * max(3, len(ident) - 7) + ident[-4:]


def check_password(pw, ident=""):
    """-> None when fine, else a short reason code."""
    if not isinstance(pw, str) or len(pw) < MIN_PW:
        return "pw_short"
    if len(pw) > MAX_PW:
        return "pw_long"
    low = pw.lower()
    if low in WEAK or low == str(ident).lower() or low in str(ident).lower().split("@")[0]:
        return "pw_weak"
    if len(set(pw)) < 3:
        return "pw_weak"
    return None


def _hash(pw, salt=None):
    salt = salt or secrets.token_bytes(16)
    try:
        h = hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=64 * 1024 * 1024, dklen=32)
        return {"alg": "scrypt", "n": SCRYPT_N, "r": SCRYPT_R, "p": SCRYPT_P, "salt": base64.b64encode(salt).decode(), "hash": base64.b64encode(h).decode()}
    except (AttributeError, ValueError, MemoryError):
        h = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 300000, 32)
        return {"alg": "pbkdf2", "it": 300000, "salt": base64.b64encode(salt).decode(), "hash": base64.b64encode(h).decode()}


def _verify(pw, rec):
    try:
        salt = base64.b64decode(rec["salt"])
        want = base64.b64decode(rec["hash"])
        if rec.get("alg") == "scrypt":
            got = hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=int(rec["n"]), r=int(rec["r"]), p=int(rec["p"]), maxmem=64 * 1024 * 1024, dklen=len(want))
        else:
            got = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, int(rec["it"]), len(want))
        return hmac.compare_digest(got, want)
    except Exception:
        return False


def _default_id_code(aid, taken):
    """The first ID code of an account made from its id (the same number on both servers); the next free number when it is taken."""
    n = int.from_bytes(hashlib.sha256(("rofpalys-id:" + aid).encode()).digest()[:8], "big") % 900_000_000
    while True:
        c = str(100_000_000 + n)
        if c not in taken:
            return c
        n = (n + 1) % 900_000_000


def _now_ms():
    return int(time.time() * 1000)


def _touch(rec):
    """The record changed: a newer revision (ms), always bigger than the one before even when the clock is behind."""
    rec["rev"] = max(_now_ms(), int(rec.get("rev") or 0) + 1)


def rev_of(rec):
    return int(rec.get("rev") or int(rec.get("created") or 0) * 1000)


class Accounts:
    def __init__(self, cfg, log=lambda *a: None, path=None):
        self.cfg = cfg
        self.log = log
        self.path = path or FILE
        self.lock = threading.Lock()
        self.fails = {}                                      # account id -> [count, locked-until, last]
        self.regs = {}                                       # address -> [timestamps]
        self.codes = {}                                      # account id -> {h, salt, exp, tries, made: [times]}: the recovery code that was sent (only in memory)
        self.asks = {}                                       # ip -> [timestamps] of "forgot password" asks
        self.db = {"v": 1, "accounts": {}, "tomb": {}}        # tomb: deleted account id -> when (ms): the other server learns about the deletion
        self._mt = None                                      # mtime of the file as we last read / wrote it (the CLI changes the same file: reset / delete)
        self._load()
        self._dummy = _hash("rofpalys-dummy-password")       # a wrong ident costs the same time as a wrong password (no "who has an account" oracle)

    # ---- storage
    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and isinstance(d.get("accounts"), dict):
                tomb = d.get("tomb") if isinstance(d.get("tomb"), dict) else {}
                self.db = {"v": 1, "accounts": {k: v for k, v in d["accounts"].items() if re.fullmatch(r"[0-9a-f]{12}", k) and isinstance(v, dict)},
                           "tomb": {k: int(v) for k, v in tomb.items() if re.fullmatch(r"[0-9a-f]{12}", str(k)) and isinstance(v, int)}}
        except (OSError, ValueError, TypeError):
            pass
        self.index = {(v.get("kind"), v.get("ident")): k for k, v in self.db["accounts"].items()}
        if self._ensure_codes():
            self._save()
        self._mt = self._stamp()

    def _ensure_codes(self):
        """Every account has an ID code and no two accounts have the same one (old accounts get theirs here; the later account of a clash gets a new one). -> True when something changed."""
        changed, seen = False, set()
        for aid, rec in sorted(self.db["accounts"].items(), key=lambda kv: (int(kv[1].get("created") or 0), kv[0])):
            c = rec.get("code")
            if not (isinstance(c, str) and ID_CODE_RE.fullmatch(c)) or c in seen:
                rec["code"] = c = _default_id_code(aid, seen)
                changed = True
            seen.add(c)
        return changed

    def _stamp(self):
        try:
            return os.stat(self.path).st_mtime_ns
        except OSError:
            return None

    def _sync(self):
        """Another process (rofpalys web account reset ...) changed the file -> read it again before we answer."""
        if self._stamp() != self._mt:
            with self.lock:
                self._load()

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".acc-", dir=os.path.dirname(self.path))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.db, f, indent=1, sort_keys=True)
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, self.path)
            self._mt = self._stamp()
            return True
        except OSError as e:
            self.log("accounts: could not save: %r" % (e,))
            return False

    def count(self):
        return len(self.db["accounts"])

    def get(self, aid):
        self._sync()
        with self.lock:
            return self.db["accounts"].get(aid)

    # ---- helpers for sessions
    def session(self, aid, epoch):
        """The account when it exists and `epoch` is still its epoch (a password change or deletion ends every older login)."""
        a = self.get(aid)
        if a and int(a.get("epoch", 1)) == int(epoch):
            return a
        return None

    # ---- sign-up / login
    def register(self, ident, password, name, ip, clean_name):
        """-> (account, None) or (None, error code)."""
        self._sync()
        cc = self.cfg.get("country_code", "62")
        kind, canon = norm_ident(ident, cc)
        if kind is None:
            return None, canon
        why = check_password(password, canon)
        if why:
            return None, why
        now = time.time()
        with self.lock:
            lst = [t for t in self.regs.get(ip, []) if now - t < 3600]
            if len(lst) >= REG_PER_HOUR:
                return None, "too_many"
            if (kind, canon) in self.index:
                return None, "exists"
            if len(self.db["accounts"]) >= int(self.cfg.get("max_accounts", 100)):
                return None, "full"
            aid = secrets.token_hex(6)
            while aid in self.db["accounts"]:
                aid = secrets.token_hex(6)
            taken = {r.get("code") for r in self.db["accounts"].values()}
            code = str(100_000_000 + secrets.randbelow(900_000_000))
            while code in taken:
                code = str(100_000_000 + secrets.randbelow(900_000_000))
            rec = {"kind": kind, "ident": canon, "name": clean_name(name or canon.split("@")[0]), "pw": _hash(password), "epoch": 1, "created": int(now), "last": int(now), "rev": _now_ms(), "code": code}
            self.db["accounts"][aid] = rec
            self.index[(kind, canon)] = aid
            lst.append(now)
            self.regs[ip] = lst
            if len(self.regs) > 500:
                self.regs.clear()
            self._save()
        self.log("account: new %s account %s from %s" % (kind, aid, ip))
        return dict(rec, id=aid), None

    def wait_seconds(self, aid):
        f = self.fails.get(aid)
        return max(0, int(f[1] - time.time()) + 1) if f and f[1] > time.time() else 0

    def login(self, ident, password):
        """-> (account, None) | (None, "bad") | (None, "wait", seconds). A wrong ident and a wrong password look the same."""
        self._sync()
        kind, canon = norm_ident(ident, self.cfg.get("country_code", "62"))
        aid = self.index.get((kind, canon)) if kind else None
        rec = self.db["accounts"].get(aid) if aid else None
        if rec is None:
            _verify(str(password)[:MAX_PW], self._dummy)
            return None, "bad"
        w = self.wait_seconds(aid)
        if w:
            return None, "wait", w
        if _verify(str(password)[:MAX_PW], rec["pw"]):
            with self.lock:
                self.fails.pop(aid, None)
                rec["last"] = int(time.time())
            return dict(rec, id=aid), None
        with self.lock:
            f = self.fails.setdefault(aid, [0, 0.0, 0.0])
            f[0] += 1
            f[2] = time.time()
            if f[0] >= LOGIN_FAILS:
                f[1] = time.time() + min(900, 30 * 2 ** (f[0] - LOGIN_FAILS))
        return None, "bad"

    # ---- backup: "forgot password" -> a 6-digit code to the e-mail / phone of the account -> a new password
    def recovery_code(self, ident, ip=""):
        """-> {"err": reason}  when that is not an e-mail address / phone number (or too many asks from this IP address: "limit"),
           else {"kind", "canon", "name", "code"}; "code" is "" when there is no such account or it may not get another one right now (the caller answers the same either way:
           nobody can find out who has an account)."""
        self._sync()
        kind, canon = norm_ident(ident, self.cfg.get("country_code", "62"))
        if kind is None:
            return {"err": canon}
        now = time.time()
        with self.lock:
            lst = [t for t in self.asks.get(ip, []) if now - t < 3600]
            if len(lst) >= CODE_ASKS_PER_HOUR:
                return {"err": "limit"}
            lst.append(now)
            self.asks[ip] = lst
            if len(self.asks) > 500:
                self.asks.clear()
            aid = self.index.get((kind, canon))
            rec = self.db["accounts"].get(aid) if aid else None
            out = {"kind": kind, "canon": canon, "name": rec["name"] if rec else "", "code": ""}
            if not rec:
                return out
            st = self.codes.setdefault(aid, {"made": []})
            st["made"] = [t for t in st["made"] if now - t < 3600]
            if len(st["made"]) >= CODES_PER_HOUR or (st["made"] and now - st["made"][-1] < CODE_GAP):
                return out
            code = "%06d" % secrets.randbelow(1000000)
            salt = secrets.token_bytes(8)
            st.update(h=hashlib.sha256(salt + code.encode()).hexdigest(), salt=salt, exp=now + CODE_TTL, tries=0)
            st["made"].append(now)
            if len(self.codes) > 500:                        # forget the old ones
                for k in [k for k, v in self.codes.items() if now > v.get("exp", 0) and not v["made"]]:
                    self.codes.pop(k, None)
            out["code"] = code
            return out

    def recovery_reset(self, ident, code, new_password):
        """-> (account, None) | (None, "bad_code") | (None, password problem). A wrong code, an old code and an unknown account all look the same.
        The code is checked BEFORE the password rule, so nobody learns anything without the code. A weak new password does not burn a guess."""
        self._sync()
        kind, canon = norm_ident(ident, self.cfg.get("country_code", "62"))
        aid = self.index.get((kind, canon)) if kind else None
        rec = self.db["accounts"].get(aid) if aid else None
        code = re.sub(r"\D", "", str(code or ""))[:8]
        ok = False
        with self.lock:
            st = self.codes.get(aid) if aid else None
            if st and st.get("h"):
                if time.time() >= st["exp"] or st["tries"] >= CODE_TRIES:
                    st.pop("h", None)                        # too old / too many wrong guesses: a new code has to be asked for
                else:
                    st["tries"] += 1
                    ok = hmac.compare_digest(st["h"], hashlib.sha256(st["salt"] + code.encode()).hexdigest())
        if not (ok and rec):
            if not rec:
                _verify("x", self._dummy)                    # about the same time as a real answer
            return None, "bad_code"
        why = check_password(new_password, canon)
        if why:
            with self.lock:
                st["tries"] = max(0, st["tries"] - 1)
            return None, why
        with self.lock:
            rec["pw"] = _hash(new_password)
            rec["epoch"] = int(rec.get("epoch", 1)) + 1      # every other device has to sign in again
            _touch(rec)
            self.fails.pop(aid, None)
            st.pop("h", None)
            self._save()
        return dict(rec, id=aid), None

    # ---- changes
    def change_password(self, aid, old, new):
        self._sync()
        rec = self.db["accounts"].get(aid)
        if not rec:
            return "gone"
        if not _verify(str(old)[:MAX_PW], rec["pw"]):
            return "bad"
        why = check_password(new, rec["ident"])
        if why:
            return why
        with self.lock:
            rec["pw"] = _hash(new)
            rec["epoch"] = int(rec.get("epoch", 1)) + 1      # every other device must sign in again
            _touch(rec)
            self._save()
        return None

    def rename(self, aid, name, clean_name):
        self._sync()
        rec = self.db["accounts"].get(aid)
        if not rec:
            return None
        with self.lock:
            rec["name"] = clean_name(name)
            _touch(rec)
            self._save()
        return rec["name"]

    def delete(self, aid, password):
        self._sync()
        rec = self.db["accounts"].get(aid)
        if not rec:
            return "gone"
        if not _verify(str(password)[:MAX_PW], rec["pw"]):
            return "bad"
        with self.lock:
            self.db["accounts"].pop(aid, None)
            self.index.pop((rec["kind"], rec["ident"]), None)
            self.db["tomb"][aid] = max(_now_ms(), int(rec.get("rev") or 0) + 1)
            self._trim_tomb()
            self._save()
        try:
            os.remove(os.path.join(CF.WEB_DIR, "u_%s.json" % aid))
        except OSError:
            pass
        return None

    # ---- the owner of the phone (rofpalys web account ...): no password needed, the files are his
    def listing(self):
        self._sync()
        rows = [(v.get("created", 0), k, v) for k, v in self.db["accounts"].items()]
        return [dict(id=k, kind=v.get("kind"), ident=v.get("ident"), name=v.get("name"), created=v.get("created", 0), last=v.get("last", 0), code=v.get("code", ""), admin=bool(v.get("admin")))
                for _c, k, v in sorted(rows, key=lambda r: (r[0], r[1]))]

    # ---- the ID code (Rofpalys Chat: add a contact by typing 9 digits)
    def by_code(self, code):
        """The account id that has this ID code (spaces / dashes are ignored), else None."""
        c = re.sub(r"[\s\-.]", "", str(code or ""))
        if not ID_CODE_RE.fullmatch(c):
            return None
        self._sync()
        with self.lock:
            return next((k for k, v in self.db["accounts"].items() if v.get("code") == c), None)

    def new_code(self, aid):
        """A new random ID code for this account (the old one stops working: use it when somebody you do not want keeps adding you). -> the code or None."""
        self._sync()
        with self.lock:
            rec = self.db["accounts"].get(aid)
            if not rec:
                return None
            taken = {r.get("code") for r in self.db["accounts"].values()}
            code = str(100_000_000 + secrets.randbelow(900_000_000))
            while code in taken:
                code = str(100_000_000 + secrets.randbelow(900_000_000))
            rec["code"] = code
            _touch(rec)
            self._save()
            return code

    # ---- the owner of the server (may press "Update now" in the app): marked on the phone with  account admin NAME
    def set_admin(self, aid, on):
        with self.lock:
            rec = self.db["accounts"].get(aid)
            if not rec:
                return False
            if on:
                rec["admin"] = True
            else:
                rec.pop("admin", None)
            self._save()                                     # not _touch: this is a decision of THIS phone, it is not copied to the other server
            return True

    def is_admin(self, aid):
        rec = self.get(aid)
        return bool(rec and rec.get("admin"))

    def names(self):
        """{account id: display name} - what other members may see (never the e-mail / phone)."""
        self._sync()
        with self.lock:
            return {k: str(v.get("name", "?")) for k, v in self.db["accounts"].items()}

    def find(self, text):
        """An e-mail / phone / account id / the exact display name -> the account id (None when there is none or when a name is not unique)."""
        self._sync()
        t = str(text or "").strip()
        if t in self.db["accounts"]:
            return t
        kind, canon = norm_ident(t, self.cfg.get("country_code", "62"))
        if kind and (kind, canon) in self.index:
            return self.index[(kind, canon)]
        hits = [k for k, v in self.db["accounts"].items() if str(v.get("name", "")).lower() == t.lower()]
        return hits[0] if len(hits) == 1 else None

    def admin_reset(self, aid, new_password):
        """-> None | error code. Every device of that account has to sign in again (the epoch grows) and its lock-out ends."""
        rec = self.db["accounts"].get(aid)
        if not rec:
            return "gone"
        why = check_password(new_password, rec["ident"])
        if why:
            return why
        with self.lock:
            rec["pw"] = _hash(new_password)
            rec["epoch"] = int(rec.get("epoch", 1)) + 1
            _touch(rec)
            self.fails.pop(aid, None)
            self._save()
        return None

    def admin_delete(self, aid):
        rec = self.db["accounts"].get(aid)
        if not rec:
            return "gone"
        with self.lock:
            self.db["accounts"].pop(aid, None)
            self.index.pop((rec["kind"], rec["ident"]), None)
            self.db["tomb"][aid] = max(_now_ms(), int(rec.get("rev") or 0) + 1)
            self._trim_tomb()
            self._save()
        try:
            os.remove(os.path.join(CF.WEB_DIR, "u_%s.json" % aid))
        except OSError:
            pass
        return None

    # ---- the second server (rofpalys_web_fleet.py): the accounts are copied between the two servers, newest change wins, a deletion travels as a "tombstone"
    def _trim_tomb(self):
        t = self.db["tomb"]
        if len(t) > 2000:
            for k in sorted(t, key=t.get)[:len(t) - 2000]:
                t.pop(k, None)

    def digest(self):
        """{"acc": {id: rev}, "tomb": {id: rev}}"""
        self._sync()
        with self.lock:
            return {"acc": {k: rev_of(v) for k, v in self.db["accounts"].items()}, "tomb": dict(self.db["tomb"])}

    def export(self, ids):
        """{id: record} of those accounts (the whole record, with the password hash): only for the other server, over a signed call."""
        self._sync()
        with self.lock:
            return {k: dict(self.db["accounts"][k], rev=rev_of(self.db["accounts"][k])) for k in ids if k in self.db["accounts"]}

    @staticmethod
    def _valid_record(r):
        try:
            pw = r["pw"]
            return (r.get("kind") in ("email", "phone") and isinstance(r.get("ident"), str) and 3 <= len(r["ident"]) <= 200 and isinstance(r.get("name"), str)
                    and isinstance(pw, dict) and pw.get("alg") in ("scrypt", "pbkdf2") and isinstance(pw.get("salt"), str) and isinstance(pw.get("hash"), str)
                    and isinstance(r.get("epoch"), int) and isinstance(r.get("created"), int) and isinstance(r.get("rev"), int))
        except (KeyError, TypeError, AttributeError):
            return False

    def apply_remote(self, recs, tombs):
        """Records / deletions of the other server. Newer wins. -> (ids added or changed, ids deleted)."""
        self._sync()
        changed, deleted = [], []
        with self.lock:
            acc, tomb = self.db["accounts"], self.db["tomb"]
            for aid, rec in (recs or {}).items():
                if not re.fullmatch(r"[0-9a-f]{12}", str(aid)) or not isinstance(rec, dict) or not self._valid_record(rec):
                    continue
                cur = acc.get(aid)
                if rec["rev"] <= max(rev_of(cur) if cur else 0, tomb.get(aid, 0)):
                    continue
                twin = self.index.get((rec["kind"], rec["ident"]))
                if twin and twin != aid:                      # the same e-mail / phone was registered on both servers while they did not see each other: the older account stays
                    if (int(acc[twin].get("created") or 0), twin) <= (rec["created"], aid):
                        continue
                    self.index.pop((rec["kind"], rec["ident"]), None)
                    acc.pop(twin, None)
                    tomb[twin] = _now_ms()
                    deleted.append(twin)
                if cur:
                    self.index.pop((cur["kind"], cur["ident"]), None)
                keep = {k: rec[k] for k in ("kind", "ident", "name", "pw", "epoch", "created", "rev")}
                if isinstance(rec.get("code"), str) and ID_CODE_RE.fullmatch(rec["code"]):
                    keep["code"] = rec["code"]
                if cur and cur.get("admin"):
                    keep["admin"] = True                      # "owner of THIS phone" stays
                keep["last"] = max(int(rec.get("last") or 0), int(cur.get("last") or 0) if cur else 0)
                acc[aid] = keep
                self.index[(keep["kind"], keep["ident"])] = aid
                tomb.pop(aid, None)
                changed.append(aid)
            for aid, rev in (tombs or {}).items():
                if not re.fullmatch(r"[0-9a-f]{12}", str(aid)) or not isinstance(rev, int):
                    continue
                cur = acc.get(aid)
                if cur and rev > rev_of(cur):
                    self.index.pop((cur["kind"], cur["ident"]), None)
                    acc.pop(aid, None)
                    tomb[aid] = rev
                    deleted.append(aid)
                elif not cur and rev > tomb.get(aid, 0):
                    tomb[aid] = rev
            if changed or deleted:
                self._ensure_codes()
                self._trim_tomb()
                self._save()
        return changed, deleted

    def public(self, aid, rec=None):
        rec = rec or self.db["accounts"].get(aid)
        if not rec:
            return None
        return {"id": aid, "kind": rec["kind"], "shown": mask(rec["kind"], rec["ident"]), "name": rec["name"], "created": rec.get("created", 0), "code": rec.get("code", ""), "admin": bool(rec.get("admin"))}

# END-OF-FILE rofpalys_web_accounts.py
