# -*- coding: utf-8 -*-
# Rofpalys Server - "Update": load the newest files of YOUR GitHub repository into this server, without a new APK
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""The page of Rofpalys (the web folder) and the program of the server live on THIS phone, and the Android / Windows apps show that page. So a new feature of the page or the
server reaches everybody when the server has the new files: no new APK, nobody signs out (the login cookies and the accounts stay where they are).

    Settings > About > Update            (the owner presses "Update now";  everybody else sees "new version ready" / "up to date")
    rofpalys server N update [check]     the same from the command line

How it works (standard library only):
  1. look:   https://raw.githubusercontent.com/USER/REPO/HEAD/VERSION      -> the newest version number of your repository (USER/REPO:  rofpalys server N github USER/REPO)
  2. load:   https://github.com/USER/REPO/archive/HEAD.zip                 -> a zip of your repository (https, from GitHub only)
  3. check:  only termux/player/rofpalys_web, rofpalys_server_1, rofpalys_server_2 are taken; every path is checked (no .., no absolute paths, no links, no odd names), only
             known file types, size limits; every .py file must compile and the server files must end with their END-OF-FILE line (a cut-off download is never installed)
  4. write:  only the files that really differ; every old file is first copied to  .rofpalys-update-backup/<old version>/  (the last 3 backups are kept) and a failure
             puts the old files back; your settings (downloads.json, apps/, accounts, favourites, playlists, web.json ...) are never touched
  5. restart: the server restarts itself (the same command line); the page reloads and the person is still signed in.
Only an ADMIN (rofpalys server N account admin NAME) may press "Update now": it replaces the program that runs on your phone. The APK itself is a different thing: when
the app (Java code) changed, a new APK is needed - NATIVE below is the version of the last such change, and the app tells it."""
import io
import json
import os
import re
import shutil
import stat
import threading
import time
import urllib.error
import urllib.request
import zipfile

NATIVE = "5.20.0"                                            # the last version in which the Android / Windows program itself changed (the page and the server update without it)
FOLDERS = ("rofpalys_web", "rofpalys_server_1", "rofpalys_server_2")
PREFIX = "termux/player/"
SKIP_TOP = {"apps", ".github", "__pycache__"}                # inside a folder: never taken ("apps" = APK / Windows files you put there yourself)
SKIP_FILES = {"downloads.json"}                              # your own setting (the GitHub of the apps)
EXT_OK = {".py", ".js", ".css", ".html", ".json", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".ico", ".webmanifest", ".md", ".txt", ".woff2"}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@+\- ]{0,99}$")
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
MAX_ZIP, MAX_FILE, MAX_TOTAL, MAX_FILES = 80 << 20, 8 << 20, 150 << 20, 4000
CHECK_TTL = 900                                              # the answer of "what is the newest version" is kept 15 minutes
UA = "RofpalysUpdate/1"

_lock = threading.Lock()
_state = {"working": False, "msg": "", "err": "", "done": 0, "t": 0.0}
_seen = {"t": 0.0, "repo": "", "ver": "", "err": ""}


def vt(v):
    """'5.20.0' -> (5, 20, 0); anything else -> ()"""
    m = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", str(v or "").strip())
    return tuple(int(x) for x in m.groups()) if m else ()


def _get(url, limit, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        buf, n = io.BytesIO(), 0
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            n += len(chunk)
            if n > limit:
                raise OverflowError("too big")
            buf.write(chunk)
        return buf.getvalue()


def latest(repo, force=False):
    """-> (newest version text, '') or ('', error code): 'no_repo' | 'network' | 'not_found'"""
    if not REPO_RE.match(repo or ""):
        return "", "no_repo"
    now = time.time()
    with _lock:
        if _seen["repo"] == repo and now - _seen["t"] < (20 if force else CHECK_TTL) and (_seen["ver"] or not _seen["err"]):
            return _seen["ver"], _seen["err"]
    ver, err = "", ""
    try:
        txt = _get("https://raw.githubusercontent.com/%s/HEAD/VERSION" % repo, 200, 20).decode("utf-8", "replace").strip()
        if vt(txt):
            ver = txt.lstrip("v")
        else:
            err = "not_found"
    except urllib.error.HTTPError as e:
        err = "not_found" if e.code in (403, 404) else "network"
    except Exception:
        err = "network"
    with _lock:
        _seen.update({"t": now, "repo": repo, "ver": ver, "err": err})
    return ver, err


def status(repo, version, force=False):
    """What the page shows: {state: 'same' | 'new' | 'unknown', current, latest, error, working, msg}"""
    out = {"current": version, "latest": "", "state": "unknown", "error": "", "native": NATIVE}
    with _lock:
        out.update({"working": _state["working"], "msg": _state["msg"], "fail": _state["err"]})
    if not repo:
        out["error"] = "no_repo"
        return out
    ver, err = latest(repo, force)
    out["latest"], out["error"] = ver, err
    if ver and vt(version):
        out["state"] = "new" if vt(ver) > vt(version) else "same"
    return out


def _safe_member(info, top):
    """The path of a zip member inside termux/player/<folder>/ -> (folder, rel) | None. Directories, links, odd names and anything outside the three folders are refused."""
    n = info.filename
    if info.is_dir() or "\\" in n or "\x00" in n or n.startswith("/") or ".." in n.split("/"):
        return None
    if (info.external_attr >> 16) & 0xFFFF and stat.S_ISLNK((info.external_attr >> 16) & 0xFFFF):
        return None
    if not n.startswith(top + PREFIX):
        return None
    parts = n[len(top + PREFIX):].split("/")
    if len(parts) < 2 or parts[0] not in FOLDERS or len(parts) > 12:
        return None
    rel = parts[1:]
    if rel[0] in SKIP_TOP or any(p.startswith(".") or p == "__pycache__" or not NAME_RE.match(p) for p in rel):
        return None
    if len(rel) == 1 and rel[0] in SKIP_FILES:
        return None
    if os.path.splitext(rel[-1])[1].lower() not in EXT_OK or rel[-1].endswith((".bak", ".part")):
        return None
    return parts[0], "/".join(rel)


def apply(repo, version, parent, log=lambda m: None):
    """Load the newest files and install them. -> {'ok': True, 'changed': N, 'latest': ver, 'backup': path}  |  {'ok': False, 'error': code}
    codes: no_repo | network | bad_zip | too_big | bad_code | write | same (nothing to do) | busy"""
    with _lock:
        if _state["working"]:
            return {"ok": False, "error": "busy"}
        _state.update({"working": True, "msg": "load", "err": "", "t": time.time()})
    try:
        res = _apply(repo, version, parent, log)
    except Exception as e:                                   # never let a bug leave the server half updated and "working" for ever
        log("update: %r" % (e,))
        res = {"ok": False, "error": "write"}
    with _lock:
        _state.update({"working": False, "msg": "", "err": "" if res.get("ok") or res.get("error") == "same" else res.get("error", "write")})
        _state["done"] = res.get("changed", 0) if res.get("ok") else 0
    return res


def _apply(repo, version, parent, log):
    if not REPO_RE.match(repo or ""):
        return {"ok": False, "error": "no_repo"}
    try:
        data = _get("https://github.com/%s/archive/HEAD.zip" % repo, MAX_ZIP, 120)
    except OverflowError:
        return {"ok": False, "error": "too_big"}
    except Exception as e:
        log("update: download failed: %r" % (e,))
        return {"ok": False, "error": "network"}
    with _lock:
        _state["msg"] = "check"
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = [i.filename for i in z.infolist()]
        top = names[0].split("/")[0] + "/" if names and "/" in names[0] else ""
        if not top or any(not n.startswith(top) for n in names):
            return {"ok": False, "error": "bad_zip"}
        newver = z.read(top + "VERSION").decode("utf-8", "replace").strip().lstrip("v") if (top + "VERSION") in names else ""
        todo, total = [], 0
        for info in z.infolist():
            sm = _safe_member(info, top)
            if not sm:
                continue
            if info.file_size > MAX_FILE:
                return {"ok": False, "error": "too_big"}
            total += info.file_size
            if total > MAX_TOTAL or len(todo) >= MAX_FILES:
                return {"ok": False, "error": "too_big"}
            folder, rel = sm
            if not os.path.isdir(os.path.join(parent, folder)):
                continue                                     # a folder this phone does not have (for example the other server's)
            body = z.read(info)
            if rel.endswith(".py"):
                try:
                    compile(body, rel, "exec")               # never install a file that is not valid Python
                except (SyntaxError, ValueError):
                    log("update: %s/%s does not compile" % (folder, rel))
                    return {"ok": False, "error": "bad_code"}
                if rel.startswith("rofpalys_web_") and ("END-OF-FILE " + rel).encode() not in body[-200:]:
                    log("update: %s/%s looks cut off" % (folder, rel))
                    return {"ok": False, "error": "bad_code"}
            todo.append((folder, rel, body))
    except zipfile.BadZipFile:
        return {"ok": False, "error": "bad_zip"}
    if not any(f == "rofpalys_web" for f, _r, _b in todo) or not any(r == "rofpalys_web_server.py" for _f, r, _b in todo):
        return {"ok": False, "error": "bad_zip"}             # not a Rofpalys repository (no page / no server in it)
    changed = []
    for folder, rel, body in todo:
        dest = os.path.join(parent, folder, *rel.split("/"))
        try:
            with open(dest, "rb") as f:
                if f.read() == body:
                    continue
        except OSError:
            pass
        changed.append((folder, rel, body, dest))
    if not changed:
        return {"ok": False, "error": "same", "latest": newver}
    with _lock:
        _state["msg"] = "write"
    bdir = os.path.join(parent, ".rofpalys-update-backup", "%s-%d" % (version or "old", int(time.time())))
    done = []
    try:
        for folder, rel, body, dest in changed:
            old = os.path.exists(dest)
            if old:
                bp = os.path.join(bdir, folder, *rel.split("/"))
                os.makedirs(os.path.dirname(bp), exist_ok=True)
                shutil.copy2(dest, bp)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest + ".part", "wb") as f:
                f.write(body)
            os.replace(dest + ".part", dest)
            done.append((folder, rel, dest, old))
    except OSError as e:
        log("update: write failed, putting the old files back: %r" % (e,))
        for folder, rel, dest, old in reversed(done):
            try:
                if old:
                    shutil.copy2(os.path.join(bdir, folder, *rel.split("/")), dest)
                else:
                    os.remove(dest)
            except OSError:
                pass
        return {"ok": False, "error": "write"}
    try:                                                     # keep the last 3 backups
        root = os.path.join(parent, ".rofpalys-update-backup")
        olds = sorted(os.listdir(root))
        for d in olds[:-3]:
            shutil.rmtree(os.path.join(root, d), ignore_errors=True)
    except OSError:
        pass
    log("update: %d file(s) installed (%s -> %s)" % (len(changed), version, newver or "?"))
    return {"ok": True, "changed": len(changed), "latest": newver, "backup": bdir}


def snapshot():
    with _lock:
        return dict(_state)

# END-OF-FILE rofpalys_web_update.py
