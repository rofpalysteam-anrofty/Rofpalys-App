#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Rofpalys - terminal UI (curses): neon look, 19 animations, karaoke lyrics, visualizer, mouse / touch
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later  (see: rofpalys --license)
import math
import os
import random
import re
import sys
import threading
import time
import unicodedata

try:
    import curses
except ImportError:
    print("ERROR: the 'curses' module was not found.")
    print("Windows: pip install windows-curses     Others: install a Python build with curses.")
    sys.exit(1)

import rofpalys_alarm as AL
import rofpalys_control as CT
import rofpalys_effects as FX
import rofpalys_engine as E
import rofpalys_i18n as I18N
import rofpalys_library as lib
import rofpalys_queue as Q
import rofpalys_sleep as SL
import rofpalys_stats as ST

tick = 0
current_anim_idx, last_anim_time = 0, 0.0
LOGO = ["╦═╗╔═╗╔═╗╔═╗╔═╗╦  ╦ ╦╔═╗", "╠╦╝║ ║╠╣ ╠═╝╠═╣║  ╚╦╝╚═╗", "╩╚═╚═╝╚  ╩  ╩ ╩╩═╝ ╩ ╚═╝"]


def hs(n):
    """Cheap deterministic hash (Python's hash(str) is slow and random per run)."""
    return (int(n) * 2654435761) & 0xFFFFFFFF


def _wid(ch):
    """Columns a character takes in a terminal: 2 for Chinese / Japanese / emoji, 0 for combining marks, else 1."""
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 2
    return 0 if unicodedata.combining(ch) else 1


def dwidth(s):
    return sum(_wid(c) for c in s)


def clip(s, n):
    """The start of s that fits in n terminal columns."""
    out, w = [], 0
    for c in s:
        k = _wid(c)
        if w + k > n:
            break
        out.append(c)
        w += k
    return "".join(out)


def center_w(s, n):
    s = clip(s, n)
    pad = n - dwidth(s)
    return " " * (pad // 2) + s + " " * (pad - pad // 2)


def ljust_w(s, n):
    s = clip(s, n)
    return s + " " * (n - dwidth(s))


def safe(scr, y, x, text, attr, max_w=999):
    try:
        scr.addstr(y, x, clip(text, max_w), attr)
    except Exception:
        pass


def ac(pair, dim=True):
    if E.aura_mode:
        return curses.color_pair(3) | (curses.A_DIM if dim else curses.A_BOLD)
    return curses.color_pair(pair) | (curses.A_DIM if dim else curses.A_NORMAL)


# ================= 19 full-screen animations: fn(put, h, w, tk) =================
def a_rain(c, tail, ch=None):
    def f(put, h, w, tk):
        a = ac(c)
        for x in range(0, w, 2):
            dy = (tk // (1 + x % 3) + hs(x)) % (h + 8)
            for y in range(dy - tail, dy + 1):
                put(y, x, chr(random.randint(33, 126)), a)
    return f


def a_waves(put, h, w, tk):
    a = ac(11)
    for x in range(w):
        put(int((math.sin(x * .15 + tk * .4) + 1) / 2 * (h - 1)), x, "≈", a)
        put(int((math.cos(x * .1 - tk * .2) + 1) / 2 * (h - 1)), x, "≈", a)


def a_plasma(put, h, w, tk):
    a, chars = ac(14), " .-+*#%@"
    for y in range(h):
        sy = math.sin(y * .3 + tk * .3)
        for x in range(w):
            i = max(0, min(len(chars) - 1, int((math.sin(x * .1 + tk * .2) + sy + 2) / 4 * len(chars))))
            if chars[i] != ' ':
                put(y, x, chars[i], a)


def a_stars(put, h, w, tk):
    a = ac(15)
    for y in range(h):
        hy = hs(y)
        x = (hy - tk * (1 + hy % 3)) % w
        put(y, x, "★" if hs(x * y) % 5 == 0 else "·", a)


def a_dna(put, h, w, tk):
    a = ac(12)
    for x in range(w):
        s, c = math.sin(x * .1 + tk * .3), math.cos(x * .1 + tk * .3)
        w1, w2 = int((s + 1) / 2 * (h - 1)), int((c + 1) / 2 * (h - 1))
        if x % 4 == 0:
            for y in range(min(w1, w2) + 1, max(w1, w2)):
                put(y, x, "|", a)
        put(w1, x, "X" if w1 == w2 else ("/" if c > 0 else "\\"), a)
        if w2 != w1:
            put(w2, x, "\\" if c > 0 else "/", a)


def a_fire(put, h, w, tk):
    a, chars = ac(10), " .,:;+*#@"
    for x in range(w):
        inten = (math.sin(x * .3 + tk * .7) + math.cos(x * .5 - tk * 1.1) + 2) / 4
        hh = int(inten * h) + random.randint(0, 1)
        for y in range(h - hh, h):
            put(y, x, chars[min(len(chars) - 1, int(((y - (h - hh)) / max(1, hh)) * (len(chars) - 1)))], a)


def a_snow(put, h, w, tk):
    a = ac(2)
    for x in range(w):
        if hs(x) % 5:
            continue
        for y in range(h):
            drift = int(math.sin(tk * .1 + y * .5) * 4)
            if y == (tk // 3 + hs(x - drift)) % h:
                put(y, x, "❄" if hs(x * y) % 3 == 0 else "*", a)


def a_ripple(put, h, w, tk):
    a, cx, cy = ac(10), w // 2, h // 2
    for y in range(h):
        for x in range(w):
            v = math.sin(math.sqrt((x - cx) ** 2 + ((y - cy) * 3) ** 2) * .4 - tk * .6)
            if v > .4:
                put(y, x, "█" if v > .7 else "▓", a)


def a_eq(put, h, w, tk):
    a = ac(11)
    for x in range(w):
        top = h - int((math.sin(x * .2 + tk * .6) + math.cos(x * .4 - tk * .4) + 2) / 4 * h) - 1
        for y in range(top + 1, h):
            put(y, x, "█", a)
        put(top, x, "▄", a)


def a_rings(put, h, w, tk):
    a, cx, cy = ac(14), w // 2, h // 2
    for y in range(h):
        for x in range(w):
            if int(math.sqrt((x - cx) ** 2 + ((y - cy) * 2.5) ** 2) - tk * .8) % 12 == 0:
                put(y, x, "◎", a)


def a_sine2(put, h, w, tk):
    a1, a2, a3 = ac(15), ac(12), ac(11)
    for x in range(w):
        y1 = int(h // 2 + math.sin(x * .15 + tk * .3) * (h // 3))
        y2 = int(h // 2 + math.sin(x * .15 + tk * .3 + math.pi) * (h // 3))
        if x % 6 == 0:
            for y in range(min(y1, y2) + 1, max(y1, y2)):
                put(y, x, "|", a3)
        put(y1, x, "▤", a1)
        put(y2, x, "▥", a2)


def a_burst(put, h, w, tk):
    a, cx, cy = ac(2), w // 2, h // 2
    for y in range(h):
        for x in range(w):
            d = math.sqrt((x - cx) ** 2 + ((y - cy) * 2) ** 2)
            if int(d - tk * 2) % 15 == 0 and hs(int(math.atan2((y - cy) * 2, x - cx) * 10)) % 4 == 0:
                put(y, x, "✦" if hs(x) % 2 == 0 else ".", a)


def a_bubbles(put, h, w, tk):
    a = ac(13)
    for x in range(0, w, 4):
        put(h - ((tk // (2 + hs(x) % 3) + hs(x)) % (h + 5)), x, ["o", "O", "°", "0", "@"][hs(x) % 5], a)


def a_glitch(put, h, w, tk):
    a = ac(10)
    for y in range(h):
        if hs(tk + y) % 5 == 0:
            for x in range(w):
                if hs(tk + x + y) % 4 == 0:
                    put(y, x, random.choice(["█", "▓", "▒", "░", "≡"]), a)


def a_diag(put, h, w, tk):
    a1, a2 = ac(11), ac(14)
    for y in range(h):
        for x in range((tk - 2 * y) % 25, w, 25):
            put(y, x, "/", a1)
        for x in range((2 * y - tk) % 25, w, 25):
            put(y, x, "\\", a2)


def a_grid(put, h, w, tk):
    a = ac(15)
    for y in range(0, h, 3):
        for x in range(0, w, 4):
            p = math.sin(x * .1 + y * .2 + tk * .3)
            if p > .1:
                put(y, x, "┼" if p > .6 else "·", a)


def a_binary(put, h, w, tk):
    a = ac(12)
    for x in range(w):
        dp = (tk + hs(x)) % (h + 10)
        for y in range(dp - 5, dp + 1):
            put(y, x, "1" if random.random() > .5 else "0", a)


def a_fireworks(put, h, w, tk):
    r = tk % 15
    for i in range(2):
        cx, cy = hs((tk // 15) + i * 10) % w, hs((tk // 15) + i * 10 + 100) % (h // 2 + h // 4)
        a = ac(10 + i + (tk // 15) % 4)
        for y in range(max(0, cy - r // 2 - 2), min(h, cy + r // 2 + 3)):
            for x in range(max(0, cx - r - 2), min(w, cx + r + 3)):
                if abs(math.sqrt((x - cx) ** 2 + ((y - cy) * 2) ** 2) - r) < 1.0:
                    put(y, x, "✦" if hs(x + y) % 2 == 0 else "✧", a)


ANIMS = [a_rain(13, 2), a_waves, a_plasma, a_stars, a_dna, a_fire, a_snow, a_ripple, a_eq, a_rain(21, 3), a_rings, a_sine2, a_burst,
         a_bubbles, a_glitch, a_diag, a_grid, a_binary, a_fireworks]
TOTAL_ANIMATIONS = len(ANIMS)


def draw_background(scr, h, w):
    global current_anim_idx, last_anim_time

    def put(y, x, ch, attr):
        if 0 <= y < h and 0 <= x < w:
            try:
                scr.addstr(y, x, ch, attr)
            except Exception:
                pass
    playing = E.is_playing and not E.is_paused
    if playing and time.time() - last_anim_time > 5.0:
        current_anim_idx, last_anim_time = (current_anim_idx + 1) % TOTAL_ANIMATIONS, time.time()
    if not playing:                                       # idle: green-ish matrix rain
        base = ac([20, 21, 22, 23, 24, 25][(tick // 62) % 6], dim=False)
        for x in range(0, w, 2):
            head = ((tick * 3) // (1 + x % 2) + x * 11) % (h + 8)
            for dy in range(6):
                if random.random() > .05:
                    put(head - dy, x, chr(random.randint(33, 126)),
                        curses.color_pair(2) | curses.A_BOLD if dy == 0 else (base | curses.A_BOLD if dy == 1 else base))
        return
    ANIMS[current_anim_idx](put, h, w, tick)


# ================= small widgets =================
def progressbar(pct, width, tk):
    width = max(1, width)
    if pct < 0:                                           # unknown duration: bouncing block
        pos = (tk // 2) % (width * 2)
        pos = pos if pos < width else width * 2 - 1 - pos
        bar = ["░"] * width
        for i, ch in ((pos, "█"), (pos - 1, "▓"), (pos + 1, "▓")):
            if 0 <= i < width:
                bar[i] = ch
        return "".join(bar)
    blocks = ["", "▏", "▎", "▍", "▌", "▋", "▊", "▉", "█"]
    fill = pct * width
    full = int(fill)
    if full >= width:
        return "█" * width
    return "█" * full + blocks[int((fill - full) * len(blocks))] + "░" * (width - full - 1)


def wave_eq(tk):
    bars = [' ', '▂', '▃', '▄', '▅', '▆', '▇', '█']
    return " [" + "".join(bars[max(0, min(7, int((math.sin(tk * .4 + i * .8) + 1) / 2 * 7)))] for i in range(4)) + "]"



_TR = {"t": 0.0, "sig": None, "rows": None, "st": "off"}


def tr_rows():
    """(translation rows of the lyrics on screen or None, state): asked at most twice a second, the work itself runs in the background."""
    now = time.time()
    sig = (id(E.current_lyrics), len(E.current_lyrics), E.current_lang, E.lyric_translate)
    if sig == _TR["sig"] and now - _TR["t"] < 0.5:
        return _TR["rows"], _TR["st"]
    rows, st = E.translation_rows()
    _TR.update(t=now, sig=sig, rows=rows, st=st)
    return rows, st


# ================= the neon look: 256 colours (8-colour terminals get a simpler version of the same layout) =================
# colours of the app icon: cyan #00eaff -> blue #1765ff -> violet #bd32ff, mint #3be3a0 for "playing"
GRAD = (51, 45, 39, 33, 63, 99, 135, 171)               # cyan -> blue -> violet (xterm-256 numbers)
PANEL = 234                                             # the dark panel behind the player box
PA = {}                                                 # name -> curses attribute (filled by init_neon)
HITS = []                                               # (y, x0, x1, kind, arg): what a click / tap on a place of the screen does (filled by draw_ui)
UI = {"mouse": os.environ.get("ROFPALYS_MOUSE", "1") != "0", "click": (0, -1, -1, 0.0), "peaks": []}
MARK_BLOCKS = " ▁▂▃▄▅▆▇█"
SEPW = 5                                                # width of "  ·  " between two key hints


def init_neon():
    """Colour pairs 31.. for the player box (1-5, 10-15 and 20-25 stay as they were: the 19 background animations use them)."""
    rich = getattr(curses, "COLORS", 8) >= 256
    PA.clear()
    pair = [30]

    def mk(name, fg256, fg8, bold=False, dim=False):
        pair[0] += 1
        try:
            curses.init_pair(pair[0], fg256 if rich else fg8, PANEL if rich else -1)
        except Exception:
            pass
        a = curses.color_pair(pair[0]) | (curses.A_BOLD if bold else 0)
        if dim and not rich:
            a |= curses.A_DIM
        PA[name] = a

    def bar(name, fg256, bg256, fg8, bold=True):                  # a filled bar: dark text on a colour (8 colours: the text colour reversed)
        pair[0] += 1
        try:
            curses.init_pair(pair[0], fg256 if rich else fg8, bg256 if rich else -1)
        except Exception:
            pass
        PA[name] = curses.color_pair(pair[0]) | (curses.A_BOLD if bold else 0) | (0 if (rich or name == "act") else curses.A_REVERSE)

    W8, C8, B8, M8, G8, Y8, R8 = (curses.COLOR_WHITE, curses.COLOR_CYAN, curses.COLOR_BLUE, curses.COLOR_MAGENTA, curses.COLOR_GREEN,
                                  curses.COLOR_YELLOW, curses.COLOR_RED)
    mk("text", 252, W8)
    mk("bold", 231, W8, bold=True)
    mk("dim", 244, W8, dim=True)
    mk("far", 240, W8, dim=True)
    mk("empty", 238, W8, dim=True)
    mk("cyan", 45, C8, bold=True)
    mk("blue", 33, B8, bold=True)
    mk("violet", 135, M8, bold=True)
    mk("mint", 49, G8, bold=True)
    mk("pink", 205, M8, bold=True)
    mk("amber", 221, Y8, bold=True)
    mk("red", 203, R8, bold=True)
    mk("border", 31, C8)
    for i, c in enumerate(GRAD):
        mk("g%d" % i, c, (C8, C8, B8, B8, B8, M8, M8, M8)[i], bold=True)
    bar("sel", 231, 24, C8)                                        # the selected row of the playlist
    bar("sel_mark", 45, 24, C8)
    bar("tab", 16, 45, C8)                                         # the open tab
    bar("chip_mint", 16, 49, G8)
    bar("chip_amber", 16, 221, Y8)
    bar("chip_violet", 16, 135, M8)
    bar("chip_pink", 16, 205, M8)
    bar("chip_cyan", 16, 45, C8)
    bar("chip_red", 16, 203, R8)
    bar("chip_gray", 252, 238, W8, bold=False)
    bar("act", 252, 236, W8, bold=True)                            # the line that is sung: a slightly lighter strip behind it
    pair[0] += 1
    try:
        curses.init_pair(pair[0], 49 if rich else G8, 236 if rich else -1)
    except Exception:
        pass
    PA["kfill"] = curses.color_pair(pair[0]) | curses.A_BOLD          # sung part of the line (mint)
    PA["kfill_plain"] = PA["kfill"]
    PA["krest"] = PA["act"] | curses.A_BOLD


def gcol(i):
    return PA["g%d" % (i % len(GRAD))]


def grad_at(x, off, span=3):
    """Gradient colour of column x: cyan -> blue -> violet -> back, `span` columns per colour; off moves it."""
    n = len(GRAD)
    p = int((x + off) // span) % (2 * n - 2)
    return gcol(p if p < n else 2 * n - 2 - p)


def put_runs(scr, y, x, parts, max_w):
    """parts = [(text, attr), ...] drawn one after another from column x; nothing goes past max_w columns."""
    used = 0
    for text, attr in parts:
        if used >= max_w:
            break
        text = clip(text, max_w - used)
        if text:
            safe(scr, y, x + used, text, attr)
            used += dwidth(text)
    return used


def put_grad(scr, y, x, text, off, span=2):
    """A text in the gradient colours (wide characters take their two columns)."""
    cx = x
    for ch in text:
        k = _wid(ch)
        if ch != " " and k:
            safe(scr, y, cx, ch, grad_at(cx - x, off, span))
        cx += k


def marquee(text, width, tk, speed=3):
    """The text, or (when it is longer than the width) a window that slides over it."""
    if dwidth(text) <= width:
        return text
    loop = text + "   •   "
    p = (tk // speed) % len(loop)
    return clip((loop + loop)[p:p + width + 8], width)


def mark_cells(tk, playing):
    """The logo mark of the app icon in text: equalizer bars, a record, equalizer bars (3 rows x 11 columns). -> [[(char, colour index), ...] per row]"""
    base = (9, 15, 21, None, 21, 15, 9)
    rows = [[], [], []]
    for i, b in enumerate(base):
        if b is None:
            for r, s in enumerate(("╭─╮", "│◉│", "╰─╯")):
                rows[r].append((s, "vinyl" if r != 1 else "dot"))
            continue
        hgt = b + (math.sin(tk * .35 + i * 1.3) * 5 if playing else 0)
        hgt = max(3, min(24, hgt))
        for r in range(3):
            f = int(max(0, min(8, hgt - (2 - r) * 8)))
            rows[r].append((MARK_BLOCKS[f], i if i < 3 else i - 1))
    return rows


def key_lines(cw, maxrows):
    """The key hints of the current language (ctrl_1 .. ctrl_5), flowed over as many centred rows as fit: nothing is cut off on a narrow screen,
    and the most used keys come first when the screen is small."""
    toks = []
    for k in (4, 2, 1, 5, 3):
        for part in E.t('ctrl_%d' % k).split(" | "):
            part = part.strip()
            if part:
                toks.append(part)

    def flow(limit):
        lines, cur, curw = [], [], 0
        for tk_ in toks:
            tw = dwidth(tk_)
            if cur and curw + SEPW + tw > limit:
                lines.append(cur)
                cur, curw = [], 0
            if cur:
                curw += SEPW
            cur.append(tk_)
            curw += tw
        if cur:
            lines.append(cur)
        return lines
    lines = flow(cw)
    total = sum(dwidth(t_) for t_ in toks) + SEPW * (len(toks) - 1)
    widest = max([dwidth(t_) for t_ in toks] or [1])
    bal = flow(min(cw, max(widest, int(total / max(1, len(lines)) * 1.12) + 4)))       # the same number of rows, about the same length each
    if len(bal) <= len(lines):
        lines = bal
    return lines[:maxrows]


def lyric_fit(text, width, frac=None):
    """A lyric line that fits `width` columns: a long line is cut with ... (the line that is sung slides along while it is sung)."""
    if dwidth(text) <= width:
        return text
    if frac is None:
        return clip(text, width - 1) + "…"
    cut = int(max(0.0, min(1.0, frac * 1.25)) * max(0, len(text) - width // 2))
    return clip(text[cut:], width)


def draw_karaoke(scr, y, x, cw, text, frac, tk):
    """The line that is sung: a strip behind it, the part that is already sung in mint, the rest in white (like the karaoke fill of the window)."""
    safe(scr, y, x, " " * cw, PA["act"])
    text = lyric_fit(text, cw - 2, frac)
    tw = dwidth(text)
    pad = max(0, (cw - tw) // 2)
    if frac is None:
        safe(scr, y, x + pad, text, PA["krest"], cw - pad)
        return
    done = clip(text, int(round(tw * max(0.0, min(1.0, frac)))))
    safe(scr, y, x + pad, done, PA["kfill"], cw - pad)
    safe(scr, y, x + pad + dwidth(done), text[len(done):], PA["krest"], cw - pad - dwidth(done))


def draw_ui(scr):
    scr.erase()
    h, w = scr.getmaxyx()
    del HITS[:]
    if E.anim_enabled:
        draw_background(scr, h, w)
    if h < 14 or w < 40:
        safe(scr, 0, 0, I18N.tr("Terminal window too small!"), curses.color_pair(2) | curses.A_BOLD)
        return
    if not PA:
        init_neon()

    playing = E.is_playing and not E.is_paused
    box_w = min(w - 2, 100)
    cw = box_w - 4
    sx = max(0, (w - box_w) // 2)
    tk = tick
    P = PA
    off = tk // 2 if playing else 0                       # the colours slide along the lines while a song plays

    # --- the line that is sung now
    act_idx, act_text, frac = -1, "", None
    if E.is_synced_lyrics and E.is_playing:
        for i, (sec, txt) in enumerate(E.synced_lyrics):
            if E.current_time_seconds >= sec:
                act_idx, act_text = i, txt
            else:
                break
        if act_idx >= 0:
            sec0 = E.synced_lyrics[act_idx][0]
            nxt = E.synced_lyrics[act_idx + 1][0] if act_idx + 1 < len(E.synced_lyrics) else sec0 + 5.0
            frac = max(0.0, min(1.0, (E.current_time_seconds - sec0) / max(0.8, min(nxt - sec0 - 0.15, 7.0))))
    if act_text == "♪":                                   # instrumental part: no words, show the animated notes
        act_text, frac = ("♪ " * (1 + (tk // 4) % 3)).strip(), None
    floating = E.ui_mode != 'lyrics' and E.is_playing and bool(act_text)
    banner = E.is_downloading or E.is_searching

    # --- the layout adapts to the height (works with the phone keyboard open)
    L = 3 if h >= 26 else 1                               # rows of the logo
    npr = 3 if h >= 22 else 2                             # rows of the "now playing" part
    maxk = 5 if h >= 32 else 4 if h >= 28 else 3 if h >= 24 else 2 if h >= 20 else 1
    keys = key_lines(cw, maxk)
    K = len(keys)
    fixed = L + K + npr + 7
    extra = (2 if banner else 0) + (2 if floating else 0)
    view = max(3, min(18, h - fixed - extra))
    box_h = fixed + extra + view
    sy = max(0, (h - box_h) // 2)
    for yy in range(sy, min(h, sy + box_h)):
        safe(scr, yy, sx, " " * box_w, P["text"])
    row = sy

    def bline(y, left, right, fill):                     # a horizontal border line, gradient colours
        parts = [(left, P["border"])]
        for xx in range(box_w - 2):
            parts.append((fill, grad_at(xx, off) if fill == "─" and y in (sy, sy + box_h - 1) else P["border"]))
        parts.append((right, P["border"]))
        put_runs(scr, y, sx, parts, box_w)

    def sep():
        nonlocal row
        bline(row, "├", "┤", "─")
        row += 1

    def edges(y=None):
        yy = row if y is None else y
        safe(scr, yy, sx, "│", P["border"], 1)
        safe(scr, yy, sx + box_w - 1, "│", P["border"], 1)

    def line(text, attr, center=True):
        nonlocal row
        edges()
        safe(scr, row, sx + 2, center_w(text, cw) if center else ljust_w(text, cw), attr, cw)
        row += 1

    # --- top border + logo
    bline(row, "╭", "╮", "─")
    row += 1
    ver = "v" + (os.environ.get("ROFPALYS_VERSION") or E.__version__)
    if L == 3:
        mark = mark_cells(tk, playing) if cw >= 52 else None
        for r in range(3):
            edges()
            x = sx + 3
            if mark:
                for s, ci in mark[r]:
                    a = P["blue"] if ci == "vinyl" else P["cyan"] if ci == "dot" else gcol(ci * 1)
                    safe(scr, row, x, s, a)
                    x += dwidth(s)
                x += 2
            for k, ch in enumerate(LOGO[r]):
                if ch != " ":
                    safe(scr, row, x + k, ch, grad_at(k + r, off, 2))
            if r == 0 and cw >= 44:
                safe(scr, row, sx + box_w - 3 - dwidth(ver), ver, P["dim"])
            if r == 1 and cw >= 44:
                wv = "".join(MARK_BLOCKS[max(1, min(8, int((math.sin(tk * .4 + i * .8) + 1) / 2 * 7) + 1))] if playing else "▁" for i in range(6))
                safe(scr, row, sx + box_w - 3 - 6, wv, P["g%d" % ((tk // 4) % 8)] if playing else P["empty"])
            if r == 2 and cw >= 44:
                hint = "[7y] GUI"
                safe(scr, row, sx + box_w - 3 - dwidth(hint), hint, P["dim"])
                HITS.append((row, sx + box_w - 3 - dwidth(hint), sx + box_w - 3, "gui", None))
            row += 1
    else:
        edges()
        word = "R O F P A L Y S"
        x0 = sx + 3
        for k, ch in enumerate(word):
            if ch != " ":
                safe(scr, row, x0 + k, ch, grad_at(k, off, 2))
        safe(scr, row, sx + box_w - 3 - dwidth(ver), ver, P["dim"])
        row += 1
    sep()

    # --- tabs
    n = len(E.songs)
    tabs = [("playlist", "♫ " + I18N.tr("PLAYLIST %d") % n, "♫ %d" % n), ("lyrics", "♪ " + I18N.tr("LYRICS"), "♪"),
            ("visualizer", "▂▅▇ " + I18N.tr("VISUALIZER"), "▂▅▇")]
    full = sum(dwidth(t_[1]) + 4 for t_ in tabs) + 2
    edges()
    x = sx + 2 + max(0, (cw - (full if full <= cw else sum(dwidth(t_[2]) + 4 for t_ in tabs) + 2)) // 2)
    for key, long_, short in tabs:
        label = " %s " % (long_ if full <= cw else short)
        on = E.ui_mode == key
        safe(scr, row, x, " " + label + " " if on else "  " + label + " ", P["tab"] if on else P["dim"])
        HITS.append((row, x, x + dwidth(label) + 2, "tab", key))
        x += dwidth(label) + 3
    row += 1
    sep()
    if E.is_downloading:
        edges()
        put_runs(scr, row, sx + 2, [(" %s " % '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'[tk % 10], P["chip_amber"]), ("  YT-DLP  ", P["amber"]), (E.dl_progress_text, P["text"])], cw)
        row += 1
        sep()
    elif E.is_searching:
        edges()
        put_runs(scr, row, sx + 2, [(" %s " % '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'[tk % 10], P["chip_cyan"]), ("  " + E.t('search'), P["cyan"]),
                                    (E.search_query + ("█" if tk % 10 < 5 else "_"), P["bold"])], cw)
        row += 1
        sep()

    # --- the body
    if E.ui_mode == 'playlist':
        if not E.songs:
            for i in range(view):
                msg, a = "", P["dim"]
                if i == view // 2:
                    msg, a = ('⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'[tk % 10] + " " + E.t('scanning')) if E.scanning else E.t('empty'), P["cyan"]
                elif i == view // 2 + 1 and not E.scanning:
                    msg = lib.storage_hint()
                line(msg, a)
        win = max(0, min(E.selected_idx - view // 2, max(0, n - view)))
        sb_y0 = row
        for i in range(win, win + view) if E.songs else ():
            edges()
            if i < n:
                path = E.songs[i]
                name = E.title_of(path)
                active, fav, sel = path == E.playing_song_name, path in E.favorites, i == E.selected_idx
                rw = cw - 1                                              # the last column is the scroll bar
                if sel:
                    safe(scr, row, sx + 2, " " * rw, P["sel"])
                    base = P["sel"]
                else:
                    base = P["mint"] if active else P["text"]
                right = 5 if (active and playing) else 0
                mw = max(4, rw - 12 - right)
                shown = clip(name, mw)
                if (active or sel) and dwidth(name) > mw:
                    shown = marquee(name, mw, tk)
                safe(scr, row, sx + 2, "▎" if sel else "▶" if active else " ", P["sel_mark"] if sel else P["mint"], 1)
                safe(scr, row, sx + 4, "♥" if fav else "·", P["pink"] if fav else (base if sel else P["far"]), 1)
                safe(scr, row, sx + 6, "%02d" % ((i + 1) % 100), base if sel else P["dim"], 2)
                safe(scr, row, sx + 9, shown, base | (curses.A_BOLD if (sel or active) else 0), mw)
                if active and playing:
                    for b in range(3):
                        v = int((math.sin(tk * .45 + b * 1.7) + 1) / 2 * 7) + 1
                        safe(scr, row, sx + 2 + rw - 4 + b, MARK_BLOCKS[v], gcol(b * 2 + (tk // 5)), 1)
                HITS.append((row, sx + 2, sx + 2 + rw, "row", i))
            row += 1
        if E.songs and n > view:                                         # scroll bar
            th = max(1, int(view * view / float(n)))
            ty = int((view - th) * win / float(max(1, n - view)))
            for k in range(view):
                safe(scr, sb_y0 + k, sx + box_w - 2, "┃" if ty <= k < ty + th else "│", P["cyan"] if ty <= k < ty + th else P["far"], 1)
    elif E.ui_mode == 'lyrics':
        trs, tst = tr_rows()
        edges()
        title = " " + E.t('lyric_title') + ((("   " + E.t('tr_busy')) if tst == "busy" else "")) + " "
        title = clip(title, cw)
        put_grad(scr, row, sx + 2 + max(0, (cw - dwidth(title)) // 2), title, off)
        row += 1
        if E.is_synced_lyrics and E.is_playing and time.time() - E.last_scroll_time > 3.0:
            E.lyrics_scroll = max(0, act_idx - ((view - 1) // 2) // (2 if trs else 1))
        left, i = view - 1, E.lyrics_scroll                    # rows still free on the screen; a lyric line with a translation takes two rows
        while left > 0:
            if i < len(E.current_lyrics):
                edges()
                txt = E.current_lyrics[i]
                if i == act_idx and E.is_playing:
                    draw_karaoke(scr, row, sx + 2, cw - 1, txt, frac, tk)
                else:
                    if E.is_synced_lyrics and act_idx >= 0:
                        d = i - act_idx
                        a = P["bold"] if d == 1 else P["text"] if d == 2 else P["dim"] if d > 2 or d == -1 else P["far"]
                    else:
                        a = P["text"]
                    shown = lyric_fit(txt, cw - 2)
                    safe(scr, row, sx + 2 + max(0, (cw - 1 - dwidth(shown)) // 2), shown, a, cw - 1)
                if E.is_synced_lyrics and 0 <= i < len(E.synced_lyrics):
                    HITS.append((row, sx + 2, sx + 2 + cw, "lyric", E.synced_lyrics[i][0]))
                row += 1
                left -= 1
                if trs and i < len(trs) and trs[i] and left > 0:
                    edges()
                    shown = lyric_fit(trs[i], cw - 2)
                    safe(scr, row, sx + 2 + max(0, (cw - 1 - dwidth(shown)) // 2), shown, P["cyan"] if (i == act_idx and E.is_playing) else P["dim"], cw - 1)
                    row += 1
                    left -= 1
            else:
                edges()
                row += 1
                left -= 1
            i += 1
    else:
        edges()
        title = " " + E.t('visual_title') + " "
        title = clip(title, cw)
        put_grad(scr, row, sx + 2 + max(0, (cw - dwidth(title)) // 2), title, off)
        row += 1
        vh = view - 1
        gap = 1 if cw >= 60 else 0                                         # wide screens: bars of two columns with a gap
        nb = max(4, cw // (2 + gap)) if gap else cw
        bw = 2 if gap else 1
        lv = E.get_levels(nb)                                              # real levels of the song that is playing (None = simulate)
        vals = []
        for b in range(nb):
            v = 0.0
            if lv:
                v = min(1.0, lv[b] * 1.5) if E.x3_vis else lv[b]
            elif playing:
                v = min(1.0, (math.sin(tk * .3 + b * .2) + math.cos(tk * .15 - b * .4) + 2) / 4 + random.random() * .3 * (math.sin(tk * .6) + 1)
                        + (math.sin(tk * .4) * .3 if b % 4 == 0 else 0.0))
                v = min(1.0, v * 1.5) if E.x3_vis else v
            vals.append(max(0.0, v))
        pk = UI["peaks"]
        if len(pk) != nb:
            pk = UI["peaks"] = [0.0] * nb
        for b in range(nb):
            pk[b] = max(vals[b], pk[b] - 0.018)
        for yv in range(vh):                                               # yv = 0 is the top row
            edges()
            x = sx + 2
            lvl_row = vh - 1 - yv                                          # rows above the floor
            col = gcol(7 - int(lvl_row * 7 / float(max(1, vh - 1))))         # floor = violet ... top = cyan
            for b in range(nb):
                eighths = vals[b] * vh * 8
                full = int(eighths // 8)
                if lvl_row < full:
                    safe(scr, row, x, "█" * bw, col, bw)
                elif lvl_row == full and eighths - full * 8 >= 1:
                    safe(scr, row, x, MARK_BLOCKS[int(eighths - full * 8)] * bw, col, bw)
                elif playing and pk[b] > 0.04 and int(pk[b] * vh) == lvl_row:
                    safe(scr, row, x, "▁" * bw, P["mint"], bw)                 # the peak that falls slowly
                elif playing and (b + yv + tk) % 23 == 0:
                    safe(scr, row, x, "·" * bw, P["far"], bw)
                x += bw + gap
            row += 1

    if floating:
        sep()
        edges()
        draw_karaoke(scr, row, sx + 2, cw, "♪  " + act_text, frac, tk)
        row += 1
    sep()

    # --- now playing: title, progress, buttons and flags
    title = E.title_of(E.playing_song_name) or E.t('no_music')
    now = time.time()
    msg = None
    if E.engine_status_msg and now - E.engine_status_time < 4.0:
        msg = ("⚠ " + E.engine_status_msg, "chip_red")
    elif E.info_msg and now - E.info_time < 2.0:
        msg = (E.info_msg, "chip_cyan")
    icon, ia = ("▶", P["mint"]) if playing else ("❚❚", P["amber"]) if E.is_paused else ("■", P["dim"])
    eng = " %s " % E.engine_name().upper()
    edges()
    tw = max(4, cw - dwidth(eng) - 6)
    put_runs(scr, row, sx + 2, [(" " + icon + " " * (3 - dwidth(icon)), ia), (marquee(title, tw, tk) if playing else clip(title, tw), P["bold"])], cw)
    safe(scr, row, sx + 2 + cw - dwidth(eng), eng, P["chip_violet"], dwidth(eng))
    if npr == 2 and msg:
        safe(scr, row, sx + 2, ljust_w(" " + msg[0], cw - dwidth(eng) - 1), P[msg[1]], cw - dwidth(eng) - 1)
    row += 1
    edges()
    t0s, t1s = E.current_time_str, E.total_time_str
    bar_x0 = sx + 2 + dwidth(t0s) + 2
    bar_w = max(8, cw - dwidth(t0s) - dwidth(t1s) - 4)
    safe(scr, row, sx + 2, t0s, P["cyan"])
    pct = E.progress_pct
    if pct < 0:                                                           # unknown duration: a bouncing block
        pos = (tk // 2) % (bar_w * 2)
        pos = pos if pos < bar_w else bar_w * 2 - 1 - pos
        parts = [("━" if abs(i - pos) > 1 else "▬", P["empty"] if abs(i - pos) > 1 else gcol(i)) for i in range(bar_w)]
    else:
        fillw = max(0.0, min(1.0, pct)) * bar_w
        kn = int(fillw)
        parts = []
        for i in range(bar_w):
            if i < kn:
                parts.append(("━", gcol(int(i * 8 / float(bar_w)))))
            elif i == kn and pct > 0 or (i == 0 and kn == 0):
                parts.append(("●", P["bold"]))
            else:
                parts.append(("─", P["empty"]))
    put_runs(scr, row, bar_x0, parts, bar_w)
    safe(scr, row, bar_x0 + bar_w + 2, t1s, P["dim"])
    HITS.append((row, bar_x0, bar_x0 + bar_w, "seek", None))
    row += 1
    if npr == 3:
        edges()
        x = sx + 2
        btns = (("|◀", "prev"), ("▶" if not playing else "❚❚", "play"), ("▶|", "next"))
        for lab, act in btns:
            a = P["chip_mint"] if act == "play" else P["chip_gray"]
            safe(scr, row, x, " %s " % lab, a)
            HITS.append((row, x, x + dwidth(lab) + 2, "btn", act))
            x += dwidth(lab) + 3
        x += 1
        vol = "♪ %d%%" % E.volume
        vb = "▁▂▃▄▅▆▇█"
        vtxt = "".join(vb[i] if E.volume * 8 / 100.0 > i else "▁" for i in range(8))
        vol_w = dwidth(vol) + 1 + 8
        vx = sx + 2 + cw - vol_w
        if msg:
            safe(scr, row, x, ljust_w(" " + msg[0], max(1, vx - x - 1)), P[msg[1]], max(1, vx - x - 1))
        else:
            chips = [(" " + E.get_mode_string() + " ", "chip_violet")]
            if E.is_paused:
                chips.append((" %s " % I18N.tr("PAUSE"), "chip_amber"))
            if E.auto_dj:
                chips.append((" AUTO-DJ ", "chip_mint"))
            if E.aura_mode:
                chips.append((" AURA ", "chip_pink"))
            if E.x3_vis:
                chips.append((" X3 ", "chip_cyan"))
            if not E.anim_enabled:
                chips.append((" %s " % I18N.tr("ANIM OFF"), "chip_gray"))
            if E.scanning:
                chips.append((" %s " % I18N.tr("SCAN"), "chip_gray"))
            if SL.active():
                chips.append((" %s %s " % (I18N.tr("SLEEP"), SL.fmt_left(SL.remaining())), "chip_amber"))
            if FX.is_active():
                chips.append((" FX %s " % FX.label(), "chip_pink"))
            if Q.upnext:
                chips.append((" Q%d " % len(Q.upnext), "chip_cyan"))
            if E.ab_a is not None:
                chips.append((" A-B " if E.ab_b is not None else " A- ", "chip_amber"))
            used = x
            for text, nm in chips:
                cwid = dwidth(text)
                if used + cwid > vx - 1:
                    break
                safe(scr, row, used, text, P[nm], cwid)
                used += cwid + 1
        safe(scr, row, vx, vol, P["cyan"])
        for i, ch in enumerate(vtxt):
            safe(scr, row, vx + dwidth(vol) + 1 + i, ch, gcol(i) if E.volume * 8 / 100.0 > i else P["empty"], 1)
        HITS.append((row, vx + dwidth(vol) + 1, vx + dwidth(vol) + 9, "vol", None))
        row += 1
    sep()

    # --- the keys
    for ln in keys:
        edges()
        parts, tot = [], 0
        for j, tkn in enumerate(ln):
            m = re.match(r"^(\[[^\]]*\])\s*(.*)$", tkn)
            if j:
                parts.append(("  ·  ", P["far"]))
            if m:
                parts += [(m.group(1), P["cyan"]), (" " + m.group(2), P["text"])] if m.group(2) else [(m.group(1), P["cyan"])]
            else:
                parts.append((tkn, P["text"]))
        tot = sum(dwidth(t_) for t_, _ in parts)
        put_runs(scr, row, sx + 2 + max(0, (cw - tot) // 2), parts, cw)
        row += 1
    bline(row, "╰", "╯", "─")


def on_mouse(y, x, bstate):
    """A click or tap on the player box, or the mouse wheel. Everything here also works with the keyboard."""
    n = len(E.songs)
    up = getattr(curses, "BUTTON4_PRESSED", 0x10000)
    dn = getattr(curses, "BUTTON5_PRESSED", 0x200000)
    if bstate & up or bstate & dn:
        d = -1 if bstate & up else 1
        if E.ui_mode == 'playlist':
            E.selected_idx = max(0, min(max(0, n - 1), E.selected_idx + 3 * d))
        elif E.ui_mode == 'lyrics':
            E.lyrics_scroll = max(0, min(max(0, len(E.current_lyrics) - 1), E.lyrics_scroll + 2 * d))
            E.last_scroll_time = time.time()
        return
    if not (bstate & (curses.BUTTON1_PRESSED | curses.BUTTON1_CLICKED | curses.BUTTON1_DOUBLE_CLICKED)):
        return
    for hy, x0, x1, kind, arg in reversed(HITS):
        if hy != y or not (x0 <= x < x1):
            continue
        if kind == "tab":
            E.ui_mode = arg
            E.last_scroll_time = 0.0
        elif kind == "row":
            if E.selected_idx == arg and 0 <= arg < n:
                E.play_song(E.songs[arg])                         # a second tap on the selected song plays it
            E.selected_idx = arg
        elif kind == "seek":
            if E.duration_known and E.playing_song_name:
                E.seek(max(0.0, min(1.0, (x - x0) / float(max(1, x1 - x0 - 1)))) * E.total_time_seconds)
        elif kind == "btn":
            if arg == "play":
                E.toggle_play()
            elif E.playing_song_name:
                E.step(-1 if arg == "prev" else 1)
        elif kind == "lyric":
            E.seek(arg)
        elif kind == "vol":
            E.set_volume(int(round(max(0.0, min(1.0, (x - x0) / float(max(1, x1 - x0 - 1)))) * 100)))
            E.save_settings()
        elif kind == "gui":
            return go_gui()                                       # True = the window is up and this terminal player ends
        return False


def set_mouse(on):
    """Taps / clicks on the player box and the mouse wheel (Termux: touch). Off: the terminal keeps its own text selection."""
    UI["mouse"] = bool(on)
    try:
        if on:
            curses.mouseinterval(0)                       # every press is reported as it happens (no waiting for a double click)
            curses.mousemask(curses.ALL_MOUSE_EVENTS)
        else:
            curses.mousemask(0)
    except Exception:
        UI["mouse"] = False


def go_gui():
    """7y: the window opens (with the song and the second that play here) and this terminal player ends -> True when the window is up.
    When the window cannot open (no display, no Tk) the song plays on in the terminal and the reason is shown on the info line."""
    import rofpalys_switch as SW
    ok_gui, why = SW.can_gui()
    if not ok_gui and why == "Tk":
        E.info(E.t('sw_fail') % "tkinter (run: rofpalys install)")
        return False
    snap = SW.snapshot(E)
    paused_here = bool(snap["playing"])
    if paused_here:
        E.toggle_play()                                   # silent while the window starts: never two sounds at once
    if not ok_gui and why == "DISPLAY" and not os.environ.get("DISPLAY"):
        os.environ["DISPLAY"] = ":0"                      # Termux:X11 / a local desktop: the usual display; the start below tells whether it really exists
    E.info(E.t('sw_gui'))
    ok, text = SW.start("GUI", snap)
    if ok:
        return True
    if paused_here:
        E.toggle_play()
    E.info(E.t('sw_fail') % text)
    return False


def _main(scr, paths, yt):
    global tick, current_anim_idx, last_anim_time
    E.load_favorites()
    E.load_settings()
    ST.load()                                         # listening statistics (shared with the GUI)
    E.refresh_playlist()
    if paths:
        E.add_external(paths)
        E.play_song(paths[0])
        E.selected_idx = E.songs.index(paths[0]) if paths[0] in E.songs else 0
    E.scan_library_async()
    if not paths:
        try:                                              # started by the GUI button "CLI": carry on with the same song at the same second
            import rofpalys_switch as SW
            snap = SW.take("CLI")
            if snap and SW.resume(E, snap):
                E.selected_idx = E.songs.index(snap["song"]) if snap["song"] in E.songs else E.selected_idx
        except Exception:
            pass
    CT.start(E, notify=E.notify_controls)
    AL.start(E.alarm_fire)
    if yt:
        threading.Thread(target=E.download_and_play_yt, args=(yt,), daemon=True).start()
    try:
        curses.curs_set(0)
    except Exception:
        pass
    scr.keypad(True)
    scr.timeout(80)
    curses.start_color()
    try:
        curses.use_default_colors()
    except Exception:
        pass

    def pair(n, fg):
        try:
            curses.init_pair(n, fg, -1)
        except Exception:
            pass
    for i, c in enumerate([curses.COLOR_CYAN, curses.COLOR_WHITE, curses.COLOR_GREEN, curses.COLOR_YELLOW, curses.COLOR_MAGENTA]):
        pair(i + 1, c)
    for i, c in enumerate([curses.COLOR_RED, curses.COLOR_BLUE, curses.COLOR_CYAN, curses.COLOR_GREEN, curses.COLOR_MAGENTA, curses.COLOR_YELLOW]):
        pair(i + 10, c)
        pair(i + 20, c)
    init_neon()                                       # the colours of the player box (256 colours when the terminal has them)
    set_mouse(UI["mouse"])

    buf, buf_t = "", 0.0
    last_anim_time = time.time()
    try:
        while not E.exit_flag:
            draw_ui(scr)
            scr.refresh()
            tick += 1
            if buf and time.time() - buf_t > 0.8:
                buf = ""
            try:
                ch = scr.getch()
            except Exception:
                continue
            if ch == -1:
                continue
            if ch == curses.KEY_RESIZE:
                scr.clear()
                continue
            if ch == curses.KEY_MOUSE:
                try:
                    _id, mx, my, _z, bstate = curses.getmouse()
                except Exception:
                    continue
                if not E.is_searching and on_mouse(my, mx, bstate):
                    break
                continue
            if E.is_searching:
                if ch in (27, 10, 13, curses.KEY_ENTER):
                    E.is_searching = False
                elif ch in (curses.KEY_BACKSPACE, 127, 8):
                    E.search_query = E.search_query[:-1]
                    E.update_search()
                elif 32 <= ch <= 126:
                    E.search_query += chr(ch)
                    E.update_search()
                continue
            n = len(E.songs)
            if ch == curses.KEY_UP:
                if E.ui_mode == 'playlist' and E.selected_idx > 0:
                    E.selected_idx -= 1
                elif E.ui_mode == 'lyrics' and E.lyrics_scroll > 0:
                    E.lyrics_scroll -= 1
                    E.last_scroll_time = time.time()
                continue
            if ch == curses.KEY_DOWN:
                if E.ui_mode == 'playlist' and E.selected_idx < n - 1:
                    E.selected_idx += 1
                elif E.ui_mode == 'lyrics' and E.lyrics_scroll < max(0, len(E.current_lyrics) - 1):
                    E.lyrics_scroll += 1
                    E.last_scroll_time = time.time()
                continue
            if ch == curses.KEY_PPAGE:
                E.selected_idx = max(0, E.selected_idx - 8)
                continue
            if ch == curses.KEY_NPAGE:
                E.selected_idx = min(max(0, n - 1), E.selected_idx + 8)
                continue
            if ch == curses.KEY_LEFT:
                E.seek(E.get_position() - 10)
                continue
            if ch == curses.KEY_RIGHT:
                E.seek(E.get_position() + 10)
                continue
            if ch in (10, 13, curses.KEY_ENTER):
                if E.ui_mode == 'playlist' and E.songs:
                    E.play_song(E.songs[E.selected_idx])
                buf = ""
                continue
            if ch == 32:
                E.toggle_play()
                continue
            if 32 <= ch <= 126:
                buf += chr(ch)
                buf_t = time.time()
                low = buf.lower()
                if low == "7xz" and E.AVAILABLE_ENGINES:
                    E.ACTIVE_ENGINE_IDX = (E.ACTIVE_ENGINE_IDX + 1) % len(E.AVAILABLE_ENGINES)
                    buf = ""
                    continue
                if low == "7m":                              # mouse / touch on or off (off: the terminal can select text again)
                    buf = ""
                    set_mouse(not UI["mouse"])
                    E.info("Mouse: " + ("ON" if UI["mouse"] else "OFF"))
                    continue
                if low == "7y":                              # back to the window (GUI): the same song, the same second
                    buf = ""
                    if go_gui():
                        break
                    continue
                if low in ("4a", "x3", "1b", "2e"):
                    if low == "4a":
                        E.aura_mode = not E.aura_mode
                    elif low == "x3":
                        E.x3_vis = not E.x3_vis
                    elif low == "1b":
                        current_anim_idx, last_anim_time = (current_anim_idx + 1) % TOTAL_ANIMATIONS, time.time()
                    else:
                        E.anim_enabled = not E.anim_enabled
                    E.save_settings()
                    buf = ""
                    continue
                if len(buf) != 1:
                    continue
                c = low
                if c == 'q':
                    break
                elif c == 'w' and E.ui_mode == 'playlist' and E.songs:
                    E.play_song(E.songs[E.selected_idx])
                elif c == 'f':
                    E.toggle_play()
                elif c in ('v', '/'):
                    E.is_searching, E.search_query = True, ""
                    E.update_search()
                elif c == 'p' and E.playing_song_name:
                    E.step(-1)
                elif c == 'n' and E.playing_song_name:
                    E.step(1)
                elif c == 'm':
                    E.play_mode = (E.play_mode + 1) % 5
                    E.save_settings()
                elif c == 'r':
                    E.deep_reset()
                    E.update_search()
                elif c == 'l' and E.ui_mode == 'playlist' and E.songs:
                    E.toggle_favorite(E.songs[E.selected_idx])
                elif c == 'z':
                    E.ui_mode = 'playlist' if E.ui_mode == 'lyrics' else 'lyrics'
                    E.last_scroll_time = 0.0
                elif c == 'c':
                    E.ui_mode = 'playlist' if E.ui_mode == 'visualizer' else 'visualizer'
                elif c == 'x':
                    i = E.SUPPORTED_LANGS.index(E.current_lang) if E.current_lang in E.SUPPORTED_LANGS else 0
                    E.current_lang = E.SUPPORTED_LANGS[(i + 1) % len(E.SUPPORTED_LANGS)]
                    E.save_settings()
                elif c == 'a':
                    E.auto_dj = not E.auto_dj
                    E.save_settings()
                elif c in ('+', '='):
                    E.change_volume(5)
                elif c == '-':
                    E.change_volume(-5)
                elif c == 's':
                    E.scan_library_async()
                elif c == 'g':                               # lyric translation on / off (rofpalys_lyrictrans.py)
                    E.lyric_translate = not E.lyric_translate
                    E.save_settings()
                    if E.lyric_translate:
                        try:
                            import rofpalys_lyrictrans as LT
                            LT.MGR.forget()
                        except Exception:
                            pass
                    _TR["sig"] = None
                    E.info(E.t('tr_on' if E.lyric_translate else 'tr_off'))
                elif c == 'e':                               # effects: normal -> bass -> vocal -> treble -> lofi -> slowed -> nightcore
                    E.fx_apply(preset=FX.PRESETS[(FX.PRESETS.index(FX.preset) + 1) % len(FX.PRESETS)])
                elif c == 'u' and E.ui_mode == 'playlist' and E.songs:
                    E.queue_add([E.songs[E.selected_idx]])      # add the selected song to Up next
                elif c == 'b':
                    E.ab_mark()                              # A-B repeat: set A, set B, clear
                elif c == 't':                               # sleep timer: off -> 15 -> 30 -> 45 -> 60 -> 120 minutes -> off
                    m = SL.cycle_preset()
                    E.info((E.t('sleep_on') % (I18N.tr("%d min") % m)) if m else E.t('sleep_off'))
                elif c == 'y':
                    curses.endwin()
                    print("\n=== DOWNLOAD AUDIO (yt-dlp) ===")
                    try:
                        url = input("URL: ").strip()
                    except (EOFError, KeyboardInterrupt):
                        url = ""
                    if url:
                        threading.Thread(target=E.download_and_play_yt, args=(url,), daemon=True).start()
                    scr.clear()
                    scr.refresh()
                    try:
                        curses.curs_set(0)
                    except Exception:
                        pass
                    scr.keypad(True)
    finally:
        AL.stop()
        CT.stop_server()
        E.shutdown()


def run(paths=None, yt=None):
    if not E.AVAILABLE_ENGINES:
        print("WARNING: no audio player found. Install mpv and the rest with:  rofpalys install      (by hand: pkg install mpv  |  sudo apt install mpv  |  sudo dnf install mpv  |  sudo pacman -S mpv)")
        print("The playlist and lyrics still work, but nothing will play.  (rofpalys doctor)")
        time.sleep(2)
    try:
        curses.wrapper(_main, list(paths or []), yt)
    except KeyboardInterrupt:
        E.shutdown()
    except Exception as e:
        E.shutdown()
        print("\nUnexpected error: %s\nThe program has stopped safely." % e)
        sys.exit(1)


if __name__ == "__main__":
    run(lib.resolve_inputs(sys.argv[1:])[0])

# END-OF-FILE rofpalys_tui.py

