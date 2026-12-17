# -*- coding: utf-8 -*-
# Rofpalys Web - the app files people can download from the web page (Android .apk, Windows .zip)
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""A FALLBACK for the download place. Normally the web page links straight to the Releases of YOUR GitHub (rofpalys_web_downloads.py) and this file is not used.
Only when no GitHub is set, the server can still hand out two files that you put on this phone yourself:

    Rofpalys.apk            the Android app             (rofpalys apk add FILE)
    Rofpalys-Windows.zip    the Windows app (portable)  (rofpalys apk add FILE)

They are looked for in  ~/.config/rofpalys/web/apps/  ("rofpalys install" never touches it). The Windows zip is handed out PERSONALISED: a small file  rofpalys-server.txt  with the
address of this server is added to the copy that the visitor gets, so the app knows where to connect at the first start. (An .apk cannot be changed after it is signed: the
Android app asks for the address once - the web page has a button that opens the app with the address already filled in.)"""
import hashlib
import io
import os
import re
import threading
import zipfile

import rofpalys_web_config as CF

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = {"android": ("Rofpalys.apk", "application/vnd.android.package-archive"),
         "windows": ("Rofpalys-Windows.zip", "application/zip")}
SERVER_FILE = "rofpalys-server.txt"
_lock = threading.Lock()
_sha = {}                                                    # path -> (mtime, size, sha256)
_zips = {}                                                   # (path, mtime, url) -> bytes  (small cache)


def dirs():
    return [os.path.join(CF.WEB_DIR, "apps")]


def find(kind):
    """Path of the file for `kind`, or None."""
    if kind not in KINDS:
        return None
    for d in dirs():
        p = os.path.join(d, KINDS[kind][0])
        if os.path.isfile(p) and os.path.getsize(p) > 1024:
            return p
    return None


def _sha256(path):
    try:
        st = os.stat(path)
    except OSError:
        return ""
    with _lock:
        c = _sha.get(path)
        if c and c[0] == st.st_mtime and c[1] == st.st_size:
            return c[2]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    with _lock:
        _sha[path] = (st.st_mtime, st.st_size, h.hexdigest())
    return h.hexdigest()


def info():
    """{"android": {"name", "size", "sha256"}, "windows": {...}} - only for files that exist."""
    out = {}
    for kind, (name, _ctype) in KINDS.items():
        p = find(kind)
        if p:
            try:
                out[kind] = {"name": name, "size": os.path.getsize(p), "sha256": _sha256(p)}
            except OSError:
                pass
    return out


def personalised_zip(path, server_url):
    """The Windows zip with  rofpalys-server.txt  (the address of this server) next to Rofpalys.exe. Returns bytes, or None when the zip cannot be read."""
    if not re.fullmatch(r"https?://[A-Za-z0-9.\-\[\]:]{1,200}", server_url or ""):
        return None
    try:
        st = os.stat(path)
        key = (path, st.st_mtime, server_url)
        with _lock:
            if key in _zips:
                return _zips[key]
        with zipfile.ZipFile(path) as zin:
            names = zin.namelist()
            exe = next((n for n in names if n.split("/")[-1].lower() == "rofpalys.exe"), None)
            prefix = exe.rsplit("/", 1)[0] + "/" if exe and "/" in exe else ""
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
                for zi in zin.infolist():
                    if zi.filename == prefix + SERVER_FILE:
                        continue
                    zout.writestr(zi, zin.read(zi.filename), compress_type=zi.compress_type)
                zout.writestr(prefix + SERVER_FILE, server_url + "\n")
        data = buf.getvalue()
    except (OSError, zipfile.BadZipFile, KeyError, ValueError):
        return None
    with _lock:
        if len(_zips) >= 3:
            _zips.pop(next(iter(_zips)))
        _zips[key] = data
    return data


def is_apk(path):
    """A cheap sanity check before an APK is added: a zip with a manifest, a classes.dex and a signature block."""
    try:
        with zipfile.ZipFile(path) as z:
            n = set(z.namelist())
        return "AndroidManifest.xml" in n and any(x.startswith("classes") and x.endswith(".dex") for x in n) and any(x.startswith("META-INF/") for x in n)
    except (OSError, zipfile.BadZipFile):
        return False

# END-OF-FILE rofpalys_web_apps.py
