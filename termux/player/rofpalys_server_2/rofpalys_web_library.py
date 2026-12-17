# -*- coding: utf-8 -*-
# Rofpalys Web - the library the web page sees: songs with short ids, tags, covers
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""The same songs the app finds (same folders, same settings). Every song gets a short id (the web never sees a file path, and only a song of this library can be asked for).
Tags (title, artist, album, length) come from ffprobe in a background thread and are kept in a small index file, so a big library is shown at once and fills up while you listen.
Covers: the picture inside the file, a cover.jpg next to it, or the one the app already found online - cut to a square and scaled by ffmpeg, kept in a cache folder."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time

import rofpalys_web_config as CF

try:
    import rofpalys_library as lib
except Exception:                                            # pragma: no cover
    lib = None
try:
    import rofpalys_engine as E
except Exception:                                            # pragma: no cover
    E = None

try:
    import rofpalys_web_role as ROLE
    ID_SALT = "rofpalys:" if ROLE.ROLE == 1 else "rofpalys:s%d:" % ROLE.ROLE
except Exception:                                            # pragma: no cover
    ID_SALT = "rofpalys:"

NATIVE = {"mp3", "m4a", "m4b", "aac", "ogg", "oga", "opus", "wav", "flac", "weba", "mp4", "webm"}      # a browser plays these as they are
COVER_SIZES = (96, 256, 640)
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")
FOLDER_ART = ("cover", "folder", "album", "front", "artwork", "albumart", "thumb")
META_FILE = os.path.join(CF.CACHE_WEB, "meta.json")
COVER_DIR = os.path.join(CF.CACHE_WEB, "covers")
_ARTIST_SPLIT = re.compile(r",\s+|\s+x\s+|\s+feat\.?\s+|\s+ft\.?\s+|\s+featuring\s+|\s+&\s+", re.I)


def song_id(path):
    """12 hex characters from the path. Server 1 keeps the ids it always had; server 2 (the other phone) mixes its number in, so two phones with the same
    path (/storage/emulated/0/Music/a.mp3) never share an id when their songs are shown together."""
    return hashlib.sha1((ID_SALT + path).encode("utf-8", "replace")).hexdigest()[:12]


def guess(path):
    """(artist, title) from the file name: 'Artist - Title (Official Video)' -> ('Artist', 'Title')."""
    name = os.path.splitext(os.path.basename(path))[0].replace("_", " ")
    name = re.sub(r"[\(\[][^)\]]*(official|video|lyric|audio|mv|hd|4k|visuali[sz]er|remaster)[^)\]]*[\)\]]", "", name, flags=re.I)
    name = re.sub(r"^\s*\d{1,3}\s*[-._)]\s+", "", name)
    name = re.sub(r"\s+", " ", name).strip(" -")
    if " - " in name:
        a, t = name.split(" - ", 1)
        return a.strip(), t.strip()
    return "", name


def split_artists(artist):
    return [a.strip() for a in _ARTIST_SPLIT.split(artist or "") if a.strip()]


def _atomic_write(path, text):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".w-", dir=os.path.dirname(path))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError:
        pass


class Library:
    def __init__(self, extra_roots=(), log=None):
        self.log = log or (lambda *a: None)
        self.extra = [os.path.abspath(os.path.expanduser(r)) for r in extra_roots]
        self.lock = threading.RLock()
        self.songs = {}                                      # id -> dict (public fields) ; "_path" is private and never leaves this module
        self.order = []
        self.version = 0
        self.state = {"scanning": False, "indexed": 0, "total": 0, "tags": bool(shutil.which("ffprobe"))}
        self.meta = {}
        self._meta_dirty = False
        self.cover_sem = threading.Semaphore(2)
        self.cover_busy = {}
        self.stop_flag = False
        try:
            with open(META_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                self.meta = raw
        except (OSError, ValueError):
            pass

    # ---------------------------------------------------------------- roots + scan
    def roots(self):
        out = []
        if E is not None:
            try:
                E.load_settings()
                out = list(E._roots())
            except Exception as e:
                self.log("settings: %r" % (e,))
        if not out and lib is not None:
            out = list(lib.default_roots())
        for r in self.extra:
            if r not in out and os.path.isdir(r):
                out.append(r)
        return out

    def start(self):
        threading.Thread(target=self._run, name="web-library", daemon=True).start()

    def _run(self):
        try:
            roots = self.roots()
            if lib is not None:
                try:
                    cached = lib.load_cache(roots)
                    if cached:
                        self._set(cached)
                except Exception:
                    pass
            self.rescan(roots)
        except Exception as e:
            self.log("library: %r" % (e,))
            self.state["scanning"] = False

    def rescan(self, roots=None):
        roots = roots or self.roots()
        self.state["scanning"] = True
        found = {}
        if lib is not None:
            skip = tuple(getattr(E, "exclude_dirs", ()) or ()) if E is not None else ()
            minsz = int(getattr(E, "min_size_kb", 0) or 0) * 1024 if E is not None else 0
            try:
                found = lib.scan(roots, lib.AUDIO_EXTS, minsz, skip_names=skip, stop=lambda: self.stop_flag)
                lib.save_cache(found, roots)
            except Exception as e:
                self.log("scan: %r" % (e,))
        for r in self.extra:                                 # folders that were named on the command line are always taken as they are
            for p, mt in self._walk(r).items():
                found.setdefault(p, mt)
        self._set(found)
        self.state["scanning"] = False
        self._index()

    def _walk(self, root, limit=50000):
        out = {}
        exts = tuple(lib.AUDIO_EXTS) if lib is not None else (".mp3", ".m4a", ".flac", ".ogg", ".opus", ".wav", ".aac")
        n = 0
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if not d.startswith(".")]
            for f in fn:
                if f.lower().endswith(exts):
                    p = os.path.join(dp, f)
                    try:
                        out[p] = os.path.getmtime(p)
                    except OSError:
                        continue
                    n += 1
                    if n >= limit:
                        return out
        return out

    def _set(self, found):
        songs, order = {}, []
        for path, mt in found.items():
            sid = song_id(path)
            ext = os.path.splitext(path)[1].lower().lstrip(".")
            m = self.meta.get(path)
            artist, title = guess(path)
            album, dur, track, year, genre = "", 0.0, 0, 0, ""
            if m and len(m) >= 9:
                try:
                    if m[2] or m[3]:
                        title, artist = m[2] or title, m[3] or artist
                    album, dur, track, year, genre = m[4], float(m[5]), int(m[6]), int(m[7]), m[8]
                except (ValueError, TypeError):
                    pass
            songs[sid] = {"id": sid, "title": title or os.path.basename(path), "artist": artist, "artists": split_artists(artist), "album": album, "dur": round(dur, 1),
                          "ext": ext, "native": ext in NATIVE, "added": int(mt or 0), "track": track, "year": year, "genre": genre, "_path": path}
            order.append(sid)
        order.sort(key=lambda s: (songs[s]["artist"] or "~").lower() + "|" + songs[s]["title"].lower())
        with self.lock:
            self.songs, self.order = songs, order
            self.version += 1
            self.state["total"] = len(order)
            self.state["indexed"] = sum(1 for s in songs.values() if s["_path"] in self.meta)

    # ---------------------------------------------------------------- tags (background)
    def _probe(self, path):
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=title,artist,album_artist,album,track,date,genre",
                                  "-of", "json", path], capture_output=True, text=True, timeout=10).stdout
            fmt = (json.loads(out or "{}").get("format") or {})
            tags = {k.lower(): str(v) for k, v in (fmt.get("tags") or {}).items()}
            dur = float(fmt.get("duration") or 0)
            tr = re.match(r"\d+", tags.get("track", "") or "")
            yr = re.match(r"\d{4}", tags.get("date", "") or "")
            return [os.path.getmtime(path), os.path.getsize(path), tags.get("title", "").strip(), (tags.get("artist") or tags.get("album_artist") or "").strip(),
                    tags.get("album", "").strip(), dur, int(tr.group(0)) if tr else 0, int(yr.group(0)) if yr else 0, tags.get("genre", "").strip()]
        except Exception:
            return None

    def _index(self):
        if not self.state["tags"]:
            return
        with self.lock:
            todo = [s["_path"] for s in self.songs.values() if s["_path"] not in self.meta]
        t0, n = time.time(), 0
        for p in todo:
            if self.stop_flag:
                break
            m = self._probe(p)
            if m is None:
                m = [0, 0, "", "", "", 0.0, 0, 0, ""]          # unreadable: do not try again every time
            self.meta[p] = m
            self._meta_dirty = True
            n += 1
            if time.time() - t0 > 6 or n % 25 == 0:
                self._refresh_from_meta()
                self._save_meta()
                t0 = time.time()
        if n:
            self._refresh_from_meta()
            self._save_meta()

    def _refresh_from_meta(self):
        with self.lock:
            found = {s["_path"]: s["added"] for s in self.songs.values()}
        self._set(found)

    def _save_meta(self):
        if self._meta_dirty:
            self._meta_dirty = False
            _atomic_write(META_FILE, json.dumps(self.meta, ensure_ascii=False, separators=(",", ":")))

    # ---------------------------------------------------------------- what the web asks for
    def path_of(self, sid):
        with self.lock:
            s = self.songs.get(sid)
            return s["_path"] if s else None

    def song(self, sid):
        with self.lock:
            return self.songs.get(sid)

    def listing(self):
        with self.lock:
            return [{k: v for k, v in self.songs[s].items() if k != "_path"} for s in self.order]

    def status(self):
        with self.lock:
            return {"version": self.version, "count": len(self.order), "scanning": self.state["scanning"], "indexed": self.state["indexed"], "tags": self.state["tags"]}

    # ---------------------------------------------------------------- covers
    def _sidecar(self, path):
        d, base = os.path.dirname(path), os.path.splitext(os.path.basename(path))[0].lower()
        try:
            names = {f.lower(): f for f in os.listdir(d)}
        except OSError:
            return ""
        for ext in IMG_EXTS:
            if base + ext in names:
                return os.path.join(d, names[base + ext])
        if sum(1 for f in names if f.endswith(tuple(lib.AUDIO_EXTS) if lib else (".mp3",))) <= 40:      # an album folder: its cover belongs to the song
            for n in FOLDER_ART:
                for ext in IMG_EXTS:
                    if n + ext in names:
                        return os.path.join(d, names[n + ext])
        return ""

    def _app_cover(self, path):
        """The cover the app (window) already found online for this song, if any."""
        try:
            import rofpalys_media as M
            artist, title = guess(path)
            key = M._key(artist, title, path)
            for f in sorted(os.listdir(M.ART_DIR)):
                if f.startswith(key) and f.lower().endswith(IMG_EXTS):
                    return os.path.join(M.ART_DIR, f)
        except Exception:
            pass
        return ""

    def cover(self, sid, size):
        """Path of a JPEG cover (square, size x size) or None. Made once, then served from the cache folder."""
        size = min(COVER_SIZES, key=lambda s: abs(s - size))
        path = self.path_of(sid)
        if not path:
            return None
        os.makedirs(COVER_DIR, exist_ok=True)
        out = os.path.join(COVER_DIR, "%s_%d.jpg" % (sid, size))
        neg = os.path.join(COVER_DIR, "%s.none" % sid)
        if os.path.isfile(out) and os.path.getsize(out) > 200:
            return out
        try:
            if os.path.isfile(neg) and time.time() - os.path.getmtime(neg) < 86400:
                return None
        except OSError:
            pass
        with self.lock:
            lk = self.cover_busy.setdefault(sid, threading.Lock())
        with lk:
            if os.path.isfile(out) and os.path.getsize(out) > 200:
                return out
            with self.cover_sem:
                res = self._make_cover(path, out, size)
            if not res:
                try:
                    open(neg, "w").close()
                except OSError:
                    pass
            return res

    def _make_cover(self, path, out, size):
        ff = shutil.which("ffmpeg")
        vf = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (size, size, size, size)
        tmp = out + ".part.jpg"
        sources = []
        side = self._sidecar(path)
        if side:
            sources.append(side)
        sources.append(path)                                 # the picture inside the file
        app = self._app_cover(path)
        if app:
            sources.append(app)
        for src in sources:
            if ff:
                try:
                    subprocess.run([ff, "-v", "error", "-y", "-i", src, "-an", "-vf", vf, "-frames:v", "1", "-q:v", "4", tmp], capture_output=True, timeout=25)
                except Exception:
                    pass
                if os.path.isfile(tmp) and os.path.getsize(tmp) > 200:
                    os.replace(tmp, out)
                    return out
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            elif src != path and src.lower().endswith((".jpg", ".jpeg")) and os.path.getsize(src) < 4 * 1024 * 1024:
                shutil.copyfile(src, out)                    # no ffmpeg: a jpeg cover is served as it is
                return out
        return None

    def close(self):
        self.stop_flag = True
        self._save_meta()

# END-OF-FILE rofpalys_web_library.py
