#!/usr/bin/env python3
"""Rofpalys for Android - build Rofpalys.apk WITHOUT Gradle, with the plain Android SDK tools (works on a PC or on Termux).

    python3 build_apk.py [--version 5.21.0] [--out FILE] [--android-jar PATH] [--keystore FILE] [--install]

What it needs (the Android SDK "build-tools" + one platform, and a JDK 17+):
    aapt2  d8 (or dx)  zipalign (optional)  apksigner    javac  keytool        android.jar (platforms/android-34/android.jar or newer, >= 26)
They are found through ANDROID_HOME / ANDROID_SDK_ROOT (build-tools/<newest>, platforms/android-<newest>) or on PATH.
PC:      install "Android command-line tools", then  sdkmanager "build-tools;34.0.0" "platforms;android-34"
Termux:  pkg install openjdk-17 aapt2 apksigner d8   (and an android.jar: pass it with --android-jar)
No SDK at hand?  Put this repository on GitHub - the workflow (.github/workflows/rofpalys-apps.yml) builds it - or use Android Studio / `gradle assembleRelease` with this folder.

The APK is signed with YOUR key, created on the first run in ~/.config/rofpalys/android/ (back it up: a new APK only installs over the old
one when it has the same key). The result goes to ~/.config/rofpalys/web/apps/Rofpalys.apk (only used by a server whose GitHub is not set).
Copyright (C) 2026 rofpalys-nagiryu - GPL-3.0-or-later"""
import argparse, glob, os, re, secrets, shutil, struct, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "app", "src", "main")
PKG = "org.rofpalys.app"
WIN = os.name == "nt"


def die(msg):
    print("error: " + msg, file=sys.stderr)
    sys.exit(1)


def run(cmd, **kw):
    print("  $ " + " ".join(str(c) for c in cmd)[:200])
    r = subprocess.run([str(c) for c in cmd], **kw)
    if r.returncode != 0:
        die("%s failed (exit %d)" % (os.path.basename(str(cmd[0])), r.returncode))
    return r


def verkey(p):
    return [int(x) if x.isdigit() else 0 for x in re.split(r"[.\-_a-zA-Z]+", os.path.basename(p)) if x != ""] or [0]


def sdk_roots():
    r = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"), os.path.expanduser("~/Android/Sdk"), os.path.expanduser("~/Library/Android/sdk"),
         os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"), "/usr/lib/android-sdk", "/opt/android-sdk", os.path.join(os.environ.get("PREFIX", ""), "share", "android-sdk")]
    return [x for x in r if x and os.path.isdir(x)]


def find_tool(name):
    exts = (".bat", ".cmd", ".exe", "") if WIN else ("",)
    for root in sdk_roots():
        for bt in sorted(glob.glob(os.path.join(root, "build-tools", "*")), key=verkey, reverse=True):
            for e in exts:
                p = os.path.join(bt, name + e)
                if os.path.isfile(p):
                    return p
    return shutil.which(name)


def find_android_jar(given):
    if given:
        return given if os.path.isfile(given) else die("android.jar not found: " + given)
    best = []
    for root in sdk_roots():
        best += glob.glob(os.path.join(root, "platforms", "android-*", "android.jar"))
    best = [b for b in best if (verkey(os.path.dirname(b))[0] if verkey(os.path.dirname(b)) else 0) >= 26]
    if not best:
        return None
    return sorted(best, key=lambda p: verkey(os.path.dirname(p)), reverse=True)[0]


def java_tool(name):
    jh = os.environ.get("JAVA_HOME")
    if jh:
        for e in ((".exe", "") if WIN else ("",)):
            p = os.path.join(jh, "bin", name + e)
            if os.path.isfile(p):
                return p
    return shutil.which(name)


def version_code(v):
    a = [int(x) for x in v.split(".")[:3]] + [0, 0]
    return a[0] * 10000 + a[1] * 100 + a[2]


def align_zip(src, dst):
    """4-byte alignment of stored entries (what zipalign -p 4 does) - used when zipalign is not installed. resources.arsc must be uncompressed + aligned."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            ni = zipfile.ZipInfo(info.filename, info.date_time)
            ni.compress_type = info.compress_type
            ni.external_attr = info.external_attr
            if info.compress_type == zipfile.ZIP_STORED:
                off = zout.fp.tell() + 30 + len(info.filename.encode("utf-8"))
                pad = (-off) % 4
                if pad:
                    n = pad + 4
                    ni.extra = struct.pack("<HH", 0xD935, n - 4) + b"\0" * (n - 4)
            zout.writestr(ni, data)


def main():
    ap = argparse.ArgumentParser(description="Build Rofpalys.apk")
    ap.add_argument("--version", default="5.21.0")
    ap.add_argument("--out", default=os.path.expanduser("~/.config/rofpalys/web/apps/Rofpalys.apk"))
    ap.add_argument("--android-jar")
    ap.add_argument("--keystore", default=os.path.expanduser("~/.config/rofpalys/android/rofpalys-release.keystore"))
    ap.add_argument("--min-sdk", default="24")
    ap.add_argument("--target-sdk", default="34")
    ap.add_argument("--check", action="store_true", help="only look for the tools")
    ap.add_argument("--install", action="store_true", help="adb install -r the result")
    a = ap.parse_args()

    aapt2, d8, dx, zipalign, apksigner = (find_tool(n) for n in ("aapt2", "d8", "dx", "zipalign", "apksigner"))
    javac, keytool = java_tool("javac"), java_tool("keytool")
    jar = find_android_jar(a.android_jar)
    missing = [n for n, v in (("aapt2", aapt2), ("d8 or dx", d8 or dx), ("apksigner", apksigner), ("javac", javac), ("keytool", keytool), ("android.jar (platform 26+)", jar)) if not v]
    print("tools: aapt2=%s d8=%s zipalign=%s apksigner=%s javac=%s android.jar=%s" % tuple(bool(x) for x in (aapt2, d8 or dx, zipalign, apksigner, javac, jar)))
    if missing:
        die("missing: " + ", ".join(missing) + "\n  see the top of this file (PC: Android command-line tools; Termux: pkg install openjdk-17 aapt2 apksigner d8), or use the GitHub Actions workflow.")
    if a.check:
        return

    shared = os.path.join(os.path.dirname(HERE), "shell")           # the first screen shared with the Windows app: ../shell  ->  app/src/main/assets/shell
    if os.path.isdir(shared):
        dst = os.path.join(MAIN, "assets", "shell")
        sync = os.path.join(os.path.dirname(HERE), "tools", "sync_shell.py")
        if os.path.isfile(sync):                                    # copies the shell AND writes the built-in server address(es) (server.json / ROFPALYS_SERVERS) into it
            subprocess.run([sys.executable, sync], check=True)
        else:
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(shared, dst)
    work = tempfile.mkdtemp(prefix="rofpalys-apk-")
    try:
        # 1. manifest with the package name (Gradle takes it from `namespace`, so the source manifest has none)
        man = os.path.join(work, "AndroidManifest.xml")
        txt = open(os.path.join(MAIN, "AndroidManifest.xml"), encoding="utf-8").read()
        open(man, "w", encoding="utf-8").write(txt.replace("<manifest ", '<manifest package="%s" ' % PKG, 1))
        # 2. resources
        print("[1/6] resources")
        compiled = os.path.join(work, "compiled.zip")
        run([aapt2, "compile", "--dir", os.path.join(MAIN, "res"), "-o", compiled])
        gen = os.path.join(work, "gen")
        os.makedirs(gen)
        base = os.path.join(work, "base.apk")
        run([aapt2, "link", "-o", base, "-I", jar, "--manifest", man, "-R", compiled, "-A", os.path.join(MAIN, "assets"), "--java", gen,
             "--min-sdk-version", a.min_sdk, "--target-sdk-version", a.target_sdk, "--version-code", str(version_code(a.version)), "--version-name", a.version, "--auto-add-overlay"])
        # 3. java -> class files
        print("[2/6] java")
        srcs = glob.glob(os.path.join(MAIN, "java", "**", "*.java"), recursive=True) + glob.glob(os.path.join(gen, "**", "*.java"), recursive=True)
        classes = os.path.join(work, "classes")
        os.makedirs(classes)
        vout = subprocess.run([javac, "-version"], capture_output=True, text=True)
        jv = re.search(r"(\d+)(?:\.(\d+))?", (vout.stdout + vout.stderr))
        major = int(jv.group(1)) if jv else 17
        if major == 1:
            major = int(jv.group(2))
        level = ["--release", "8"] if major >= 9 else ["-source", "1.8", "-target", "1.8"]
        run([javac, "-encoding", "UTF-8", "-Xlint:-options", "-nowarn"] + level + ["-cp", jar, "-d", classes] + srcs)
        # 4. dex
        print("[3/6] dex")
        dexdir = os.path.join(work, "dex")
        os.makedirs(dexdir)
        cls = glob.glob(os.path.join(classes, "**", "*.class"), recursive=True)
        if d8:
            run([d8, "--release", "--min-api", a.min_sdk, "--lib", jar, "--output", dexdir] + cls)
        else:
            run([dx, "--dex", "--output=" + os.path.join(dexdir, "classes.dex"), classes])
        # 5. put classes.dex into the apk (keeping resources.arsc stored: Android 11+ needs it uncompressed)
        print("[4/6] package")
        unsigned = os.path.join(work, "unsigned.apk")
        with zipfile.ZipFile(base) as zin, zipfile.ZipFile(unsigned, "w") as zout:
            for info in zin.infolist():
                zout.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
            zout.write(os.path.join(dexdir, "classes.dex"), "classes.dex", compress_type=zipfile.ZIP_DEFLATED)
        aligned = os.path.join(work, "aligned.apk")
        print("[5/6] align")
        if zipalign:
            run([zipalign, "-f", "-p", "4", unsigned, aligned])
        else:
            align_zip(unsigned, aligned)
        # 6. sign with your own key
        print("[6/6] sign")
        pwfile = os.path.splitext(a.keystore)[0] + ".pass"
        if not os.path.isfile(a.keystore):
            os.makedirs(os.path.dirname(a.keystore), exist_ok=True)
            pw = secrets.token_urlsafe(18)
            run([keytool, "-genkeypair", "-keystore", a.keystore, "-alias", "rofpalys", "-keyalg", "RSA", "-keysize", "2048", "-validity", "36500",
                 "-storepass", pw, "-keypass", pw, "-dname", "CN=Rofpalys, O=Rofpalys"], stdout=subprocess.DEVNULL)
            with open(pwfile, "w") as f:
                f.write(pw)
            for p in (a.keystore, pwfile):
                try:
                    os.chmod(p, 0o600)
                except OSError:
                    pass
            print("  NEW KEY made: %s  (+ %s)\n  BACK THEM UP - a future APK only installs over this one when it is signed with the same key." % (a.keystore, pwfile))
        pw = open(pwfile).read().strip() if os.path.isfile(pwfile) else os.environ.get("ROFPALYS_KEYSTORE_PASSWORD", "")
        if not pw:
            die("the password of %s is unknown (expected in %s or ROFPALYS_KEYSTORE_PASSWORD)" % (a.keystore, pwfile))
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        run([apksigner, "sign", "--ks", a.keystore, "--ks-pass", "pass:" + pw, "--key-pass", "pass:" + pw, "--out", a.out, aligned])
        run([apksigner, "verify", a.out])
        print("done: %s (%d KB)" % (a.out, os.path.getsize(a.out) // 1024))
        if a.install:
            adb = shutil.which("adb")
            if adb:
                run([adb, "install", "-r", a.out])
            else:
                print("adb not found: copy the file to the phone and open it.")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
