# -*- coding: utf-8 -*-
# Rofpalys Web - Rofpalys Chat: members, friends, invitations, direct messages, groups with a shared playlist
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""A small chat for the ACCOUNTS of one Rofpalys server (only people with an account can chat).

* Members: every account of the server (display name only, never the e-mail / phone). Friends: you ask, the other person accepts (an invitation), then you can write to each other.
  Nobody can write to a stranger: that keeps an open sign-up from becoming a spam box.
* Groups: you make a group of your friends (they get an invitation), everybody in it writes in the same thread and shares a GROUP PLAYLIST of songs of this server.
* END-TO-END ENCRYPTED. The page of the sender locks every message in the browser / app (AES-256-GCM; the message key is wrapped for each person in the chat with an
  ECDH P-256 key pair of that person) and sends only the locked bytes. This server stores and passes on random-looking bytes: it can NOT read the words, and neither can
  the tunnel (Cloudflare) in between. Only the people in the chat can open them. Each person's private key never leaves their devices unlocked: it is stored on the server
  only inside a "vault" locked with a passphrase that only that person knows (so a second device can unlock it too). The server still sees what it needs to deliver:
  who writes to whom, when, how long, the names of groups, the group playlists. It does not see the words.
* Everything is kept on THIS phone in ~/.config/rofpalys/web/chat.json (readable by you only). Limits: text 1000 characters, the last 200 messages of a thread, 30 people in a group,
  200 friends, 20 groups per person, 20 messages per 30 seconds per person.
"""
import base64
import hashlib
import json
import os
import re
import secrets
import tempfile
import threading
import time

import rofpalys_web_config as CF

FILE = os.path.join(CF.WEB_DIR, "chat.json")
MAX_TEXT, MAX_MSGS, MAX_GROUP, MAX_FRIENDS, MAX_GROUPS, MAX_SONGS, MAX_INVITES = 1000, 200, 30, 200, 20, 100, 50
RATE_N, RATE_S = 20, 30.0
ID_RE = re.compile(r"^[0-9a-f]{12}$")
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]")


def clean_text(t, limit=MAX_TEXT):
    t = CTRL.sub("", str(t or "")).replace("\r\n", "\n").replace("\r", "\n").strip()
    return t[:limit]


def _b64(s, lo, hi=None):
    """Length in bytes of a standard base64 string when it is valid and lo <= n <= hi, else -1."""
    if not isinstance(s, str) or len(s) > 40000 or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", s) or len(s) % 4:
        return -1
    try:
        n = len(base64.b64decode(s, validate=True))
    except (ValueError, TypeError):
        return -1
    return n if (n >= lo and (hi is None or n <= hi)) else -1


def check_pub(p):
    """An uncompressed P-256 public key: 65 bytes, the first one 0x04."""
    if _b64(p, 65, 65) < 0:
        return False
    return base64.b64decode(p)[0] == 4


def check_vault(v):
    """The private key, locked with the person's passphrase (PBKDF2-SHA256 -> AES-GCM) -> a clean copy or None."""
    if not isinstance(v, dict) or v.get("v") != 1 or v.get("kdf") != "PBKDF2-SHA256":
        return None
    it = v.get("iter")
    if not isinstance(it, int) or isinstance(it, bool) or not 100000 <= it <= 2000000:
        return None
    if _b64(v.get("salt"), 16, 32) < 0 or _b64(v.get("iv"), 12, 12) < 0 or _b64(v.get("ct"), 32, 400) < 0:
        return None
    return {"v": 1, "kdf": "PBKDF2-SHA256", "iter": it, "salt": v["salt"], "iv": v["iv"], "ct": v["ct"]}


def check_env(env, members):
    """A locked message: {v:1, iv, ct, keys:{account id: {epk, iv, wk}}} -> a clean copy or None. The server can not look inside; it only checks the shape and the size."""
    if not isinstance(env, dict) or env.get("v") != 1:
        return None
    if _b64(env.get("iv"), 12, 12) < 0 or _b64(env.get("ct"), 17, MAX_TEXT * 4 + 64) < 0:
        return None
    ks = env.get("keys")
    if not isinstance(ks, dict) or not 1 <= len(ks) <= MAX_GROUP:
        return None
    out = {}
    for uid, k in ks.items():
        if uid not in members or not isinstance(k, dict) or _b64(k.get("epk"), 65, 65) < 0 or _b64(k.get("iv"), 12, 12) < 0 or _b64(k.get("wk"), 48, 48) < 0:
            return None
        out[uid] = {"epk": k["epk"], "iv": k["iv"], "wk": k["wk"]}
    return {"v": 1, "iv": env["iv"], "ct": env["ct"], "keys": out}


def dm_id(a, b):
    x, y = sorted((a, b))
    return "d" + hashlib.sha1((x + "|" + y).encode("ascii")).hexdigest()[:11]


class Chat:
    def __init__(self, accounts, log=lambda *a: None, path=None):
        self.acc = accounts
        self.log = log
        self.path = path or FILE
        self.lock = threading.RLock()
        self.rate = {}
        self.bad = {}                                        # account id -> times of wrong ID codes typed (see friend_by_code)
        self.timer = None
        self.db = {"v": 1, "threads": {}, "friends": {}, "invites": {}, "keys": {}}
        self._load()

    # ---- storage
    def _load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                for k in ("threads", "friends", "invites", "keys"):
                    if isinstance(d.get(k), dict):
                        self.db[k] = d[k]
        except (OSError, ValueError, TypeError):
            pass

    def _write(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".chat-", dir=os.path.dirname(self.path))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.db, f, ensure_ascii=False, separators=(",", ":"))
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, self.path)
        except OSError as e:
            self.log("chat: could not save: %r" % (e,))

    def save(self, soon=False):
        """soon = True for messages (written within 1.5 s, many messages = one write); structure changes are written at once."""
        with self.lock:
            if not soon:
                self._write()
                return
            if self.timer is None:
                self.timer = threading.Timer(1.5, self.flush)
                self.timer.daemon = True
                self.timer.start()

    def flush(self):
        with self.lock:
            self.timer = None
            self._write()

    # ---- small helpers
    def _names(self):
        return self.acc.names()

    def _friends(self, uid):
        return self.db["friends"].setdefault(uid, [])

    def _are_friends(self, a, b):
        return b in self.db["friends"].get(a, []) and a in self.db["friends"].get(b, [])

    def _invites(self, uid):
        return self.db["invites"].setdefault(uid, [])

    def _rate_ok(self, uid):
        now = time.time()
        lst = [t for t in self.rate.get(uid, []) if now - t < RATE_S]
        if len(lst) >= RATE_N:
            self.rate[uid] = lst
            return False
        lst.append(now)
        self.rate[uid] = lst
        if len(self.rate) > 500:
            self.rate.clear()
        return True

    def _member_threads(self, uid):
        return [(tid, t) for tid, t in self.db["threads"].items() if uid in t["members"]]

    def _msg_out(self, m, names, me=None):
        """What one person gets of a message: a system note in clear, or the locked message with ONLY the key that was wrapped for that person."""
        out = {"id": m["id"], "u": m["u"], "n": names.get(m["u"], "") if m["u"] else "", "ts": m["ts"], "sys": 1 if m.get("sys") else 0}
        if m.get("sys"):
            out["t"] = m["t"]
        else:
            e = m.get("env") or {}
            k = (e.get("keys") or {}).get(me)
            out["env"] = {"v": 1, "iv": e.get("iv"), "ct": e.get("ct"), "k": k} if k else None
        return out

    def _add_msg(self, t, uid, text, system=False, env=None):
        t["n"] = int(t.get("n", 0)) + 1
        m = {"id": t["n"], "u": uid, "ts": int(time.time()), "sys": 1 if system else 0}
        if system:
            m["t"] = text
        else:
            m["env"] = env
        t["msgs"].append(m)
        if len(t["msgs"]) > MAX_MSGS:
            del t["msgs"][:len(t["msgs"]) - MAX_MSGS]

    def _unread(self, t, uid):
        seen = int(t.get("seen", {}).get(uid, 0))
        return sum(1 for m in t["msgs"] if m["id"] > seen and m["u"] != uid and not m.get("sys"))

    # ---- reading
    def overview(self, me, online):
        with self.lock:
            names = self._names()
            friends = []
            for f in self._friends(me):
                if f in names and self._are_friends(me, f):
                    friends.append({"uid": f, "name": names[f], "online": f in online, "tid": dm_id(me, f)})
            friends.sort(key=lambda x: x["name"].lower())
            convs, unread = [], 0
            for tid, t in self._member_threads(me):
                last = t["msgs"][-1] if t["msgs"] else None
                u = self._unread(t, me)
                unread += u
                if t["type"] == "dm":
                    other = [x for x in t["members"] if x != me]
                    title = names.get(other[0], "?") if other else "?"
                    if not other or other[0] not in names:
                        continue
                else:
                    title = t["name"]
                convs.append({"tid": tid, "type": t["type"], "title": title, "members": len(t["members"]), "unread": u, "songs": len(t.get("songs", [])),
                              "last": self._msg_out(last, names, me) if last else None, "ts": last["ts"] if last else t.get("created", 0)})
            convs.sort(key=lambda c: -c["ts"])
            inv = []
            for i in self._invites(me):
                if i["from"] not in names:
                    continue
                row = {"id": i["id"], "type": i["t"], "from": {"uid": i["from"], "name": names[i["from"]]}, "ts": i["ts"]}
                if i["t"] == "group":
                    t = self.db["threads"].get(i.get("tid"))
                    if not t:
                        continue
                    row["group"] = t["name"]
                inv.append(row)
            return {"ok": True, "me": me, "friends": friends, "convs": convs, "invites": inv, "unread": unread, "groups": [c for c in convs if c["type"] == "group"]}

    def friend_by_code(self, me, code):
        """Add a contact by the ID code (9 digits) of the other person. -> (True, {"rel", "name"}) | (False, "nocode" | "slow" | "gone" | "full" | "busy").
        Wrong codes are slowed down (a code cannot be guessed by trying numbers): 8 misses in 10 minutes and this account has to wait."""
        now = time.time()
        with self.lock:
            miss = [t for t in self.bad.get(me, []) if now - t < 600]
            self.bad[me] = miss
            if len(miss) >= 8:
                return False, "slow"
        uid = self.acc.by_code(code)
        if not uid or uid == me:
            with self.lock:
                self.bad.setdefault(me, []).append(now)
                if len(self.bad) > 500:
                    self.bad.clear()
            return False, "nocode"
        ok, res = self.friend_request(me, uid)
        if ok and isinstance(res, dict):
            res = dict(res, name=self._names().get(uid, "?"))
            if res.get("accepted"):
                res["rel"] = "friend"                        # they had asked you first: this is the "yes"
        return ok, res

    def thread(self, me, tid, after, online):
        with self.lock:
            names = self._names()
            t = self.db["threads"].get(tid)
            if t is None:
                # a direct thread nobody has written in yet
                other = next((f for f in self._friends(me) if dm_id(me, f) == tid and self._are_friends(me, f)), None)
                if not other or other not in names:
                    return False, "gone"
                return True, {"ok": True, "thread": {"tid": tid, "type": "dm", "name": names[other], "owner": "", "members": [{"uid": other, "name": names[other], "online": other in online}], "songs": []}, "msgs": []}
            if me not in t["members"]:
                return False, "gone"
            seen = t.setdefault("seen", {})
            last = t["msgs"][-1]["id"] if t["msgs"] else 0
            if seen.get(me) != last:
                seen[me] = last
                self.save(soon=True)
            after = int(after) if isinstance(after, int) or str(after).isdigit() else 0
            msgs = [self._msg_out(m, names, me) for m in t["msgs"] if m["id"] > after]
            mem = [{"uid": u, "name": names.get(u, "?"), "online": u in online} for u in t["members"] if u in names]
            title = t["name"]
            if t["type"] == "dm":
                other = next((x for x in t["members"] if x != me), None)
                title = names.get(other, "?")
            return True, {"ok": True, "thread": {"tid": tid, "type": t["type"], "name": title, "owner": t.get("owner", ""), "members": mem, "songs": list(t.get("songs", []))}, "msgs": msgs}

    # ---- changes: each returns (True, data) or (False, error code)
    def friend_request(self, me, uid):
        with self.lock:
            names = self._names()
            if uid == me or uid not in names:
                return False, "gone"
            if self._are_friends(me, uid):
                return True, {"rel": "friend"}
            mine = self._invites(me)
            hit = next((i for i in mine if i["t"] == "friend" and i["from"] == uid), None)
            if hit:                                              # they asked first: this is the answer "yes"
                return self.invite_reply(me, hit["id"], True)
            theirs = self._invites(uid)
            if any(i["t"] == "friend" and i["from"] == me for i in theirs):
                return True, {"rel": "sent"}
            if len(self._friends(me)) >= MAX_FRIENDS:
                return False, "full"
            if len(theirs) >= MAX_INVITES:
                return False, "busy"
            theirs.append({"id": secrets.token_hex(6), "t": "friend", "from": me, "ts": int(time.time())})
            self.save()
            return True, {"rel": "sent"}

    def invite_reply(self, me, iid, accept):
        with self.lock:
            lst = self._invites(me)
            i = next((x for x in lst if x["id"] == iid), None)
            if not i:
                return False, "gone"
            lst.remove(i)
            names = self._names()
            if accept and i["from"] in names:
                if i["t"] == "friend":
                    for a, b in ((me, i["from"]), (i["from"], me)):
                        fl = self._friends(a)
                        if b not in fl and len(fl) < MAX_FRIENDS:
                            fl.append(b)
                else:
                    t = self.db["threads"].get(i.get("tid"))
                    if not t:
                        self.save()
                        return False, "gone"
                    if me not in t["members"]:
                        if len(t["members"]) >= MAX_GROUP:
                            self.save()
                            return False, "full"
                        if sum(1 for _k, x in self._member_threads(me) if x["type"] == "group") >= MAX_GROUPS:
                            self.save()
                            return False, "full"
                        t["members"].append(me)
                        self._add_msg(t, me, "joined", system=True)
            self.save()
            return True, {"accepted": bool(accept)}

    def unfriend(self, me, uid):
        with self.lock:
            for a, b in ((me, uid), (uid, me)):
                fl = self._friends(a)
                if b in fl:
                    fl.remove(b)
            self.save()
            return True, {}

    def group_create(self, me, name, uids):
        name = clean_text(name, 30).replace("\n", " ")
        if not name:
            return False, "name"
        with self.lock:
            names = self._names()
            if me not in names:
                return False, "gone"
            if sum(1 for _t, t in self._member_threads(me) if t["type"] == "group") >= MAX_GROUPS:
                return False, "full"
            pick = []
            for u in (uids if isinstance(uids, list) else [])[:MAX_GROUP - 1]:
                if isinstance(u, str) and u in names and u != me and self._are_friends(me, u) and u not in pick:
                    pick.append(u)
            tid = secrets.token_hex(6)
            t = {"type": "group", "name": name, "owner": me, "members": [me], "created": int(time.time()), "msgs": [], "n": 0, "seen": {}, "songs": []}
            self._add_msg(t, me, "created the group", system=True)
            self.db["threads"][tid] = t
            for u in pick:
                lst = self._invites(u)
                if len(lst) < MAX_INVITES:
                    lst.append({"id": secrets.token_hex(6), "t": "group", "from": me, "tid": tid, "ts": int(time.time())})
            self.save()
            return True, {"tid": tid, "invited": len(pick)}

    def group_invite(self, me, tid, uid):
        with self.lock:
            t = self.db["threads"].get(tid)
            names = self._names()
            if not t or t["type"] != "group" or me not in t["members"] or uid not in names:
                return False, "gone"
            if uid in t["members"]:
                return True, {}
            if not self._are_friends(me, uid):
                return False, "not_friends"
            lst = self._invites(uid)
            if any(i["t"] == "group" and i.get("tid") == tid for i in lst):
                return True, {}
            if len(lst) >= MAX_INVITES:
                return False, "busy"
            lst.append({"id": secrets.token_hex(6), "t": "group", "from": me, "tid": tid, "ts": int(time.time())})
            self.save()
            return True, {}

    def leave(self, me, tid):
        with self.lock:
            t = self.db["threads"].get(tid)
            if not t or t["type"] != "group" or me not in t["members"]:
                return False, "gone"
            t["members"].remove(me)
            if not t["members"]:
                del self.db["threads"][tid]
                for lst in self.db["invites"].values():
                    lst[:] = [i for i in lst if i.get("tid") != tid]
            else:
                if t.get("owner") == me:
                    t["owner"] = t["members"][0]
                self._add_msg(t, me, "left", system=True)
            self.save()
            return True, {}

    def send(self, me, tid, to, env):
        """env = the locked message (see check_env). The server never gets, and never asks for, the words."""
        with self.lock:
            names = self._names()
            if me not in names:
                return False, "gone"
            if not to and not tid:
                return False, "gone"
            if to:
                if to not in names or not self._are_friends(me, to):
                    return False, "not_friends"
                tid = dm_id(me, to)
            t = self.db["threads"].get(tid)
            if t is None:
                other = next((f for f in self._friends(me) if dm_id(me, f) == tid and self._are_friends(me, f)), None)
                if not other:
                    return False, "gone"
                members = sorted([me, other])
            else:
                if me not in t["members"]:
                    return False, "gone"
                members = list(t["members"])
                if t["type"] == "dm":
                    other = next((x for x in t["members"] if x != me), None)
                    if not other or not self._are_friends(me, other):
                        return False, "not_friends"
            clean = check_env(env, set(members))
            if clean is None or me not in clean["keys"]:
                return False, "bad"
            if not self._rate_ok(me):
                return False, "slow"
            if t is None:
                if len(self.db["threads"]) >= 1000:
                    return False, "full"
                t = self.db["threads"][tid] = {"type": "dm", "name": "", "owner": "", "members": members, "created": int(time.time()), "msgs": [], "n": 0, "seen": {}}
            self._add_msg(t, me, "", env=clean)
            t.setdefault("seen", {})[me] = t["msgs"][-1]["id"]
            self.save(soon=True)
            return True, {"tid": tid, "id": t["msgs"][-1]["id"]}

    # ---- keys: the public key of everybody, the locked private key only for its owner
    def vault_get(self, me):
        with self.lock:
            k = self.db["keys"].get(me)
            return {"vault": ({"pub": k["pub"], "kv": k.get("kv", 1), "vault": k["vault"]} if k else None)}

    def vault_set(self, me, pub, vault, replace):
        v = check_vault(vault)
        if not check_pub(pub) or v is None:
            return False, "bad"
        with self.lock:
            old = self.db["keys"].get(me)
            if old and not replace:
                return False, "exists"
            self.db["keys"][me] = {"pub": pub, "vault": v, "kv": (int(old.get("kv", 1)) + 1) if old else 1, "ts": int(time.time())}
            self.save()
            return True, {"kv": self.db["keys"][me]["kv"]}

    def keys_for(self, me, uids):
        """{account id: {pub, kv}} for the people I may write to or read from: me, my friends, and everybody in my groups."""
        with self.lock:
            ok = {me} | set(self._friends(me))
            for _tid, t in self._member_threads(me):
                ok |= set(t["members"])
            out = {}
            for u in uids[:MAX_GROUP + 5]:
                k = self.db["keys"].get(u)
                if k and u in ok:
                    out[u] = {"pub": k["pub"], "kv": k.get("kv", 1)}
            return {"keys": out}

    def playlist(self, me, tid, sid, op, known):
        """The shared playlist of a group: op add | remove. known(sid) tells whether the song is in this server's library."""
        with self.lock:
            t = self.db["threads"].get(tid)
            if not t or t["type"] != "group" or me not in t["members"]:
                return False, "gone"
            songs = t.setdefault("songs", [])
            if not (isinstance(sid, str) and ID_RE.match(sid)):
                return False, "bad"
            if op == "add":
                if sid in songs:
                    return True, {}
                if not known(sid):
                    return False, "bad"
                if len(songs) >= MAX_SONGS:
                    return False, "full"
                songs.append(sid)
            elif op == "remove":
                if sid in songs:
                    songs.remove(sid)
            else:
                return False, "bad"
            self.save()
            return True, {"songs": list(songs)}

    def forget(self, uid):
        """An account was deleted: its friends, invitations and group seats go."""
        with self.lock:
            self.db["friends"].pop(uid, None)
            self.db["invites"].pop(uid, None)
            self.db["keys"].pop(uid, None)
            for lst in self.db["friends"].values():
                if uid in lst:
                    lst.remove(uid)
            for lst in self.db["invites"].values():
                lst[:] = [i for i in lst if i["from"] != uid]
            for tid in [k for k, t in self.db["threads"].items() if uid in t["members"]]:
                t = self.db["threads"][tid]
                if t["type"] == "dm":
                    del self.db["threads"][tid]
                else:
                    self.leave(uid, tid)
            self.save()

# END-OF-FILE rofpalys_web_chat.py
