# -*- coding: utf-8 -*-
# Rofpalys Web - lyrics for the web page (the same lyrics engine as the app: .lrc next to the song, the cache, CyroKayAI / Musixmatch / LRCLIB)
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""The page asks for the lyrics of a song by its id. What the phone already has (a .lrc beside the song, or the cache the app filled) is answered at once. Otherwise ONE background
worker fetches them with the same engine the app uses (so a song gets the same synced lyrics here as on the phone), writes them to the same cache, and the page, which asks again every
2 seconds while the answer is "loading", shows them as soon as they are there. The queue is short on purpose: a phone is not a lyrics server."""
import collections
import os
import threading
import time

try:
    import rofpalys_lyrics as LY
except Exception:                                            # pragma: no cover - lyrics are optional
    LY = None
try:
    import rofpalys_lyrictrans as LT                         # the same translator as the app (Google Translate's public endpoint, MyMemory as backup)
except Exception:                                            # pragma: no cover
    LT = None
try:
    import rofpalys_engine as E
except Exception:                                            # pragma: no cover
    E = None

QUEUE_MAX = 12
NOTE_TEXTS = ("🎶", "🎵", "♫", "♪")


def _pack(raw, source):
    """raw lyrics text -> the JSON the page shows."""
    lines, synced = LY.parse(raw)
    if not lines:
        return {"state": "none"}
    if synced:
        lines = LY.add_breaks(lines)
        out = [[round(t, 2), "" if (not text or text.strip() in NOTE_TEXTS) else text] for t, text in lines]
        return {"state": "ready", "synced": True, "lines": out, "source": source}
    return {"state": "ready", "synced": False, "lines": [[0, t] for t in lines[:600]], "source": source}


class Lyrics:
    def __init__(self, library, log=None):
        self.lib = library
        self.log = log or (lambda *a: None)
        self.lock = threading.Lock()
        self.cv = threading.Condition(self.lock)
        self.queue = collections.deque()
        self.busy = {}                                       # sid -> started
        self.failed = {}                                     # sid -> time of the last miss (do not ask the internet again at once)
        self.stop_flag = False
        self.available = LY is not None
        if self.available:
            threading.Thread(target=self._worker, name="web-lyrics", daemon=True).start()

    def close(self):
        self.stop_flag = True
        with self.cv:
            self.cv.notify_all()

    def _local(self, path):
        """Lyrics that are already on the phone: (raw, source) or ('', '')."""
        side = LY.sidecar(path)
        if side:
            try:
                with open(side, "r", encoding="utf-8", errors="replace") as f:
                    return f.read(400000), "file"
            except OSError:
                pass
        return LY.read_cache(path)

    def get(self, sid, fetch=True):
        if not self.available:
            return {"state": "none", "reason": "off"}
        song = self.lib.song(sid)
        path = self.lib.path_of(sid)
        if not song or not path:
            return {"state": "none"}
        try:
            raw, src = self._local(path)
            if raw and raw.strip():
                res = _pack(raw, src)
                if res["state"] == "ready":
                    return res
        except Exception as e:
            self.log("lyrics read: %r" % (e,))
        with self.cv:
            if sid in self.busy or sid in self.queue:
                return {"state": "loading"}
            miss = self.failed.get(sid)
            if miss and time.time() - miss < 600:
                return {"state": "none"}
            if not fetch:
                return {"state": "none"}
            if len(self.queue) >= QUEUE_MAX:
                return {"state": "busy"}
            self.queue.append(sid)
            self.cv.notify()
        return {"state": "loading"}

    def translated(self, sid, lang):
        """A translation under every lyric line. -> {"state": ready | busy | same | none | net | quota | off, "lines": [text or "" per lyric line], "to": lang, "progress": 0..1}.
        It runs in the background (the page asks again every 2 s while "busy"); finished translations stay on disk, so the same song in the same language is never sent twice.
        The lyric TEXT (nothing else: no account, no file name) goes to the online service - the page asks the person first."""
        if LT is None or not self.available:
            return {"state": "off"}
        if lang not in ("en", "id", "zh", "de", "ja", "ru"):
            return {"state": "none"}
        r = self.get(sid, fetch=False)
        if r.get("state") != "ready":
            return {"state": "none"}
        lines = [str(x[1] or "") for x in r["lines"]]
        target = LT.target_code(lang)
        LT.MGR.ensure(lines, target)
        res = LT.MGR.get(lines, target)
        if res is not None and res.status == "ok":
            return {"state": "ready", "lines": res.lines, "to": lang, "service": res.service}
        st = LT.MGR.state(lines, target)
        return {"state": "busy" if st == "idle" else st, "to": lang, "progress": round(LT.MGR.progress(lines, target), 2)}

    def _worker(self):
        while not self.stop_flag:
            with self.cv:
                while not self.queue and not self.stop_flag:
                    self.cv.wait(1.0)
                if self.stop_flag:
                    return
                sid = self.queue.popleft()
                self.busy[sid] = time.time()
            ok = False
            try:
                song, path = self.lib.song(sid), self.lib.path_of(sid)
                if song and path:
                    artist, title = song["artist"], song["title"]
                    if not artist:
                        artist = LY.guess(path)[0] if hasattr(LY, "guess") else ""
                    yt = bool(getattr(E, "lyrics_youtube", True)) if E is not None else True
                    raw, source, _ = LY.fetch_best(artist, title, float(song.get("dur") or 0), allow_youtube=yt, path=path, stop=lambda: self.stop_flag)
                    if raw and raw.strip():
                        LY.write_cache(path, raw, source or "web")
                        ok = True
            except Exception as e:
                self.log("lyrics fetch: %r" % (e,))
            with self.cv:
                self.busy.pop(sid, None)
                if not ok:
                    self.failed[sid] = time.time()
                    if len(self.failed) > 2000:
                        self.failed.clear()

# END-OF-FILE rofpalys_web_lyrics.py
