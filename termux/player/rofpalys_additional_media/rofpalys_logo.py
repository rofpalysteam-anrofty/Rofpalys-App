#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Rofpalys - the logo: the swirl. One SVG (the menu icon) and the same picture drawn in plain Python (PNG icons, window icon, app window)
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
"""No UI at import time, no PIL, no numpy: the PNG files are drawn here with a tiny anti-aliased rasterizer (zlib + struct only), so every Linux and Termux gets the same icon.

  LOGO_SVG              the logo as SVG text (256 x 256) - written to  ~/.local/share/icons/hicolor/scalable/apps/rofpalys.svg
  svg()                 the SVG that is in use: your own  ~/.config/rofpalys/logo.svg  (or $ROFPALYS_LOGO) when that file exists, else LOGO_SVG
  png(size)             the logo as PNG bytes (any size 16..1024; cached in ~/.cache/rofpalys/logo)
  photo(master, size)   a tkinter.PhotoImage of it (Tk 8.6 reads PNG)
  set_icon(window)      the logo as the icon of a Tk window (title bar / task bar)
  write_icons(home)     the SVG + PNG 48/128/256 under <home>/icons/hicolor/...  -> list of files that were written

Your own logo: save an SVG as ~/.config/rofpalys/logo.svg and run  rofpalys app install.  The menu takes the SVG as it is; the PNG sizes are made from it with
rsvg-convert / inkscape / ImageMagick when one is installed (else the built-in drawing is used for the PNG sizes)."""
import base64
import hashlib
import math
import os
import shutil
import struct
import subprocess
import tempfile
import zlib

LOGO_VERSION = 3                                     # change it when the drawing changes: the cached PNG files are made again
ICON_SIZES = (48, 128, 256)

# ------------------------------------------------------------------ the design (256 x 256): a dark rounded square and the swirl (a 100 x 100 outline, the same path as rofpalys_web/static/img/logo-mark.svg)
BG0, BG1 = "#14171d", "#07080a"                      # the card: dark, top left -> bottom right
FG0, FGM, FG1 = "#f4f7fb", "#d9f6e9", "#2ad18c"      # the swirl: white -> soft mint -> Rofpalys green
CARD = (0, 0, 256, 256, 58)                          # x, y, width, height, corner radius of the rounded square
MARK_AT = (44.0, 44.0, 1.68)                         # where the 100 x 100 swirl sits in the 256 x 256 card: x, y, scale
MARK_PATH = "M45.7 47.6 45.7 48.1 46.4 49.2 48.3 50.6 50.4 51.4 51.1 51.3 51.6 51 49.2 50.1 47.7 49.1 46.1 47.7ZM50.8 36.2 50 36.3 48.9 37.2 48.2 38.5 48.3 39.1 49.4 38.5 50.8 36.5ZM43.7 2.6 41.5 3.6 38.8 5.2 33.3 9.7 30.9 12.2 28 15.8 26.2 18.1 24.6 21.1 24 21.7 23.9 21.1 25.3 16.9 26.2 14.9 25.9 14.7 25.5 15 24 16.9 22.7 19.2 20.5 25.4 19.8 28 19.2 29 19 28.6 19.6 24 19.6 22.1 19.3 22.1 17.9 23.9 16.1 28.4 14.9 33.4 14.7 34.8 14.7 38.9 14.9 41.7 15.6 45.2 16.1 46.6 15.9 47.2 15 47.1 15 47.8 15.6 49.6 16.6 52.1 16.6 52.6 15.8 51.9 14.2 49.7 11.9 45.2 11.1 42.7 9.1 34.5 8.8 34.6 8.5 35.4 8.2 39 7.9 39.4 7.5 39.1 6.8 35.7 6.4 32.4 6.6 28 7.4 24.7 7.4 24.2 7.2 24.2 6.4 24.9 5.5 26.3 4.5 28.5 4 30.2 3.8 32.5 3.9 37 4.3 39.2 4.1 39.5 3.8 39.5 3.7 40.3 4.9 44.6 4.3 44.1 2.6 41.6 0.6 37.7 0.3 37.7 0.1 38 0 39.1 0.6 41.4 1.8 44.3 5 49 7.6 52.2 8 53 7.8 53.1 5.2 51.4 2.4 48.8 2.1 48.7 1.9 48.9 1.9 49.3 3.6 52.2 5.8 54.8 11.2 60 15.9 63.7 20.6 66.7 20.9 67.1 20.2 67.2 18.9 66.7 17.3 66.5 15.8 65.9 14.8 65.9 9.6 63.8 9.3 63.9 9.4 64.4 11.3 66.2 14.3 67.9 19.8 70.3 21.5 71.2 22.8 72.2 24.5 73 27.7 74.1 30.1 74.7 30.5 74.9 30.8 75.4 30.6 75.6 28.3 75.6 24.4 75.2 21.8 74.7 18.6 73.4 18.1 73.4 18.1 73.8 21 75.8 23.4 76.8 26.1 77.8 30.6 78.8 35.5 79.1 42.7 78 42.8 78.1 42.5 78.6 39.6 80.2 39.6 80.5 40.2 80.6 43.6 80 49.3 77.8 52.2 76.2 53.1 75.9 53.1 76.3 52.2 77.1 52.3 77.4 52.7 77.4 55.3 76 58.6 73.5 60.5 71.5 63.9 67.4 64.9 65.4 67 62.9 68.3 60.8 70.4 56.1 70.6 56.2 70.6 56.9 69.9 60.3 70 60.9 70.6 60.4 71.4 59.3 72.7 56.2 73.2 53.4 73.2 49.5 72.8 47.7 72.4 46.6 72.6 46.1 73.4 47.2 74.1 48.9 74.4 48.9 74.4 47.7 73.7 45.8 72.8 44.1 71.7 42.6 71.7 42.3 71.9 42.2 73 43 73.1 42.7 72.7 41.8 70.5 39.6 68.2 38.1 66.2 37.2 66.4 36.9 67.5 36.9 69.9 37.4 69.9 37.1 69.5 36.6 67.5 35.4 63.5 34.2 60.3 34.3 57.1 34.9 56.8 34.6 58.1 33.6 56.7 33.5 54.5 34.4 53.5 35 52.2 36.3 50.4 38.6 49.7 38.9 48.9 39.8 48.2 39.7 47.8 40.1 47.2 41.7 46.9 44.1 47.2 46.4 47.7 47.5 48.5 48.4 49.7 49.4 52 50.3 52.7 50.3 54.2 50 54.9 49.7 55.8 48.9 56.5 48 56.7 47.2 56.3 46.6 55.9 46.6 54.7 47.3 52.9 47.4 51.7 46 51.3 45.1 51.2 44 51.7 42.3 53.4 39.8 55.1 39.5 56.3 38.9 56.8 38.8 58.2 38.9 59.1 39.2 60.8 40.4 61.9 41.5 62.9 43 63.6 43 64 43.4 65.2 46.2 65.3 48 64.8 48.6 64.3 50.9 63.4 53.1 62.9 53.6 62.7 53.6 62.6 53.4 62.7 52.3 62.6 52.1 62.3 52.1 59.7 54.7 57.3 56.4 55.9 56.9 55.4 56.4 51.1 56.8 48.5 56.7 46.6 56.4 44.1 55.4 43.5 54.7 44.3 54.7 46.4 55.2 48.1 55.3 48.2 54.9 45.1 53 43.2 52.1 41.6 50.5 40.4 48.3 39.8 46.3 39.1 44.7 38.5 42.5 38.5 41.3 38.2 40.8 37.9 41 37.4 42.3 37.2 45 36.9 45.5 36.6 45.2 36.4 44.5 36.5 41.8 37.2 38.8 39.1 35.1 41 32.1 42 31.1 42.4 31.1 41.2 34 41.1 34.6 41.3 34.7 46.8 29.9 50.3 27.9 50.8 27.7 51.1 27.9 50.5 28.7 50.6 29 51 29 55.9 27.3 58 27 61.2 27 61.7 27.3 61.5 27.6 59.2 28.1 58.5 28.1 58.1 28.4 58.1 28.7 58.6 29 62.8 29.1 66.4 29.4 68.9 29.9 71 30.6 72.1 31.5 71.6 31.6 70.8 31.4 70.6 31.6 71 32 74.3 33.5 76 35 77.3 36.5 77.8 37.4 77.5 37.7 75.7 36.6 75.5 36.7 75.5 37 79.1 42 78.8 42.4 78 42.1 77.9 42.8 79.5 47 79.6 49.1 78.8 49.7 77.9 52.2 77.8 54.5 76.9 56.2 74 60.6 72.7 63.7 70.7 67.1 65.9 73.7 65.7 74.2 66 74.3 67.3 73.5 67.7 73.5 67.6 73.8 61.8 80.4 61.8 80.6 62 80.7 63.4 80.1 63.5 80.3 63.3 80.8 60.9 83.3 56.2 87.9 49.1 93.4 49.1 93.7 50.5 93.4 53.6 92.3 55.6 91.3 56.3 91.2 59.8 89.2 63 86.9 63.1 87.2 62.6 88.1 60.5 91.3 57.3 95.1 55.4 96.9 55.3 97.3 55.7 97.4 58.9 95.6 63.1 92.2 67 87.8 69.9 83.5 71 82.8 73.2 78.5 74.9 74.7 75.2 74.9 75.1 76.1 75.3 76.1 76.7 74 78.5 69.9 79.2 67.4 79.7 66.5 80 67.1 80 68.2 80.3 68.2 81.7 64 82.3 60.9 82.7 60.3 82.9 60.4 83 60.9 83 62.6 83.1 62.7 83.4 62.4 84.3 58.9 84.3 55.8 83.9 52.8 83 48.9 83 44.4 82.5 42.2 81.7 40.8 81.8 40.3 82.2 40.5 86.1 45.5 89.9 52 90.3 52.2 90.5 52 90.3 51.2 90.3 50.7 91.1 51.4 92.8 55 93.4 56.7 93.6 56.8 94 56.6 94.4 57.1 96.8 63 97.3 64.4 97.3 65.4 97.7 66.2 97.9 68.2 98.2 68.7 98.4 68.7 98.6 68.2 98.8 66.4 98.7 62.6 98.2 59.7 97.3 57.4 97.3 57 97.5 56.9 98.2 57.6 99.2 59.6 99.7 61.1 100 60.9 99.9 59.4 99 55.8 97.2 51.7 94.5 46.7 91.2 41.6 91.5 41.5 91.8 41.7 94.3 44.4 95.1 45 95.2 44.7 95 44.1 92.4 40.3 91 38.7 87.2 35.1 86.7 34.4 87.1 34.3 88.5 35.1 90.3 35.7 91.4 36.4 91.8 36.3 91.5 35.7 89.5 33.9 82.2 29.6 81 29.1 80 28.4 80.2 28.1 81 28.1 82.7 28.4 82.6 28.1 82.1 27.7 77.1 25.1 72.4 23.4 72.5 23 73.9 22.9 78.8 23.1 81 23.6 81.1 23.1 80.9 22.9 76.2 20.9 71.5 19.8 69.7 19.6 65.7 19.6 62 20.1 61.1 20.1 60.9 20 61.2 19.5 63.5 18.6 65.9 17.8 67.6 17.5 67.9 17.2 67.7 16.9 65.2 16.8 61.6 16.9 58.7 17.4 55.5 18.3 52.7 19.4 52.2 19.4 52 18.9 51.5 18.9 48 20.7 43.9 23.9 44 23.4 45.5 21.6 45.5 21.1 45.2 21.1 44.3 21.6 42.1 23.2 40.5 24.8 37.9 27.9 36 30.7 35.7 30.6 35.8 30 37.1 27 37.1 26.8 36.8 26.8 34.6 29.3 33.5 31.2 32.4 33.6 31.5 36.4 31.2 39.4 30.9 40.2 30.7 40.1 30.2 38 30.2 34.6 30.4 33.2 29.9 33.1 29.6 33.5 28.5 36.3 28.1 39.5 28.3 42.5 28.8 44.6 28.7 45.3 28.3 45.1 27.8 44.2 27 42.3 26.8 41.1 26.4 41 26.2 41.4 26.2 43.9 27.2 46.6 29.3 50.2 33.5 55 33.3 55.3 32.6 55 30.1 53.3 29 52.2 28.7 52.1 29.2 53.2 31.3 55.9 32.8 57.3 35.3 59 35.7 59.3 35.7 59.8 36.2 60.4 39.5 61.8 42.1 62.6 45.8 63.1 46.2 63.4 45.8 63.8 43.3 64.1 37.7 63.9 37.9 64.2 39.3 64.8 43.3 65.9 46.9 66 48.8 65.7 53.2 64.5 54.4 64.3 56.6 63.5 60.6 61.2 63 59.3 63.1 59.5 63 60 60.7 63.1 58.4 65.4 56.1 67.3 54.1 68.3 52.9 68.5 50.8 69.4 49.5 69.2 45.4 69.2 43.2 68.9 42.5 69 42.5 69.2 43.6 69.6 44 70 43.4 70.3 41.4 70.2 38.4 69.9 34.9 68.9 34.6 68.7 34.8 68.5 37 68.5 37.1 68.2 36.8 67.8 35.9 67.3 32.1 65.7 30.1 64.7 24.5 60.1 23.4 58.6 23.3 58.1 23.8 58.1 24.8 58.8 25 58.8 25.1 58.5 22.9 54.8 21.2 52.3 20 49.1 19.8 45.7 20 44.8 20.3 45.1 20.5 46.4 20.7 46.5 20.9 46.1 21.6 43.5 22.7 37.4 22.9 37.2 23.1 37.4 23.2 38.2 23.5 38.4 25.7 33.8 31.3 25.7 35.6 21.2 36 20.4 37.2 19.4 37.9 18.1 43.5 13.3 47.2 10.9 50 9.3 49.8 9 48.5 9.1 48.3 8.9 48.8 8.3 52 6.4 53.8 5 53.6 4.7 52 4.9 43.5 8 38.1 11.1 35.7 13 35.1 13.2 35 13 38.5 8.3 43.9 2.9 43.9 2.6Z"

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%(bg0)s"/><stop offset="1" stop-color="%(bg1)s"/></linearGradient>
    <linearGradient id="sw" gradientUnits="userSpaceOnUse" x1="14" y1="10" x2="88" y2="92"><stop offset="0" stop-color="%(fg0)s"/><stop offset=".45" stop-color="%(fgm)s"/><stop offset="1" stop-color="%(fg1)s"/></linearGradient>
  </defs>
  <rect x="%(cx)s" y="%(cy)s" width="%(cw)s" height="%(ch)s" rx="%(cr)s" fill="url(#bg)"/>
  <g transform="translate(%(mx)s %(my)s) scale(%(ms)s)"><path fill="url(#sw)" fill-rule="evenodd" d="%(path)s"/></g>
</svg>
"""


def _num(v):
    return ("%g" % v)


def _build_svg():
    x, y, w, h, r = CARD
    d = dict(bg0=BG0, bg1=BG1, fg0=FG0, fgm=FGM, fg1=FG1, cx=_num(x), cy=_num(y), cw=_num(w), ch=_num(h), cr=_num(r), mx=_num(MARK_AT[0]), my=_num(MARK_AT[1]), ms=_num(MARK_AT[2]), path=MARK_PATH)
    return LOGO_SVG % d


LOGO_SVG = _build_svg()                              # the template above, filled in with the numbers of the design


# ------------------------------------------------------------------ which SVG is in use (the built-in one, or the user's own)
def custom_path():
    p = os.environ.get("ROFPALYS_LOGO") or os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config"), "rofpalys", "logo.svg")
    return p if os.path.isfile(p) else None


def svg():
    """The SVG text in use: the user's own file when there is one (and it looks like an SVG), else the built-in logo."""
    p = custom_path()
    if p:
        try:
            with open(p, encoding="utf-8") as f:
                t = f.read()
            if "<svg" in t:
                return t
        except (OSError, ValueError):
            pass
    return LOGO_SVG


def _cache_dir():
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"), "rofpalys", "logo")


# ------------------------------------------------------------------ a tiny anti-aliased rasterizer (signed distance fields)
def _hex(c):
    c = c.lstrip("#")
    return (int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0)


def _grad(stops, p0, p1):
    """-> f(x, y) -> (r, g, b): a linear gradient between two points (user space)."""
    st = [(o, _hex(c)) for o, c in stops]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ll = (dx * dx + dy * dy) or 1.0

    def f(x, y):
        t = ((x - p0[0]) * dx + (y - p0[1]) * dy) / ll
        if t <= st[0][0]:
            return st[0][1]
        for i in range(1, len(st)):
            if t <= st[i][0]:
                o0, c0 = st[i - 1]
                o1, c1 = st[i]
                u = (t - o0) / ((o1 - o0) or 1.0)
                return (c0[0] + (c1[0] - c0[0]) * u, c0[1] + (c1[1] - c0[1]) * u, c0[2] + (c1[2] - c0[2]) * u)
        return st[-1][1]
    return f


def _sd_rrect(cx, cy, hw, hh, r):
    iw, ih = hw - r, hh - r

    def sd(x, y):
        qx, qy = abs(x - cx) - iw, abs(y - cy) - ih
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r
    return sd


class _Canvas:
    """Premultiplied RGBA floats; everything is drawn in the 256 x 256 design space and scaled to the pixel size."""

    def __init__(self, size):
        self.n = size
        self.k = size / 256.0                       # pixels per design unit
        self.r = [0.0] * (size * size)
        self.g = [0.0] * (size * size)
        self.b = [0.0] * (size * size)
        self.a = [0.0] * (size * size)

    def paint(self, box, sd, col, op=1.0, glow=None, ring=None):
        """box = (x0, y0, x1, y1) in design units; sd(x, y) the signed distance (negative inside); col = (r, g, b) or f(x, y);
        glow = (sigma, strength): a soft halo outside; ring = (cx, cy, r0, r1): only the pixels whose distance to (cx, cy) lies between r0 and r1 are looked at."""
        n, k = self.n, self.k
        pad = glow[0] * 3.0 if glow else 0.0
        px0, py0 = max(0, int((box[0] - pad) * k)), max(0, int((box[1] - pad) * k))
        px1, py1 = min(n, int((box[2] + pad) * k) + 2), min(n, int((box[3] + pad) * k) + 2)
        aa = 1.0 / k
        fn = callable(col)
        r_, g_, b_, a_ = self.r, self.g, self.b, self.a
        for py in range(py0, py1):
            Y = (py + 0.5) / k
            xa, xb = px0, px1
            if ring:
                dy = Y - ring[1]
                spans = []
                ro = ring[3]
                if abs(dy) < ro:
                    wo = math.sqrt(ro * ro - dy * dy)
                    ri = ring[2]
                    if abs(dy) < ri:
                        wi = math.sqrt(ri * ri - dy * dy)
                        spans = [(ring[0] - wo, ring[0] - wi), (ring[0] + wi, ring[0] + wo)]
                    else:
                        spans = [(ring[0] - wo, ring[0] + wo)]
                rng = [(max(px0, int(s0 * k) - 1), min(px1, int(s1 * k) + 2)) for s0, s1 in spans]
            else:
                rng = [(xa, xb)]
            for xa, xb in rng:
                base = py * n
                for px in range(xa, xb):
                    X = (px + 0.5) / k
                    d = sd(X, Y)
                    cov = 0.5 - d / aa
                    if cov >= 1.0:
                        cov = 1.0
                    elif cov < 0.0:
                        cov = 0.0
                    al = cov
                    if glow and d > 0.0:
                        gv = glow[1] * math.exp(-0.5 * (d / glow[0]) ** 2)
                        if gv > 0.004:
                            al = 1.0 - (1.0 - cov) * (1.0 - gv)
                    if al <= 0.0:
                        continue
                    al *= op
                    c = col(X, Y) if fn else col
                    i = base + px
                    ia = 1.0 - al
                    r_[i] = c[0] * al + r_[i] * ia
                    g_[i] = c[1] * al + g_[i] * ia
                    b_[i] = c[2] * al + b_[i] * ia
                    a_[i] = al + a_[i] * ia

    def png(self):
        n = self.n
        raw = bytearray()
        for y in range(n):
            raw.append(0)
            for x in range(n):
                i = y * n + x
                al = self.a[i]
                if al <= 0.0:
                    raw += b"\x00\x00\x00\x00"
                    continue
                raw.append(min(255, int(self.r[i] / al * 255 + 0.5)))
                raw.append(min(255, int(self.g[i] / al * 255 + 0.5)))
                raw.append(min(255, int(self.b[i] / al * 255 + 0.5)))
                raw.append(min(255, int(al * 255 + 0.5)))

        def chunk(tag, data):
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xffffffff)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")


def _contours(path):
    """'M x y x y ... Z M ...' (absolute coordinates, implicit line-to) -> a list of point lists."""
    out = []
    for sub in path.split("Z"):
        nums = [float(v) for v in sub.replace("M", " ").split()]
        if len(nums) >= 6:
            out.append(list(zip(nums[0::2], nums[1::2])))
    return out


def _fill_even_odd(cv, contours, col):
    """Fills the outlines (even-odd rule: the holes stay empty) with 4 sub-scanlines per pixel row and exact horizontal coverage; col(x, y) -> (r, g, b) in design units."""
    n, k = cv.n, cv.k
    sub = 4
    edges = []
    for pts in contours:
        m = len(pts)
        for i in range(m):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % m]
            if y0 != y1:
                edges.append((min(y0, y1), max(y0, y1), x0, y0, (x1 - x0) / (y1 - y0)))
    if not edges:
        return
    top = int(min(e[0] for e in edges)) - 1
    bot = int(max(e[1] for e in edges)) + 2
    for py in range(max(0, top), min(n, bot)):
        cov = [0.0] * (n + 1)
        used = False
        for sy in range(sub):
            y = py + (sy + 0.5) / sub
            xs = sorted(e[2] + (y - e[3]) * e[4] for e in edges if e[0] <= y < e[1])
            for j in range(0, len(xs) - 1, 2):
                xa, xb = max(0.0, xs[j]), min(float(n), xs[j + 1])
                if xb <= xa:
                    continue
                used = True
                ia, ib = int(xa), int(xb)
                if ia == ib:
                    cov[ia] += xb - xa
                else:
                    cov[ia] += ia + 1 - xa
                    for i in range(ia + 1, ib):
                        cov[i] += 1.0
                    cov[ib] += xb - ib
        if not used:
            continue
        base = py * n
        Y = (py + 0.5) / k
        for px in range(n):
            al = cov[px] / sub
            if al <= 0.0:
                continue
            if al > 1.0:
                al = 1.0
            c = col((px + 0.5) / k, Y)
            i = base + px
            ia = 1.0 - al
            cv.r[i] = c[0] * al + cv.r[i] * ia
            cv.g[i] = c[1] * al + cv.g[i] * ia
            cv.b[i] = c[2] * al + cv.b[i] * ia
            cv.a[i] = al + cv.a[i] * ia


def _draw(size):
    cv = _Canvas(size)
    x, y, w, h, r = CARD
    bgc = _grad([(0, BG0), (1, BG1)], (x, y), (x + w, y + h))
    cv.paint((x, y, x + w, y + h), _sd_rrect(x + w / 2.0, y + h / 2.0, w / 2.0, h / 2.0, r), bgc)
    mx, my, ms = MARK_AT
    swirl = _grad([(0, FG0), (0.45, FGM), (1, FG1)], (mx + 14 * ms, my + 10 * ms), (mx + 88 * ms, my + 92 * ms))
    k = cv.k
    cont = [[((mx + px * ms) * k, (my + py * ms) * k) for px, py in pts] for pts in _contours(MARK_PATH)]
    _fill_even_odd(cv, cont, swirl)
    return cv.png()


# ------------------------------------------------------------------ PNG at a size: custom SVG through an external tool, else the built-in drawing; cached on disk
def _external_png(text, size):
    """The user's own SVG -> PNG with rsvg-convert, inkscape or ImageMagick (whichever is installed) -> bytes or None."""
    try:
        d = tempfile.mkdtemp(prefix="rofpalys-logo-")
    except OSError:
        return None
    try:
        src, dst = os.path.join(d, "logo.svg"), os.path.join(d, "logo.png")
        with open(src, "w", encoding="utf-8") as f:
            f.write(text)
        tries = []
        if shutil.which("rsvg-convert"):
            tries.append(["rsvg-convert", "-w", str(size), "-h", str(size), "-o", dst, src])
        if shutil.which("inkscape"):
            tries.append(["inkscape", src, "-o", dst, "-w", str(size), "-h", str(size)])
        for im in ("magick", "convert"):
            if shutil.which(im):
                tries.append([im, "-background", "none", "-density", "384", src, "-resize", "%dx%d" % (size, size), dst])
                break
        for cmd in tries:
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=60)
                with open(dst, "rb") as f:
                    data = f.read()
                if data[:8] == b"\x89PNG\r\n\x1a\n":
                    return data
            except (OSError, subprocess.SubprocessError):
                continue
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return None


_MEM = {}


def png(size=256):
    """The logo as PNG bytes at size x size pixels (16..1024)."""
    size = max(16, min(1024, int(size)))
    text = svg()
    key = (size, hashlib.sha1((text + str(LOGO_VERSION)).encode("utf-8", "replace")).hexdigest()[:12])
    if key in _MEM:
        return _MEM[key]
    path = os.path.join(_cache_dir(), "logo-%d-%s.png" % key)
    try:
        with open(path, "rb") as f:
            data = f.read()
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            _MEM[key] = data
            return data
    except OSError:
        pass
    data = _external_png(text, size) if text != LOGO_SVG else None
    if data is None:
        data = _draw(size)
    _MEM[key] = data
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except OSError:
        pass
    return data


def photo(master, size=64):
    """A tkinter.PhotoImage of the logo (keep a reference to it) - None when Tk cannot read it."""
    try:
        import tkinter as tk
        return tk.PhotoImage(master=master, data=base64.b64encode(png(size)))
    except Exception:
        return None


def set_icon(win):
    """The logo as the icon of a Tk window (title bar, task bar, Alt-Tab). Never raises: a missing icon is not worth a crash."""
    try:
        imgs = [photo(win, s) for s in (32, 64)]
        imgs = [i for i in imgs if i is not None]
        if imgs:
            win.iconphoto(True, *imgs)
            win._rofpalys_icons = imgs                  # Tk forgets an image that Python has dropped
            return True
    except Exception:
        pass
    return False


def write_icons(home):
    """Writes <home>/icons/hicolor/scalable/apps/rofpalys.svg and .../<N>x<N>/apps/rofpalys.png (48, 128, 256) when they differ -> list of what was written."""
    changed = []
    base = os.path.join(home, "icons", "hicolor")
    items = [(os.path.join(base, "scalable", "apps", "rofpalys.svg"), svg().encode("utf-8"))]
    items += [(os.path.join(base, "%dx%d" % (s, s), "apps", "rofpalys.png"), png(s)) for s in ICON_SIZES]
    for path, data in items:
        try:
            with open(path, "rb") as f:
                if f.read() == data:
                    continue
        except OSError:
            pass
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
        changed.append(path)
    return changed


def selftest(verbose=True):
    ok = True
    for s in (16, 48):
        d = png(s)
        w, h = struct.unpack(">II", d[16:24])
        good = d[:8] == b"\x89PNG\r\n\x1a\n" and (w, h) == (s, s) and d.rstrip().endswith(b"IEND\xaeB`\x82")
        ok = ok and good
        if verbose:
            print("  [%s] logo png %d x %d (%d bytes)" % ("ok" if good else "FAIL", s, s, len(d)))
    good = "<svg" in LOGO_SVG and "%(" not in LOGO_SVG and LOGO_SVG.count("<path") == 1 and len(_contours(MARK_PATH)) >= 2 and LOGO_SVG.rstrip().endswith("</svg>")
    ok = ok and good
    if verbose:
        print("  [%s] logo svg" % ("ok" if good else "FAIL"))
    return ok


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 2 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
    elif len(sys.argv) >= 2 and sys.argv[1] == "selftest":
        sys.exit(0 if selftest() else 1)
    elif len(sys.argv) >= 2:
        out = sys.argv[1]
        if out.lower().endswith(".svg"):
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(svg())
        else:
            with open(out, "wb") as fh:
                fh.write(png(int(sys.argv[2]) if len(sys.argv) > 2 else 256))
        print("written: " + out)
    else:
        print("usage: python rofpalys_logo.py FILE.png [SIZE] | FILE.svg | selftest")

# END-OF-FILE rofpalys_logo.py
