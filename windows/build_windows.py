#!/usr/bin/env python3
"""Build Rofpalys-Windows.zip (Rofpalys.exe + README + Install.cmd + icon) on any computer that has Go (1.21+) and Python 3 -
Linux, macOS, Windows or Termux (pkg install golang). The exe is cross-compiled; no C compiler, no Windows tools, no downloads (Go standard library only).
    python3 build_windows.py [--version 5.20.2] [--out ../dist] [--arm64]
Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later"""
import argparse, os, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def crlf(data):
    return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="5.20.2")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "dist"))
    ap.add_argument("--arm64", action="store_true", help="build for Windows on ARM instead of x64")
    a = ap.parse_args()
    go = shutil.which("go")
    if not go:
        sys.exit("Go is not installed (https://go.dev/dl  or  pkg install golang).")
    arch = "arm64" if a.arm64 else "amd64"
    # the connect screen is shared with the Android app: copy it next to main.go (go:embed cannot reach outside the folder)
    src, dst = os.path.join(HERE, "..", "shell"), os.path.join(HERE, "shell")
    sync = os.path.join(HERE, "..", "tools", "sync_shell.py")
    if os.path.isfile(sync):                       # copies the shell and writes the built-in server address(es) (server.json) into it
        subprocess.run([sys.executable, sync], check=True)
    elif os.path.isdir(src):
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
    if not os.path.isdir(dst):
        sys.exit("shell/ is missing")
    if not os.path.exists(os.path.join(HERE, "rofpalys_windows_%s.syso" % arch)) or not os.path.exists(os.path.join(HERE, "res", "rofpalys.ico")):
        print("making the icon and resources ...")
        try:
            subprocess.run([sys.executable, os.path.join(HERE, "tools", "mksyso.py")], check=True)
        except (subprocess.CalledProcessError, OSError):
            print("  (no icon: rsvg-convert / Pillow missing - the exe works without it)")
    exe = os.path.join(HERE, "Rofpalys.exe")
    env = dict(os.environ, GOOS="windows", GOARCH=arch, CGO_ENABLED="0", GOFLAGS="-mod=mod")
    print("go build (windows/%s) ..." % arch)
    subprocess.run([go, "build", "-trimpath", "-ldflags", "-s -w -H=windowsgui -X main.version=" + a.version, "-o", exe, "."], cwd=HERE, env=env, check=True)
    os.makedirs(a.out, exist_ok=True)
    zp = os.path.abspath(os.path.join(a.out, "Rofpalys-Windows.zip"))
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(exe, "Rofpalys/Rofpalys.exe")
        for n in ("README.txt", "Install.cmd", "Uninstall.cmd"):
            z.writestr("Rofpalys/" + n, crlf(open(os.path.join(HERE, "dist_src", n), "rb").read()))
        ico = os.path.join(HERE, "res", "rofpalys.ico")
        if os.path.exists(ico):
            z.write(ico, "Rofpalys/rofpalys.ico")
    os.remove(exe)
    print("done: %s (%d KB)" % (zp, os.path.getsize(zp) // 1024))


if __name__ == "__main__":
    main()
