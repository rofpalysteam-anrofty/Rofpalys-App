# -*- coding: utf-8 -*-
# Rofpalys Server - where the apps are downloaded from: the GitHub of the owner
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""The web page (Rofpalys Web) has the download place of the apps. The files are NOT kept on the phone: a click goes straight to the GitHub release of the owner's repository
(the repository made from the folder rofpalys_app; GitHub builds the APK and the Windows app there):

    https://github.com/USER/REPO/releases/latest/download/Rofpalys.apk
    https://github.com/USER/REPO/releases/latest/download/Rofpalys-Windows.zip

so the person never has to open GitHub: the browser starts the download, and Android offers to install the file when it is done (Android does not allow an install without
that one tap). USER/REPO is set once:   rofpalys server N github USER/REPO   (or in rofpalys_web/downloads.json, the file that belongs to the web folder).
The app itself (APK / Windows) has no download place: downloads exist only on the web page."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
WEB_ROOT = os.path.join(os.path.dirname(HERE), "rofpalys_web")
FILE = os.path.join(WEB_ROOT, "downloads.json")
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
DEFAULTS = {"github": "", "android": "Rofpalys.apk", "windows": "Rofpalys-Windows.zip", "termux_dir": "termux", "termux_install": "install.sh"}


def parse_repo(text):
    """'USER/REPO' | 'https://github.com/USER/REPO' | 'https://github.com/USER/REPO.git' | 'github.com/USER/REPO/releases' -> 'USER/REPO' (or '')."""
    t = str(text or "").strip()
    t = re.sub(r"^(https?://)?(www\.)?github\.com/", "", t, flags=re.I)
    t = re.sub(r"^git@github\.com:", "", t, flags=re.I)
    parts = [p for p in t.split("/") if p]
    if len(parts) < 2:
        return ""
    repo = re.sub(r"\.git$", "", parts[1], flags=re.I)
    out = "%s/%s" % (parts[0], repo)
    return out if REPO_RE.match(out) and repo not in (".", "..") else ""


def settings(cfg=None):
    d = dict(DEFAULTS)
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for k in DEFAULTS:
                if isinstance(raw.get(k), str):
                    d[k] = raw[k]
    except (OSError, ValueError):
        pass
    d["github"] = parse_repo((cfg or {}).get("github") or d["github"])
    for k in ("android", "windows", "termux_dir", "termux_install"):
        if not re.fullmatch(r"[A-Za-z0-9._\-]{1,80}", d[k]):
            d[k] = DEFAULTS[k]
    return d


def info(cfg=None):
    """What the page shows. repo '' = not set yet."""
    d = settings(cfg)
    repo = d["github"]
    if not repo:
        return {"repo": ""}
    base = "https://github.com/" + repo
    name = repo.split("/")[1]
    clone = "git clone --depth 1 %s.git ~/%s" % (base, name)
    run = "bash ~/%s/%s/%s" % (name, d["termux_dir"], d["termux_install"])
    return {"repo": repo, "repo_url": base,
            "android": {"name": d["android"], "url": "%s/releases/latest/download/%s" % (base, d["android"])},
            "windows": {"name": d["windows"], "url": "%s/releases/latest/download/%s" % (base, d["windows"])},
            "termux": {"git": clone, "run": run, "all": "pkg install -y git python && %s && %s" % (clone, run), "update": "cd ~/%s && git pull && %s" % (name, run)}}

# END-OF-FILE rofpalys_web_downloads.py
