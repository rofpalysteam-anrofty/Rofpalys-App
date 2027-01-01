#!/usr/bin/env python3
# Rofpalys - release notes from CHANGELOG.md (used by .github/workflows/rofpalys-apps.yml, and you can run it by hand).
#
# Copyright (C) 2026 rofpalys-nagiryu
# License: GPL-3.0-or-later (see: rofpalys --license)
#
#   python3 tools/release_notes.py 5.21.0 --repo USER/REPO [--sums dist/SHA256SUMS.txt]   the text of the Release (markdown)
#   python3 tools/release_notes.py 5.21.0 --title                                          the title of the Release
#   python3 tools/release_notes.py --list                                                  every version of CHANGELOG.md, newest first
#
# A heading of CHANGELOG.md looks like   ## [5.21.0] - 2026-12-18 - Media notification and background playback
# A version without a section still gets a short, valid text (the build never fails because of the notes).
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHANGELOG = os.path.join(os.path.dirname(HERE), "CHANGELOG.md")
HEAD = re.compile(r"^## \[(\d+\.\d+\.\d+)\](?:\s+-\s+(\d{4}-\d{2}-\d{2}))?(?:\s+-\s+(.+?))?\s*$")


def sections(path=CHANGELOG):
    """[(version, date, headline, body)] newest first (the order of the file)."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    out, cur = [], None
    for ln in lines:
        m = HEAD.match(ln)
        if m:
            cur = [m.group(1), m.group(2) or "", (m.group(3) or "").strip(), []]
            out.append(cur)
        elif cur is not None:
            cur[3].append(ln)
    return [(v, d, h, "\n".join(b).strip()) for v, d, h, b in out]


def find(version, path=CHANGELOG):
    for s in sections(path):
        if s[0] == version:
            return s
    return None


def title(version, path=CHANGELOG):
    s = find(version, path)
    return "Rofpalys %s - %s" % (version, s[2]) if s and s[2] else "Rofpalys %s" % version


def notes(version, repo="", sums="", path=CHANGELOG):
    s = find(version, path)
    out = []
    if s:
        if s[2]:
            out.append("**%s**%s" % (s[2], (" - " + s[1]) if s[1] else ""))
            out.append("")
        # "### Added" -> "#### Added": the Release page has its own big title
        out.append(re.sub(r"(?m)^### ", "#### ", s[3]))
    else:
        out.append("Rofpalys apps %s" % version)
    out += ["", "---", "", "### Install", ""]
    out.append("- **Android** - download `Rofpalys.apk`, open it, allow \"install unknown apps\" for your browser once, tap *Install*.")
    out.append("- **Windows** - download `Rofpalys-Windows.zip`, unzip it, open `Rofpalys.exe` (Windows may warn: the program is not code-signed - *More info > Run anyway*).")
    r = repo or "USER/REPO"
    d = "~/" + r.split("/")[-1]
    out.append("- **Termux / Linux** - `pkg install -y git python`, then `git clone --depth 1 https://github.com/%s.git %s` and `sh %s/termux/install.sh`." % (r, d, d))
    out.append("- **Everything in one zip** - `rofpalys_%s_full.zip`: the whole Rofpalys (`sh rofpalys install`) with the sources of the apps. The zips of **every version** are kept in the folder [zips/](https://github.com/%s/tree/main/zips) of this repository." % (version, r))
    out.append("- **First start** - type the address of your Rofpalys server (or both addresses, phone A and phone B, separated by a space), then sign in or make a free account.")
    out += ["", "### Check the files", ""]
    sums = (sums or "").strip()
    if sums and os.path.isfile(sums):
        with open(sums, encoding="utf-8") as f:
            body = f.read().strip()
        out += ["SHA-256 of the files of this release (also attached as `SHA256SUMS.txt`):", "", "```", body, "```"]
    else:
        out.append("The SHA-256 of every file of this release is in the attached `SHA256SUMS.txt`.")
    if repo:
        out += ["", "Everything that changed in every version: [CHANGELOG.md](https://github.com/%s/blob/main/CHANGELOG.md)" % repo]
    return "\n".join(out).rstrip() + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description="Rofpalys release notes from CHANGELOG.md")
    ap.add_argument("version", nargs="?")
    ap.add_argument("--repo", default="")
    ap.add_argument("--sums", default="")
    ap.add_argument("--title", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--changelog", default=CHANGELOG)
    a = ap.parse_args(argv)
    if a.list:
        for s in sections(a.changelog):
            print(s[0])
        return 0
    if not a.version or not re.match(r"^\d+\.\d+\.\d+$", a.version):
        ap.error("give a version like 5.21.0")
    if a.title:
        print(title(a.version, a.changelog))
    else:
        sys.stdout.write(notes(a.version, a.repo, a.sums, a.changelog))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
