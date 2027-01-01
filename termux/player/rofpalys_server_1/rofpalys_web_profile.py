# -*- coding: utf-8 -*-
# Rofpalys Web - profiles (favourites, playlists, history, settings per name) and "who is listening now"
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""Everybody who logs in picks a name. The same name is the same profile on every phone or computer: its favourites, playlists, recently played songs, play counts and page settings
(language, theme, sound quality ...) are kept in ~/.config/rofpalys/web/u_<id>.json on the phone that runs the server. Every change is validated and limited in size (a listener can
fill only his own small file). "Listening now" shows what the other listeners play (can be switched off in the settings of a profile)."""
import json
import os
import re
import tempfile
import threading
import time

import rofpalys_web_auth as AU
import rofpalys_web_config as CF

MAX_FAV, MAX_LISTS, MAX_LIST_SONGS, MAX_RECENT, MAX_PLAYS = 5000, 100, 5000, 60, 8000
MAX_DAYS, MAX_LISTEN_CALL = 400, 300                          # listening time: how many days are kept, and the most seconds that one report may add
ID_RE = re.compile(r"^[0-9a-f]{12}$")
SETTINGS = {                                                 # key -> validator (anything else is dropped)
    "lang": lambda v: v in ("en", "id", "zh", "de", "ja", "ru"),
    "theme": lambda v: v in ("laut", "aurora", "classic", "modern", "cyberpunk"),
    "quality": lambda v: v in ("orig", "high", "normal", "low"),
    "accent": lambda v: v in ("cover", "theme"),
    "vis": lambda v: v in ("bars", "wave", "ring", "off"),
    "volume": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1,
    "eq": lambda v: isinstance(v, list) and len(v) == 10 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and -12 <= x <= 12 for x in v),
    "eqon": lambda v: isinstance(v, bool),
    "crossfade": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 12,
    "share": lambda v: isinstance(v, bool),
    "motion": lambda v: isinstance(v, bool),
    "disc": lambda v: isinstance(v, bool),                                                   # Now Playing: the cover as a turning record (Laut look)
    "shuffle": lambda v: isinstance(v, bool),
    "autoplay": lambda v: isinstance(v, bool),
    "repeat": lambda v: v in ("off", "all", "one"),
    "lyrics_size": lambda v: v in ("s", "m", "l"),
    "lyrics_tr": lambda v: v in ("", "en", "id", "zh", "de", "ja", "ru"),                 # a translation under every lyric line: "" = off, else the language
    "lyrics_tr_ok": lambda v: isinstance(v, bool),                                       # the person knows that the lyric text is sent to an online service
    "queue": lambda v: isinstance(v, list) and len(v) <= 300 and all(isinstance(x, str) and ID_RE.match(x) for x in v),
    "last": lambda v: isinstance(v, str) and bool(ID_RE.match(v)),
    "fx": lambda v: _fx_ok(v),                                  # Sound Studio: preset, tone, voice (see _fx_ok)
}

FX_PRESETS = ("normal", "bass", "superbass", "vocal", "slowed", "slowed_reverb", "super_slowed", "ultra_slowed", "treble", "lofi", "nightcore", "8d", "cinema", "club", "acoustic", "custom")
FX_VOICES = ("none", "robot", "alien", "man", "woman", "child", "monster", "ghost", "radio", "megaphone", "underwater", "echo")
FX_ROOMS = ("light", "room", "hall", "cave")
FX_NUM = {"bass": (-12, 15), "mid": (-12, 12), "treble": (-12, 12), "gain": (-12, 12), "speed": (0.5, 2.0), "pitch": (-12, 12), "width": (0, 200), "reverb": (0, 100)}
FX_BOOL = ("on", "tape", "eight_d", "lofi", "night")


def _num(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi


def _fx_ok(v):
    """The Sound Studio settings: a small object; every key is checked, unknown keys make the whole object invalid."""
    if not isinstance(v, dict) or len(v) > 24:
        return False
    for k, x in v.items():
        if k in FX_BOOL:
            if not isinstance(x, bool):
                return False
        elif k in FX_NUM:
            if not _num(x, *FX_NUM[k]):
                return False
        elif k == "preset":
            if x not in FX_PRESETS:
                return False
        elif k == "voice":
            if x not in FX_VOICES:
                return False
        elif k == "room":
            if x not in FX_ROOMS:
                return False
        else:
            return False
    return True


DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _clean_listen(raw):
    """Listening time: {"total": seconds, "days": {"YYYY-MM-DD": seconds}} (the newest MAX_DAYS days)."""
    out = {"total": 0, "days": {}}
    if not isinstance(raw, dict):
        return out
    days = raw.get("days") if isinstance(raw.get("days"), dict) else {}
    for k in sorted(days)[-MAX_DAYS:]:
        v = days[k]
        if DAY_RE.match(str(k)) and isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 86400:
            out["days"][k] = v
    t = raw.get("total")
    out["total"] = t if isinstance(t, int) and not isinstance(t, bool) and t >= 0 else sum(out["days"].values())
    return out


def _name(text, limit=60):
    return re.sub(r"[\x00-\x1f\x7f<>]", "", str(text or "")).strip()[:limit]


class Profiles:
    def __init__(self, library, log=None, known=None):
        self.lib = library
        self.known = known                                   # the second server: a song of the OTHER phone is known too (sid -> bool)
        self.revs = None                                     # uid -> revision (ms): which profile is newer on which server (filled when the other server asks)
        self.log = log or (lambda *a: None)
        self.lock = threading.RLock()
        self.cache = {}                                      # uid -> dict
        self.dirty = set()
        os.makedirs(CF.WEB_DIR, exist_ok=True)
        self._stop = False
        threading.Thread(target=self._saver, name="web-profile-save", daemon=True).start()

    # ---------------------------------------------------------------- disk
    def _file(self, uid):
        return os.path.join(CF.WEB_DIR, "u_%s.json" % uid)

    def _blank(self, name):
        return {"name": name, "created": int(time.time()), "favorites": [], "playlists": [], "recents": [], "plays": {}, "settings": {}, "listen": {"total": 0, "days": {}}, "rev": 0}

    def _load(self, uid, name):
        with self.lock:
            p = self.cache.get(uid)
            if p is not None:
                return p
            try:
                with open(self._file(uid), "r", encoding="utf-8") as f:
                    raw = json.load(f)
                p = self._clean(raw, name)
            except (OSError, ValueError, TypeError):
                p = self._blank(name)
            p["name"] = name
            self.cache[uid] = p
            if len(self.cache) > 200:                        # a phone: keep memory small
                for k in [k for k in self.cache if k not in self.dirty and k != uid][:100]:
                    self.cache.pop(k, None)
            return p

    def _clean(self, raw, name):
        """What a file (or the other server) says -> a profile that is safe to use (only what we know, every value checked)."""
        p = self._blank(name)
        try:
            if isinstance(raw, dict):
                p["rev"] = raw["rev"] if isinstance(raw.get("rev"), int) and raw["rev"] > 0 else 0
                p["created"] = int(raw.get("created") or p["created"])
                p["favorites"] = [x for x in raw.get("favorites", []) if isinstance(x, str) and ID_RE.match(x)][:MAX_FAV]
                p["recents"] = [x for x in raw.get("recents", []) if isinstance(x, str) and ID_RE.match(x)][:MAX_RECENT]
                p["plays"] = {k: int(v) for k, v in (raw.get("plays") or {}).items() if ID_RE.match(str(k)) and isinstance(v, int)}
                p["listen"] = _clean_listen(raw.get("listen"))
                for pl in (raw.get("playlists") or [])[:MAX_LISTS]:
                    if isinstance(pl, dict) and re.match(r"^[0-9a-f]{8}$", str(pl.get("id", ""))):
                        p["playlists"].append({"id": pl["id"], "name": _name(pl.get("name"), 60) or "Playlist", "created": int(pl.get("created") or 0),
                                               "songs": [x for x in pl.get("songs", []) if isinstance(x, str) and ID_RE.match(x)][:MAX_LIST_SONGS]})
                for k, v in (raw.get("settings") or {}).items():
                    if k in SETTINGS and SETTINGS[k](v):
                        p["settings"][k] = v
        except (ValueError, TypeError, AttributeError):
            p = self._blank(name)
        return p

    def _saver(self):
        while not self._stop:
            time.sleep(2.0)
            self.flush()

    def flush(self):
        with self.lock:
            todo = [(u, json.dumps(self.cache[u], ensure_ascii=False, separators=(",", ":"))) for u in list(self.dirty) if u in self.cache]
            self.dirty.clear()
        for uid, text in todo:
            try:
                fd, tmp = tempfile.mkstemp(prefix=".u-", dir=CF.WEB_DIR)
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(tmp, self._file(uid))
            except OSError as e:
                self.log("profile save: %r" % (e,))

    def forget(self, uid):
        """The account was deleted: drop the profile from memory and from disk (no late flush may bring it back)."""
        with self.lock:
            self.cache.pop(uid, None)
            self.dirty.discard(uid)
            if self.revs is not None:
                self.revs.pop(uid, None)
        try:
            os.remove(self._file(uid))
        except OSError:
            pass

    def close(self):
        self._stop = True
        self.flush()

    # ---------------------------------------------------------------- the second server: which profile is newer where, and taking the newer one
    def _scan_revs(self):
        revs = {}
        try:
            names = os.listdir(CF.WEB_DIR)
        except OSError:
            names = []
        for fn in names:
            m = re.fullmatch(r"u_([0-9a-f]{12})\.json", fn)
            if not m:
                continue
            fp = os.path.join(CF.WEB_DIR, fn)
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                rev = raw.get("rev") if isinstance(raw, dict) and isinstance(raw.get("rev"), int) else 0
                revs[m.group(1)] = rev or int(os.stat(fp).st_mtime * 1000)
            except (OSError, ValueError):
                pass
        return revs

    def digest(self):
        """{uid: revision}"""
        with self.lock:
            if self.revs is None:
                self.revs = self._scan_revs()
            out = dict(self.revs)
            for uid, p in self.cache.items():
                if uid in self.dirty or uid not in out:
                    out[uid] = int(p.get("rev") or 0) or out.get(uid, 0)
            return out

    def export(self, uid):
        with self.lock:
            self.flush_one(uid)
            try:
                with open(self._file(uid), "r", encoding="utf-8") as f:
                    raw = json.load(f)
            except (OSError, ValueError):
                return None
        if isinstance(raw, dict):
            raw["rev"] = raw["rev"] if isinstance(raw.get("rev"), int) and raw["rev"] > 0 else self.digest().get(uid, 0)
            return raw
        return None

    def flush_one(self, uid):
        if uid in self.dirty and uid in self.cache:
            self.flush()

    def apply_remote(self, uid, raw):
        """The newer profile of the other server (every field is checked again here). True when it was taken."""
        if not isinstance(raw, dict) or not isinstance(raw.get("rev"), int):
            return False
        with self.lock:
            if self.revs is None:
                self.revs = self._scan_revs()
            if raw["rev"] <= self.digest().get(uid, 0):
                return False
            p = self._clean(raw, str(raw.get("name") or "")[:60] or "Listener")
            p["rev"] = raw["rev"]
            self.cache[uid] = p
            self.revs[uid] = p["rev"]
            self.dirty.add(uid)
        return True

    # ---------------------------------------------------------------- reading
    def get(self, uid, name):
        with self.lock:
            p = self._load(uid, name)
            return json.loads(json.dumps(p))

    # ---------------------------------------------------------------- changing (every call returns the new profile)
    def _known(self, sid):
        return isinstance(sid, str) and bool(ID_RE.match(sid)) and (self.lib.song(sid) is not None or bool(self.known and self.known(sid)))

    def apply(self, uid, name, op, data):
        """op: fav | play | listen | settings | pl_create | pl_rename | pl_delete | pl_add | pl_remove | pl_move. Returns (ok, profile-or-error)."""
        with self.lock:
            p = self._load(uid, name)
            try:
                err = self._do(p, op, data if isinstance(data, dict) else {})
            except (KeyError, ValueError, TypeError):
                err = "bad request"
            if err:
                return False, err
            p["rev"] = max(int(time.time() * 1000), int(p.get("rev") or 0) + 1)
            if self.revs is not None:
                self.revs[uid] = p["rev"]
            self.dirty.add(uid)
            return True, json.loads(json.dumps(p))

    def _pl(self, p, pid):
        for pl in p["playlists"]:
            if pl["id"] == pid:
                return pl
        return None

    def _do(self, p, op, d):
        if op == "fav":
            sid, on = d.get("id"), bool(d.get("on"))
            if not self._known(sid):
                return "unknown song"
            if on and sid not in p["favorites"]:
                if len(p["favorites"]) >= MAX_FAV:
                    return "too many"
                p["favorites"].insert(0, sid)
            elif not on and sid in p["favorites"]:
                p["favorites"].remove(sid)
            return ""
        if op == "play":
            sid = d.get("id")
            if not self._known(sid):
                return "unknown song"
            if sid in p["recents"]:
                p["recents"].remove(sid)
            p["recents"].insert(0, sid)
            del p["recents"][MAX_RECENT:]
            p["plays"][sid] = p["plays"].get(sid, 0) + 1
            if len(p["plays"]) > MAX_PLAYS:
                for k in sorted(p["plays"], key=p["plays"].get)[:MAX_PLAYS // 10]:
                    p["plays"].pop(k, None)
            return ""
        if op == "listen":
            secs = d.get("secs")
            if isinstance(secs, bool) or not isinstance(secs, (int, float)) or not 0 < secs <= MAX_LISTEN_CALL:
                return "bad request"
            secs = int(round(secs))
            li = p.setdefault("listen", {"total": 0, "days": {}})
            day = time.strftime("%Y-%m-%d")
            li["days"][day] = min(86400, li["days"].get(day, 0) + secs)
            li["total"] = li.get("total", 0) + secs
            for k in sorted(li["days"])[:-MAX_DAYS]:
                li["days"].pop(k, None)
            return ""
        if op == "settings":
            for k, v in d.items():
                if k in SETTINGS and SETTINGS[k](v):
                    p["settings"][k] = v
            return ""
        if op == "pl_create":
            if len(p["playlists"]) >= MAX_LISTS:
                return "too many"
            nm = _name(d.get("name")) or "Playlist %d" % (len(p["playlists"]) + 1)
            pid = os.urandom(4).hex()
            songs = [s for s in (d.get("songs") or [])[:MAX_LIST_SONGS] if self._known(s)]
            p["playlists"].insert(0, {"id": pid, "name": nm, "created": int(time.time()), "songs": list(dict.fromkeys(songs))})
            return ""
        pl = self._pl(p, d.get("pid"))
        if pl is None:
            return "unknown playlist"
        if op == "pl_rename":
            pl["name"] = _name(d.get("name")) or pl["name"]
        elif op == "pl_delete":
            p["playlists"].remove(pl)
        elif op == "pl_add":
            adds = d.get("ids") if isinstance(d.get("ids"), list) else [d.get("id")]
            for s in adds[:500]:
                if self._known(s) and s not in pl["songs"]:
                    if len(pl["songs"]) >= MAX_LIST_SONGS:
                        return "too many"
                    pl["songs"].append(s)
        elif op == "pl_remove":
            pl["songs"] = [s for s in pl["songs"] if s != d.get("id")]
        elif op == "pl_move":
            a, b = int(d.get("from")), int(d.get("to"))
            if not (0 <= a < len(pl["songs"]) and 0 <= b < len(pl["songs"])):
                return "bad index"
            pl["songs"].insert(b, pl["songs"].pop(a))
        else:
            return "unknown action"
        return ""


class Presence:
    """Who is listening to what right now (every page reports every ~10 s; after 30 s of silence the listener is gone)."""
    TTL = 30.0

    def __init__(self):
        self.lock = threading.Lock()
        self.now = {}

    def beat(self, uid, name, sid, playing, pos, share=True):
        with self.lock:
            if not share:
                self.now.pop(uid, None)
                return
            e = self.now.setdefault(uid, {"since": time.time()})
            e.update({"name": name, "sid": sid if (isinstance(sid, str) and ID_RE.match(sid)) else "", "playing": bool(playing),
                      "pos": float(pos) if isinstance(pos, (int, float)) and not isinstance(pos, bool) else 0.0, "ts": time.time()})

    def leave(self, uid):
        with self.lock:
            self.now.pop(uid, None)

    def listing(self, me=None):
        t = time.time()
        with self.lock:
            for k in [k for k, v in self.now.items() if t - v["ts"] > self.TTL]:
                self.now.pop(k, None)
            return [{"uid": k, "name": v["name"], "sid": v["sid"], "playing": v["playing"], "me": k == me, "ago": int(t - v["ts"]), "since": int(t - v["since"])}
                    for k, v in sorted(self.now.items(), key=lambda kv: kv[1]["since"])]

    def count(self):
        return len(self.listing())

# END-OF-FILE rofpalys_web_profile.py
