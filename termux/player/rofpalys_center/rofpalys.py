#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Rofpalys - main launcher. File name here: rofpalys.py  (so phones can download/open it)
# Install it as:  cp rofpalys.py $PREFIX/bin/rofpalys
#
# Copyright (C) 2026 rofpalys-nagiryu
#
# This program is free software: you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without
# even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details. You should have received a copy of the GNU General Public
# License along with this program. If not, see <https://www.gnu.org/licenses/>.
"""Rofpalys launcher = the PARENT file. It finds every other file, checks that none was cut off, installs them and starts the program.

  rofpalys.py                 this file  (installed as the command  rofpalys)
  CORE FILES (required)       rofpalys_library / _sleep / _lyrics / _CyroKayAI_* (9 files, below) / _queue / _effects / _spectrum / _stats / _playlists / _alarm /
                              _control / _engine / _media / _tui / _gui_base / _gui   .py       -> the list is MODULES below
  THE LYRIC BRAIN (CyroKayAI 4)  rofpalys_CyroKayAI_lyric.py  = the conductor: creator check, internet check, fitting every line to the real voice, 🎶 / 🎵 markers
                              _ears (listening: voice / melody / notes / tempo)   _text (syllables, silences, word times)   _learn (teaches a voice
                              detector on the song itself)   _memory (what it learned from your songs and corrections)   _turbo (all processor cores)
                              _clock (steady song clock + Spotify-style scroll maths)   _view (the Tk screen that draws the live lyrics)
                              _providers (where the lyrics come from: MUSIXMATCH is the standard and, by default, the only source;  rofpalys lyrics source all  adds
                              syncedlyrics, lrcdl, lyriq, librelyrics and the built-in LRCLIB / YouTube / lyrics.ovh, each judged by the audio fit)
                              _warp (the lyrics FOLLOW THE RECORDING: one shift + a slower / faster clock for the whole song: 5:25 lyrics on a 5:30 recording, the voice
                              coming in at 0:10 where the first line says 0:05; and when the audio is unclear the first line still goes onto the first singing).
                              rofpalys_lyrics.py asks the brain first; this launcher only installs the files and runs  rofpalys lyrics ...
  SUPPORT FILES (optional)    rofpalys_analytics.py (+ _calc, _text) = the statistics recorder and its tamper-evident log, rofpalys_theme.py = the three looks
                              (Classic / Modern / Cyberpunk: colours AND shapes AND type - the whole window is built again when you switch), rofpalys_gui_stats_charts.py
                              = the drawing parts of the Statistics page (a menu item in the sidebar, under Now Playing). Without them the player still starts;
                              it just has no statistics and only the Classic look.  Commands:  rofpalys stats ...   rofpalys theme ...
  FEATURE FILES (optional)    rofpalys_gui_playlists.py, rofpalys_gui_queue.py, rofpalys_gui_stats.py, rofpalys_gui_theme.py, rofpalys_gui_effects.py,
                              rofpalys_gui_sleep.py, rofpalys_gui_lyrics.py ...  and any file YOU add: rofpalys_gui_<name>.py
  NEW IN 5.9 (five features)  rofpalys_gui_palette.py = command palette, Ctrl+K: songs, artists, folders, pages and actions in one box
                              rofpalys_gui_mixes.py   = smart mixes (the "Mix" tab): heavy rotation, on repeat, forgotten favorites, fresh finds, night / morning / daily mix, all-time top
                              rofpalys_gui_rewind.py  = Rewind: your month or year in music (a tab of the Statistics page), export as SVG / HTML / text
                              rofpalys_gui_goals.py   = daily listening goal, goal streak and 19 badges (a tab of the Statistics page)
                              rofpalys_gui_remote.py  = Web Remote: control the player from a browser, with a secret token (off until you turn it on in the "..." menu)
                              rofpalys_insight.py     = the shared reader of the listening history that mixes, Rewind and goals use (optional, like the analytics files)
  THE APP (5.9.1)             the icon launcher lives IN THIS FILE now (it used to be rofpalys_launcher.py + rofpalys_logo.svg + rofpalys_launcher.desktop + install_launcher.sh):
                              rofpalys app = the window with the logo and the GUI / CLI switch;  rofpalys install also puts the icon in the application menu and on the
                              Desktop (Linux and Termux desktops; on Termux the menu entry goes to $PREFIX/share/applications, where the XFCE menu looks);  rofpalys app install
                              shows exactly where everything went;  rofpalys app remove takes it away again.  Those four old files are not needed any more.

NEW IN 5.11 (languages)     the icon opens the GUI at once; [GUI | CLI] under the name ROFPALYS in the window and  7y  in the terminal switch screens and keep the song.
                              ONE language for everything: rofpalys_i18n.py (+ rofpalys_i18n_<id|zh|de|ja|ru>.py, one catalogue each) - English, Indonesian, Chinese,
                              German, Japanese, Russian: window, terminal, statistics, remote page, reports.  Language in the menu or  rofpalys lang CODE  (rofpalys lang check).
                              rofpalys_lyrictrans.py = a translation under every lyric line in the language you chose (machine translation by free online services,
                              needs internet, sends the lyric text to them; switch: the "..." menu / Settings / key G in the terminal; rofpalys lang test CODE).
                              rofpalys_switch.py = the GUI <-> CLI hand-over (song, second, paused or playing).

NEW IN 5.18 (4 folders, 2 servers)   the project is four folders now:  rofpalys_web (the web page + the download place of the apps),  rofpalys_server_1 (the server of phone A),
                            rofpalys_server_2 (the server of phone B: the same program, the 2nd / backup server),  rofpalys_app (the code you put on YOUR GitHub: Android + Windows
                            apps, the workflow that builds them, README.md, the Termux-with-git installer).  Phone A:  rofpalys server 1 --tunnel   phone B:  rofpalys server 2
                            --tunnel   then on one phone  rofpalys server N add ADDRESS-OF-THE-OTHER  KEY  - both on = the songs of both phones, one on = only its own; accounts and
                            profiles are copied between the two. Downloads (APK, Windows, Termux) exist ONLY on the web page and go straight to your GitHub releases; the apps have no
                            download place.   rofpalys web  still works (= rofpalys server 1).   rofpalys apk github  explains the GitHub steps.
                            NO ACCESS CODE any more: people get in only with an ACCOUNT (Gmail or a phone number + password). When somebody makes an account the server sends one notice
                            "your account is now connected to this Gmail / phone number" (rofpalys server N notify email YOU@gmail.com | sms on; nothing is verified, nothing has to be
                            answered). A FIXED public address that stays the same after the server was off and on again:  rofpalys server N link ngrok|cloudflare|own ...
                            The owner makes / resets accounts:  rofpalys server N account add|reset.

NEW IN 5.17 (App Rofpalys)  Rofpalys Web as an APP: Android (APK) and Windows (Rofpalys.exe), accounts, and a clear message when the server is off. The server stays on this phone:
                            rofpalys web --tunnel +apk  turned the "app mode" on (always on since 5.18) - the web page then offers  App Rofpalys [Download]  and people sign in with Gmail or a phone number plus
                            a password of their own (account = the same likes and playlists on every device; the access code is needed once to create an account, --signup open|closed
                            changes that). When the phone / the server is off, the app says: "Sorry, the server is not connected. Rofpalys is still in DEV development ..." and retries.
                            Windows: rofpalys_web/apps/Rofpalys-Windows.zip is built (Go, cross-compiled, no Windows tools). Android: the APK cannot be built by the release itself -
                            rofpalys apk build (SDK tools) or rofpalys apk ci (GitHub Actions), then rofpalys apk add Rofpalys.apk.   rofpalys apk status | add | build | ci | remove

NEW IN 5.16 (Rofpalys Web)  the web player: this phone is the SERVER, the music is the website. rofpalys web  starts it; anybody who opens the address and types the access code
                            gets a Spotify-Web-like player (Home, Search, Library, artists, albums, playlists, mixes, full-screen Now Playing with karaoke lyrics, visualizer, 10-band
                            equaliser, crossfade, sleep timer, 3 looks, 6 languages, installable as an app) and the songs STREAM from the phone to that browser - like a phone call.
                            Everything is in the folder  rofpalys_web/  (server/ = Python, only the standard library; static/ = HTML, CSS, JavaScript).  Safe by default: only this
                            phone can reach it until you say --lan, an access code (PIN) is always needed, songs are named by ids, never by paths.  rofpalys web --help
NEW IN 5.15 (lyrics only on Now Playing, new terminal look)  the sliding lyrics no longer show up on Home: they belong to the Now Playing page only. The terminal player has a new neon
                            look (rounded box, gradient logo, pill tabs, gradient progress bar, karaoke lyrics, coloured visualizer, scroll bar) and works with mouse / touch:
                            tap a tab, a song (twice = play), a lyric line, the progress bar, the buttons; wheel scrolls.  7m  turns mouse / touch off and on.
NEW IN 5.14 (one install)   ONE command does everything:  rofpalys install   - it looks at the system (Termux, Ubuntu, Linux Mint, Debian, Fedora, Arch, Manjaro, Pop!_OS,
                              Zorin, openSUSE, elementary, Kali, MX, EndeavourOS, Rocky, Linux Lite ... by /etc/os-release and the package manager that is there) and installs
                              what is missing: python tkinter, mpv, ffmpeg, yt-dlp, pip, numpy (Termux also termux-api) with pkg / apt / dnf / pacman / zypper / apk / xbps / brew,
                              then the files, the command (and ~/.local/bin in PATH), the app icon and the lyric downloaders (rofpalys lyrics providers install is part of it).
                              First time, from the unpacked folder:  sh rofpalys install   (the helper next to rofpalys_center/ finds / installs Python 3.8+); afterwards
                              plain  rofpalys install .  --dry-run only shows the commands.  Since 5.17 the logo is the swirl (rofpalys_logo.py): the
                              menu / Desktop icon (SVG + PNG 48 / 128 / 256), the window icon and the logo of the sidebar; your own SVG:  ~/.config/rofpalys/logo.svg.

NEW IN 5.13 (Spotify-like)  the library is a set of pages: chips Home | Songs | Mix | Artists | Playlists | Favorites; Songs / Mix / Artists / Playlists are square cards; an artist
                              opens an artist page (popular songs, albums, "Appears on"); a playlist page with a photo, "Add to this playlist" (search, recommended songs),
                              "Save in" and "Name your playlist".  Sidebar: Home, Favorites, Visualizer, Queue, Now Playing, Statistics, Settings (it folds to icons).
                              The "..." button is gone: everything is in the Settings page (Playback, Sound, Library, Lyrics, Appearance, Language, Tools, Data, About).
                              Home has Made for you / Suggested / Most played / Recently added and a footer.  Now Playing: a three-dot menu (Add to playlist, Add to Queue,
                              Open Queue, Open album, View artist), a bigger square cover.  Sound Studio (the equalizer button): knobs for bass / treble / gain, 5 band
                              equalizer, speed, pitch, reverb, stereo width, 8D, 11 voice characters (robot, man, woman, child, monster, alien, ghost, radio, megaphone,
                              underwater), presets; rofpalys ctl fx|voice|bass|treble|pitch|width|8d.  Only music in Termux's own storage is scanned (Settings > Library).
                              Modern is the default look.  rofpalys install lyric = one command for all the lyric downloaders.
                              rofpalys_gui_browse.py (pages) / _dialogs.py (dialogs, sheets) / _settings.py (the Settings page) are new feature files.

NEW IN 5.12 (home page)     the Home tab of the library is a page of cards now: banner "Welcome to RofPalys" with Play Now, Now Playing card, Quick Access (play, liked songs,
                              playlists, top charts), Recently Played, Your Playlists, Top Artists.  Three layouts - Dashboard / Showcase / List (the old list) -
                              from the Look window (F6), Settings, the "..." menu or key F8.  Colours, corners and type stay those of Classic / Modern / Cyberpunk.
                              rofpalys_gui_home.py = the page;  the tabs of the library got icons in the looks that show icons.

THE FOLDER TREE (5.10)      the files can lie flat in one folder (as before) or in the tidy tree below; the launcher finds them either way, checks them, and installs
                              them flat into the program folder.  rofpalys organize  builds the tree from the loose files (copies; --move removes the loose copies).
                                anrofty_rofpalys/
                                  rofpalys_center/            rofpalys.py  (this file: the parent)
                                  rofpalys_system/            rofpalys_control, _engine, _tui, _lyrics, _insight, _switch, _lyrictrans
                                  rofpalys_gui_center/        rofpalys_gui, rofpalys_gui_base
                                  rofpalys_gui_system/        rofpalys_gui_<name>: effects, lyrics, lyricview, playlists, queue, sleep, stats, stats_charts, template,
                                                              theme, palette, mixes, rewind, goals, remote ... and every feature file you add
                                  cyrokayAI/                  rofpalys_CyroKayAI_<name>: clock, ears, learn, lyric, memory, providers, text, turbo, view, warp
                                  rofpalys_analytics/         rofpalys_analytics, _analytics_calc, _analytics_text
                                  rofpalys_language/          rofpalys_i18n, rofpalys_i18n_id / _zh / _de / _ja / _ru  (the catalogues)
                                  rofpalys_additional_media/  alarm, effects, library, media, playlists, queue, sleep, spectrum, stats, theme
                              A file that is not in the table goes by its name (rofpalys_gui_* -> rofpalys_gui_system, rofpalys_CyroKayAI_* -> cyrokayAI, ...). New folders
                              and files are fine: the launcher looks in every sub-folder of the tree.

Add a feature = add one file:  copy rofpalys_gui_template.py to rofpalys_gui_<name>.py (in rofpalys_gui_system/ or next to this file), edit it, then  rofpalys install.
Nothing else has to change: the launcher discovers the file, checks it (its last line must be  # END-OF-FILE <its name>), installs it, and the
GUI loads it by itself.  List everything with  rofpalys features ,  check completeness with  rofpalys verify .
"""
import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import time
import urllib.request

VERSION = "5.21.0"
REPO_RAW = "https://raw.githubusercontent.com/rofpalys-nagiryu/rofpalys-/main/"
SELF = os.path.realpath(__file__)
MODULES = ("rofpalys_library.py", "rofpalys_sleep.py", "rofpalys_lyrics.py", "rofpalys_CyroKayAI_ears.py", "rofpalys_CyroKayAI_text.py", "rofpalys_CyroKayAI_turbo.py", "rofpalys_CyroKayAI_memory.py", "rofpalys_CyroKayAI_providers.py", "rofpalys_CyroKayAI_warp.py",
           "rofpalys_CyroKayAI_learn.py", "rofpalys_CyroKayAI_clock.py", "rofpalys_CyroKayAI_view.py", "rofpalys_CyroKayAI_lyric.py", "rofpalys_queue.py", "rofpalys_effects.py", "rofpalys_spectrum.py", "rofpalys_stats.py",
           "rofpalys_playlists.py", "rofpalys_alarm.py", "rofpalys_control.py", "rofpalys_engine.py", "rofpalys_media.py", "rofpalys_tui.py", "rofpalys_i18n.py", "rofpalys_switch.py",
           "rofpalys_gui_base.py", "rofpalys_gui.py")        # REQUIRED files. Any other rofpalys_*.py (e.g. rofpalys_gui_playlists.py) is a feature file: found, checked and installed by itself
SUPPORT = ("rofpalys_theme.py", "rofpalys_analytics.py", "rofpalys_analytics_calc.py", "rofpalys_analytics_text.py", "rofpalys_gui_stats_charts.py", "rofpalys_insight.py",
           "rofpalys_i18n_id.py", "rofpalys_i18n_zh.py", "rofpalys_i18n_de.py", "rofpalys_i18n_ja.py", "rofpalys_i18n_ru.py", "rofpalys_lyrictrans.py", "rofpalys_logo.py")      # optional: the player starts without them (a missing language file = that language shows English)
HOME = os.path.expanduser("~")
PREFIX = os.environ.get("PREFIX", "")
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.txt"
HELP = """Rofpalys %s - music player for Termux, Linux, macOS and Windows   (GPL-3.0-or-later)

  rofpalys                      terminal UI (whole library)
  rofpalys FILE|FOLDER|M3U ...  play songs from ANYWHERE (they join the list)
  rofpalys gui [FILE ...]       graphical UI with cover art, video and lyrics (needs a display; Termux: python-tkinter + X11/VNC)
  rofpalys app [--mode gui|cli] [--now]   the app window with the Rofpalys logo: choose GUI or CLI and start (--now starts at once, no window)
                                the app ICON opens the window player (GUI) at once; its right-click menu has GUI, CLI and the chooser.  GUI: the [GUI | CLI] buttons under the
                                name ROFPALYS switch to the terminal; terminal: type 7y to come back - the song carries on at the same second
  rofpalys app install|remove   put the Rofpalys icon in the application menu and on the Desktop / take it away (rofpalys install does it too; Linux)
  rofpalys server 1|2 [--lan] [--tunnel] [--daemon]   the SERVER of phone A (1) or phone B (2): the web page, the player, the apps' connection (sign in with an account).
                                --lan = Wi-Fi, --tunnel = a public https address, --daemon = in the background;  rofpalys server N status | stop | --help
  rofpalys server N account list|add|reset|delete   the accounts (people sign in with Gmail / a phone number + password; there is NO access code)
  rofpalys server N notify email YOU@gmail.com | sms on      the message "your account is now connected to this Gmail / phone number" (Gmail app password; SMS = this phone's SIM)
  rofpalys server N link ngrok|cloudflare|own ...            a FIXED public address: the same link after the server was off and on again
  (rofpalys web = the old name of server 1; +apk is not needed any more: accounts and the app connection are always on)
  rofpalys server N add ADDRESS [KEY]   two phones: put the address of the other server in this one - with both on, the songs of BOTH phones are shown together
  rofpalys server N key | servers | remove | github USER/REPO      the link key / the two servers / forget the other / your GitHub (download buttons of the web page)
  rofpalys apk [status|github|add FILE|build [android|windows]|remove android|windows]   the apps: built on YOUR GitHub from the folder rofpalys_app (rofpalys apk github)
  rofpalys media [reset]        show / delete the downloaded cover art and video cache
  rofpalys scan                 scan home + phone storage and print what was found
  rofpalys yt URL               download audio with yt-dlp and play it
  rofpalys doctor               check players, storage access, tools; suggests fixes
  rofpalys integrate            Termux: share a song/link from any app -> plays here; shortcuts for the Termux:Widget
  rofpalys ctl COMMAND          steer the running player: next, prev, toggle, vol +5, seek +10, sleep 30, queue FILE, fx slowed, lyrics sync ...   (rofpalys ctl help)
  rofpalys lyrics FILE ...      CyroKayAI: who made it -> internet -> listen -> fetch from Musixmatch -> force the lyrics onto the real recording (🎶 / 🎵 for the melody)
  rofpalys lyrics melody|analyze|timeline|cut|all|bench|learn|forget|view|source|providers|reset|selftest   (rofpalys lyrics help)
  rofpalys lyrics source [musixmatch|all]   MUSIXMATCH is the standard (default: the only source); "all" also asks the other downloaders + LRCLIB / YouTube / lyrics.ovh
  rofpalys lyrics providers     the downloaders behind it: musixmatch -> syncedlyrics -> lrcdl -> lyriq -> librelyrics (+ the built-in safety net in "all" mode);
                                installing them is part of  rofpalys install  now (the old  providers install  still works)
  rofpalys now [--json]         what is playing right now
  rofpalys stats [PAGE]         statistics in the terminal: overview, songs, artists, days, hours, heatmap, log, records, quality, verify, export ...   (rofpalys stats help)
  rofpalys lang [CODE]          the language of EVERYTHING (window, terminal, statistics, lyric translation): en id zh de ja ru;  rofpalys lang check | lang test [CODE]
  rofpalys theme [NAME]         the look: classic (brown) | modern | cyberpunk - an open window follows at once (F6 in the window switches too)
  rofpalys daemon               player without a window: notification buttons, alarms and ctl keep working in the background
  rofpalys install [--yes]      EVERYTHING in one command: the system packages for YOUR system (Termux pkg, apt, dnf, pacman, zypper ...: tkinter, mpv, ffmpeg, yt-dlp, pip,
                                numpy), the files, the command in PATH, the app icon, and the lyric downloaders (syncedlyrics = Musixmatch, lrcdl, lyriq, librelyrics).
                                --dry-run shows the system commands only;  --no-system | --no-python | --no-lyric skip a part
  rofpalys install lyric        only the lyric downloaders (they are part of  rofpalys install  too)   (also: install lyrics)
  rofpalys organize [FOLDER] [--move]   put the loose rofpalys_*.py files into the tidy tree  FOLDER/anrofty_rofpalys/<group>/  (copies; --move removes the loose copies)
  rofpalys verify               check that every installed file is complete (finds a paste that was cut off)
  rofpalys features             list the core files and the feature files (rofpalys_gui_<name>.py) and which are on
  rofpalys reset [-y] [--keep-favorites] [--keep-stats]   DEEP reset: delete everything Rofpalys stored (settings, favorites, lyrics + CyroKayAI measurements, caches, statistics history...); never your songs
  rofpalys update               fetch the newest files from GitHub
  rofpalys --license | --version | --help
""" % VERSION


def libdir():
    """Where the 4 module files live: next to this file, $ROFPALYS_HOME, $PREFIX/lib/rofpalys, ~/.local/share/rofpalys."""
    cands = [os.environ.get("ROFPALYS_HOME"), os.path.dirname(SELF), os.path.join(PREFIX, "lib", "rofpalys") if PREFIX else None,
             os.path.join(HOME, ".local", "share", "rofpalys")]
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "rofpalys_engine.py")):
            return c
    return None


def install_dir():
    if PREFIX and os.access(os.path.join(PREFIX, "lib"), os.W_OK):
        return os.path.join(PREFIX, "lib", "rofpalys")
    return os.path.join(HOME, ".local", "share", "rofpalys")


def make_executable(path):
    try:
        mode = os.stat(path).st_mode
        if (mode & 0o111) != 0o111:
            os.chmod(path, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            return True
    except OSError:
        pass
    return False


def fix_permissions(d):
    """The equivalent of: chmod +x $PREFIX/bin/rofpalys  and the module files. Runs on every start (cheap)."""
    changed = [p for p in [SELF] + ([os.path.join(d, m) for m in MODULES] if d else []) if os.path.isfile(p) and make_executable(p)]
    if changed and "--quiet" not in sys.argv:
        print("[rofpalys] permissions set (chmod +x): " + ", ".join(os.path.basename(p) for p in changed))


def fetch(name, timeout=25):
    req = urllib.request.Request(REPO_RAW + name, headers={"User-Agent": "Rofpalys-updater/" + VERSION})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------ automatic install: finds the downloaded / pasted files and puts them in place
def bin_path():
    b = os.path.join(PREFIX, "bin") if PREFIX else ""
    if b and os.path.isdir(b) and os.access(b, os.W_OK):
        return os.path.join(b, "rofpalys")
    return os.path.join(HOME, ".local", "bin", "rofpalys")


def is_installed():
    return os.path.realpath(SELF) == os.path.realpath(bin_path())


_NAME = re.compile(r"^(rofpalys(?:_[A-Za-z0-9_]*[A-Za-z0-9])?)(?:[ _-]?\(\d+\))?\.py$")        # rofpalys.py, rofpalys_<anything>.py (capitals allowed: rofpalys_CyroKayAI_lyric.py), and copies like "name (1).py"

# MANIFEST-BEGIN (written by the release script: lines, bytes, sha256[:16] of each module of this release)
MANIFEST = {
    'rofpalys_CyroKayAI_clock.py': (360, 17645, '656b01e37d271021'),
    'rofpalys_CyroKayAI_ears.py': (663, 29052, '69a108b304c2d9c2'),
    'rofpalys_CyroKayAI_learn.py': (327, 17038, 'b1edc1129a4480e5'),
    'rofpalys_CyroKayAI_lyric.py': (1746, 92805, 'c880cc1d3665ae60'),
    'rofpalys_CyroKayAI_memory.py': (261, 10439, 'aefeaa07c9b2a724'),
    'rofpalys_CyroKayAI_providers.py': (1061, 52242, 'b5fd3faa8aab84dc'),
    'rofpalys_CyroKayAI_text.py': (109, 5352, 'ffbe6e488ca586fb'),
    'rofpalys_CyroKayAI_turbo.py': (193, 7470, 'f9dd515600691675'),
    'rofpalys_CyroKayAI_view.py': (421, 20503, 'f023a0924efcf347'),
    'rofpalys_CyroKayAI_warp.py': (126, 7507, 'fb6b411a2c8b85d3'),
    'rofpalys_alarm.py': (140, 4421, 'c8a0cdb6444d9807'),
    'rofpalys_analytics.py': (1471, 66986, '637fa3070dbdd3a9'),
    'rofpalys_analytics_calc.py': (644, 28716, '1b31b645f7a9ecc6'),
    'rofpalys_analytics_text.py': (473, 30456, '9788c4d9cd58e3e5'),
    'rofpalys_control.py': (386, 16015, 'a0a679011a266b68'),
    'rofpalys_effects.py': (291, 12739, '97ae3ea27c4e8df7'),
    'rofpalys_engine.py': (1297, 54335, '585f70846526db12'),
    'rofpalys_gui.py': (2046, 96247, '8a53d3ae47c698c8'),
    'rofpalys_gui_base.py': (1121, 68055, 'be0afc1f6e3faf4b'),
    'rofpalys_gui_browse.py': (714, 36385, 'c4a38f3fe4b1cb71'),
    'rofpalys_gui_dialogs.py': (202, 9219, '5867c6c740b7918e'),
    'rofpalys_gui_effects.py': (522, 26177, 'b75be08aeb511138'),
    'rofpalys_gui_goals.py': (386, 20512, 'e5a16dec4ee48788'),
    'rofpalys_gui_home.py': (765, 41752, '9071bf7c490340fb'),
    'rofpalys_gui_lyrics.py': (271, 13693, '126efbdbc1fe4a15'),
    'rofpalys_gui_lyricview.py': (350, 14981, 'da61390566429290'),
    'rofpalys_gui_mixes.py': (233, 11137, '6d086996b24ba964'),
    'rofpalys_gui_palette.py': (561, 26388, 'b1740f1be06b4cb1'),
    'rofpalys_gui_playlists.py': (598, 25210, '7a2d9bb5a9dc00b5'),
    'rofpalys_gui_queue.py': (133, 4961, 'dec0fe3de8b65a9a'),
    'rofpalys_gui_remote.py': (976, 50566, '9c6676424a2804c7'),
    'rofpalys_gui_rewind.py': (481, 29247, 'e35208c4cacedcfb'),
    'rofpalys_gui_settings.py': (525, 28794, '0aa206f117b181d5'),
    'rofpalys_gui_sleep.py': (233, 12073, 'bdfe9d9a22a407e0'),
    'rofpalys_gui_stats.py': (981, 51111, '8276118daa0c882f'),
    'rofpalys_gui_stats_charts.py': (258, 13415, 'a0f6d5b5fd57bae6'),
    'rofpalys_gui_template.py': (41, 2852, 'e0f6c669a95caf29'),
    'rofpalys_gui_theme.py': (297, 16170, '6fca8bf6229817a0'),
    'rofpalys_i18n.py': (250, 11094, 'd7b7ba7af011ecb8'),
    'rofpalys_i18n_de.py': (855, 53981, 'ca28cfdd7fbe4a59'),
    'rofpalys_i18n_id.py': (855, 51302, '5751a0a569894e28'),
    'rofpalys_i18n_ja.py': (855, 59992, '72e7575bf9ca50c7'),
    'rofpalys_i18n_ru.py': (855, 69951, 'e4b7ac27853a4daf'),
    'rofpalys_i18n_zh.py': (855, 51084, 'e9adfe3cb440ce16'),
    'rofpalys_insight.py': (188, 5848, '14a680502f3e1fea'),
    'rofpalys_library.py': (418, 17898, '52aa722f9a82227b'),
    'rofpalys_logo.py': (430, 23600, 'ad3572c93434c500'),
    'rofpalys_lyrics.py': (466, 19752, '8305cfa3756aebd1'),
    'rofpalys_lyrictrans.py': (461, 18466, 'b3d80c8b6012dbc8'),
    'rofpalys_media.py': (775, 27335, 'c5f7150bf1223a97'),
    'rofpalys_playlists.py': (276, 7986, 'de02c171959ae128'),
    'rofpalys_queue.py': (88, 2404, 'eda3a36ef052db1a'),
    'rofpalys_sleep.py': (228, 9812, 'd97ce01c93cd0e44'),
    'rofpalys_spectrum.py': (140, 4719, '36bcf8e6d9634dd3'),
    'rofpalys_stats.py': (128, 4436, '081c18568fa4b7b7'),
    'rofpalys_switch.py': (165, 7081, '50e965c00cfb3d44'),
    'rofpalys_theme.py': (532, 26522, 'b8a2e59edc3580bf'),
    'rofpalys_tui.py': (1237, 50870, 'ec034f715b8da502'),
}
# MANIFEST-END
# PROJ-MANIFEST-BEGIN (written by the release script: bytes, sha256[:16] of each file of the folders rofpalys_web / rofpalys_server_1 / _2 / rofpalys_app of this release)
PROJ_MANIFEST = {
    'rofpalys_web': {
        'DEV.md': (29002, 'cb73310546b61105'),
        'README.md': (18576, 'd2f0edc90b17aac2'),
        'downloads.json': (145, 'cfa120df5172f3b0'),
        'static/css/account.css': (12459, '85a570e11adf2fd6'),
        'static/css/aurora.css': (30809, '5a33ff4b332efeed'),
        'static/css/base.css': (21448, 'f1e800c7ed41d795'),
        'static/css/chat.css': (18475, 'b6ccfeff520d3dbe'),
        'static/css/laut.css': (22511, '95fbcb5eff183633'),
        'static/css/nowplaying.css': (24848, 'c4dcaf8510dd33e4'),
        'static/css/perf.css': (1363, '990c42b3df800340'),
        'static/css/settings.css': (13183, '025a788c9ee65643'),
        'static/css/shell.css': (18589, 'b294732cf9ba598e'),
        'static/css/studio.css': (4896, '7041ccdddf2c092f'),
        'static/css/views.css': (35970, '387250ba0e1c8411'),
        'static/i18n/de.json': (37487, '5e097fc8a946dd0d'),
        'static/i18n/en.json': (34303, '7ac93b00c657325d'),
        'static/i18n/id.json': (35046, '344594aca4eb4a6a'),
        'static/i18n/ja.json': (44134, '2c425f79de97f883'),
        'static/i18n/ru.json': (50329, '4d58824486153113'),
        'static/i18n/zh.json': (34511, '5925d264b5601043'),
        'static/img/icon-192.png': (16654, 'b8a03be1d532cc8b'),
        'static/img/icon-512.png': (57763, '168bbb9272281a4f'),
        'static/img/icon-maskable-512.png': (44002, '5df48de493e09ab6'),
        'static/img/icon.svg': (6591, '4ab3979b200673be'),
        'static/img/logo-mark.svg': (6083, '48dd65629368fc56'),
        'static/index.html': (2179, 'd089cb06ef38bff0'),
        'static/js/account.js': (36171, '96a838c5e5aeebe8'),
        'static/js/app.js': (32364, '6e902e7725684462'),
        'static/js/aurora.js': (3467, '5da4095e7a0e67b9'),
        'static/js/chat.js': (37643, '0f11fa5f2024dfc0'),
        'static/js/chatcrypto.js': (13118, '657b101b56726e09'),
        'static/js/core.js': (32860, 'e5f598c29ca63109'),
        'static/js/data.js': (11844, 'c43e16533611ec69'),
        'static/js/fx-worklet.js': (3382, 'a71962f9e9a74b63'),
        'static/js/fx.js': (23507, '06ea716dad2830fd'),
        'static/js/guard.js': (7398, 'f5f8d9a03ebafdff'),
        'static/js/nowplaying.js': (30728, '6b9257a97b475a81'),
        'static/js/player.js': (26085, '6da75ee8777442de'),
        'static/js/rows.js': (12898, 'f48e77c9bed3dfc6'),
        'static/js/settings.js': (26952, '681718fd2a9acb31'),
        'static/js/stats.js': (6589, 'f2d36ee9aa1913bf'),
        'static/js/studio.js': (10149, '7a5457e161ad3af9'),
        'static/js/update.js': (4262, '597dba45b961f82b'),
        'static/js/views.js': (85343, '669b0dd02df87e65'),
        'static/manifest.webmanifest': (693, '0bf74f23cdbd1cb1'),
        'static/sw.js': (2015, '4717ac767eef7da7'),
    },
    'rofpalys_server_1': {
        'README.md': (3094, '555d76630eba2d26'),
        'rofpalys_web_accounts.py': (28050, '27baf50eb308356f'),
        'rofpalys_web_apps.py': (4701, 'a1c1b1e942b81d5c'),
        'rofpalys_web_auth.py': (5890, 'e7b8aafa2dcf205a'),
        'rofpalys_web_chat.py': (24012, 'e21e6798d4e608de'),
        'rofpalys_web_config.py': (5853, '2ee8b4ff9383548d'),
        'rofpalys_web_downloads.py': (3475, 'c15c88052794cd11'),
        'rofpalys_web_fleet.py': (31485, '1d4b318886a38842'),
        'rofpalys_web_library.py': (14918, '74a5880f76de8418'),
        'rofpalys_web_lyrics.py': (6839, '95cee666c679652d'),
        'rofpalys_web_notify.py': (18629, 'd9141516b4d5595a'),
        'rofpalys_web_profile.py': (18395, '69132a9be2686c9a'),
        'rofpalys_web_publish.py': (20924, '6d6c869e469786a1'),
        'rofpalys_web_role.py': (754, '8e5ce5b00d8daf74'),
        'rofpalys_web_server.py': (120232, '8f2ad2f5ab02f2f1'),
        'rofpalys_web_stream.py': (16074, 'a8ae358781a94b04'),
        'rofpalys_web_update.py': (12366, '2b27f8681dfd55cc'),
        'rofpalys_web_vault.py': (16234, '639e54db91aaa779'),
    },
    'rofpalys_server_2': {
        'README.md': (3204, '460b223a72cb1848'),
        'rofpalys_web_accounts.py': (28050, '27baf50eb308356f'),
        'rofpalys_web_apps.py': (4701, 'a1c1b1e942b81d5c'),
        'rofpalys_web_auth.py': (5890, 'e7b8aafa2dcf205a'),
        'rofpalys_web_chat.py': (24012, 'e21e6798d4e608de'),
        'rofpalys_web_config.py': (5853, '2ee8b4ff9383548d'),
        'rofpalys_web_downloads.py': (3475, 'c15c88052794cd11'),
        'rofpalys_web_fleet.py': (31485, '1d4b318886a38842'),
        'rofpalys_web_library.py': (14918, '74a5880f76de8418'),
        'rofpalys_web_lyrics.py': (6839, '95cee666c679652d'),
        'rofpalys_web_notify.py': (18629, 'd9141516b4d5595a'),
        'rofpalys_web_profile.py': (18395, '69132a9be2686c9a'),
        'rofpalys_web_publish.py': (20924, '6d6c869e469786a1'),
        'rofpalys_web_role.py': (754, 'bc6fcba8b26012bd'),
        'rofpalys_web_server.py': (120232, '8f2ad2f5ab02f2f1'),
        'rofpalys_web_stream.py': (16074, 'a8ae358781a94b04'),
        'rofpalys_web_update.py': (12366, '2b27f8681dfd55cc'),
        'rofpalys_web_vault.py': (16234, '639e54db91aaa779'),
    },
    'rofpalys_app': {
        '.github/workflows/rofpalys-apps.yml': (10075, '8efa746647c16b33'),
        '.gitignore': (253, '05c16d81fbac5c33'),
        'CHANGELOG.md': (21438, 'f1a0325fba57b4d8'),
        'LICENSE': (35149, '3972dc9744f6499f'),
        'README.id.md': (18709, 'eddaa532ae4eb2e8'),
        'README.md': (20474, '3f92809dab063e5e'),
        'VERSION': (7, '9b0cd9bbea48c948'),
        'android/README.md': (4080, 'f62504aad8d3bc8b'),
        'android/app/build.gradle': (2324, '02c8ecaa0bc2ddf0'),
        'android/app/src/main/AndroidManifest.xml': (4411, 'ac6f6eb58d93a827'),
        'android/app/src/main/java/org/rofpalys/app/App.java': (348, 'f47b9a28d2766009'),
        'android/app/src/main/java/org/rofpalys/app/MainActivity.java': (25308, '46005e646c87dc43'),
        'android/app/src/main/java/org/rofpalys/app/PlaybackService.java': (18339, 'dcfbebc75105e8a6'),
        'android/app/src/main/java/org/rofpalys/app/Problems.java': (3681, '064477ecae7f94b0'),
        'android/app/src/main/res/drawable-hdpi/ic_stat_rofpalys.png': (1278, '64187348927276e4'),
        'android/app/src/main/res/drawable-mdpi/ic_stat_rofpalys.png': (730, 'c3169857a3c6d348'),
        'android/app/src/main/res/drawable-xhdpi/ic_stat_rofpalys.png': (1958, '32759aeabb0315be'),
        'android/app/src/main/res/drawable-xxhdpi/ic_stat_rofpalys.png': (3453, 'a350b8c075cf6eb5'),
        'android/app/src/main/res/drawable-xxxhdpi/ic_stat_rofpalys.png': (4902, 'c1296546d2bb864a'),
        'android/app/src/main/res/drawable/ic_next.xml': (314, '7248bd0606264e2a'),
        'android/app/src/main/res/drawable/ic_pause.xml': (309, 'd8e975d8787ce826'),
        'android/app/src/main/res/drawable/ic_play.xml': (292, '7d01bc499902cbd7'),
        'android/app/src/main/res/drawable/ic_prev.xml': (306, 'a002b81fa5e06463'),
        'android/app/src/main/res/drawable/ic_stat_music.xml': (377, '9c953cac1be6bf8c'),
        'android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml': (245, 'b59b4e195fd504bd'),
        'android/app/src/main/res/mipmap-hdpi/ic_launcher.png': (4754, 'ccc1f1bab03ab543'),
        'android/app/src/main/res/mipmap-hdpi/ic_launcher_fg.png': (8287, '5166118fdebbd7db'),
        'android/app/src/main/res/mipmap-mdpi/ic_launcher.png': (2823, 'ee484fd53c3c92c3'),
        'android/app/src/main/res/mipmap-mdpi/ic_launcher_fg.png': (4997, '10f84b6edddd2510'),
        'android/app/src/main/res/mipmap-xhdpi/ic_launcher.png': (6983, '6d4b5164da999f0e'),
        'android/app/src/main/res/mipmap-xhdpi/ic_launcher_fg.png': (11760, 'abfd9a1fc89cee58'),
        'android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png': (11609, '4b5e5888414775da'),
        'android/app/src/main/res/mipmap-xxhdpi/ic_launcher_fg.png': (19532, '4c5c39cce0970b80'),
        'android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png': (16654, 'b8a03be1d532cc8b'),
        'android/app/src/main/res/mipmap-xxxhdpi/ic_launcher_fg.png': (29064, 'fecc6de5ead76119'),
        'android/app/src/main/res/values/colors.xml': (184, '06a189d626b2612e'),
        'android/app/src/main/res/values/strings.xml': (341, '1f04cb2d890d94ee'),
        'android/app/src/main/res/values/styles.xml': (473, '9b6819dab35870f9'),
        'android/build.gradle': (205, 'd4d7372bae2b8938'),
        'android/build_apk.py': (11507, 'e10ad4d34ff0aaf4'),
        'android/gradle.properties': (107, 'fd3dc84bf51d1748'),
        'android/settings.gradle': (325, 'bd4cd6be72b642ac'),
        'docs/PASANG.id.md': (10165, '01735d4073f857b3'),
        'docs/SERVERS.md': (22259, 'b0910a1b931fb13e'),
        'docs/SETUP.md': (4596, 'e01ec15a6ccd6612'),
        'docs/buku/01-sejarah.md': (7420, '799b4f831b279f8c'),
        'docs/buku/02-tujuan-dan-prinsip.md': (4782, 'e645801d639d0584'),
        'docs/buku/03-cara-kerja.md': (11316, 'd4618da54b74324a'),
        'docs/buku/04-pasang-dan-jalankan.md': (15566, '539c912948cc6797'),
        'docs/buku/05-seri-dan-zip.md': (23144, '14367dba2a5d7d77'),
        'docs/buku/12-tanya-jawab.md': (11018, '8da202b757e91091'),
        'docs/buku/13-glosarium.md': (5330, 'b2ede4ae02565357'),
        'docs/buku/README.md': (4771, '31b60d070edb0cc9'),
        'docs/logo.png': (35450, '29c81ec54c69ccb5'),
        'docs/screenshots/home.jpg': (92769, 'be01e86b283d85d6'),
        'docs/screenshots/phone-home.jpg': (81810, '30b58d995a288dfa'),
        'docs/screenshots/phone-songs.jpg': (74807, '5b995ae92b6ae639'),
        'docs/screenshots/phone-sound-studio.jpg': (77919, 'efeb9c9d62551463'),
        'docs/screenshots/songs.jpg': (89139, '3954cdffdebbc7b9'),
        'docs/screenshots/sound-studio.jpg': (93768, '6fddc4cd39d18fce'),
        'docs/screenshots/welcome.jpg': (49049, '71f0b3fcfd0f6112'),
        'docs/social-preview.png': (71832, 'dc10c98f538175cd'),
        'server.json': (670, '1a349c9125055885'),
        'shell/defaults.js': (289, '7704b2508a3d1dc6'),
        'shell/index.html': (2983, '82232a1eb3a0098f'),
        'shell/logo.svg': (6591, '4ab3979b200673be'),
        'shell/shell.css': (5392, '234ad045e315e3f5'),
        'shell/shell.js': (26129, '6be8063913136165'),
        'termux/README.md': (1437, '66665738e1461e80'),
        'termux/install.sh': (1738, '469d7e588f722fb6'),
        'tools/build_full_zip.py': (5015, 'e609d1ab6cf91de0'),
        'tools/make_icons.py': (5036, '96bfc32b198575b4'),
        'tools/make_keystore.py': (2797, 'b6029026ed081462'),
        'tools/release_notes.py': (4884, '6cd5a10ea0ce149c'),
        'tools/sync_shell.py': (3432, '6a46ab1bb51fbe1c'),
        'windows/browser_other.go': (746, 'b6f49f289d049320'),
        'windows/browser_windows.go': (1797, '4d9ad7f801b7321b'),
        'windows/build_windows.py': (3187, 'abeb9f30cccbbcd8'),
        'windows/dist_src/Install.cmd': (1826, '6aae4425f0b35119'),
        'windows/dist_src/README.txt': (1651, '9ccb1359fb6761cd'),
        'windows/dist_src/Uninstall.cmd': (45, 'f34bc4af38d8daad'),
        'windows/go.mod': (33, '4a97ba0c25e7259c'),
        'windows/main.go': (13406, '4aff901e5eebe443'),
        'windows/res/rofpalys.ico': (44687, '2faa644e8daa2fef'),
        'windows/rofpalys_windows_386.syso': (46110, 'dfd97b9152794557'),
        'windows/rofpalys_windows_amd64.syso': (46110, 'd86e9bca2d096e3a'),
        'windows/rofpalys_windows_arm64.syso': (46110, '0df719d703e54937'),
        'windows/tools/mksyso.py': (6234, 'aa8500e316928bc6'),
    },
}
# PROJ-MANIFEST-END


LEGACY_APP_FILES = ("rofpalys_launcher.py", "rofpalys_logo.svg", "rofpalys_launcher.desktop", "install_launcher.sh")      # the four loose files of the old icon launcher: all inside this file now


# ------------------------------------------------------------------ the tidy folder tree (optional: loose files in one folder work as before)
ROOT_NAME = "anrofty_rofpalys"
ROOT_NAMES = (ROOT_NAME, "anfty_rofpalys")                 # the second spelling is accepted too (it was typed that way in the first sketch of the tree)
LAYOUT = {                                                 # folder -> the files in it; a file that is not listed goes by its name (see folder_of)
    "rofpalys_center": ("rofpalys.py",),
    "rofpalys_system": ("rofpalys_control.py", "rofpalys_engine.py", "rofpalys_tui.py", "rofpalys_lyrics.py", "rofpalys_insight.py", "rofpalys_switch.py", "rofpalys_lyrictrans.py"),
    "rofpalys_gui_center": ("rofpalys_gui.py", "rofpalys_gui_base.py"),
    "rofpalys_gui_system": ("rofpalys_gui_effects.py", "rofpalys_gui_lyrics.py", "rofpalys_gui_lyricview.py", "rofpalys_gui_playlists.py", "rofpalys_gui_queue.py",
                            "rofpalys_gui_sleep.py", "rofpalys_gui_stats.py", "rofpalys_gui_stats_charts.py", "rofpalys_gui_template.py", "rofpalys_gui_theme.py",
                            "rofpalys_gui_palette.py", "rofpalys_gui_mixes.py", "rofpalys_gui_rewind.py", "rofpalys_gui_goals.py", "rofpalys_gui_remote.py", "rofpalys_gui_home.py",
                            "rofpalys_gui_browse.py", "rofpalys_gui_dialogs.py", "rofpalys_gui_settings.py"),
    "cyrokayAI": ("rofpalys_CyroKayAI_clock.py", "rofpalys_CyroKayAI_ears.py", "rofpalys_CyroKayAI_learn.py", "rofpalys_CyroKayAI_lyric.py", "rofpalys_CyroKayAI_memory.py",
                  "rofpalys_CyroKayAI_providers.py", "rofpalys_CyroKayAI_text.py", "rofpalys_CyroKayAI_turbo.py", "rofpalys_CyroKayAI_view.py", "rofpalys_CyroKayAI_warp.py"),
    "rofpalys_analytics": ("rofpalys_analytics.py", "rofpalys_analytics_calc.py", "rofpalys_analytics_text.py"),
    "rofpalys_language": ("rofpalys_i18n.py", "rofpalys_i18n_id.py", "rofpalys_i18n_zh.py", "rofpalys_i18n_de.py", "rofpalys_i18n_ja.py", "rofpalys_i18n_ru.py"),
    "rofpalys_additional_media": ("rofpalys_alarm.py", "rofpalys_effects.py", "rofpalys_library.py", "rofpalys_media.py", "rofpalys_playlists.py", "rofpalys_queue.py",
                                  "rofpalys_sleep.py", "rofpalys_spectrum.py", "rofpalys_stats.py", "rofpalys_theme.py", "rofpalys_logo.py"),
}


def folder_of(name):
    """The folder of the tree a file belongs in."""
    for folder, files in LAYOUT.items():
        if name in files:
            return folder
    low = name.lower()
    if low.startswith("rofpalys_cyrokayai_"):
        return "cyrokayAI"
    if low.startswith("rofpalys_analytics"):
        return "rofpalys_analytics"
    if low.startswith("rofpalys_i18n"):
        return "rofpalys_language"
    if low.startswith("rofpalys_gui_"):
        return "rofpalys_gui_system"
    return "rofpalys_system"


def search_dirs():
    """The folders where downloaded / pasted files are looked for (real paths, no duplicates, only those that exist)."""
    dirs = [os.path.dirname(SELF), os.getcwd(), HOME, os.path.join(HOME, "storage", "downloads"), os.path.join(HOME, "storage", "shared", "Download"),
            os.path.join(HOME, "Downloads")]
    seen, out = set(), []
    for d in dirs:
        d = os.path.realpath(d)
        if d not in seen and os.path.isdir(d):
            seen.add(d)
            out.append(d)
    return out


def project_roots():
    """The folder trees (anrofty_rofpalys/ ...) that can be seen from where files are looked for: the one this file lies in, and any in the search folders."""
    roots, seen = [], set()

    def add(r):
        r = os.path.realpath(r)
        if r not in seen and os.path.isdir(r):
            seen.add(r)
            roots.append(r)
    for d in search_dirs():
        cur = d
        for _ in range(4):                                                  # inside the tree: .../anrofty_rofpalys/rofpalys_center
            b = os.path.basename(cur)
            if b in ROOT_NAMES or b in LAYOUT:
                add(cur if b in ROOT_NAMES else os.path.dirname(cur))
                break
            up = os.path.dirname(cur)
            if up == cur:
                break
            cur = up
        try:
            entries = sorted(os.listdir(d))
        except OSError:
            continue
        for e in entries:                                                   # a tree next to the loose files (any name for the root folder)
            p = os.path.join(d, e)
            if e in ROOT_NAMES or os.path.isdir(os.path.join(p, "rofpalys_center")):
                add(p)
            elif "rofpalys" in e.lower() or "anrofty" in e.lower():         # an unpacked zip often has a wrapper folder around the tree
                try:
                    for c in sorted(os.listdir(p)):
                        if c in ROOT_NAMES or os.path.isdir(os.path.join(p, c, "rofpalys_center")):
                            add(os.path.join(p, c))
                except OSError:
                    pass
    return roots


def source_dirs():
    """search_dirs() plus every folder of the trees found (the root and each sub-folder: new folders are fine)."""
    out, seen = [], set()

    def add(d):
        d = os.path.realpath(d)
        if d not in seen and os.path.isdir(d):
            seen.add(d)
            out.append(d)
    for d in search_dirs():
        add(d)
    for r in project_roots():
        add(r)
        try:
            subs = sorted(os.listdir(r))
        except OSError:
            continue
        for sdir in subs:
            if not sdir.startswith("."):
                add(os.path.join(r, sdir))
    return out


def legacy_app_files():
    """Old launcher files lying around (they are not used any more) - [path, ...]."""
    out = []
    for d in search_dirs():
        try:
            out += [os.path.join(d, f) for f in sorted(os.listdir(d)) if re.sub(r"[ _-]?\(\d+\)(?=\.)", "", f) in LEGACY_APP_FILES]
        except OSError:
            pass
    return out


def find_sources():
    """{'rofpalys_gui.py': [(mtime, path), ...newest first]} - every copy found next to this script, in the current folder, home and Downloads, and in the folder tree."""
    found = {}
    for d in source_dirs():
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for f in names:
            m = _NAME.match(f)
            if not m or (m.group(1) + ".py") in LEGACY_APP_FILES:        # rofpalys_launcher.py is part of this file now: never treated as a feature file
                continue
            path = os.path.join(d, f)
            try:
                mt = os.path.getmtime(path)
            except OSError:
                continue
            found.setdefault(m.group(1) + ".py", []).append((mt, path))
    for k in found:
        found[k].sort(reverse=True)
    return found


def inspect(path, name):
    """('ok' | 'modified' | 'cut' | 'broken', explanation).
    cut = the file stops early (typical when a long paste into nano is cut off) - it may still be valid Python, so it is detected by
    the END-OF-FILE marker and by the line count of the release."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        return "broken", str(e)
    lines, sha = data.count(b"\n"), hashlib.sha256(data).hexdigest()[:16]
    exp = MANIFEST.get(name)
    if exp and sha == exp[2]:
        return "ok", ""
    if exp and hashlib.sha256(data.replace(b"\r\n", b"\n").rstrip() + b"\n").hexdigest()[:16] == exp[2]:
        return "ok", ""                                                        # only blank lines at the end / Windows line ends differ: copying and downloading add those
    try:
        compile(data, path, "exec")
    except SyntaxError as e:
        return "broken", "syntax error at line %s - the file has a pasting mistake or is cut off (%d lines%s)" % (e.lineno, lines, (", release: %d" % exp[0]) if exp else "")
    if (b"END-OF-FILE " + name.encode()) not in data.rstrip()[-300:]:
        return "cut", "the file stops early: %d lines%s - the paste was cut off" % (lines, (", the release has %d" % exp[0]) if exp else "")
    if exp:
        return "modified", "differs from this release (%d lines, release: %d) - edited or from another version" % (lines, exp[0])
    return "ok", ""


def _put(src, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dest)
    make_executable(dest)


def read_feature_meta(path):
    """FEATURE = {...} of a feature file, read WITHOUT running it (None if there is none)."""
    import ast
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            tree = ast.parse(f.read())
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "FEATURE" for t in node.targets):
                return ast.literal_eval(node.value)
    except Exception:
        pass
    return None


def cmd_features(d):
    """What is installed: the required core files and every feature file (rofpalys_gui_<name>.py ...) with its title, version and state."""
    if d is None:
        print("Rofpalys is not installed here.  Run:  sh rofpalys install   (in the unpacked folder)   or:  python3 rofpalys.py install")
        return 1
    print("Rofpalys %s - program folder: %s\n" % (VERSION, d))
    print("CORE FILES (required)")
    for n in MODULES:
        st = "ok" if os.path.isfile(os.path.join(d, n)) and inspect(os.path.join(d, n), n)[0] in ("ok", "modified") else "PROBLEM"
        print("  %-8s %s" % (st, n))
    print("\nSUPPORT FILES (optional: without them there are no statistics and only the Classic look)")
    for n in SUPPORT:
        have = os.path.isfile(os.path.join(d, n))
        st = inspect(os.path.join(d, n), n)[0] if have else "absent"
        print("  %-8s %s" % ({"ok": "ok", "modified": "ok", "absent": "absent", "cut": "CUT OFF", "broken": "CUT OFF"}[st], n))
    print("\nFEATURE FILES (optional: add a file here and it is used the next time you start the program)")
    feats = sorted(f for f in os.listdir(d) if re.match(r"^rofpalys_[A-Za-z0-9_]+\.py$", f) and f not in MODULES and f not in SUPPORT)
    for f in feats:
        meta = read_feature_meta(os.path.join(d, f)) or {}
        st, why = inspect(os.path.join(d, f), f)
        state = "CUT OFF" if st in ("cut", "broken") else ("off" if meta.get("enabled") is False else "on")
        print("  %-8s %-28s v%-5s %s" % (state, f, meta.get("version", "?"), meta.get("title", "(no FEATURE info)")))
    if not feats:
        print("  (none)")
    print("\nAdd a feature: copy rofpalys_gui_template.py to rofpalys_gui_<name>.py, edit it, run  rofpalys install")
    return 0


# ------------------------------------------------------------------ the project folders that sit next to the modules (the folder tree of the release)
#   rofpalys_web       the web page itself (static/ = HTML, CSS, JavaScript) + the download place of the apps          -> installed next to the modules
#   rofpalys_server_1  the server of phone A  (python, standard library only)       rofpalys server 1 ...                    -> installed
#   rofpalys_server_2  the server of phone B  (the same program, number 2: the 2nd / backup server)  rofpalys server 2 ...    -> installed
#   rofpalys_app       the code that goes to YOUR GitHub (Android + Windows apps, workflow, README, Termux installer)  -> NOT installed (it is for GitHub, not for the phone)
PROJ = {
    "rofpalys_web": (("static/index.html", "downloads.json"), True),
    "rofpalys_server_1": (("rofpalys_web_server.py", "rofpalys_web_role.py"), True),
    "rofpalys_server_2": (("rofpalys_web_server.py", "rofpalys_web_role.py"), True),
    "rofpalys_app": (("README.md", "android/build_apk.py"), False),
}
WEB_NAME = "rofpalys_web"
APP_NAME = "rofpalys_app"
_WEB_SKIP = (".pyc", ".pyo", ".part", ".tmp", ".swp")


def _web_files(root):
    """{path with /: real path} of every file of a project folder (caches and hidden files left out; .github is kept: it is the GitHub workflow)."""
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(x for x in dn if x != "__pycache__" and (not x.startswith(".") or x == ".github"))
        for f in sorted(fn):
            if (f.startswith(".") and dp == root and False) or f.endswith(_WEB_SKIP) or f in (".DS_Store",):
                continue
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = p
    return out


def proj_ok(name, path):
    return os.path.isdir(path) and all(os.path.isfile(os.path.join(path, *n.split("/"))) for n in PROJ[name][0])


def proj_target(name):
    """The installed copy: next to the module files."""
    return os.path.join(install_dir(), name)


def proj_sources(name):
    """[path, ...] every folder of this name that is complete - next to this file, in the folder trees, in the search folders - newest first."""
    found, seen = [], {os.path.realpath(proj_target(name))} if PROJ[name][1] else set()
    for parent in search_dirs() + project_roots():
        p = os.path.realpath(os.path.join(parent, name))
        if p in seen or not proj_ok(name, p):
            continue
        seen.add(p)
        try:
            found.append((os.path.getmtime(os.path.join(p, *PROJ[name][0][0].split("/"))), p))
        except OSError:
            pass
    return [p for mt, p in sorted(found, reverse=True)]


def proj_dir(name):
    """Where this folder runs from: the installed copy, else the newest copy that lies next to the files."""
    if PROJ[name][1]:
        t = proj_target(name)
        if proj_ok(name, t):
            return t
    src = proj_sources(name)
    return src[0] if src else None


def proj_check(name, path):
    """(problems, notes) of a project folder against this release. A missing file or a file that was cut off is a problem, an edited file only a note."""
    probs, notes = [], []
    have = _web_files(path)
    need = PROJ[name][0]
    for rel in need:
        if rel not in have:
            probs.append("%s: missing" % rel)
    for rel, (size, sha) in sorted(PROJ_MANIFEST.get(name, {}).items()):
        p = have.get(rel)
        if p is None:
            if rel not in need:
                probs.append("%s: missing" % rel)
            continue
        try:
            with open(p, "rb") as f:
                data = f.read()
        except OSError as e:
            probs.append("%s: %s" % (rel, e))
            continue
        if hashlib.sha256(data).hexdigest()[:16] == sha:
            continue
        if len(data) < size:
            probs.append("%s: cut off (%d of %d bytes)" % (rel, len(data), size))
        elif rel.endswith(".py"):
            try:
                compile(data, p, "exec")
            except SyntaxError as e:
                probs.append("%s: syntax error at line %s" % (rel, e.lineno))
                continue
            notes.append("%s: differs from this release" % rel)
        else:
            notes.append("%s: differs from this release" % rel)
    return probs, notes


def proj_install(name):
    """Put a whole project folder where the modules live. -> (changed, problems, notes). A file that is already there and the same is left alone, a file that is not part of
    the new folder any more is removed from the installed copy. Your profiles, accounts, playlists and settings live in the config folder - they are never touched."""
    target = proj_target(name)
    srcs = proj_sources(name)
    if not srcs:
        return [], [], []
    chosen, notes, errs = None, [], []
    for s_ in srcs:
        probs, nts = proj_check(name, s_)
        if not probs:
            chosen, notes = s_, nts
            break
        errs.append("%s: %s" % (s_, "; ".join(probs[:4])))
    if chosen is None:
        return [], ["%s/ is incomplete - download it again: %s" % (name, " | ".join(errs))], []
    src, changed = _web_files(chosen), []
    try:
        for rel, p in src.items():
            dest = os.path.join(target, *rel.split("/"))
            with open(p, "rb") as f:
                data = f.read()
            if same_bytes(dest, data):
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            tmp = dest + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, dest)
            changed.append(rel)
        if os.path.isdir(target):
            for rel, p in _web_files(target).items():
                if rel not in src:
                    os.remove(p)
                    changed.append("-" + rel)
    except OSError as e:
        return changed, ["%s/ could not be written to %s: %s" % (name, target, e)], notes
    return changed, [], notes


def proj_install_all():
    """The three folders that live next to the modules. -> (changed names, problems, notes)"""
    changed, probs, notes = [], [], []
    for name, (need, inst) in PROJ.items():
        if not inst:
            continue
        c, pr, nt = proj_install(name)
        if c:
            changed.append("%s (%d)" % (name, len(c)))
        probs += pr
        notes += nt
    return changed, probs, notes


def _server_runs_from(n):
    """('server folder', None) or (None, why)  for  rofpalys server N"""
    name = "rofpalys_server_%s" % n
    wd = proj_dir(name)
    if wd is None:
        return None, ("The folder %s/ was not found.\nIt is part of the release (anrofty_rofpalys/%s). Put it next to the other files (Downloads or ~) and run:  rofpalys install" % (name, name))
    probs, _notes = proj_check(name, wd)
    if probs:
        return None, "The folder %s is incomplete:\n   - %s\nDownload the release again (tap the file card), then run:  rofpalys install" % (wd, "\n   - ".join(probs[:10]))
    page = os.path.join(os.path.dirname(wd), WEB_NAME, "static", "index.html")
    if not os.path.isfile(page):
        return None, "The page (%s/) is not next to %s. Put %s/ next to it and run:  rofpalys install" % (WEB_NAME, wd, WEB_NAME)
    return wd, None


def cmd_server(args):
    """rofpalys server 1|2 ...   run the server of phone A (1) or phone B (2): the web page, the player, the apps' connection - and, with two phones, the songs of both (rofpalys server 1 --help)."""
    a = list(args)
    if not a or a[0] not in ("1", "2"):
        print(cmd_server.__doc__ + """

  rofpalys server 1 --tunnel           phone A (the one in use): public https address (a fixed one: rofpalys server 1 link ...)
  rofpalys server 2 --tunnel           phone B (the one kept: the 2nd / backup server)
  rofpalys server 1 add ADDRESS [KEY]  put the address of the other server in this one (the key only the first time; it is in the banner of the other one)
  rofpalys server 1 --help             everything else (account, notify, link, key, servers, remove, github USER/REPO, status, stop, --daemon ...)
Rofpalys Web = the page + the download place of the apps;  the apps and Termux (git) come from YOUR GitHub (the folder rofpalys_app).""")
        return 0 if a[:1] in (["-h"], ["--help"], ["help"]) else 1
    wd, why = _server_runs_from(a[0])
    if wd is None:
        print("Rofpalys server %s: %s" % (a[0], why))
        return 1
    d = libdir()
    if d and d not in sys.path:
        sys.path.append(d)
    sys.path.insert(0, wd)
    try:
        import rofpalys_web_server as WS
    except ImportError as e:
        print("Rofpalys server %s: a file of the server is missing (%s).  Run:  rofpalys install" % (a[0], e))
        return 1
    return WS.main(a[1:])


def cmd_web(args):
    """rofpalys web ...   the old name of  rofpalys server 1 ..."""
    return cmd_server(["1"] + list(args))


# ------------------------------------------------------------------ App Rofpalys: Android APK / Windows app. They are built on YOUR GitHub (folder rofpalys_app); the web page links to the releases there.
APK_NAMES = {"android": "Rofpalys.apk", "windows": "Rofpalys-Windows.zip"}


def apk_dir():
    """Files you added by hand (rofpalys app add FILE): only used when your GitHub is not set. Never touched by  rofpalys install."""
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"), "rofpalys", "web", "apps")


def _apk_find(kind):
    p = os.path.join(apk_dir(), APK_NAMES[kind])
    return [("yours", p)] if os.path.isfile(p) else []


def _apk_kind_of(path):
    """'android' | 'windows' | None - by looking INSIDE the zip, not at the name."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if "AndroidManifest.xml" in names and any(n.endswith(".dex") for n in names):
                raw = z.read("AndroidManifest.xml")
                if "org.rofpalys.app".encode("utf-16-le") not in raw and b"org.rofpalys.app" not in raw:
                    return "android-other"
                return "android"
            if any(n.lower().endswith("rofpalys.exe") for n in names):
                return "windows"
    except (OSError, zipfile.BadZipFile):
        pass
    return None


def _apk_say_status():
    sd = None
    for n in ("1", "2"):
        sd, _w = _server_runs_from(n)
        if sd:
            break
    github = ""
    if sd:
        sys.path.insert(0, sd)
        try:
            import rofpalys_web_downloads as _dl
            import rofpalys_web_config as _cf
            github = _dl.settings(_cf.load())["github"]
        except Exception:
            github = ""
        finally:
            sys.path.pop(0)
    print("  your GitHub : %s" % (("github.com/" + github + "   -> the web page's buttons go to its releases (latest)") if github else
                                  "not set.   rofpalys server 1 github USER/REPO      (the repository made from the folder rofpalys_app)"))
    for kind, label in (("android", "Android APK "), ("windows", "Windows zip ")):
        hits = _apk_find(kind)
        if hits:
            print("  %s: %s  (added by hand, %.1f MB)%s" % (label, hits[0][1], os.path.getsize(hits[0][1]) / 1048576.0, "   [only used while your GitHub is not set]" if github else ""))
        else:
            print("  %s: built on GitHub (folder rofpalys_app)" % label)
    try:
        if sd:
            sys.path.insert(0, sd)
            try:
                import rofpalys_web_server as _ws
                run = _ws.read_pid()
            finally:
                sys.path.pop(0)
            if run:
                print("  server      : server %s running on port %s%s" % (run.get("role", "?"), run.get("port"), (" at " + run["url"]) if run.get("url") else ""))
            else:
                print("  server      : off.   Start it:  rofpalys server 1 --tunnel")
    except Exception:
        pass


def cmd_apk(args):
    """rofpalys apk ...   the apps of Rofpalys: Android APK + Windows. They are built by GitHub from the folder rofpalys_app; the web page links to them."""
    a = list(args)
    sub = a[0] if a else "status"
    if sub in ("-h", "--help", "help"):
        print(cmd_apk.__doc__ + """
  rofpalys apk                 where the downloads come from now
  rofpalys apk github          the steps: put the folder rofpalys_app on YOUR GitHub - GitHub builds the APK and the Windows app, the web page links to them
  rofpalys apk add FILE        (only without GitHub) hand out this APK / Rofpalys-Windows.zip from this phone:  copied to """ + apk_dir() + """
  rofpalys apk build           build the APK here with the Android SDK tools (aapt2, d8, apksigner, javac, android.jar; PC or Termux)
  rofpalys apk build windows   build Rofpalys-Windows.zip here (needs Go:  pkg install golang)
  rofpalys apk remove android|windows   forget a file you added""")
        return 0
    if sub in ("status", "list"):
        print("App Rofpalys (downloads exist only on the web page; the apps themselves have no download place):")
        _apk_say_status()
        return 0
    if sub == "add":
        if len(a) < 2 or not os.path.isfile(os.path.expanduser(a[1])):
            print("Usage:  rofpalys apk add FILE   (an APK of Rofpalys, or Rofpalys-Windows.zip)")
            return 1
        src = os.path.abspath(os.path.expanduser(a[1]))
        kind = _apk_kind_of(src)
        if kind == "android-other":
            print("This APK is not Rofpalys (its package is not org.rofpalys.app). Not added.")
            return 1
        if kind is None:
            print("That file is neither the Rofpalys APK nor the Windows zip (Rofpalys/Rofpalys.exe inside). Not added.")
            return 1
        dest = os.path.join(apk_dir(), APK_NAMES[kind])
        os.makedirs(apk_dir(), exist_ok=True)
        with open(src, "rb") as f:
            data = f.read()
        if not same_bytes(dest, data):
            with open(dest + ".part", "wb") as f:
                f.write(data)
            os.replace(dest + ".part", dest)
        print("Added the %s app: %s (%.1f MB). It is handed out by the server only while your GitHub is not set (rofpalys server N github USER/REPO)." % (kind, dest, len(data) / 1048576.0))
        return 0
    if sub == "remove":
        kind = a[1] if len(a) > 1 else ""
        if kind not in APK_NAMES:
            print("Usage:  rofpalys apk remove android|windows")
            return 1
        p = os.path.join(apk_dir(), APK_NAMES[kind])
        if os.path.isfile(p):
            os.remove(p)
            print("Removed " + p)
        else:
            print("There is no %s file of yours." % kind)
        return 0
    wd = proj_dir(APP_NAME)
    if wd is None and sub not in ("github", "ci"):
        print("The folder %s/ (the code for your GitHub) is not installed here: it is for GitHub only. Take it from the zip of the release (rofpalys_..._rofpalys_app_for_github.zip, or anrofty_rofpalys/%s)." % (APP_NAME, APP_NAME))
        return 1
    if sub in ("github", "ci"):
        wd = wd or ("%s/   (from the release zip: rofpalys_..._rofpalys_app_for_github.zip - it is not installed on the phone)" % APP_NAME)
        print("""Put the app on YOUR GitHub (once):
  1. On github.com make a new repository (any name, e.g. rofpalys).
  2. Put everything that is INSIDE the folder
       %s
     into that repository (upload the files on the GitHub web page, or:  git init && git add . && git commit -m Rofpalys && git remote add origin ... && git push -u origin main).
     The folder .github/workflows/ must be there too (it is what builds the apps).
  3. On GitHub: Actions -> "Rofpalys apps" -> Run workflow. After ~5 minutes the Release 'latest' holds  Rofpalys.apk  and  Rofpalys-Windows.zip.
  4. Tell the server where it is:   rofpalys server 1 github USER/REPO      (and on phone B:  rofpalys server 2 github USER/REPO)
     The download buttons of the web page then go straight to those files - nobody has to open GitHub.
  Termux with a desktop, installed with git:  see termux/ in that repository (the web page shows the command).
  More: README.md in that folder.""" % wd)
        return 0
    src = wd
    if sub == "build":
        what = a[1] if len(a) > 1 and not a[1].startswith("-") else "android"
        rest = [x for x in a[1:] if x != what]
        if what == "windows":
            script = os.path.join(src, "windows", "build_windows.py")
            cmd = [sys.executable, script, "--version", VERSION, "--out", apk_dir()] + rest
        elif what == "android":
            script = os.path.join(src, "android", "build_apk.py")
            cmd = [sys.executable, script, "--version", VERSION] + rest
        else:
            print("Usage:  rofpalys apk build [android|windows]")
            return 1
        if not os.path.isfile(script):
            print("The build files are not in %s. Download the release again." % wd)
            return 1
        r = subprocess.call(cmd)
        if r != 0 and what == "android":
            print("\nNo Android SDK here? Easy way:  rofpalys apk github  (GitHub builds it for free) - or build on a PC with Android Studio / Gradle: %s" % os.path.join(src, "android"))
        return r
    print("Unknown:  rofpalys apk %s     (rofpalys apk --help)" % sub)
    return 1


def cmd_verify(d):
    """Are the installed files complete? (Catches a paste that was cut off.)"""
    if d is None:
        print("Rofpalys: no installed modules found.  Run:  sh rofpalys install   (in the unpacked folder)   or:  python3 rofpalys.py install")
        return 1
    bad = 0
    print("Checking %s" % d)
    extras = sorted({f for f in os.listdir(d) if re.match(r"^rofpalys_[A-Za-z0-9_]+\.py$", f)} | set(MANIFEST)) if os.path.isdir(d) else []
    for name in list(MODULES) + [n for n in extras if n not in MODULES]:
        p = os.path.join(d, name)
        if not os.path.isfile(p):
            if name in MODULES:
                print("  MISSING   %s" % name)
                bad += 1
            else:
                print("  absent    %s   (optional %s file - not installed)" % (name, "support" if name in SUPPORT else "feature"))
            continue
        st, why = inspect(p, name)
        print("  %-9s %s%s%s" % ({"ok": "ok", "modified": "changed", "cut": "CUT OFF", "broken": "BROKEN"}[st], name, "" if name in MODULES else ("   (support)" if name in SUPPORT else "   (feature)"), ("   " + why) if why else ""))
        bad += st in ("cut", "broken")
    for name, (need, inst) in PROJ.items():
        wd = proj_dir(name)
        what = {"rofpalys_web": "the page + download place", "rofpalys_server_1": "server of phone A", "rofpalys_server_2": "server of phone B", "rofpalys_app": "code for your GitHub"}[name]
        if wd is None:
            print("  absent    %s/   (%s - not here)" % (name, what))
            continue
        probs, notes = proj_check(name, wd)
        n = len(_web_files(wd))
        if probs:
            print("  BROKEN    %s/   %s" % (name, "; ".join(probs[:5])))
            bad += 1
        else:
            print("  ok        %s/   (%d files%s)   (%s)" % (name, n, ("; " + "; ".join(notes[:3])) if notes else "", what))
    if bad:
        print("\nFix: download the marked file(s) again (tap the file card, do not paste), put it in Downloads or ~, then run:  rofpalys install")
    return 1 if bad else 0


# ------------------------------------------------------------------ the system: which Linux (or Termux), which package manager, which packages - and putting them in place
# `rofpalys install` does it all by itself: it looks at /etc/os-release (or Termux), picks the package manager (pkg, apt, dnf, pacman, zypper, apk, xbps, brew) and installs what is
# missing:  python tkinter (the window), mpv, ffmpeg, yt-dlp, pip, numpy (and termux-api on Termux).  Nothing is installed that is already there.
MIN_PY = (3, 8)
WANT = ("tk", "mpv", "ffmpeg", "yt-dlp", "pip", "numpy", "termux-api")            # termux-api only on Termux
WHY = {"tk": "tkinter    the window (GUI)", "mpv": "mpv        the player: seek, equalizer, speed", "ffmpeg": "ffmpeg     song length, cover art, video, CyroKayAI",
       "yt-dlp": "yt-dlp     rofpalys yt URL, video, captions", "pip": "pip        Python packages (the lyric downloaders)", "numpy": "numpy      the full CyroKayAI voice detector",
       "termux-api": "termux-api notification buttons, volume keys"}
PM = {                                                                              # package manager -> how it installs (and refreshes its list when a package is not found)
    "pkg": dict(bin="pkg", install=["pkg", "install", "-y"], update=["pkg", "update", "-y"], root=False),
    "apt": dict(bin="apt-get", install=["apt-get", "install", "-y"], update=["apt-get", "update"], env={"DEBIAN_FRONTEND": "noninteractive"}),
    "dnf": dict(bin="dnf", install=["dnf", "install", "-y"], update=None),
    "pacman": dict(bin="pacman", install=["pacman", "-S", "--needed", "--noconfirm"], update=["pacman", "-Sy", "--noconfirm"]),
    "zypper": dict(bin="zypper", install=["zypper", "--non-interactive", "install"], update=["zypper", "--non-interactive", "refresh"]),
    "apk": dict(bin="apk", install=["apk", "add"], update=["apk", "update"]),
    "xbps": dict(bin="xbps-install", install=["xbps-install", "-y"], update=["xbps-install", "-Sy"]),
    "brew": dict(bin="brew", install=["brew", "install"], update=None, root=False),
}
PKG_NAMES = {                                                                       # package manager -> {what: [package names to try, best first]}
    "pkg": {"tk": ["python-tkinter"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg"], "yt-dlp": ["yt-dlp"], "pip": ["python-pip"], "numpy": ["python-numpy"], "termux-api": ["termux-api"]},
    "apt": {"tk": ["python3-tk"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg"], "yt-dlp": ["yt-dlp"], "pip": ["python3-pip"], "numpy": ["python3-numpy"]},
    "dnf": {"tk": ["python3-tkinter"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg", "ffmpeg-free"], "yt-dlp": ["yt-dlp"], "pip": ["python3-pip"], "numpy": ["python3-numpy"]},
    "pacman": {"tk": ["tk"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg"], "yt-dlp": ["yt-dlp"], "pip": ["python-pip"], "numpy": ["python-numpy"]},
    "zypper": {"tk": ["python3-tk"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg", "ffmpeg-8", "ffmpeg-7", "ffmpeg-6", "ffmpeg-4"], "yt-dlp": ["yt-dlp"], "pip": ["python3-pip"], "numpy": ["python3-numpy"]},
    "apk": {"tk": ["py3-tkinter"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg"], "yt-dlp": ["yt-dlp"], "pip": ["py3-pip"], "numpy": ["py3-numpy"]},
    "xbps": {"tk": ["python3-tkinter"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg"], "yt-dlp": ["yt-dlp"], "pip": ["python3-pip"], "numpy": ["python3-numpy"]},
    "brew": {"tk": ["python-tk"], "mpv": ["mpv"], "ffmpeg": ["ffmpeg"], "yt-dlp": ["yt-dlp"]},
}
_FAMILIES = (                                                                       # the os-release  ID  /  ID_LIKE  words of each family
    ("apt", ("debian", "ubuntu", "linuxmint", "mint", "pop", "zorin", "elementary", "kali", "mx", "linuxlite", "raspbian", "devuan", "neon", "parrot", "deepin", "pureos", "tuxedo", "lite")),
    ("dnf", ("fedora", "rhel", "centos", "rocky", "almalinux", "alma", "ol", "amzn", "nobara")),
    ("pacman", ("arch", "manjaro", "endeavouros", "artix", "garuda", "cachyos", "arcolinux", "archarm", "manjaro-arm")),
    ("zypper", ("suse", "sles", "sled", "sle", "opensuse", "opensuse-leap", "opensuse-tumbleweed", "opensuse-microos")),
    ("apk", ("alpine", "postmarketos")),
    ("xbps", ("void",)),
)
_EL_IDS = ("rhel", "centos", "rocky", "almalinux", "alma", "ol")                    # Enterprise Linux: mpv / yt-dlp need EPEL, ffmpeg needs RPM Fusion


def os_release():
    """/etc/os-release as a dict (ROFPALYS_OS_RELEASE=FILE reads another file: for testing)."""
    out = {}
    path = os.environ.get("ROFPALYS_OS_RELEASE")
    for p in ([path] if path else ["/etc/os-release", "/usr/lib/os-release"]):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    m = re.match(r"\s*([A-Z_0-9]+)\s*=\s*(.*?)\s*$", line)
                    if m:
                        v = m.group(2)
                        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                            v = v[1:-1]
                        out[m.group(1)] = v
        except OSError:
            continue
        if out:
            break
    return out


def is_termux():
    return bool(os.environ.get("TERMUX_VERSION") or os.environ.get("ROFPALYS_FAKE_TERMUX")) or "com.termux" in PREFIX or os.path.isdir("/data/data/com.termux/files/usr")


def system_info():
    """-> {"kind": termux|linux|macos|windows|other, "id", "name", "like": [...], "version", "pm": package manager name or None}."""
    if is_termux():
        return dict(kind="termux", id="termux", name="Termux (Android)", like=[], version="", pm="pkg")
    if sys.platform == "darwin":
        return dict(kind="macos", id="macos", name="macOS", like=[], version="", pm="brew" if shutil.which("brew") else None)
    if os.name == "nt" or sys.platform.startswith("win"):
        return dict(kind="windows", id="windows", name="Windows", like=[], version="", pm=None)
    rel = os_release()
    oid = rel.get("ID", "").lower()
    like = rel.get("ID_LIKE", "").lower().split()
    pm = None
    for tok in [oid] + like:
        for fam, members in _FAMILIES:
            if tok in members or (fam == "zypper" and tok.startswith("opensuse")):
                pm = fam
                break
        if pm:
            break
    if pm is None or not shutil.which(PM[pm]["bin"]):                                # an unknown distro, or the family's tool is not there (a container): whatever is installed
        for fam in ("apt", "dnf", "pacman", "zypper", "apk", "xbps"):
            if shutil.which(PM[fam]["bin"]):
                pm = fam
                break
    name = rel.get("PRETTY_NAME") or rel.get("NAME") or "Linux"
    return dict(kind="linux", id=oid, name=name, like=like, version=rel.get("VERSION_ID", ""), pm=pm)


_SYS = {}


def sysinfo():
    if not _SYS:
        _SYS.update(system_info())
    return _SYS


def candidates(info, key):
    """The package names to try for `key` on this system, best first. A Python that is not the system's own python3 (python3.11 next to an old python3) needs its own packages."""
    names = list(PKG_NAMES.get(info["pm"], {}).get(key, []))
    d = shutil.which("python3")
    if names and key in ("tk", "pip", "numpy") and info["pm"] in ("apt", "dnf", "zypper") and d and os.path.realpath(d) != os.path.realpath(sys.executable):
        v = sys.version_info
        own = {"apt": {"tk": "python%d.%d-tk"}, "dnf": {"tk": "python%d.%d-tkinter", "pip": "python%d.%d-pip", "numpy": "python%d.%d-numpy"},
               "zypper": {"tk": "python%d%d-tk", "pip": "python%d%d-pip", "numpy": "python%d%d-numpy"}}[info["pm"]].get(key)
        if own:
            names.insert(0, own % (v[0], v[1]))
    return names


def pkg_hint(*keys):
    """The command a person would type to install these things by hand on this system (for the messages of doctor and friends)."""
    info = sysinfo()
    spec = PM.get(info["pm"] or "")
    names = []
    for k in keys:
        names += candidates(info, k)[:1]
    if not spec or not names:
        return "rofpalys install"
    root = spec.get("root", True) and not (hasattr(os, "geteuid") and os.geteuid() == 0)
    return ("sudo " if root else "") + " ".join(spec["install"] + names)


def sudo_prefix(info):
    """[] (no need), ["sudo"] / ["doas"], or None (not root and no way to become root)."""
    if info["kind"] in ("termux", "macos") or (hasattr(os, "geteuid") and os.geteuid() == 0):
        return []
    for tool in ("sudo", "doas"):
        if shutil.which(tool):
            return [tool]
    return None


def can_sudo(prefix):
    """True when the package manager can be started now: no sudo needed, a password-less sudo, or a terminal where sudo can ask for the password."""
    if not prefix or prefix[0] != "sudo":
        return True
    try:
        if subprocess.call(["sudo", "-n", "true"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
            return True
    except OSError:
        return False
    return sys.stdin.isatty()


def run_cmd(cmd, dry=False, env=None):
    """Shows the command and runs it with the terminal attached (sudo can ask for a password) -> exit code."""
    import shlex
    print("  $ " + " ".join(shlex.quote(c) for c in cmd))
    if dry:
        return 0
    e = dict(os.environ)
    e.update(env or {})
    try:
        return subprocess.call(cmd, env=e)
    except KeyboardInterrupt:
        print("  (interrupted)")
        return 130
    except OSError as exc:
        print("  could not run it: %s" % exc)
        return 127


def ask_yes(question, yes=False):
    """--yes says yes; without a terminal the answer is no (the commands are printed instead); else Enter = yes."""
    if yes:
        return True
    if not sys.stdin.isatty():
        return False
    try:
        return input("%s [Y/n] " % question).strip().lower() in ("", "y", "yes", "ya")
    except (EOFError, KeyboardInterrupt):
        return False


def _py_ok(mod):
    try:
        return subprocess.call([sys.executable, "-c", "import " + mod], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60) == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _pip_ok():
    try:
        return subprocess.call([sys.executable, "-m", "pip", "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60) == 0
    except (OSError, subprocess.SubprocessError):
        return False


PROBES = {                                                                          # what is there?  (looked at again after every install, in a fresh process where it matters)
    "tk": lambda: _py_ok("tkinter"),
    "mpv": lambda: bool(shutil.which("mpv")),
    "ffmpeg": lambda: bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
    "yt-dlp": lambda: bool(shutil.which("yt-dlp")) or _py_ok("yt_dlp"),
    "pip": _pip_ok,
    "numpy": lambda: _py_ok("numpy"),
    "termux-api": lambda: bool(shutil.which("termux-notification")),
}


def wanted(info):
    w = list(WANT)
    if info["kind"] != "termux":
        w.remove("termux-api")
    if info["kind"] == "macos":
        w = [k for k in w if k not in ("pip", "numpy")]
    return w


class _Sys(object):
    """One run of the system step: the system, dry-run, whether the package list was refreshed already."""

    def __init__(self, info, dry=False, yes=False):
        self.info, self.dry, self.yes, self.updated = info, dry, yes, False
        self.prefix = sudo_prefix(info)

    def pm(self, pkgs, extra=()):
        """One package-manager call (one retry after refreshing its package list) -> True when it worked."""
        spec = PM[self.info["pm"]]
        base = spec["install"] + list(extra) + list(pkgs)
        if self.prefix is None:
            print("  this needs root and there is no sudo / doas here.  Run as root:  " + " ".join(base))
            return False
        if not self.dry and not can_sudo(self.prefix):
            print("  sudo needs a password and there is no terminal.  Run this yourself:  sudo " + " ".join(base))
            return False
        cmd = self.prefix + base
        rc = run_cmd(cmd, self.dry, spec.get("env"))
        if rc not in (0, 130) and not self.dry and spec.get("update") and not self.updated:
            self.updated = True
            print("  (not found / failed - refreshing the package list and trying once more)")
            run_cmd(self.prefix + spec["update"], self.dry, spec.get("env"))
            rc = run_cmd(cmd, self.dry, spec.get("env"))
        return rc == 0

    def run(self, cmd):
        if self.prefix is None:
            print("  needs root:  " + " ".join(cmd))
            return False
        return run_cmd(self.prefix + cmd, self.dry) == 0

    def enterprise_repos(self):
        """Rocky / RHEL / Alma / CentOS: mpv and yt-dlp live in EPEL (needs CRB / PowerTools too)."""
        print("  Enterprise Linux: switching on EPEL (+ CRB) - mpv and yt-dlp are in there")
        ok = self.pm(["epel-release"])
        if not ok and self.info["id"] == "rhel":
            ok = self.pm(["https://dl.fedoraproject.org/pub/epel/epel-release-latest-%s.noarch.rpm" % (self.info["version"].split(".")[0] or "9")], ["--nogpgcheck"])
        if shutil.which("crb") or self.dry:
            self.run(["crb", "enable"])
        else:
            self.pm(["dnf-plugins-core"])
            for repo in ("crb", "powertools"):
                if self.run(["dnf", "config-manager", "--set-enabled", repo]):
                    break
        return ok

    def rpmfusion(self, left):
        """mpv / ffmpeg that the distribution itself does not carry: RPM Fusion (third party, but the one Fedora's own documentation points to). Asks first."""
        info = self.info
        el = info["id"] in _EL_IDS
        ver = info["version"].split(".")[0]
        url = "https://mirrors.rpmfusion.org/free/%s/rpmfusion-free-release-%s.noarch.rpm" % ("el" if el else "fedora", ver)
        print("  %s is not in the %s repositories. RPM Fusion (free) has it:  %s" % (" and ".join(left), "Enterprise Linux" if el else "Fedora", url))
        if not ask_yes("  Add RPM Fusion and install it?", self.yes):
            print("  skipped (run  rofpalys install --yes  to allow it, or add RPM Fusion yourself)")
            return False
        ok = self.pm([url], ["--nogpgcheck"] if el else [])
        if ok:
            ok = self.pm([candidates(info, k)[0] for k in left if k in ("mpv", "ffmpeg")])
        return ok


def install_system(info, dry=False, yes=False):
    """Looks at what Rofpalys needs, installs what is missing with the system's package manager -> the list of what is still missing."""
    todo = wanted(info)
    pretend = [x for x in os.environ.get("ROFPALYS_ASSUME_MISSING", "").replace(" ", "").split(",") if x]       # "all" or "mpv,ffmpeg": see the commands for a fresh system (with --dry-run)
    miss = [k for k in todo if k in pretend or "all" in pretend or not PROBES[k]()]
    for k in todo:
        print("   %-8s %s" % ("MISSING" if k in miss else "ok", WHY[k]))
    if not miss:
        print("  everything the system provides is there.")
        return []
    if not info["pm"]:
        print("  no package manager found (%s): install these yourself: %s" % (info["name"], ", ".join(miss)))
        return miss
    S = _Sys(info, dry, yes)
    pm = info["pm"]
    if pm == "dnf" and info["id"] in _EL_IDS and any(k in miss for k in ("mpv", "yt-dlp", "ffmpeg")):
        S.enterprise_repos()
    batch = [candidates(info, k)[0] for k in miss if candidates(info, k)]
    unknown = [k for k in miss if not candidates(info, k)]
    ok = bool(batch) and S.pm(batch)
    left = unknown + ([] if dry else [k for k in miss if k not in unknown and not PROBES[k]()])
    if left and not ok and batch:                                                    # one name did not exist (older release): one by one, next name
        for k in list(left):
            for cand in candidates(info, k):
                if S.pm([cand]) and PROBES[k]():
                    left.remove(k)
                    break
    gap = [k for k in left if k in ("mpv", "ffmpeg")]
    if gap and pm == "dnf" and not dry:
        S.rpmfusion(gap)
        left = [k for k in left if not PROBES[k]()]
    if left:
        hand = [k for k in left if candidates(info, k)]
        print("  still missing: %s%s" % (", ".join(left), ("   (by hand:  %s)" % pkg_hint(*hand)) if hand else ""))
    elif dry:
        print("  (dry run: these commands would be run)")
    else:
        print("  system packages: done")
    return left


def pip_install(names, dry=False, extra=()):
    """pip install for THIS Python -> (ok, message). A system-managed Python (PEP 668, "externally-managed-environment") is retried with --user --break-system-packages."""
    cmd = [sys.executable, "-m", "pip", "install"] + list(extra) + list(names)
    print("  $ " + " ".join(cmd))
    if dry:
        return True, "dry run"
    for attempt in (cmd, cmd + ["--user", "--break-system-packages"]):
        try:
            p = subprocess.run(attempt, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=1200)
        except (OSError, subprocess.SubprocessError) as e:
            return False, "%s: %s" % (type(e).__name__, e)
        txt = p.stdout.decode("utf-8", "replace")
        if p.returncode == 0:
            return True, "installed"
        if "externally-managed" not in txt or attempt is not cmd:
            return False, (txt.strip().splitlines() or ["pip failed"])[-1][:160]
    return False, "pip failed"


def python_helpers(info, dry=False, extra=()):
    """What the system packages could not give: yt-dlp and numpy through pip (Termux: numpy only from  pkg install python-numpy, pip would compile it for ages)."""
    todo = []
    if not PROBES["yt-dlp"]():
        todo.append("yt-dlp")
    if not PROBES["numpy"]() and info["kind"] != "termux":
        todo.append("numpy")
    if not todo:
        print("  yt-dlp, numpy: there")
        return True
    if not PROBES["pip"]() and not dry:
        print("  pip is missing for %s: %s" % (sys.executable, ", ".join(todo)))
        return False
    good = True
    for n in todo:
        ok, msg = pip_install([n], dry, extra)
        print("  %-8s %s  %s" % (n, "ok    " if ok else "FAILED", msg))
        good = good and ok
    return good


def ensure_path(bp, was_in_path=False):
    """The  rofpalys  command lives in ~/.local/bin on Linux: when that is not in PATH it is added to ~/.profile, ~/.bashrc (and ~/.zshrc, fish) once -> the files written."""
    d = os.path.dirname(bp)
    if is_termux() or not d.startswith(HOME) or (was_in_path and not os.environ.get("ROFPALYS_FORCE_PATH")):
        return []
    shown = "$HOME" + d[len(HOME):]
    sh_block = '\n# added by rofpalys install\ncase ":$PATH:" in *":%s:"*) ;; *) export PATH="%s:$PATH" ;; esac\n' % (shown, shown)
    shell = os.environ.get("SHELL", "")
    targets = [(os.path.join(HOME, ".profile"), sh_block)]
    if "bash" in shell or os.path.isfile(os.path.join(HOME, ".bashrc")):
        targets.append((os.path.join(HOME, ".bashrc"), sh_block))
    if "zsh" in shell or os.path.isfile(os.path.join(HOME, ".zshrc")):
        targets.append((os.path.join(HOME, ".zshrc"), sh_block))
    if "fish" in shell:
        targets.append((os.path.join(HOME, ".config", "fish", "conf.d", "rofpalys.fish"), "# added by rofpalys install\nfish_add_path %s\n" % d))
    done = []
    for path, block in targets:
        try:
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    old = f.read()
            except OSError:
                old = ""
            if "added by rofpalys install" in old:
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(block)
            done.append(_short(path))
        except OSError:
            continue
    return done


def command_bytes(src):
    """The installed command is rofpalys.py with its first line  #!/usr/bin/env python3.  When Rofpalys was started with another Python (python3.11 next to an old python3),
    that one is written in instead."""
    with open(src, "rb") as f:
        data = f.read()
    exe = sys.executable
    d = shutil.which("python3")
    if not exe or (d and os.path.realpath(d) == os.path.realpath(exe)) or " " in exe or len(exe) > 110 or not data.startswith(b"#!") or b"\n" not in data:
        return data
    return b"#!" + exe.encode() + data[data.index(b"\n"):]


def same_bytes(path, data):
    try:
        with open(path, "rb") as f:
            return f.read() == data
    except OSError:
        return False


def old_python_message():
    info = sysinfo()
    fix = {"apt": "sudo apt-get install python3.8   (or any newer python3.x)", "dnf": "sudo dnf install python3.11", "zypper": "sudo zypper install python311 python311-tk python311-pip",
           "pacman": "sudo pacman -S python", "pkg": "pkg install python", "apk": "apk add python3", "xbps": "xbps-install -y python3", "brew": "brew install python"}.get(info["pm"] or "", "install Python 3.8 or newer")
    return ("Rofpalys needs Python %d.%d or newer - this is Python %d.%d.%d (%s).\n   %s:\n     %s\n   then start Rofpalys with that Python (for example  python3.11 %s install ).\n"
            "   The helper  rofpalys  (the file without .py, next to rofpalys_center/) picks the newest Python by itself:  sh rofpalys install"
            % (MIN_PY[0], MIN_PY[1], sys.version_info[0], sys.version_info[1], sys.version_info[2], sys.executable, info["name"], fix, SELF))


ROOT_SH = r'''#!/bin/sh
# Rofpalys - first start from the unpacked folder:   sh rofpalys install      (or  ./rofpalys install ).
# It finds a Python 3.8+ (installs one when there is none), then runs  rofpalys_center/rofpalys.py  with the same arguments.
# After  rofpalys install  the real command  rofpalys  is in your PATH, so later it is just:  rofpalys install   |   rofpalys   |   rofpalys gui
here=$(cd "$(dirname "$0")" 2>/dev/null && pwd)
main="$here/rofpalys_center/rofpalys.py"
[ -f "$main" ] || main="$here/rofpalys.py"
[ -f "$main" ] || { echo "rofpalys.py not found next to this script" >&2; exit 1; }
termux=""
{ [ -n "$TERMUX_VERSION" ] || [ -d /data/data/com.termux/files/usr ]; } && termux=1

find_python() {
    for p in python3.14 python3.13 python3.12 python3.11 python3.10 python3.9 python3.8 python3 python; do
        if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
            echo "$p"
            return 0
        fi
    done
    return 1
}

as_root() {
    if [ "$(id -u)" = 0 ] || [ -n "$termux" ]; then "$@"
    elif command -v sudo >/dev/null 2>&1; then sudo "$@"
    elif command -v doas >/dev/null 2>&1; then doas "$@"
    else echo "[rofpalys] needs root for:  $*" >&2; return 1
    fi
}

install_python() {
    echo "[rofpalys] no Python 3.8 or newer found - installing one ..."
    if [ -n "$termux" ]; then pkg install -y python
    elif command -v apt-get >/dev/null 2>&1; then
        as_root apt-get update
        for pk in python3 python3.8; do as_root apt-get install -y "$pk" && find_python >/dev/null && break; done
    elif command -v dnf >/dev/null 2>&1; then
        for pk in python3 python3.12 python3.11 python3.9; do as_root dnf install -y "$pk" && find_python >/dev/null && break; done
    elif command -v pacman >/dev/null 2>&1; then as_root pacman -S --needed --noconfirm python
    elif command -v zypper >/dev/null 2>&1; then
        for pk in python3 python313 python312 python311; do as_root zypper --non-interactive install "$pk" && find_python >/dev/null && break; done
    elif command -v apk >/dev/null 2>&1; then as_root apk add python3
    elif command -v xbps-install >/dev/null 2>&1; then as_root xbps-install -y python3
    else echo "[rofpalys] unknown system: install Python 3.8 or newer yourself, then run this again" >&2
    fi
}

py=$(find_python)
if [ -z "$py" ]; then
    install_python
    py=$(find_python)
fi
[ -n "$py" ] || { echo "[rofpalys] Python 3.8 or newer is needed (not found)." >&2; exit 1; }
exec "$py" "$main" "$@"
'''


def lyric_providers(args=(), quiet=False):
    """The lyric downloaders of CyroKayAI (musixmatch = the syncedlyrics package, lrcdl, lyriq, librelyrics) with pip -> True when all of them are there.
    Part of  rofpalys install ; alone:  rofpalys install lyric  (and the old  rofpalys lyrics providers install )."""
    d = libdir()
    if d is None or not os.path.isfile(os.path.join(d, "rofpalys_CyroKayAI_providers.py")):
        print("rofpalys_CyroKayAI_providers.py is missing.  Download it again, put it in Downloads or ~, then run:  rofpalys install")
        return False
    if d not in sys.path:
        sys.path.insert(0, d)
    try:
        import rofpalys_CyroKayAI_providers as PV
    except ImportError as e:
        print("rofpalys_CyroKayAI_providers.py could not be loaded: %s" % (e,))
        return False
    flags = [a for a in args if a.startswith("--") and a not in ("--dry-run", "--no-system", "--no-python", "--no-lyric", "--yes")]
    only = [a for a in args if not a.startswith("-") and a in PV.DEFAULT_ORDER]
    names = only or list(PV.DEFAULT_ORDER)
    if not quiet:
        print("Rofpalys %s - lyric downloaders: %s\n" % (VERSION, " -> ".join(names)))
    res = PV.install(names, flags, lambda m: print("  " + m))
    for n, (ok, msg) in res.items():
        print("  %-13s %s  %s" % (n, "ok    " if ok else "FAILED", msg))
    good = all(ok for ok, _ in res.values())
    print("\n" + PV.format_status("id" if os.environ.get("ROFPALYS_LANG", "").lower().startswith("id") else "en"))
    print("\n" + ("Done.  Musixmatch is the standard source.  To let the other downloaders help as well:  rofpalys lyrics source all" if good else
                  "Something could not be installed (a Python that is too old for one of them only skips that one).  Try again later:  rofpalys install lyric"))
    return good


def cmd_install_lyric(args=()):
    """rofpalys install lyric  (also: lyrics, lirik, and the old  rofpalys lyrics providers install ): only the lyric downloaders."""
    return 0 if lyric_providers(args) else 1


def cmd_install(args=(), auto=False):
    """rofpalys install = EVERYTHING in one command:  [1/4] the system packages this Linux / Termux needs (python tkinter, mpv, ffmpeg, yt-dlp, pip, numpy; chosen by the
    system: pkg, apt, dnf, pacman, zypper ...)  [2/4] the module files, the command, permissions and the app icon  [3/4] the Python helpers and the lyric downloaders
    (what  rofpalys lyrics providers install  did)  [4/4] the command in PATH and a check.  Every file is checked first; a cut-off copy is never installed.
    Flags: --dry-run (only show the system commands), --yes (also allow third-party repositories), --no-system, --no-python, --no-lyric, --break-system-packages."""
    args = list(args)

    def flag(*names):
        return any(a in args for a in names)
    dry, yes = flag("--dry-run", "-n"), flag("--yes", "-y")
    info = sysinfo()
    bp = bin_path()
    bdir = os.path.dirname(bp)
    path_ok = bdir in os.environ.get("PATH", "").split(os.pathsep)
    if not path_ok and os.path.isdir(bdir):
        os.environ["PATH"] = bdir + os.pathsep + os.environ.get("PATH", "")        # programs that pip --user puts there are found by the checks below
    if not auto:
        print("Rofpalys %s - installing on %s%s\n" % (VERSION, info["name"], (" - packages with %s" % info["pm"]) if info["pm"] else ""))
    left = []
    if not auto and not flag("--no-system"):
        print("[1/4] system packages")
        left = install_system(info, dry, yes)
        print()
    if dry:
        print("(dry run: nothing was changed. Without --dry-run the files, the app icon, the Python helpers and the lyric downloaders follow.)")
        return 0
    if not auto:
        print("[2/4] Rofpalys files and the app icon")
    found, target = find_sources(), install_dir()
    problems, done, warns = [], [], []
    names = list(MODULES) + sorted(n for n in found if n not in MODULES and n != "rofpalys.py")      # feature files are picked up automatically
    for name in names:
        chosen, errs = None, []
        for mt, src in found.get(name, []):
            st, why = inspect(src, name)
            if st in ("ok", "modified"):
                chosen = src
                if st == "modified":
                    warns.append("%s: %s" % (name, why))
                break
            errs.append("%s: %s" % (src, why))
        if chosen:
            dest = os.path.join(target, name)
            if os.path.realpath(chosen) != os.path.realpath(dest):
                with open(chosen, "rb") as f:
                    data = f.read()
                if not same_bytes(dest, data):                                              # a copy that is already there and the same is left alone
                    _put(chosen, dest)
                    done.append(name)
                if os.path.dirname(os.path.realpath(chosen)) == os.path.realpath(HOME):      # like the old `mv ~/rofpalys_*.py ...`
                    try:
                        os.remove(chosen)
                    except OSError:
                        pass
        else:
            have = os.path.join(target, name)
            if errs:
                problems.append("%s - %s" % (name, "; ".join(errs)))
            elif not os.path.isfile(have) and name in MODULES:
                problems.append("%s: not found (looked in %s, ~, Downloads)" % (name, os.path.dirname(SELF)))
            if os.path.isfile(have) and errs:
                st, why = inspect(have, name)
                if st in ("cut", "broken"):
                    problems.append("%s: the INSTALLED copy is also bad (%s)" % (name, why))
    cands = list(found.get("rofpalys.py", []))
    if SELF.endswith(".py") and not is_installed():
        cands.append((os.path.getmtime(SELF), SELF))
    for mt, src in sorted(cands, reverse=True):
        st, why = inspect(src, "rofpalys.py")
        if st in ("ok", "modified"):
            if os.path.realpath(src) != os.path.realpath(bp):
                want = command_bytes(src)
                if not same_bytes(bp, want):
                    os.makedirs(os.path.dirname(bp), exist_ok=True)
                    with open(bp + ".part", "wb") as f:
                        f.write(want)
                    os.replace(bp + ".part", bp)
                    done.append("rofpalys (command)")
            break
        problems.append("rofpalys.py (%s): %s" % (src, why))
    make_executable(bp)
    for m in names:
        make_executable(os.path.join(target, m))
    if done:
        print("[rofpalys] installed: " + ", ".join(done))
        print("           modules -> %s\n           command -> %s" % (target, bp))
    for w in warns:
        print("[rofpalys] note: " + w)
    wchanged, wprobs, wnotes = proj_install_all()
    if wchanged:
        print("[rofpalys] web page + servers: %s -> %s   (start it:  rofpalys server 1   or   rofpalys server 2 on the other phone)" % (", ".join(wchanged), install_dir()))
    for w in wnotes[:3]:
        print("[rofpalys] note: " + w)
    problems += wprobs
    menu = app_install(quiet=True) if os.path.isfile(bp) else []        # the icon in the application menu (Linux / Termux desktop): whatever else is wrong, it still starts the window
    if menu:
        print("[rofpalys] app icon: %s  (details: rofpalys app install;  take it away: rofpalys app remove)" % ", ".join(menu))
    old = legacy_app_files()
    if old:
        print("[rofpalys] note: the icon launcher is part of rofpalys.py now. These old files are not used any more and can be deleted:\n           " + "\n           ".join(old))
    if problems:
        print("[rofpalys] PROBLEMS - these files are incomplete. Download them again (tap the file card instead of pasting), then run  rofpalys install :")
        for pr in problems:
            print("   - " + pr)
        return 1
    if not done and not menu and not wchanged:
        print("[rofpalys] everything is already installed and up to date.")
    if auto:
        print("           (the system tools, numpy and the lyric downloaders:   rofpalys install   - it installs them by itself)")
        return 0
    print("\n[3/4] Python helpers and lyric downloaders")
    sys.path.insert(0, target)
    if flag("--no-python"):
        print("  skipped (--no-python)")
    else:
        python_helpers(info, False, [a for a in args if a == "--break-system-packages"])
    if flag("--no-lyric"):
        print("  lyric downloaders skipped (--no-lyric)")
    else:
        lyric_providers(args, quiet=True)
    print("\n[4/4] command and check")
    fixed = ensure_path(bp, path_ok)
    if fixed:
        print("  PATH: %s is now added in %s" % (_short(bdir), ", ".join(fixed)))
    if not path_ok and info["kind"] != "termux":
        print("  open a NEW terminal (or run:  export PATH=\"%s:$PATH\" ) - then  rofpalys  works from anywhere." % ("$HOME" + bdir[len(HOME):] if bdir.startswith(HOME) else bdir))
    if left:
        print("  not installed (some functions stay off): %s   ->  %s" % (", ".join(left), pkg_hint(*[k for k in left if candidates(info, k)])))
    cmd_doctor(target)
    print("\nDone.  Start:  rofpalys gui   (window)   |   rofpalys   (terminal)   |   rofpalys app   (the window with the logo)")
    return 0


def cmd_organize(args):
    """rofpalys organize [FOLDER] [--move]: the loose rofpalys_*.py files -> FOLDER/anrofty_rofpalys/<group>/ (FOLDER = here). Copies the newest COMPLETE copy of every
    file (a cut-off copy is never used); --move then removes the loose copies that are identical to what was put in the tree. The running file is never removed."""
    move = "--move" in args
    rest = [a for a in args if not a.startswith("-")]
    base = os.path.realpath(os.path.expanduser(rest[0])) if rest else os.getcwd()
    if os.path.basename(base) in ROOT_NAMES:
        root = base
    else:
        root = os.path.join(base, ROOT_NAME)
    found = find_sources()
    names = sorted(n for n in found if n != "rofpalys.py") + (["rofpalys.py"] if "rofpalys.py" in found or SELF.endswith(".py") else [])
    if not names:
        print("[rofpalys] no rofpalys_*.py files found (looked in: %s)" % ", ".join(source_dirs()))
        return 1
    placed, same, bad, removed = {}, 0, [], 0
    for name in names:
        cands = list(found.get(name, []))
        if name == "rofpalys.py" and SELF.endswith(".py") and os.path.isfile(SELF):
            cands.append((os.path.getmtime(SELF), SELF))
        chosen, errs = None, []
        for mt, src in sorted(cands, reverse=True):
            st, why = inspect(src, name)
            if st in ("ok", "modified"):
                chosen = src
                break
            errs.append("%s: %s" % (src, why))
        if not chosen:
            bad.append("%s - %s" % (name, "; ".join(errs) or "not found"))
            continue
        folder = folder_of(name)
        dest = os.path.join(root, folder, name)
        if os.path.realpath(chosen) == os.path.realpath(dest):
            same += 1
        else:
            _put(chosen, dest)
            placed.setdefault(folder, []).append(name)
        if move:
            try:
                with open(dest, "rb") as f:
                    want = hashlib.sha256(f.read()).hexdigest()
            except OSError:
                continue
            for mt, src in cands:
                if os.path.realpath(src) in (os.path.realpath(dest), os.path.realpath(SELF)) or os.path.realpath(os.path.dirname(src)).startswith(os.path.realpath(root)):
                    continue
                try:
                    with open(src, "rb") as f:
                        if hashlib.sha256(f.read()).hexdigest() == want:
                            os.remove(src)
                            removed += 1
                except OSError:
                    pass
    total = sum(len(v) for v in placed.values())
    print("[rofpalys] folder tree: %s" % root)
    for folder in LAYOUT:
        if folder in placed:
            print("  %-27s %2d new   %s" % (folder + "/", len(placed[folder]), ", ".join(n[len("rofpalys_"):-3] if n != "rofpalys.py" else n for n in placed[folder])))
    for folder in sorted(set(placed) - set(LAYOUT)):
        print("  %-27s %2d new" % (folder + "/", len(placed[folder])))
    print("[rofpalys] %d file(s) put in place, %d already there%s" % (total, same, (", %d loose copy(ies) removed" % removed) if move else ""))
    for b in bad:
        print("[rofpalys] NOT put in the tree (incomplete): " + b)
    cmd = os.path.join(root, "rofpalys_center", "rofpalys.py")
    if move and os.path.isfile(SELF) and not os.path.realpath(SELF).startswith(os.path.realpath(root) + os.sep):
        print("[rofpalys] this running file (%s) was not removed: it is the same as rofpalys_center/rofpalys.py, delete it yourself when you like" % SELF)
    helper = os.path.join(root, "rofpalys")                 # the helper script: runs rofpalys_center/rofpalys.py with a Python 3.8+ (installs one if there is none)
    try:
        if _write_text(helper, ROOT_SH, 0o755):
            print("[rofpalys] helper written: %s" % helper)
    except OSError:
        pass
    print("Install / start from the tree:  cd %s && sh rofpalys install      (afterwards just:  rofpalys install)" % root)
    print("                                or:  python3 %s install" % cmd)
    return 1 if bad else 0


def start_recorder(surface):
    """Start the statistics recorder (rofpalys_analytics.py) for this program: 'gui', 'tui' or 'daemon'. Silent and harmless when the file is missing or anything goes wrong:
    the music must never depend on its statistics."""
    if os.environ.get("ROFPALYS_NO_STATS"):
        return None
    try:
        import rofpalys_analytics as AN
        import rofpalys_engine as E
        return AN.start(E, surface)
    except Exception:
        return None


def cmd_daemon(d):
    """The player without a window: the control socket, the notification buttons and the alarms keep working (start it with `nohup rofpalys daemon &`)."""
    import signal
    sys.path.insert(0, d)
    import rofpalys_alarm as AL
    import rofpalys_control as CT
    import rofpalys_engine as E
    import rofpalys_stats as ST
    E.load_favorites()
    E.load_settings()
    ST.load()
    E.refresh_playlist()
    E.scan_library_async()
    on = CT.start(E, notify=E.notify_controls)
    if not on["socket"]:
        print("Another Rofpalys is already running (the control socket is taken). Close it first, or just use:  rofpalys ctl ...")
        return 1
    start_recorder("daemon")                               # statistics: what the daemon plays and what you do through ctl and the notification buttons
    AL.start(E.alarm_fire)
    stop = []
    for name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda *a: stop.append(1))
    print("Rofpalys daemon is running (notification buttons: %s). Steer it with:  rofpalys ctl help   |   Ctrl+C stops it." % ("on" if on["notification"] else "off"))
    print("Termux tip: run  termux-wake-lock  so Android does not put it to sleep (needed for alarms).")
    try:
        while not stop:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        AL.stop()
        CT.stop_server()
        E.shutdown()
    return 0


def cmd_reset(d, args):
    """Deep reset from the terminal. Deletes only what Rofpalys created for itself (see rofpalys_engine.reset_everything)."""
    sys.path.insert(0, d)
    import rofpalys_engine as E
    import rofpalys_library as lib
    pidf = os.path.join(lib.CACHE_DIR, "gui.pid")
    try:
        with open(pidf) as f:
            pid = int(f.read().strip() or 0)
        if pid and pid != os.getpid() and os.name != "nt":
            os.kill(pid, 0)
            print("The Rofpalys window is still open (pid %d). Close it first - otherwise it saves its old state again when it closes." % pid)
            return 1
    except (OSError, ValueError):
        pass
    keep = "--keep-favorites" in args
    keep_stats = "--keep-stats" in args
    an_dir = os.path.join(lib.CONFIG_DIR, "analytics")
    if os.path.isdir(an_dir) and not keep_stats:
        try:
            import rofpalys_analytics as AN
            if AN.status()["recording_elsewhere"]:
                print("A Rofpalys program (window, terminal player or daemon) is still open and writing statistics. Close it first.")
                return 1
        except Exception:
            pass
    targets = [p for p in (os.path.join(lib.CONFIG_DIR, n) for n in ("rof_settings.json", "gui.json", "rof_favorites.json", "theme.json")) if os.path.isfile(p)]
    size = 0
    for root, _, files in os.walk(lib.CACHE_DIR):
        size += sum(os.path.getsize(os.path.join(root, f)) for f in files if os.path.exists(os.path.join(root, f)))
    print("DEEP RESET will delete:")
    for p in targets:
        if keep and p.endswith("rof_favorites.json"):
            continue
        print("   " + p)
    print("   %s   (lyrics, CyroKayAI measurements, covers, videos, library cache - %.1f MB)" % (lib.CACHE_DIR, size / 1048576.0))
    if os.path.isdir(an_dir):
        an_size = sum(os.path.getsize(os.path.join(r_, f_)) for r_, _, fs_ in os.walk(an_dir) for f_ in fs_ if os.path.exists(os.path.join(r_, f_)))
        print("   %s   (%s - %.1f MB)" % (an_dir, "statistics history: KEPT because of --keep-stats" if keep_stats else "ALL statistics history (the tamper-evident log); keep it with --keep-stats", an_size / 1048576.0))
    print("NOT touched: your songs, your own .lrc files, the audio in Music/ROFPALys, the Rofpalys program files.")
    if not ("-y" in args or "--yes" in args):
        try:
            if input("Type RESET to continue: ").strip() != "RESET":
                print("Cancelled.")
                return 1
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return 1
    removed = E.reset_everything(keep_favorites=keep)
    if os.path.isdir(an_dir) and not keep_stats:
        try:
            shutil.rmtree(an_dir)
            removed = list(removed or []) + [an_dir]
        except OSError as e:
            print("could not remove %s: %s" % (an_dir, e))
    tj = os.path.join(lib.CONFIG_DIR, "theme.json")
    if os.path.isfile(tj):
        try:
            os.remove(tj)
            removed = list(removed or []) + [tj]
        except OSError:
            pass
    print("Done: %d item(s) removed. Start Rofpalys again - it begins like the first time." % len(removed))
    return 0


def cmd_update():
    d = libdir() or install_dir()
    os.makedirs(d, exist_ok=True)
    print("Updating from", REPO_RAW)
    ok = 0
    for name in ("rofpalys.py",) + MODULES + SUPPORT:
        try:
            data = fetch(name)
            compile(data, name, "exec")                    # never install a file that is not valid Python
            if b"rofpalys" not in data.lower():
                raise ValueError("does not look like a Rofpalys file")
        except Exception as e:
            if name not in SUPPORT:                        # an optional file that is not in the repository (yet) is no news
                print("  skip %-20s %s" % (name, e))
            continue
        dest = SELF if name == "rofpalys.py" else os.path.join(d, name)
        try:
            if os.path.exists(dest):
                shutil.copy2(dest, dest + ".bak")
            with open(dest + ".part", "wb") as f:
                f.write(data)
            os.replace(dest + ".part", dest)
            make_executable(dest)
            ok += 1
            print("  ok   %s" % name)
        except OSError as e:
            print("  FAIL %-20s %s" % (name, e))
    try:                                                   # GNU license text next to the code
        data = urllib.request.urlopen(LICENSE_URL, timeout=15).read()
        with open(os.path.join(d, "COPYING"), "wb") as f:
            f.write(data)
    except Exception:
        pass
    print("%d file(s) updated. (old versions kept as *.bak)" % ok)
    return 0 if ok else 1


def cmd_license(d):
    print("Rofpalys %s - Copyright (C) 2026 rofpalys-nagiryu" % VERSION)
    print("Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later).")
    print("This is free software: you may redistribute and modify it under the terms of the GPL.")
    print("There is NO WARRANTY, to the extent permitted by law.")
    print("Full text: " + LICENSE_URL)
    if d and os.path.isfile(os.path.join(d, "COPYING")):
        print("Local copy: " + os.path.join(d, "COPYING"))
    else:
        print("Get a local copy with:  rofpalys update")
    return 0


def cmd_integrate():
    """Termux: 'Share -> Termux' from any app runs ~/bin/termux-file-editor (files) and ~/bin/termux-url-opener (links)."""
    import rofpalys_library as lib
    if not lib.IS_TERMUX:
        print("integrate is for Termux only. On Linux/macOS/Windows, set Rofpalys as the 'open with' app for audio files:  rofpalys %f")
        return 1
    sh = os.path.join(PREFIX, "bin", "sh")
    binp = os.path.join(HOME, "bin")
    os.makedirs(binp, exist_ok=True)
    scripts = os.path.join(HOME, ".shortcuts")             # Termux:Widget shows every script in this folder as a button
    os.makedirs(scripts, exist_ok=True)
    for label, body in (("Rofpalys Play-Pause", "rofpalys ctl toggle"), ("Rofpalys Next", "rofpalys ctl next"), ("Rofpalys Previous", "rofpalys ctl prev"),
                        ("Rofpalys Sleep 30 min", "rofpalys ctl sleep 30"), ("Rofpalys Volume up", "rofpalys ctl vol +10"), ("Rofpalys Volume down", "rofpalys ctl vol -10")):
        p = os.path.join(scripts, label)
        if os.path.exists(p) and "rofpalys-hook" not in open(p, errors="replace").read():
            continue
        with open(p, "w") as f:
            f.write("#!%s\n# rofpalys-hook\n%s\n" % (sh, body))
        make_executable(p)
    print("  ok   %s  (Termux:Widget buttons: Play-Pause, Next, Previous, Sleep 30, Volume)" % scripts)
    hooks = {"termux-file-editor": 'exec rofpalys play "$@"',
             "termux-url-opener": 'case "$1" in\n  http*|*youtu*) exec rofpalys yt "$1" ;;\n  *) exec rofpalys play "$@" ;;\nesac'}
    for name, body in hooks.items():
        p = os.path.join(binp, name)
        if os.path.exists(p) and "rofpalys-hook" not in open(p, errors="replace").read():
            print("  skip %s (you already have your own; backup not touched)" % p)
            continue
        with open(p, "w") as f:
            f.write("#!%s\n# rofpalys-hook\n%s\n" % (sh, body))
        make_executable(p)
        print("  ok   " + p)
    print("Now in any app: Share -> Termux. Audio files open in Rofpalys; YouTube links download and play.")
    return 0


# ------------------------------------------------------------------ the app: the window with the Rofpalys logo, the menu entry and the Desktop icon
# All of this used to be four loose files (rofpalys_launcher.py, rofpalys_logo.svg, rofpalys_launcher.desktop, install_launcher.sh). Nothing needs tkinter until the window opens.
def logo_mod():
    """rofpalys_logo.py (the swirl logo: SVG, PNG icons, window icon): from the program folder, the tree this file lies in, or next to it -> the module, or None when the file is missing."""
    mod = sys.modules.get("rofpalys_logo")
    if mod is not None:
        return mod
    try:
        import rofpalys_logo as mod
        return mod
    except ImportError:
        pass
    dirs = [libdir()] + [os.path.dirname(pth) for _mt, pth in find_sources().get("rofpalys_logo.py", [])]
    for dd in dirs:
        if dd and os.path.isfile(os.path.join(dd, "rofpalys_logo.py")):
            if dd not in sys.path:
                sys.path.insert(0, dd)
            try:
                import rofpalys_logo as mod
                return mod
            except ImportError:
                continue
    return None


DESKTOP_ENTRY = """[Desktop Entry]
Type=Application
Name=Rofpalys
Comment=Rofpalys Music Suite (GUI / CLI)
Exec=%(gui)s
Icon=%(icon)s
Terminal=false
Categories=AudioVideo;Audio;Player;
Keywords=music;player;audio;lyrics;equalizer;
Actions=gui;cli;window;
X-Rofpalys-Menu=1

[Desktop Action gui]
Name=Buka GUI
Exec=%(gui)s

[Desktop Action cli]
Name=Buka CLI
Exec=%(cli)s

[Desktop Action window]
Name=Pilih mode (jendela GUI / CLI)
Exec=%(open)s
"""
APP_COLORS = dict(black="#07030f", panel="#0f0a22", brown="#7a2fd0", sand="#7df3ff", blue="#1765ff", sky="#bd32ff", cyan="#00eaff", green="#2ecc71", text="#e8f4ff", mute="#8a8fb0")      # the neon of the logo
APP_MODES = {"GUI": dict(sub="gui", color=APP_COLORS["cyan"], desc="Tampilan grafis - terminal disembunyikan"),
             "CLI": dict(sub="tui", color=APP_COLORS["sky"], desc="Mode terminal - diketik otomatis di terminal")}
_APP_T = "Rofpalys CLI"
APP_TERMS = (("xfce4-terminal", ["-T", _APP_T, "-x"]), ("gnome-terminal", ["--title", _APP_T, "--"]), ("mate-terminal", ["--title", _APP_T, "-x"]), ("konsole", ["-e"]),
             ("qterminal", ["-e"]), ("lxterminal", ["-t", _APP_T, "-e"]), ("alacritty", ["-t", _APP_T, "-e"]), ("kitty", ["--title", _APP_T]),
             ("x-terminal-emulator", ["-e"]), ("xterm", ["-T", _APP_T, "-e"]))


def app_log_path():
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(HOME, ".cache"), "rofpalys", "launcher.log")


def app_cmd(sub):
    """The command that starts Rofpalys in a sub-mode: THIS Python with THIS file (so the Python that has tkinter and the rest is the one that runs it)."""
    return [sys.executable or "python3", SELF, sub]


def app_log_tail():
    """The last line the started program wrote to launcher.log (what went wrong), shortened."""
    try:
        with open(app_log_path(), "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4000))
            lines = [x.strip() for x in f.read().decode("utf-8", "replace").splitlines() if x.strip()]
        return (lines[-1][:140] + " ...") if lines and len(lines[-1]) > 140 else (lines[-1] if lines else "")
    except OSError:
        return ""


def app_start(mode):
    """Starts Rofpalys in the chosen mode -> (ok, text for the window, process or None). GUI: in the background, the terminal is not shown (what it prints goes to launcher.log).
    CLI: a terminal window that runs  rofpalys tui  (it shows its own errors)."""
    cmd = app_cmd(APP_MODES[mode]["sub"])
    dn = subprocess.DEVNULL
    try:
        if mode == "GUI":
            lp = app_log_path()
            os.makedirs(os.path.dirname(lp), exist_ok=True)
            kw = {"start_new_session": True} if os.name == "posix" else {"creationflags": getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
            with open(lp, "ab") as log:
                proc = subprocess.Popen(cmd, stdin=dn, stdout=log, stderr=log, cwd=HOME, **kw)
            return True, "Rofpalys GUI dijalankan", proc
        import shlex
        script = (shlex.join(cmd) + '; rc=$?; [ $rc -ne 0 ] && { echo; read -r -p "[exit $rc] Enter untuk menutup..." _; }; exit $rc')
        for term, pre in APP_TERMS:
            if shutil.which(term):
                subprocess.Popen([term, *pre, "bash", "-lc", script], stdin=dn, stdout=dn, stderr=dn, start_new_session=True)
                return True, "CLI dibuka di " + term, None
        return False, "Terminal tidak ditemukan (pasang xterm / xfce4-terminal)", None
    except OSError as e:
        return False, str(e), None


def app_run(mode):
    """app_start without the process: (ok, text)."""
    ok, text, _proc = app_start(mode)
    return ok, text


def app_failed(proc, wait=1.2):
    """A GUI that was started a moment ago: did it die at once? -> the reason (log tail) or None when it is running (or ended well)."""
    if proc is None:
        return None
    try:
        rc = proc.wait(timeout=wait)
    except subprocess.TimeoutExpired:
        return None
    if rc in (0, None):
        return None
    return "gagal (kode %s): %s" % (rc, app_log_tail() or app_log_path())


def app_error_window(text, mode="GUI"):
    """The icon starts Rofpalys without a terminal, so a start that fails would be silent: a small window says why and offers the terminal version.
    Silent when there is no display or no tkinter (then there is nobody to show it to)."""
    try:
        import tkinter as tk
        root = tk.Tk()
    except Exception:
        return
    C = APP_COLORS
    root.title("Rofpalys")
    LG = logo_mod()
    if LG:
        LG.set_icon(root)
    root.configure(bg=C["black"])
    root.geometry("560x260")
    tk.Label(root, text="Rofpalys %s tidak bisa dibuka" % mode, bg=C["black"], fg="#e5534b", font=("DejaVu Sans", 13, "bold")).pack(pady=(16, 6))
    tk.Label(root, text=text, bg=C["black"], fg=C["text"], wraplength=520, justify="left", font=("DejaVu Sans", 10)).pack(padx=16, fill="x")
    tk.Label(root, text="Log: " + app_log_path(), bg=C["black"], fg=C["mute"], wraplength=520, justify="left", font=("DejaVu Sans", 9)).pack(padx=16, pady=(8, 0), fill="x")
    row = tk.Frame(root, bg=C["black"])
    row.pack(side="bottom", pady=14)

    def cli():
        ok, _t, _p = app_start("CLI")
        if ok:
            root.destroy()

    if mode == "GUI":
        tk.Button(row, text="Buka versi CLI", command=cli, bg=C["sky"], fg=C["black"], relief="flat", padx=16, pady=6).pack(side="left", padx=6)
    tk.Button(row, text="Tutup", command=root.destroy, bg=C["panel"], fg=C["text"], relief="flat", padx=16, pady=6).pack(side="left", padx=6)
    try:
        root.mainloop()
    except Exception:
        pass


def app_draw_logo(cv, cx, cy, r, accent):
    """The logo on a Tk canvas: the swirl of rofpalys_logo at the size that fits (a letter when that file is missing) -> the image (keep a reference to it)."""
    cv.delete("all")
    LG = logo_mod()
    size = int(max(48, min(256, r * 2)))
    size -= size % 16
    img = LG.photo(cv, size) if LG else None
    if img is not None:
        cv.create_image(cx, cy, image=img)
        return img
    cv.create_text(cx, cy, text="R", fill=accent, font=("DejaVu Sans", int(max(20, r * 0.9)), "bold"))
    return None


def app_window(mode):
    """The app window: the logo, a GUI / CLI menu and one big button. Keys: Enter = start, g / c = mode, Esc = close."""
    import tkinter as tk
    C = APP_COLORS

    class AppWindow(tk.Tk):
        def __init__(self, first):
            super().__init__()
            self.title("Rofpalys")
            LG = logo_mod()
            if LG:
                LG.set_icon(self)
            self._logo_sig, self._logo_img = None, None
            self.geometry("520x380")
            self.minsize(340, 300)
            self.configure(bg=C["black"])
            self.mode = tk.StringVar(value=first)
            top = tk.Frame(self, bg=C["panel"])
            top.pack(fill="x")
            self.mb = tk.Menubutton(top, bg=C["panel"], fg=C["text"], relief="flat", activebackground=C["brown"], activeforeground=C["text"], padx=12, pady=6,
                                    font=("DejaVu Sans", 11, "bold"))
            menu = tk.Menu(self.mb, tearoff=0, bg=C["panel"], fg=C["text"], activebackground=C["brown"], activeforeground=C["text"], selectcolor=C["green"])
            for m in APP_MODES:
                menu.add_radiobutton(label=m, variable=self.mode, value=m, command=self.refresh)
            self.mb["menu"] = menu
            self.mb.pack(side="left")
            tk.Label(top, text="ANROFTY", bg=C["panel"], fg=C["brown"], font=("DejaVu Sans", 9, "bold")).pack(side="right", padx=12)
            self.cv = tk.Canvas(self, bg=C["black"], highlightthickness=0)
            self.lbl_name = tk.Label(self, text="R O F P A L Y S", bg=C["black"], fg=C["text"])
            self.lbl_desc = tk.Label(self, bg=C["black"], fg=C["mute"])
            self.lbl_cmd = tk.Label(self, bg=C["black"], fg=C["sand"])
            self.btn = tk.Button(self, text="▶  JALANKAN", relief="flat", bd=0, fg=C["black"], padx=24, pady=8, command=self.go, font=("DejaVu Sans", 12, "bold"))
            self.lbl_status = tk.Label(self, bg=C["black"], fg=C["mute"], font=("DejaVu Sans", 9))
            # the text parts are packed from the bottom FIRST and the logo canvas LAST: a small window then shrinks the logo, never the button or the status line
            self.lbl_status.pack(side="bottom", pady=(0, 8))
            self.btn.pack(side="bottom", pady=8)
            for w in (self.lbl_cmd, self.lbl_desc, self.lbl_name):
                w.pack(side="bottom")
            self.cv.pack(fill="both", expand=True)
            self.cv.bind("<Configure>", lambda e: self.refresh())
            self.bind("<Return>", lambda e: self.go())
            self.bind("<Escape>", lambda e: self.destroy())
            self.bind("g", lambda e: self.set_mode("GUI"))
            self.bind("c", lambda e: self.set_mode("CLI"))

        def set_mode(self, m):
            self.mode.set(m)
            self.refresh()

        def refresh(self):
            m = self.mode.get()
            info = APP_MODES[m]
            w, h = self.cv.winfo_width(), self.cv.winfo_height()
            r = max(30, min(w, h) / 2 - 8)
            sig = (int(r * 2) // 16, w // 2, h // 2, info["color"] if logo_mod() is None else "")
            if sig != self._logo_sig:                                          # drawing the picture takes a moment: only when its size changed
                self._logo_sig = sig
                self._logo_img = app_draw_logo(self.cv, w / 2, h / 2, r, info["color"])
            fs = max(14, min(30, self.winfo_width() // 16))
            self.lbl_name.config(font=("DejaVu Sans", fs, "bold"))
            self.lbl_desc.config(text=info["desc"], font=("DejaVu Sans", 10))
            self.lbl_cmd.config(text="$ rofpalys " + info["sub"], font=("DejaVu Sans Mono", 10))
            self.mb.config(text="☰  %s  ▾" % m)
            self.btn.config(bg=info["color"], activebackground=info["color"])

        def go(self):
            ok, text, proc = app_start(self.mode.get())
            self.lbl_status.config(text=text, fg=C["green"] if ok else "#e5534b")
            if not ok:
                return
            if proc is None:
                self.after(700, self.destroy)                  # CLI: the terminal shows its own errors
            else:
                self.after(1300, lambda: self.settle(proc))

        def settle(self, proc):
            """The GUI was started 1.3 s ago: if it died at once, stay open and say why (launcher.log); otherwise this window is done."""
            why = app_failed(proc, wait=0)
            if why:
                self.lbl_status.config(text="Rofpalys " + why, fg="#e5534b", wraplength=max(200, self.winfo_width() - 24))
            else:
                self.destroy()

    AppWindow(mode).mainloop()


# --- the icon in the application menu (what install_launcher.sh did) - Linux and Termux desktops
def desktop_dir():
    """The Desktop folder (as the user's own settings name it: ~/.config/user-dirs.dirs), or None when there is none (or it is the home folder itself)."""
    cand = os.path.join(HOME, "Desktop")
    try:
        with open(os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config"), "user-dirs.dirs"), encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r'\s*XDG_DESKTOP_DIR\s*=\s*"?([^"\n]*)"?', line)
                if m and m.group(1).strip():
                    cand = m.group(1).strip().replace("$HOME", HOME).rstrip("/") or cand
    except OSError:
        pass
    return cand if os.path.isdir(cand) and os.path.realpath(cand) != os.path.realpath(HOME) else None


def app_linux():
    """Linux and Android (Termux) have application menus; Python 3.13+ calls the Termux platform 'android'."""
    return sys.platform.startswith(("linux", "android"))


def termux_share():
    """$PREFIX/share on Termux - where Termux's own programs (and the desktop menu) look - else None."""
    if PREFIX and "com.termux" in PREFIX and os.access(os.path.join(PREFIX, "share"), os.W_OK):
        return os.path.join(PREFIX, "share")
    return None


def data_homes():
    """The folders a menu entry can live in, the one Rofpalys writes to first: Termux $PREFIX/share (then ~/.local/share); elsewhere ~/.local/share ($XDG_DATA_HOME)."""
    xdg = os.environ.get("XDG_DATA_HOME")
    user = xdg or os.path.join(HOME, ".local", "share")
    sysd = termux_share()
    homes = [sysd, user] if (sysd and not xdg) else [user] + ([sysd] if sysd else [])
    return [h for i, h in enumerate(homes) if h not in homes[:i]]


def _icon_path(home):
    """The icon the menu entry points to: the 256 px PNG (every desktop reads a PNG by its path, an SVG only some)."""
    return os.path.join(home, "icons", "hicolor", "256x256", "apps", "rofpalys.png")


def _icon_files(home):
    """Every icon file Rofpalys writes under one data home: the scalable SVG and the PNGs of 48, 128 and 256 pixels."""
    base = os.path.join(home, "icons", "hicolor")
    return [os.path.join(base, "scalable", "apps", "rofpalys.svg")] + [os.path.join(base, "%dx%d" % (n, n), "apps", "rofpalys.png") for n in (48, 128, 256)]


def _entry_path(home):
    return os.path.join(home, "applications", "rofpalys.desktop")


def app_files():
    """Where the icon, the menu entry and the Desktop icon are written: {"icon", "entry", "desktop"?}."""
    home = data_homes()[0]
    out = {"icon": _icon_path(home), "entry": _entry_path(home)}
    dd = desktop_dir()
    if dd:
        out["desktop"] = os.path.join(dd, "rofpalys.desktop")
    return out


def _dq(arg):
    """One argument of an Exec= line, quoted the way the Desktop Entry specification wants it (spaces, quotes, $, backticks, backslash, %)."""
    arg = str(arg).replace("%", "%%")
    if re.match(r"^[A-Za-z0-9_@+=:,./%-]+$", arg):
        return arg
    return '"' + re.sub(r'(["`$])', r"\\\1", arg.replace("\\", "\\\\\\\\")) + '"'


def app_python():
    """The Python for Exec= lines. Termux (and pyenv, venvs) have  python  and  python3  that are the same program; which name started us depends on how Rofpalys was called
    ("python ~/rofpalys.py" or the  rofpalys  command), so the name is made the same every time: python3 when that is the same file as this Python, else what sys.executable says."""
    exe = sys.executable or "python3"
    try:
        real = os.path.realpath(exe)
        cand = os.path.join(os.path.dirname(exe), "python3")
        if os.path.isfile(cand) and os.path.realpath(cand) == real:
            return cand
    except OSError:
        pass
    return exe


def app_base():
    """The start of every Exec= line: this Python, the installed command (or this file), and  app."""
    exe = bin_path() if os.path.isfile(bin_path()) else SELF
    return "%s %s app" % (_dq(app_python()), _dq(exe))


def app_entry_text(icon):
    base = app_base()
    return DESKTOP_ENTRY % dict(open=base, gui=base + " --mode gui --now", cli=base + " --mode cli --now", icon=icon)


def app_owned(path):
    """Is this .desktop file ours (written by this launcher, or by the old install_launcher.sh)? Another one with the same name is never touched."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            t = f.read()
    except OSError:
        return False
    return "X-Rofpalys-Menu" in t or "rofpalys_launcher.py" in t


def _write_text(path, text, mode=None):
    """Writes the file when its content differs (a .part file first, so a crash never leaves half a file) -> True when something was written."""
    try:
        with open(path, encoding="utf-8") as f:
            same = f.read() == text
    except OSError:
        same = False
    if not same:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    if mode is not None:
        try:
            os.chmod(path, mode)                           # a launcher on the Desktop must be executable to be trusted
        except OSError:
            pass
    return not same


def _refresh_menu_cache(folder):
    exe = shutil.which("update-desktop-database")
    if exe:
        try:
            subprocess.run([exe, folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        except (OSError, subprocess.SubprocessError):
            pass
    icons = os.path.join(os.path.dirname(folder), "icons", "hicolor")
    exe = shutil.which("gtk-update-icon-cache")
    if exe and os.path.isdir(icons):                       # the icon theme cache: a new icon is found by name at once
        try:
            subprocess.run([exe, "-f", "-t", icons], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.SubprocessError):
            pass
    exe = shutil.which("xfdesktop")                        # XFCE: the desktop (icons + right-click menu) reads its files again, when we are inside that session
    if exe and os.environ.get("DISPLAY"):
        try:
            subprocess.run([exe, "--reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass


def _short(path):
    return ("~" + path[len(HOME):]) if HOME and path.startswith(HOME + os.sep) else path


def app_install(quiet=False, force=False):
    """Puts the logo (icon), the menu entry and - when there is a Desktop folder - the Desktop icon in place -> what was written, e.g. ["icon", "menu entry"] ([] = nothing to do / skipped).
    Linux and Termux desktops only; ROFPALYS_NO_MENU=1 turns it off (not for the explicit  rofpalys app install ). A file with that name that is not ours is left alone;
    an older entry of ours in another menu folder is removed (the one in your home folder would hide the new one)."""
    if not app_linux() or (os.environ.get("ROFPALYS_NO_MENU") and not force):
        if not quiet:
            print("The menu icon is for Linux desktops (also a Termux X11 / VNC desktop). Here, open the window with:  rofpalys app")
        return []
    f, changed = app_files(), []
    try:
        LG = logo_mod()
        if LG is None:
            print("[rofpalys] note: rofpalys_logo.py is missing - the menu entry has no icon (download it again, then  rofpalys install )")
        elif LG.write_icons(data_homes()[0]):
            changed.append("icon")
        text = app_entry_text(f["icon"])
        for key, label in (("entry", "menu entry"), ("desktop", "Desktop icon")):
            if key not in f:
                continue
            if os.path.exists(f[key]) and not app_owned(f[key]):
                print("[rofpalys] note: %s exists and is not Rofpalys's own - left alone" % f[key])
                continue
            if _write_text(f[key], text, 0o755):
                changed.append(label)
    except OSError as e:
        print("[rofpalys] could not write the app icon: %s" % e)
        return changed
    for home in data_homes()[1:]:                          # an older entry of ours somewhere else would hide (or double) the new one
        e = _entry_path(home)
        if os.path.isfile(e) and app_owned(e):
            try:
                os.remove(e)
                for i in _icon_files(home):
                    if os.path.isfile(i):
                        os.remove(i)
                changed.append("older entry in %s removed" % _short(home))
            except OSError:
                pass
    if changed:
        _refresh_menu_cache(os.path.dirname(f["entry"]))
    return changed


def app_remove():
    """Takes the icon, the menu entry and the Desktop icon away, wherever Rofpalys put them (only its own files) -> what was removed."""
    gone = []
    homes = data_homes()
    targets = [(_entry_path(h), "menu entry", True) for h in homes] + [(p, "Desktop icon", True) for p in [app_files().get("desktop")] if p] + [(i, "icon", False) for h in homes for i in _icon_files(h)]
    for p, label, check in targets:
        if not os.path.isfile(p) or (check and not app_owned(p)):
            continue
        try:
            os.remove(p)
            gone.append(label)
        except OSError as e:
            print("[rofpalys] could not remove %s: %s" % (p, e))
    if gone:
        _refresh_menu_cache(os.path.dirname(app_files()["entry"]))
    return gone


def app_status():
    """One line for  rofpalys doctor ."""
    if not app_linux():
        return "the menu icon is for Linux desktops; the window works everywhere:  rofpalys app"
    found = [h for h in data_homes() if os.path.isfile(_entry_path(h))]
    if not found:
        return "no menu icon yet ->  rofpalys app install   (the window:  rofpalys app)"
    home = found[0]
    entry = _entry_path(home)
    if not app_owned(entry):
        return "a menu entry named rofpalys.desktop that is not Rofpalys's own exists (left alone)"
    try:
        with open(entry, encoding="utf-8") as fh:
            same = fh.read() == app_entry_text(_icon_path(home))
    except OSError:
        same = False
    if same and os.path.isfile(_icon_path(home)):
        return "icon + menu entry installed (%s)%s" % (entry, "; Desktop icon too" if os.path.isfile(app_files().get("desktop", "")) else "")
    return "the menu entry is out of date (other Python or location, or the icon file is gone) ->  rofpalys app install"


def app_report():
    """What is where - printed by  rofpalys app install , so a missing icon can be traced."""
    f = app_files()
    for label, key in (("icon", "icon"), ("menu entry", "entry"), ("Desktop icon", "desktop")):
        if key in f:
            print("   %-13s %-8s %s" % (label, "ok" if os.path.isfile(f[key]) else "MISSING", f[key]))
        else:
            print("   %-13s none     no Desktop folder found (looked for ~/Desktop and in ~/.config/user-dirs.dirs)" % label)
    print("   starts with   %s" % app_base())
    print("   look for it:  Applications > Multimedia > Rofpalys  (and on the Desktop)")
    print("   not there yet? Menus are cached: restart the desktop (Termux X11: Stop Desktop, then start it again) or log out and in again.")


def cmd_app(args):
    """rofpalys app [--mode gui|cli] [--now]  |  rofpalys app install  |  rofpalys app remove"""
    import argparse
    ap = argparse.ArgumentParser(prog="rofpalys app", description="The Rofpalys app window (logo + GUI / CLI) and its menu icon.")
    ap.add_argument("action", nargs="?", choices=("install", "remove"), help="install = icon in the application menu and on the Desktop; remove = take it away")
    ap.add_argument("--mode", choices=("gui", "cli"), default="gui", help="the mode that is chosen when the window opens (default gui)")
    ap.add_argument("--now", action="store_true", help="start at once, without the window")
    a = ap.parse_args(args)
    if a.action == "install":
        if not app_linux():
            app_install()
            return 1
        done = app_install(force=True)
        print("[rofpalys] app icon: %s" % (", ".join(done) if done else "already in place"))
        app_report()
        return 0
    if a.action == "remove":
        gone = app_remove()
        print("[rofpalys] app icon removed: %s" % (", ".join(gone) if gone else "nothing of Rofpalys's own to remove"))
        return 0
    mode = a.mode.upper()
    if a.now:
        ok, text, proc = app_start(mode)
        why = app_failed(proc) if ok else None
        print(("Rofpalys " + why) if why else text)
        if why or not ok:
            app_error_window(("Rofpalys " + why) if why else text, mode)          # an icon has no terminal: the reason is shown in a small window
        return 0 if ok and not why else 1
    try:
        import tkinter as tk
    except ImportError:
        print("The app window needs tkinter:  %s   (or just:  rofpalys install)   |   or start directly:  rofpalys app --now   /   rofpalys tui" % pkg_hint("tk"))
        return 1
    try:
        app_window(mode)
    except tk.TclError as e:
        print("The app window could not open (%s).  It needs a graphical display (Termux: X11 / VNC).  Without one:  rofpalys tui" % e)
        return 1
    return 0


def cmd_doctor(d):
    import platform
    import rofpalys_library as lib
    import rofpalys_engine as E
    print("Rofpalys %s | Python %s | %s%s" % (VERSION, platform.python_version(), sys.platform, " (Termux)" if lib.IS_TERMUX else ""))
    cmd_verify(d)
    print("modules : %s" % d)
    print("config  : %s" % lib.CONFIG_DIR)
    names = [e["name"] for e in E.AVAILABLE_ENGINES]
    print("players : %s" % (", ".join(names) or "NONE"))
    if not names:
        print("   -> install one:  %s   (or just:  rofpalys install)" % pkg_hint("mpv"))
    elif "mpv" not in names and "ffplay" not in names and "VLC" not in names:
        print("   -> only basic players found: no seek. Better:  %s" % pkg_hint("mpv"))
    print("seek    : %s" % ("yes" if any(e.get("seek") or e["name"] == "PyGame" for e in E.AVAILABLE_ENGINES) else "no (needs mpv/ffplay/VLC/mplayer/PyGame)"))
    print("ffprobe : %s" % ("ok" if shutil.which("ffprobe") else "missing -> no song length;  " + pkg_hint("ffmpeg")))
    print("yt-dlp  : %s" % ("ok" if shutil.which("yt-dlp") else "missing -> no auto video / audio download;  " + pkg_hint("yt-dlp")))
    print("control : %s%s" % ("socket ok" if hasattr(__import__("socket"), "AF_UNIX") else "no unix sockets here (rofpalys ctl is off)",
                              "; notification buttons ready (termux-notification found)" if shutil.which("termux-notification") else ("; notification buttons need the Termux:API app + pkg install termux-api" if lib.IS_TERMUX else "")))
    print("effects : %s" % ("mpv/ffplay found: equalizer, speed, slowed+reverb work" if ("mpv" in names or "ffplay" in names) else "need mpv (%s) or ffplay" % pkg_hint("mpv")))
    print("spectrum: %s" % ("real audio visualizer ready (ffmpeg)" if shutil.which("ffmpeg") else "needs ffmpeg for the real visualizer; the simulation is used"))
    print("lyrics  : safety net LRCLIB + lyrics.ovh online%s" % ("; YouTube captions via yt-dlp" if shutil.which("yt-dlp") else " (install yt-dlp for YouTube captions)"))
    try:
        import rofpalys_CyroKayAI_providers as PV
        rows = PV.status()
        print("providers: %s" % "  >  ".join("%s %s" % (r["name"], ("ok" + (" " + r["version"] if r["version"] else "")) if r["installed"] else ("needs Python %d.%d+" % PV.MIN_PY[r["name"]]) if not r["python_ok"] else "MISSING") for r in rows))
        print("source  : %s" % ("ONLY Musixmatch (the standard); lyrics are forced onto the recording.  Other sources:  rofpalys lyrics source all" if PV.strict() else
                                "all sources, Musixmatch first.  Musixmatch only:  rofpalys lyrics source musixmatch"))
        if any(not r["installed"] and r["python_ok"] for r in rows):
            print("          -> install the missing ones:  rofpalys install lyric")
    except ImportError:
        print("providers: rofpalys_CyroKayAI_providers.py missing -> only the built-in LRCLIB / lyrics.ovh;  rofpalys install")
    try:
        import rofpalys_CyroKayAI_lyric as CK
        print("cyrokay : brain v%s | voice detector: %s | ffprobe (creator tags): %s | internet: %s | self-test: %s" % (
            CK.__version__, "full (numpy)" if CK.np is not None else "basic - for the full one: " + pkg_hint("numpy"), "ok" if shutil.which("ffprobe") else "missing (%s)" % pkg_hint("ffmpeg"),
            "online" if CK.internet_ok(force=True) else "offline", "OK" if CK.selftest(False) else "FAILED"))
        if CK.np is None:
            sb = os.path.join(PREFIX, "bin") if PREFIX else ""
            mine = bool(sb) and os.path.realpath(sys.executable).startswith(os.path.realpath(sb))
            print("          numpy    : missing for %s" % sys.executable)
            if PREFIX and not mine:
                print("          -> this is not Termux's own python (pyenv / venv): 'pkg install python-numpy' installs numpy for Termux's python, which this one cannot see.")
                print("             Either  pkg install python-numpy python-tkinter  and use Termux's python (pyenv global system),  or  pip install numpy  into this one (it compiles: slow).")
        try:
            import rofpalys_CyroKayAI_turbo as TB
            print("          processor: %s" % TB.describe())
        except ImportError:
            print("          processor: rofpalys_CyroKayAI_turbo.py missing -> single core")
        try:
            import rofpalys_CyroKayAI_memory as MEM
            print("          memory   : %s" % MEM.summary())
        except ImportError:
            print("          memory   : rofpalys_CyroKayAI_memory.py missing -> nothing is learned between songs")
        if not shutil.which("ffmpeg"):
            print("          -> without ffmpeg CyroKayAI cannot listen to the song: lyrics keep the times of the file, markers still work;  " + pkg_hint("ffmpeg"))
    except ImportError:
        print("cyrokay : rofpalys_CyroKayAI_lyric.py missing -> lyrics work the old way, without the exact sync;  rofpalys install")
    try:
        import rofpalys_analytics as AN
        print("stats   : %s" % AN.describe())
        print("          rofpalys stats  |  rofpalys stats verify  |  rofpalys stats export csv FILE  |  page: Statistics in the sidebar, or F7")
    except ImportError:
        print("stats   : rofpalys_analytics.py (+ _calc, _text) missing -> no statistics;  rofpalys install")
    except Exception as e:
        print("stats   : problem reading the statistics: %r" % (e,))
    try:
        import rofpalys_theme as TH
        print("look    : %s  (colours + shapes + type; rofpalys theme classic|modern|cyberpunk; window: Settings > Display, or F6)" % TH.INFO[TH.current()]["name"])
    except ImportError:
        print("look    : rofpalys_theme.py missing -> only the Classic look;  rofpalys install")
    try:                                                     # the Web Remote: what is saved (never the token itself)
        import json as _json
        if not os.path.isfile(os.path.join(d, "rofpalys_gui_remote.py")):
            raise FileNotFoundError("feature file not installed")
        with open(os.path.join(lib.CONFIG_DIR, "remote.json"), "r", encoding="utf-8") as _f:
            _rc = _json.load(_f)
        print("remote  : Web Remote is %s (%s, port %s);  the link and the switch are in the window: Settings > Tools > Remote Web" % ("ON at start" if _rc.get("enabled") else "off", "other devices on your Wi-Fi allowed" if _rc.get("lan") else "this device only", _rc.get("port", 8765)))
    except (OSError, ValueError):
        if os.path.isfile(os.path.join(d, "rofpalys_gui_remote.py")):
            print("remote  : Web Remote is off (window: Settings > Tools > Remote Web; it is off until you turn it on)")
        else:
            print("remote  : not installed (rofpalys_gui_remote.py is missing;  put it next to rofpalys.py, then  rofpalys install)")
    try:                                                     # the project folders: the page, the two servers, the folder for GitHub; is a server running
        for _name in ("rofpalys_web", "rofpalys_server_1", "rofpalys_server_2", "rofpalys_app"):
            _wd = proj_dir(_name)
            if _wd is None:
                print("folders : %s/ not here%s" % (_name, "" if _name == "rofpalys_app" else "  (put it next to rofpalys.py, then  rofpalys install)"))
                continue
            _pr, _nt = proj_check(_name, _wd)
            if _pr:
                print("folders : %s/ is incomplete (%s);  download it again, then  rofpalys install" % (_name, _pr[0]))
        _sd = None
        for _n in ("1", "2"):
            _sd, _w = _server_runs_from(_n)
            if _sd:
                sys.path.insert(0, _sd)
                try:
                    import rofpalys_web_server as _ws
                    _run = _ws.read_pid()
                finally:
                    sys.path.pop(0)
                    sys.modules.pop("rofpalys_web_server", None)
                if _run:
                    print("server  : server %s is RUNNING on port %s (%s%s)%s;  rofpalys server %s servers | stop | --help" % (
                        _run.get("role", _n), _run["port"], "Wi-Fi allowed" if _run.get("lan") else "this phone only", "",
                        (" at " + _run["url"]) if _run.get("url") else "", _run.get("role", _n)))
                    break
        else:
            print("server  : off.   Phone A:  rofpalys server 1 --tunnel      Phone B:  rofpalys server 2 --tunnel")
        _have = [k for k in ("android", "windows") if _apk_find(k)]
        print("apps    : downloads come from YOUR GitHub (folder rofpalys_app; rofpalys apk github)%s" % ((";  added by hand: " + ", ".join(_have)) if _have else ""))
    except Exception as e:
        print("server  : could not check the servers: %r" % (e,))
    print("app     : %s" % app_status())
    print("ffmpeg  : %s" % ("ok (cover conversion + video playback)" if shutil.which("ffmpeg") else "missing -> no cover art / video in the GUI;  " + pkg_hint("ffmpeg")))
    try:
        import PIL  # noqa: F401
        print("pillow  : ok (faster cover scaling)")
    except ImportError:
        print("pillow  : not installed (optional; ffmpeg is used instead)")
    try:
        import tkinter  # noqa: F401
        print("tkinter : ok (GUI available, display: %s)" % (os.environ.get("DISPLAY") or "none"))
    except ImportError:
        print("tkinter : missing -> GUI off;  " + pkg_hint("tk") + "   (or just:  rofpalys install)")
    if lib.IS_TERMUX:
        print("storage : %s" % ("ok" if os.path.isdir(os.path.join(HOME, "storage")) else "NOT linked -> run: termux-setup-storage"))
        print("volume  : %s" % ("termux-volume ok" if shutil.which("termux-volume") else "install Termux:API app + pkg install termux-api for the volume keys"))
    E.load_settings()
    t0 = time.time()
    roots = E._roots()
    print("scan    : roots = %s" % ", ".join(roots))
    n = len(lib.scan(roots, lib.AUDIO_EXTS, E.min_size_kb * 1024, skip_names=E.exclude_dirs))
    print("          %d songs found in %.1fs" % (n, time.time() - t0))
    return 0


def main(argv):
    os.environ["ROFPALYS_VERSION"] = VERSION                # shown in the header of the terminal player
    os.environ["ROFPALYS_LAUNCHER"] = SELF                  # the programs started from here (the GUI button "CLI", "7y" in the terminal) find their way back with it
    os.environ["ROFPALYS_VERSION"] = VERSION
    if sys.version_info < MIN_PY:
        print(old_python_message())
        return 1
    d = libdir()
    fix_permissions(d)                                     # chmod +x on every start, even for --version
    if "--version" in argv or "-V" in argv:
        print("Rofpalys " + VERSION)
        return 0
    if argv[:1] in (["--help"], ["-h"], ["help"]):
        print(HELP)
        return 0
    if argv[:1] == ["--license"] or argv[:1] == ["license"]:
        return cmd_license(d)
    if argv[:1] == ["update"]:
        return cmd_update()
    if argv[:1] == ["install"] and argv[1:2] and argv[1].lower() in ("lyric", "lyrics", "lirik"):
        return cmd_install_lyric(argv[2:])
    if argv[:3] == ["lyrics", "providers", "install"]:                      # the old command: it is part of  rofpalys install  now, and still works alone
        print("[rofpalys] the lyric downloaders are installed by  rofpalys install  now (together with everything else). Only them:  rofpalys install lyric\n")
        return cmd_install_lyric(argv[3:])
    if argv[:1] == ["install"]:
        return cmd_install(argv[1:])
    if argv[:1] == ["organize"]:
        return cmd_organize(argv[1:])
    if not is_installed() and not os.environ.get("ROFPALYS_NO_AUTO") and SELF.endswith(".py"):
        rc = cmd_install(auto=True)                        # first run from a downloaded file: set everything up, then carry on
        if rc != 0:
            return rc
        bp = bin_path()
        try:
            os.execv(sys.executable, [sys.executable, bp] + argv)
        except OSError:
            pass
        d = libdir()
    if argv[:1] == ["app"] and argv[1:2] in (["install"], ["remove"]):
        return cmd_app(argv[1:])                           # only files: no modules needed
    if argv[:1] == ["server"]:
        return cmd_server(argv[1:])                        # the servers (phone A / phone B) run on the standard library alone: the modules are only an extra
    if argv[:1] == ["web"]:
        return cmd_web(argv[1:])                           # the old name of  rofpalys server 1
    if argv[:1] == ["apk"]:
        return cmd_apk(argv[1:])                           # the apps (APK / Windows) of the web page: files only
    if d is None:
        print("Rofpalys: module files not found (rofpalys_engine.py, ...).")
        print("Download all the files into one folder (Downloads or ~) and run:  python3 rofpalys.py install   (or  sh rofpalys install)")
        return 1
    sys.path.insert(0, d)
    gone = [m for m in MODULES if not os.path.isfile(os.path.join(d, m))]
    if gone and argv[:1] not in (["verify"], ["reset"]):                       # a friendly message instead of a Python traceback
        print("Rofpalys: %d file(s) are missing in %s:\n   %s" % (len(gone), d, ", ".join(gone)))
        print("Download them again (tap the file card), put them in Downloads or ~, then run:  rofpalys install")
        return 1
    cmd, rest = (argv[0], argv[1:]) if argv and argv[0] in ("gui", "tui", "play", "scan", "yt", "doctor", "integrate", "media", "reset", "verify", "ctl", "now", "daemon", "features", "lyrics", "stats", "theme", "app", "lang") else (None, argv)
    if cmd == "app":
        return cmd_app(rest)
    if cmd == "lang":
        try:
            import rofpalys_i18n as I18N_
        except ImportError as e:
            print("rofpalys_i18n.py is missing: %s\nDownload it again (tap the file card), put it in Downloads or ~, then run:  rofpalys install" % e)
            return 1
        return I18N_.cli(rest)
    if cmd == "doctor":
        return cmd_doctor(d)
    if cmd == "integrate":
        return cmd_integrate()
    if cmd == "reset":
        return cmd_reset(d, rest)
    if cmd in ("ctl", "now"):
        import rofpalys_control as CT
        return CT.ctl_main((["now"] if cmd == "now" else []) + rest)
    if cmd == "daemon":
        return cmd_daemon(d)
    if cmd == "verify":
        return cmd_verify(d)
    if cmd == "features":
        return cmd_features(d)
    if cmd in ("stats", "theme"):
        mod = "rofpalys_analytics" if cmd == "stats" else "rofpalys_theme"
        try:
            M_ = __import__(mod)
        except ImportError as e:
            print("%s.py (or a file it needs) is missing: %s\nDownload it again (tap the file card), put it in Downloads or ~, then run:  rofpalys install" % (mod, e))
            return 1
        return M_.cli(rest)
    if cmd == "lyrics":
        try:
            import rofpalys_CyroKayAI_lyric as CK
        except ImportError:
            print("rofpalys_CyroKayAI_lyric.py is missing.  Download it again (tap the file card), put it in Downloads or ~, then run:  rofpalys install")
            return 1
        return CK.cli(rest)
    import rofpalys_library as lib
    if cmd == "scan":
        import rofpalys_engine as E
        E.load_settings()
        t0 = time.time()
        found = E.scan_library_sync()
        print("%d songs in %.1fs" % (len(found), time.time() - t0))
        for p in sorted(found)[:15]:
            print("  " + p)
        if len(found) > 15:
            print("  ... and %d more" % (len(found) - 15))
        if not found and lib.storage_hint():
            print("Hint: " + lib.storage_hint())
        return 0
    if cmd == "media":
        import rofpalys_media as M
        if rest[:1] == ["reset"]:
            M.reset_all()
            print("Downloaded cover art and video deleted (your own files were not touched).")
        a, v = M.cache_info()
        print("Cover art cache: %.1f MB | Video cache: %.1f MB | %s" % (a, v, M.MEDIA_DIR))
        return 0
    if cmd == "yt":
        if not rest:
            print("usage: rofpalys yt URL")
            return 1
        import rofpalys_tui
        start_recorder("tui")
        rofpalys_tui.run([], yt=rest[0])
        return 0
    paths, skipped = lib.resolve_inputs([a for a in rest if not a.startswith("--")])
    for s in skipped:
        print("skipped (not an audio file / folder / unreachable): " + s)
    if cmd == "gui":
        import rofpalys_gui
        if not hasattr(rofpalys_gui, "main"):
            print("rofpalys_gui.py is incomplete (cut off while pasting).  Check with:  rofpalys verify")
            return 1
        start_recorder("gui")
        return rofpalys_gui.main(paths)
    import rofpalys_tui
    if not hasattr(rofpalys_tui, "run"):
        print("rofpalys_tui.py is incomplete (cut off while pasting).  Check with:  rofpalys verify")
        return 1
    start_recorder("tui")
    rofpalys_tui.run(paths)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:                                 # e.g.  rofpalys ctl help | head
        sys.exit(0)

# END-OF-FILE rofpalys.py
