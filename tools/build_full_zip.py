#!/usr/bin/env python3
"""Rofpalys - build the "full" install zip of one version.

    python3 tools/build_full_zip.py                    the working tree  -> zips/rofpalys_<VERSION>_full.zip
    python3 tools/build_full_zip.py --ref v5.19.0      what a tag (or any commit) held -> zips/rofpalys_5.19.0_full.zip
    python3 tools/build_full_zip.py --out DIR          put the zip somewhere else (default: zips/ of this repository)
    python3 tools/build_full_zip.py --all-tags         every tag v*.*.* that has no zip yet

What is inside (the layout that `sh rofpalys install` expects):
    anrofty_rofpalys/                   = termux/player/   the whole Rofpalys (rofpalys, rofpalys_center, rofpalys_web, rofpalys_server_1 ...)
    anrofty_rofpalys/rofpalys_app/      = everything else of this repository (android/, windows/, shell/, tools/, docs/ ...)
    anrofty_rofpalys/BACA_DULU.md       = docs/PASANG.id.md (the Indonesian setup guide), when the version has it

The zip of a version never contains zips/ itself. Every zip is listed with its SHA-256 in zips/SHA256SUMS.txt.
Only the Python standard library and git are needed.  Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later
"""
import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
import time
import zipfile

ROOT = "anrofty_rofpalys"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def git(*args, binary=False):
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, check=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def files_of(ref):
    """[(path, executable, read())] of a ref, or of the working tree when ref is None."""
    out = []
    if ref is None:
        for f in git("ls-files", "-co", "--exclude-standard").split("\n"):
            p = os.path.join(REPO, f)
            if f and os.path.isfile(p):
                out.append((f, bool(os.stat(p).st_mode & 0o111), (lambda p=p: open(p, "rb").read())))
    else:
        for ln in git("ls-tree", "-r", ref).split("\n"):
            m = re.match(r"^(\d+) blob [0-9a-f]+\t(.+)$", ln)
            if m:
                out.append((m.group(2), m.group(1) == "100755", (lambda f=m.group(2): git("show", "%s:%s" % (ref, f), binary=True))))
    return [x for x in out if not x[0].startswith("zips/")]


def build(ref, out_dir):
    files = files_of(ref)
    byname = {f: (x, r) for f, x, r in files}
    if "VERSION" not in byname:
        sys.exit("no VERSION file in %s" % (ref or "the working tree"))
    version = byname["VERSION"][1]().decode().strip()
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        sys.exit("VERSION is not like 5.21.0: %r" % version)
    when = int(git("log", "-1", "--format=%ct", ref).strip()) if ref else int(os.environ.get("SOURCE_DATE_EPOCH") or time.time())
    dt = time.gmtime(when)[:6]
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "rofpalys_%s_full.zip" % version)
    if os.path.exists(out):
        os.remove(out)

    def add(z, arc, data, exe):
        zi = zipfile.ZipInfo(arc, date_time=dt)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = (stat.S_IFREG | (0o755 if exe else 0o644)) << 16
        z.writestr(zi, data, compresslevel=9)

    n = 0
    with zipfile.ZipFile(out, "w") as z:
        for f, exe, read in sorted(files):
            arc = ROOT + "/" + f[len("termux/player/"):] if f.startswith("termux/player/") else ROOT + "/rofpalys_app/" + f
            add(z, arc, read(), exe)
            n += 1
        if "docs/PASANG.id.md" in byname:
            add(z, ROOT + "/BACA_DULU.md", byname["docs/PASANG.id.md"][1](), False)
            n += 1
    sums = os.path.join(out_dir, "SHA256SUMS.txt")
    h = hashlib.sha256(open(out, "rb").read()).hexdigest()
    lines = [x for x in (open(sums).read().split("\n") if os.path.exists(sums) else []) if x.strip() and not x.endswith("  " + os.path.basename(out))]
    lines.append("%s  %s" % (h, os.path.basename(out)))
    lines.sort(key=lambda x: [int(p) if p.isdigit() else 0 for p in re.findall(r"\d+", x.split("  ", 1)[1])])
    open(sums, "w").write("\n".join(lines) + "\n")
    print("%s  %d files  %d KB  sha256 %s..." % (out, n, os.path.getsize(out) // 1024, h[:16]))
    return out


def main():
    ap = argparse.ArgumentParser(description="build the full Rofpalys zip of a version")
    ap.add_argument("--ref", help="a tag or commit (default: the working tree)")
    ap.add_argument("--out", default=os.path.join(REPO, "zips"), help="folder for the zip (default: zips/)")
    ap.add_argument("--all-tags", action="store_true", help="build the zip of every tag vX.Y.Z that has none yet")
    a = ap.parse_args()
    if a.all_tags:
        for t in git("tag", "--list", "v*.*.*").split():
            v = t[1:]
            if not os.path.exists(os.path.join(a.out, "rofpalys_%s_full.zip" % v)):
                build(t, a.out)
        return
    build(a.ref, a.out)


if __name__ == "__main__":
    main()
