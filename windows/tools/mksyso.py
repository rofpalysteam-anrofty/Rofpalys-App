#!/usr/bin/env python3
"""Rofpalys: make the Windows resources (the icon of Rofpalys.exe + an app manifest) without any Windows tool.
It writes   rofpalys_windows_<arch>.syso   (a COFF object with a .rsrc section) that `go build` links into the exe automatically,
and   res/rofpalys.ico   (the icon file, also used for the shortcuts).
Needs: Python 3, Pillow, rsvg-convert (or ImageMagick `convert`) to draw the logo.   Usage:  python3 tools/mksyso.py [logo.svg]
Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later"""
import io, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZES = (16, 24, 32, 48, 64, 128, 256)
MANIFEST = b"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <assemblyIdentity type="win32" name="rofpalys.windows" version="5.18.0.0"/>
  <description>Rofpalys - music from your own phone</description>
  <trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application>
    <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/><supportedOS Id="{1f676c76-80e1-4239-95bb-83d0f6d0da78}"/>
  </application></compatibility>
</assembly>
"""
MACHINES = {"amd64": (0x8664, 0x0003), "386": (0x014C, 0x0007), "arm64": (0xAA64, 0x0002)}   # machine, IMAGE_REL_*_ADDR32NB


def draw_png(svg, size):
    try:
        return subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), svg], check=True, capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return subprocess.run(["convert", "-background", "none", "-density", "384", svg, "-resize", "%dx%d" % (size, size), "png:-"], check=True, capture_output=True).stdout


def make_ico(pngs):
    head = struct.pack("<HHH", 0, 1, len(pngs))
    off = 6 + 16 * len(pngs)
    ents, blobs = b"", b""
    for size, data in pngs:
        w = 0 if size >= 256 else size
        ents += struct.pack("<BBBBHHII", w, w, 0, 0, 1, 32, len(data), off + len(blobs))
        blobs += data
    return head + ents + blobs


class Res:
    """a tiny resource tree: type -> name -> lang -> bytes"""
    def __init__(self):
        self.t = {}
    def add(self, rtype, name, lang, data):
        self.t.setdefault(rtype, {}).setdefault(name, {})[lang] = data

    def build(self):
        # layout: directories first (root, type dirs, name dirs, lang dirs), then data entries, then the data blobs
        dirs, entries = [], []          # collected in order
        def dsize(n): return 16 + 8 * n
        types = sorted(self.t)
        offs = {}
        pos = dsize(len(types))
        for ty in types:
            offs[("t", ty)] = pos
            pos += dsize(len(self.t[ty]))
        for ty in types:
            for nm in sorted(self.t[ty]):
                offs[("n", ty, nm)] = pos
                pos += dsize(len(self.t[ty][nm]))
        leaves = []
        for ty in types:
            for nm in sorted(self.t[ty]):
                for lg in sorted(self.t[ty][nm]):
                    leaves.append((ty, nm, lg))
        for lf in leaves:
            offs[("e",) + lf] = pos
            pos += 16
        blob_start = pos
        blobs, boff = b"", {}
        for lf in leaves:
            boff[lf] = blob_start + len(blobs)
            d = self.t[lf[0]][lf[1]][lf[2]]
            blobs += d + b"\0" * (-len(d) % 4)
        out = b""
        def dirhdr(n): return struct.pack("<IIHHHH", 0, 0, 0, 0, 0, n)
        out += dirhdr(len(types)) + b"".join(struct.pack("<II", ty, 0x80000000 | offs[("t", ty)]) for ty in types)
        for ty in types:
            out += dirhdr(len(self.t[ty])) + b"".join(struct.pack("<II", nm, 0x80000000 | offs[("n", ty, nm)]) for nm in sorted(self.t[ty]))
        for ty in types:
            for nm in sorted(self.t[ty]):
                out += dirhdr(len(self.t[ty][nm])) + b"".join(struct.pack("<II", lg, offs[("e", ty, nm, lg)]) for lg in sorted(self.t[ty][nm]))
        relocs = []
        for lf in leaves:
            relocs.append(len(out))                                      # the OffsetToData field of this data entry (RVA, so it gets a relocation)
            out += struct.pack("<IIII", boff[lf], len(self.t[lf[0]][lf[1]][lf[2]]), 0, 0)
        assert len(out) == blob_start
        return out + blobs, relocs


def coff(rsrc, relocs, machine, rel_type):
    n = len(relocs)
    raw_off = 20 + 40
    rel_off = raw_off + len(rsrc)
    sym_off = rel_off + 10 * n
    hdr = struct.pack("<HHIIIHH", machine, 1, 0, sym_off, 2, 0, 0)
    sec = struct.pack("<8sIIIIIIHHI", b".rsrc", 0, 0, len(rsrc), raw_off, rel_off, 0, n, 0, 0xC0000040)
    rel = b"".join(struct.pack("<IIH", r, 0, rel_type) for r in relocs)   # symbol 0 = the .rsrc section
    sym = struct.pack("<8sIhHBB", b".rsrc", 0, 1, 0, 3, 1) + struct.pack("<IHHIHBBBB", len(rsrc), n, 0, 0, 0, 0, 0, 0, 0)[:18]
    return hdr + sec + rsrc + rel + sym + struct.pack("<I", 4)


def main():
    svg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(ROOT), "shell", "logo.svg")
    pngs = [(s, draw_png(svg, s)) for s in SIZES]
    os.makedirs(os.path.join(ROOT, "res"), exist_ok=True)
    ico = make_ico(pngs)
    open(os.path.join(ROOT, "res", "rofpalys.ico"), "wb").write(ico)
    r = Res()
    grp = struct.pack("<HHH", 0, 1, len(pngs))
    for i, (s, data) in enumerate(pngs, 1):
        r.add(3, i, 0x0409, data)                                       # RT_ICON
        w = 0 if s >= 256 else s
        grp += struct.pack("<BBBBHHIH", w, w, 0, 0, 1, 32, len(data), i)
    r.add(14, 1, 0x0409, grp)                                           # RT_GROUP_ICON
    r.add(24, 1, 0x0409, MANIFEST)                                      # RT_MANIFEST
    rsrc, relocs = r.build()
    for arch, (mach, rt) in MACHINES.items():
        open(os.path.join(ROOT, "rofpalys_windows_%s.syso" % arch), "wb").write(coff(rsrc, relocs, mach, rt))
    print("icon %d bytes, resources %d bytes, %d data entries" % (len(ico), len(rsrc), len(relocs)))


if __name__ == "__main__":
    main()
