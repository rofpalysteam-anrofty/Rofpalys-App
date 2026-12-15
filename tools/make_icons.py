#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rofpalys: draw every icon of the web page and of the apps from ONE file: static/img/logo-mark.svg (the swirl, 100 x 100, one path).

  static/img/icon.svg  icon-192.png  icon-512.png  icon-maskable-512.png     (the web page, the home-screen icon / PWA)
  shell/logo.svg                                                  (the connect screen of both apps, the Windows icon)
  android/app/src/main/res/mipmap-*/ic_launcher.png, ic_launcher_fg.png
  then  tools/sync_shell.py  copies the shell, and  windows/tools/mksyso.py  makes the Windows icon.

Needs rsvg-convert (librsvg).  Usage:  python3 tools/make_icons.py
To change the logo: replace static/img/logo-mark.svg (keep the viewBox 0 0 100 100) and run this again."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))                  # the folder rofpalys_app (the repository root)
WEB = os.path.join(os.path.dirname(HERE), "rofpalys_web")                          # the logo lives in the web folder (not in the GitHub repository: the icons are already made)
if not os.path.isdir(os.path.join(WEB, "static", "img")):
    raise SystemExit("make_icons.py needs the folder rofpalys_web next to rofpalys_app (the logo). The icons in this repository are already made - you only need this when the logo changes.")
IMG = os.path.join(WEB, "static", "img")
RES = os.path.join(HERE, "android", "app", "src", "main", "res")
BG0, BG1 = "#14171d", "#07080a"                    # the dark card
FG0, FG1 = "#f4f7fb", "#2ad18c"                    # the swirl: white -> Rofpalys green


def mark_path():
    with open(os.path.join(IMG, "logo-mark.svg"), encoding="utf-8") as f:
        m = re.search(r'\sd="([^"]+)"', f.read())
    if not m:
        sys.exit("logo-mark.svg has no path")
    return m.group(1)


def svg(kind="icon"):
    """kind: icon = rounded dark card + swirl; full = square card (maskable); fg = swirl only, in the safe zone (Android adaptive icon)."""
    d = mark_path()
    defs = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
            '<linearGradient id="sw" gradientUnits="userSpaceOnUse" x1="14" y1="10" x2="88" y2="92"><stop offset="0" stop-color="%s"/><stop offset=".45" stop-color="#d9f6e9"/><stop offset="1" stop-color="%s"/></linearGradient></defs>' % (BG0, BG1, FG0, FG1))
    if kind == "icon":                                                 # 256 x 256: the mark is 168 wide, centred
        body = '<rect width="256" height="256" rx="58" fill="url(#bg)"/><g transform="translate(44 44) scale(1.68)"><path fill="url(#sw)" fill-rule="evenodd" d="%s"/></g>' % d
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">%s%s</svg>\n' % (defs, body)
    if kind == "full":                                                 # a maskable icon: the system cuts the shape, the mark stays inside the inner 60 %
        body = '<rect width="256" height="256" fill="url(#bg)"/><g transform="translate(51 51) scale(1.54)"><path fill="url(#sw)" fill-rule="evenodd" d="%s"/></g>' % d
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">%s%s</svg>\n' % (defs, body)
    body = '<g transform="translate(54 54)"><path transform="scale(1.48)" fill="url(#sw)" fill-rule="evenodd" d="%s"/></g>' % d      # mark 148 of 256 -> about 58 %% of the 108 dp layer
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">%s%s</svg>\n' % (defs, body)


def render(text, size, out):
    if not shutil.which("rsvg-convert"):
        sys.exit("rsvg-convert is needed (librsvg)")
    t = tempfile.mkdtemp(prefix="rofpalys-icons-")
    try:
        src = os.path.join(t, "in.svg")
        with open(src, "w", encoding="utf-8") as f:
            f.write(text)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), "-o", out, src], check=True)
    finally:
        shutil.rmtree(t, ignore_errors=True)


def main():
    icon, full, fg = svg("icon"), svg("full"), svg("fg")
    with open(os.path.join(IMG, "icon.svg"), "w", encoding="utf-8") as f:
        f.write(icon)
    with open(os.path.join(HERE, "shell", "logo.svg"), "w", encoding="utf-8") as f:
        f.write(icon)
    render(icon, 192, os.path.join(IMG, "icon-192.png"))
    render(icon, 512, os.path.join(IMG, "icon-512.png"))
    render(full, 512, os.path.join(IMG, "icon-maskable-512.png"))
    for name, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
        render(icon, px, os.path.join(RES, "mipmap-" + name, "ic_launcher.png"))
        render(fg, px * 9 // 4, os.path.join(RES, "mipmap-" + name, "ic_launcher_fg.png"))      # 108 dp -> 2.25 x the 48 dp size
    print("icons written")


if __name__ == "__main__":
    main()
