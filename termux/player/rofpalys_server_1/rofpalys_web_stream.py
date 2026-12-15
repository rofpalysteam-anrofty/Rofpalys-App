# -*- coding: utf-8 -*-
# Rofpalys Web - sending the audio: files with Range (seek), converted songs (ffmpeg), covers
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""This is the part that makes the phone sound in another person's browser.
* A song the browser can play (mp3, m4a, ogg, opus, flac, wav ...) is sent as it is, with HTTP Range: the browser asks for "bytes 5000000-" when the listener drags the bar,
  and only that piece travels (this is what makes seeking instant, and what Safari / iOS insist on).
* A song the browser cannot play (wma, ape, alac, ...) or a quality that was asked for ("low" = 96 kbit/s to save mobile data) is converted by ffmpeg to mp3 (or aac if this ffmpeg has no mp3).
  The conversion is written to the cache folder while it is sent, so the listener hears the start at once; the next time (or another listener) gets the finished file with Range.
* At most `max_converts` conversions run at the same time (a phone has few cores), and at most `max_streams` downloads are open at once; the cache folder is trimmed to `convert_cache_mb`."""
import errno
import os
import re
import shutil
import subprocess
import threading
import time

MIME = {"mp3": "audio/mpeg", "m4a": "audio/mp4", "m4b": "audio/mp4", "mp4": "audio/mp4", "aac": "audio/aac", "ogg": "audio/ogg", "oga": "audio/ogg", "opus": "audio/ogg",
        "wav": "audio/wav", "flac": "audio/flac", "weba": "audio/webm", "webm": "audio/webm"}
QUALITY = {"low": 96, "normal": 160, "high": 256}            # kbit/s of a converted song ("orig" sends the file as it is when the browser can play it)
CHUNK = 64 * 1024
_RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


class _Gone(Exception):
    """The listener closed the connection (a normal thing while seeking or skipping)."""


def parse_range(header, size):
    """-> (start, end) inclusive, None for 'no usable Range' (send everything), or 'bad' (416)."""
    if not header:
        return None
    m = _RANGE.match(header.strip())
    if not m:
        return None                                          # several ranges or odd syntax: the whole file is a legal answer
    a, b = m.group(1), m.group(2)
    if a == "" and b == "":
        return None
    if a == "":                                              # the last N bytes
        n = int(b)
        if n == 0:
            return "bad"
        return (max(0, size - n), size - 1)
    start = int(a)
    end = int(b) if b else size - 1
    if start >= size or start > end:
        return "bad"
    return (start, min(end, size - 1))


def _write(handler, data):
    try:
        handler.wfile.write(data)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError):
        raise _Gone()
    except OSError as e:
        if e.errno in (errno.EPIPE, errno.ECONNRESET, errno.ETIMEDOUT):
            raise _Gone()
        raise


def send_file(handler, path, ctype, head=False, download_name=None, cache="private, max-age=3600"):
    """200 / 206 / 304 / 416 for a file on disk."""
    try:
        st = os.stat(path)
        f = None if head else open(path, "rb")
    except OSError:
        handler.send_error_json(404, "not found")
        return
    try:
        size = st.st_size
        etag = '"%x-%x"' % (int(st.st_mtime), size)
        if handler.headers.get("If-None-Match") == etag and not handler.headers.get("Range"):
            handler.send_response(304)
            handler.send_header("ETag", etag)
            handler.send_header("Content-Length", "0")
            handler.end_headers()
            return
        rng = parse_range(handler.headers.get("Range"), size)
        if rng == "bad":
            handler.send_response(416)
            handler.send_header("Content-Range", "bytes */%d" % size)
            handler.send_header("Content-Length", "0")
            handler.end_headers()
            return
        if rng and handler.headers.get("If-Range") not in (None, etag):
            rng = None                                       # the file changed since the browser started: whole file
        start, end = rng if rng else (0, size - 1)
        handler.send_response(206 if rng else 200)
        handler.send_header("Content-Type", ctype)
        handler.send_header("Accept-Ranges", "bytes")
        handler.send_header("ETag", etag)
        handler.send_header("Cache-Control", cache)
        handler.send_header("Content-Length", str(end - start + 1 if size else 0))
        if rng:
            handler.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        if download_name:
            handler.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + _quote(download_name))
        handler.end_headers()
        if head or not size:
            return
        f.seek(start)
        left = end - start + 1
        try:
            while left > 0:
                buf = f.read(min(CHUNK, left))
                if not buf:
                    break
                _write(handler, buf)
                left -= len(buf)
        except _Gone:
            handler.close_connection = True
    finally:
        if f:
            f.close()


def _quote(name):
    from urllib.parse import quote
    return quote(name, safe="")


class Convert:
    """One ffmpeg job: source file -> cache file (mp3 / aac). Shared by every listener that asks for the same song + quality."""

    def __init__(self, key, src, out, fmt, kbps):
        self.key, self.src, self.out, self.fmt, self.kbps = key, src, out, fmt, kbps
        self.part = out + ".part"
        self.cond = threading.Condition()
        self.done = False
        self.ok = False
        self.proc = None
        self.started = time.time()
        self.dur = 0.0

    def finish(self, ok):
        with self.cond:
            self.done, self.ok = True, ok
            self.cond.notify_all()


class Streamer:
    def __init__(self, cfg, cache_dir, log=None):
        self.cfg = cfg
        self.log = log or (lambda *a: None)
        self.dir = os.path.join(cache_dir, "converted")
        os.makedirs(self.dir, exist_ok=True)
        self.ffmpeg = shutil.which("ffmpeg")
        self.fmt = "mp3"
        if self.ffmpeg:
            try:
                enc = subprocess.run([self.ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10).stdout
                if "libmp3lame" not in enc:
                    self.fmt = "aac" if re.search(r"\saac\s", enc) else ""
            except Exception:
                pass
        else:
            self.fmt = ""
        self.streams = threading.BoundedSemaphore(int(cfg["max_streams"]))
        self.converts = threading.BoundedSemaphore(int(cfg["max_converts"]))
        self.jobs = {}
        self.lock = threading.Lock()
        self.open_streams = 0
        self._cleanup_t = 0.0
        self._clean_partials()

    # ------------------------------------------------------------------ housekeeping
    def _clean_partials(self):
        try:
            for f in os.listdir(self.dir):
                if f.endswith(".part"):
                    os.remove(os.path.join(self.dir, f))     # from a run that was stopped in the middle
        except OSError:
            pass

    def trim(self):
        """Keep the cache folder under the size limit: the least recently used files go first."""
        if time.time() - self._cleanup_t < 30:
            return
        self._cleanup_t = time.time()
        limit = int(self.cfg["convert_cache_mb"]) * 1024 * 1024
        try:
            items = []
            for f in os.listdir(self.dir):
                p = os.path.join(self.dir, f)
                if f.endswith(".part"):
                    continue
                st = os.stat(p)
                items.append((st.st_atime if st.st_atime > st.st_mtime else st.st_mtime, st.st_size, p))
            total = sum(i[1] for i in items)
            for _, size, p in sorted(items):
                if total <= limit:
                    break
                try:
                    os.remove(p)
                    total -= size
                except OSError:
                    pass
        except OSError:
            pass

    def info(self):
        return {"convert": bool(self.fmt), "format": self.fmt, "streams": self.open_streams, "jobs": sum(1 for j in list(self.jobs.values()) if not j.done)}

    # ------------------------------------------------------------------ what to send
    def plan(self, song, quality):
        """-> ('file', ext) to send the original, ('convert', kbps) to convert, or ('none', 0) when it cannot be played at all."""
        q = quality if quality in QUALITY else "orig"
        if q == "orig":
            if song["native"]:
                return "file", song["ext"]
            q = "high"
        if not self.fmt:
            return ("file", song["ext"]) if song["native"] else ("none", 0)
        return "convert", QUALITY[q]

    def serve(self, handler, sid, song, path, quality="orig", wait=False, head=False):
        kind, arg = self.plan(song, quality)
        if kind == "none":
            handler.send_error_json(415, "this song needs ffmpeg to be played in a browser")
            return
        if not self.streams.acquire(blocking=False):
            handler.send_response(503)
            handler.send_header("Retry-After", "3")
            handler.send_header("Content-Length", "0")
            handler.end_headers()
            return
        self.open_streams += 1
        try:
            if kind == "file":
                send_file(handler, path, MIME.get(arg, "application/octet-stream"), head=head)
            else:
                self._serve_converted(handler, sid, song, path, arg, wait, head)
        finally:
            self.open_streams -= 1
            self.streams.release()

    # ------------------------------------------------------------------ conversion
    def _key(self, sid, path, kbps):
        try:
            st = os.stat(path)
            stamp = "%x%x" % (int(st.st_mtime), st.st_size)
        except OSError:
            stamp = "0"
        return "%s_%d_%s.%s" % (sid, kbps, stamp, "mp3" if self.fmt == "mp3" else "aac")

    def status(self, sid, path, kbps):
        key = self._key(sid, path, kbps)
        out = os.path.join(self.dir, key)
        if os.path.isfile(out):
            return {"state": "done"}
        j = self.jobs.get(key)
        if j and not j.done:
            return {"state": "running", "age": round(time.time() - j.started, 1)}
        return {"state": "none"}

    def _job(self, sid, path, kbps):
        key = self._key(sid, path, kbps)
        out = os.path.join(self.dir, key)
        if os.path.isfile(out) and os.path.getsize(out) > 1000:
            try:
                os.utime(out, None)
            except OSError:
                pass
            return None, out
        with self.lock:
            j = self.jobs.get(key)
            if j is None or (j.done and not j.ok):
                j = Convert(key, path, out, self.fmt, kbps)
                self.jobs[key] = j
                threading.Thread(target=self._run, args=(j,), name="web-convert", daemon=True).start()
            if len(self.jobs) > 64:
                for k in [k for k, v in self.jobs.items() if v.done][:32]:
                    self.jobs.pop(k, None)
        return j, out

    def _run(self, j):
        with self.converts:
            cmd = [self.ffmpeg, "-v", "error", "-nostdin", "-y", "-i", j.src, "-vn", "-map", "0:a:0", "-map_metadata", "-1"]
            if j.fmt == "mp3":
                cmd += ["-c:a", "libmp3lame", "-b:a", "%dk" % j.kbps, "-write_xing", "0", "-write_id3v2", "0", "-f", "mp3"]
            else:
                cmd += ["-c:a", "aac", "-b:a", "%dk" % j.kbps, "-f", "adts"]
            cmd.append(j.part)
            ok = False
            try:
                j.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                try:
                    _, err = j.proc.communicate(timeout=900)
                except subprocess.TimeoutExpired:
                    j.proc.kill()
                    err = b"timeout"
                ok = j.proc.returncode == 0 and os.path.isfile(j.part) and os.path.getsize(j.part) > 1000
                if not ok:
                    self.log("convert failed: %s: %s" % (os.path.basename(j.src), (err or b"")[-200:].decode("utf-8", "replace").strip()))
                else:
                    os.replace(j.part, j.out)
            except Exception as e:
                self.log("convert: %r" % (e,))
            if not ok:
                try:
                    os.remove(j.part)
                except OSError:
                    pass
            j.finish(ok)
            self.trim()

    def _serve_converted(self, handler, sid, song, path, kbps, wait, head):
        ctype = "audio/mpeg" if self.fmt == "mp3" else "audio/aac"
        j, out = self._job(sid, path, kbps)
        if j is None:
            send_file(handler, out, ctype, head=head)
            return
        if head:                                             # the size is not known yet: say so and send nothing
            handler.send_response(200)
            handler.send_header("Content-Type", ctype)
            handler.send_header("Accept-Ranges", "none")
            handler.send_header("Content-Length", "0")
            handler.end_headers()
            return
        if wait:                                             # Safari / iOS: wait for the whole file and then send it with Range
            with j.cond:
                end = time.time() + 180
                while not j.done and time.time() < end:
                    j.cond.wait(1.0)
            if j.done and j.ok and os.path.isfile(j.out):
                send_file(handler, j.out, ctype)
            else:
                handler.send_error_json(503 if not j.done else 500, "conversion failed")
            return
        self._progressive(handler, j, ctype)

    def _progressive(self, handler, j, ctype):
        """Send the file while ffmpeg is still writing it. The length is not known, so the answer ends when the connection closes."""
        handler.send_response(200)
        handler.send_header("Content-Type", ctype)
        handler.send_header("Accept-Ranges", "none")
        handler.send_header("Cache-Control", "no-store")
        handler.send_header("Connection", "close")
        handler.end_headers()
        handler.close_connection = True
        try:
            handler.connection.settimeout(900)               # a listener who pauses for a while must not lose the rest of the song
        except OSError:
            pass
        pos, f, last = 0, None, time.time()
        try:
            while True:
                if f is None:
                    for p in (j.part, j.out):
                        try:
                            f = open(p, "rb")
                            break
                        except OSError:
                            f = None
                f_data = b""
                if f is not None:
                    f.seek(pos)
                    f_data = f.read(CHUNK)
                if f_data:
                    _write(handler, f_data)
                    pos += len(f_data)
                    last = time.time()
                    continue
                if j.done:
                    if not j.ok:
                        break
                    if f is not None and f.name == j.part:   # the file was renamed while we read it: read the rest from the final name
                        f.close()
                        f = open(j.out, "rb")
                        continue
                    break
                if time.time() - last > 60:
                    break
                with j.cond:
                    if not j.done:
                        j.cond.wait(0.08)
        except _Gone:
            pass
        except OSError:
            pass
        finally:
            if f is not None:
                f.close()

# END-OF-FILE rofpalys_web_stream.py
