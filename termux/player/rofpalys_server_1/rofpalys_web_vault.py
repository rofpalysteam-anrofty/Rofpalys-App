# -*- coding: utf-8 -*-
# Rofpalys Web - "User account": the private register of who signed up (e-mail / phone, name, IP address, time ...), locked with THREE passwords
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""The owner of the phone keeps a private register of the accounts: who (name, e-mail address or phone number), when, from which IP address, with which browser / app, and what
happened later (password changed, account deleted). It is ONE file on the phone - nothing of it is ever sent to a web page, to the app or to the other phone:

    ~/.config/rofpalys/web/private/user_account.vault     one sealed record per line (the register itself)
    ~/.config/rofpalys/web/private/user_account.pub       the public key (the running server uses ONLY this one: it can WRITE records but cannot read a single one)
    ~/.config/rofpalys/web/private/user_account.key       the private key, locked by three passwords one inside the other (password 1 inside 2 inside 3)

  * You make the three passwords yourself, once:            rofpalys server 1 users setup        (typed hidden; never written in any file or in the code; at least 10 characters, all different)
  * Reading / deleting needs all three again:               rofpalys server 1 users | users show NAME | users delete NAME | users passwords
  * Deleting an account here deletes the account itself (profile, favourites, playlists, chat) AND sends the person an e-mail: "your account was deleted". The record is erased.
  * User passwords are NOT in this file and cannot be read by anybody (the accounts file keeps only a salted scrypt hash). A forgotten password is solved by the code that is e-mailed.

How it is locked (standard library only, no extra package):
  * every record is a "sealed box": a new X25519 key pair per record (RFC 7748) + the public key of the register -> HKDF-SHA256 -> HMAC-SHA256 counter-mode stream + HMAC-SHA256 tag (encrypt-then-MAC);
  * the private key is wrapped three times, each time with a key made by scrypt (N=2^15) from one password, again encrypt-then-MAC. One wrong password and nothing opens.
  * Keep a copy of user_account.key (it is locked, so a copy is safe): without it the register can no longer be read when the phone is lost.
Only the owner of the phone can open it; whoever gets the phone with its files still needs the three passwords."""
import base64
import getpass
import hashlib
import hmac
import json
import os
import secrets
import struct
import tempfile
import threading
import time
import unicodedata

try:
    import fcntl
except ImportError:                                          # not on Termux / Linux: no lock between the server and the command (never the case on the phone)
    fcntl = None

import rofpalys_web_config as CF

DIR = os.path.join(CF.WEB_DIR, "private")
MAGIC = "ROFPALYS-USER-ACCOUNT 1"
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 15, 8, 1
MIN_PASS = 10
BASE = (9).to_bytes(32, "little")
P25519 = 2 ** 255 - 19
A24 = 121665


class VaultError(Exception):
    pass


# ---------------------------------------------------------------- X25519 (RFC 7748, section 5)
def x25519(k, u):
    """Scalar k (32 bytes) times the point with x-coordinate u (32 bytes) -> 32 bytes."""
    kb = bytearray(k)
    kb[0] &= 248
    kb[31] &= 127
    kb[31] |= 64
    n = int.from_bytes(kb, "little")
    x1 = int.from_bytes(u, "little") & ((1 << 255) - 1)
    x2, z2, x3, z3, swap = 1, 0, x1, 1, 0
    for t in range(254, -1, -1):
        kt = (n >> t) & 1
        swap ^= kt
        if swap:
            x2, x3, z2, z3 = x3, x2, z3, z2
        swap = kt
        a = (x2 + z2) % P25519
        aa = a * a % P25519
        b = (x2 - z2) % P25519
        bb = b * b % P25519
        e = (aa - bb) % P25519
        c = (x3 + z3) % P25519
        d = (x3 - z3) % P25519
        da = d * a % P25519
        cb = c * b % P25519
        x3 = pow(da + cb, 2, P25519)
        z3 = x1 * pow(da - cb, 2, P25519) % P25519
        x2 = aa * bb % P25519
        z2 = e * (aa + A24 * e) % P25519
    if swap:
        x2, x3, z2, z3 = x3, x2, z3, z2
    return (x2 * pow(z2, P25519 - 2, P25519) % P25519).to_bytes(32, "little")


# ---------------------------------------------------------------- small building blocks
def _hkdf(ikm, salt, info, n):
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    out, t, i = b"", b"", 1
    while len(out) < n:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        out += t
        i += 1
    return out[:n]


def _stream(key, nonce, n):
    out = bytearray()
    i = 0
    while len(out) < n:
        out += hmac.new(key, nonce + struct.pack(">Q", i), hashlib.sha256).digest()
        i += 1
    return bytes(out[:n])


def _xor(a, b):
    if not a:
        return b""
    return (int.from_bytes(a, "big") ^ int.from_bytes(b[:len(a)], "big")).to_bytes(len(a), "big")


def _b64(b):
    return base64.b64encode(b).decode("ascii")


# ---------------------------------------------------------------- sealed box: anybody with the public key can write, only the private key reads
def seal(pub, plain):
    """bytes -> text line (base64). Needs only the PUBLIC key."""
    esk = secrets.token_bytes(32)
    epk = x25519(esk, BASE)
    shared = x25519(esk, pub)
    if not any(shared):
        raise VaultError("bad public key")
    km = _hkdf(shared, epk + pub, b"rofpalys-user-account-record-v1", 64)
    nonce = secrets.token_bytes(16)
    ct = _xor(plain, _stream(km[:32], nonce, len(plain)))
    tag = hmac.new(km[32:], epk + nonce + ct, hashlib.sha256).digest()
    return _b64(epk + nonce + ct + tag)


def unseal(sk, line):
    """text line -> bytes; VaultError when it was not written for this key or was changed."""
    try:
        raw = base64.b64decode(line.strip(), validate=True)
        epk, nonce, ct, tag = raw[:32], raw[32:48], raw[48:-32], raw[-32:]
        if len(raw) < 80:
            raise ValueError
        pub = x25519(sk, BASE)
        shared = x25519(sk, epk)
        km = _hkdf(shared, epk + pub, b"rofpalys-user-account-record-v1", 64)
        if not hmac.compare_digest(hmac.new(km[32:], epk + nonce + ct, hashlib.sha256).digest(), tag):
            raise ValueError
        return _xor(ct, _stream(km[:32], nonce, len(ct)))
    except (ValueError, TypeError):
        raise VaultError("a record could not be opened")


def _norm(pw):
    return unicodedata.normalize("NFKC", pw).encode("utf-8")


def _wrap(pw, data):
    salt = secrets.token_bytes(16)
    km = hashlib.scrypt(_norm(pw), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=256 * 1024 * 1024, dklen=64)
    nonce = secrets.token_bytes(16)
    ct = _xor(data, _stream(km[:32], nonce, len(data)))
    return salt + nonce + ct + hmac.new(km[32:], b"wrap" + salt + nonce + ct, hashlib.sha256).digest()


def _unwrap(pw, blob):
    if len(blob) < 64:
        raise VaultError("wrong password")
    salt, nonce, ct, tag = blob[:16], blob[16:32], blob[32:-32], blob[-32:]
    km = hashlib.scrypt(_norm(pw), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, maxmem=256 * 1024 * 1024, dklen=64)
    if not hmac.compare_digest(hmac.new(km[32:], b"wrap" + salt + nonce + ct, hashlib.sha256).digest(), tag):
        raise VaultError("wrong password")
    return _xor(ct, _stream(km[:32], nonce, len(ct)))


def lock_key(sk, pws):
    """The private key inside password 1, that inside password 2, that inside password 3."""
    blob = sk
    for pw in pws:
        blob = _wrap(pw, blob)
    return blob


def unlock_key(blob, pws):
    for pw in reversed(pws):
        blob = _unwrap(pw, blob)
    if len(blob) != 32:
        raise VaultError("wrong password")
    return blob


def check_new_passwords(pws):
    """-> None or a text for the owner."""
    if len(pws) != 3:
        return "three passwords are needed"
    for i, p in enumerate(pws, 1):
        if len(p) < MIN_PASS:
            return "password %d is too short (at least %d characters)" % (i, MIN_PASS)
    if len(set(pws)) != 3:
        return "the three passwords must all be different"
    return None


# ---------------------------------------------------------------- the files
class Vault:
    def __init__(self, log=lambda *a: None, folder=None):
        self.log = log
        self.dir = folder or DIR
        self.file = os.path.join(self.dir, "user_account.vault")
        self.pubf = os.path.join(self.dir, "user_account.pub")
        self.keyf = os.path.join(self.dir, "user_account.key")
        self.lockf = os.path.join(self.dir, ".user_account.lock")
        self._pub = None
        self._pub_mt = None
        self.bad = 0

    # ---- what the running server needs: the public key only
    def pub(self):
        try:
            mt = os.stat(self.pubf).st_mtime_ns
            if self._pub is None or mt != self._pub_mt:
                with open(self.pubf, "r", encoding="utf-8") as f:
                    d = json.load(f)
                k = base64.b64decode(d["pub"], validate=True)
                if len(k) != 32:
                    raise ValueError
                self._pub, self._pub_mt = k, mt
            return self._pub
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def ready(self):
        return self.pub() is not None

    def _dir(self):
        os.makedirs(self.dir, exist_ok=True)
        try:
            os.chmod(self.dir, 0o700)
        except OSError:
            pass

    def _lock(self):
        self._dir()
        fd = os.open(self.lockf, os.O_CREAT | os.O_RDWR, 0o600)
        if fcntl:
            fcntl.flock(fd, fcntl.LOCK_EX)
        return fd

    @staticmethod
    def _unlock(fd):
        try:
            if fcntl:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def add(self, ev, wait=False):
        """Write one record (a dict). Never raises, never blocks a request (a thread does it) unless wait=True. -> True when it was written (wait=True) / queued."""
        if not self.ready():
            return False
        ev = dict(ev, at=int(time.time()))
        if wait:
            return self._add(ev)
        threading.Thread(target=self._add, args=(ev,), name="vault", daemon=True).start()
        return True

    def _add(self, ev):
        try:
            pub = self.pub()
            plain = json.dumps(ev, ensure_ascii=False, separators=(",", ":"))[:4000].encode("utf-8")
            line = seal(pub, plain)
            fd = self._lock()
            try:
                new = not os.path.exists(self.file)
                with os.fdopen(os.open(self.file, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600), "a", encoding="ascii") as f:
                    if new:
                        f.write(MAGIC + "\n")
                    f.write(line + "\n")
            finally:
                self._unlock(fd)
            return True
        except Exception as ex:                              # the register must never break a sign-up
            self.log("user account file: could not write (%r)" % (ex,))
            return False

    # ---- what the owner's command needs: all three passwords
    def lines(self):
        try:
            with open(self.file, "r", encoding="ascii") as f:
                rows = [ln.strip() for ln in f.read().splitlines()]
        except OSError:
            return []
        return [ln for ln in rows if ln and not ln.startswith("ROFPALYS-")]

    def open_key(self, pws):
        try:
            with open(self.keyf, "r", encoding="utf-8") as f:
                d = json.load(f)
            blob = base64.b64decode(d["wrap"], validate=True)
        except (OSError, ValueError, KeyError, TypeError):
            raise VaultError("the key file is missing (user_account.key) - set it up first:  users setup")
        sk = unlock_key(blob, pws)
        if self.pub() is not None and x25519(sk, BASE) != self.pub():
            raise VaultError("wrong password")
        return sk

    def events(self, sk):
        """[(line, event dict)] in file order. A line that cannot be opened is skipped (and counted in .bad)."""
        out, self.bad = [], 0
        for ln in self.lines():
            try:
                out.append((ln, json.loads(unseal(sk, ln).decode("utf-8"))))
            except (VaultError, ValueError):
                self.bad += 1
        return out

    def state(self, sk):
        """{account id: {"reg": event or None, "log": [later events]}} and the set of deleted ids (their records are erased at the next rewrite)."""
        acc, gone = {}, set()
        for _ln, ev in self.events(sk):
            i = str(ev.get("id") or "")
            if ev.get("t") == "reg":
                acc[i] = {"reg": ev, "log": []}
                gone.discard(i)
            elif ev.get("t") == "del":
                gone.add(i)
                acc.pop(i, None)
            else:
                acc.setdefault(i, {"reg": None, "log": []})["log"].append(ev)
        return acc, gone

    def compact(self, sk, also=()):
        """Erase every record of an account that was deleted (and the deletion marks themselves), and of the ids in `also`. -> number of lines removed.
        All under the lock: a record the server appends meanwhile waits and is kept."""
        fd = self._lock()
        try:
            rows = self.events(sk)
            gone = {str(ev.get("id") or "") for _ln, ev in rows if ev.get("t") == "del"} | set(also)
            keep = [ln for ln, ev in rows if str(ev.get("id") or "") not in gone]
            removed = len(rows) - len(keep)
            if removed:
                tf, tmp = tempfile.mkstemp(prefix=".uav-", dir=self.dir)
                with os.fdopen(tf, "w", encoding="ascii") as f:
                    f.write(MAGIC + "\n" + "".join(ln + "\n" for ln in keep))
                os.chmod(tmp, 0o600)
                os.replace(tmp, self.file)
            return removed
        finally:
            self._unlock(fd)

    # ---- one-time setup / change of the three passwords
    def setup(self, pws, existing=()):
        """New key pair locked with the three passwords. `existing` = accounts that were made before the register: they get a record without IP. -> number imported."""
        why = check_new_passwords(pws)
        if why:
            raise VaultError(why)
        if os.path.exists(self.keyf):
            raise VaultError("the register is set up already (to change the passwords:  users passwords)")
        sk = secrets.token_bytes(32)
        pub = x25519(sk, BASE)
        self._dir()
        self._write_key(sk, pws, pub)
        if not os.path.exists(self.file):
            with open(os.open(self.file, os.O_WRONLY | os.O_CREAT, 0o600), "w", encoding="ascii") as f:
                f.write(MAGIC + "\n")
        self._pub = None
        n = 0
        for rec in existing:
            n += 1 if self._add(dict(rec, t="reg", ip="", ua="", how="before the register", at=int(rec.get("created") or time.time()))) else 0
        return n

    def _write_key(self, sk, pws, pub):
        blob = lock_key(sk, pws)
        for path, data in ((self.keyf, {"v": 1, "kdf": "scrypt", "n": SCRYPT_N, "layers": 3, "wrap": _b64(blob)}), (self.pubf, {"v": 1, "pub": _b64(pub), "made": int(time.time())})):
            tf, tmp = tempfile.mkstemp(prefix=".uak-", dir=self.dir)
            with os.fdopen(tf, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)

    def change_passwords(self, old, new):
        why = check_new_passwords(new)
        if why:
            raise VaultError(why)
        sk = self.open_key(old)
        self._write_key(sk, new, x25519(sk, BASE))


# ---------------------------------------------------------------- asking for the passwords (hidden typing)
def ask_passwords(confirm=False, prompt=getpass.getpass):
    """Three hidden prompts. confirm=True asks every password twice (for a new one)."""
    out = []
    for i in (1, 2, 3):
        p = prompt("  Password %d of 3: " % i)
        if confirm and prompt("  Password %d again: " % i) != p:
            raise VaultError("the two entries of password %d are not the same" % i)
        out.append(p)
    return out

# END-OF-FILE rofpalys_web_vault.py
