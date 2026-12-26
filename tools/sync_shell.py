#!/usr/bin/env python3
"""Copy the shared first screen (shell/) into the Android project assets and the Windows build folder, and write the server address(es)
that are built into the apps (server.json, or the environment variable ROFPALYS_SERVERS, space separated) into  defaults.js  of both copies.
    python3 tools/sync_shell.py"""
import json, os, re, shutil, sys
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(here, "shell")


def clean(u):
    """'My-Name.ngrok-free.app', 'https://x.example.com/abc?d' -> 'https://my-name.ngrok-free.app' | None"""
    u = (u or "").strip().strip("\"'<>(),;")
    if not u or re.search(r"\s", u):
        return None
    if "://" not in u:
        u = "https://" + u
    m = re.match(r"^(https?)://([A-Za-z0-9.\-]+)(:\d{1,5})?(?:[/?#].*)?$", u)
    if not m or "." not in m.group(2):
        return None
    return "%s://%s%s" % (m.group(1).lower(), m.group(2).lower(), m.group(3) or "")


def servers():
    raw = os.environ.get("ROFPALYS_SERVERS", "").strip()
    if raw:
        items, where = re.split(r"[\s,;]+", raw), "ROFPALYS_SERVERS"
    else:
        try:
            with open(os.path.join(here, "server.json"), encoding="utf-8") as f:
                items, where = json.load(f).get("servers") or [], "server.json"
        except (OSError, ValueError):
            items, where = [], "no server.json"
    out = []
    for i in items:
        u = clean(str(i))
        if u and u not in out and len(out) < 4:
            out.append(u)
        elif i and not u:
            print("ignored (not a web address): %r" % i, file=sys.stderr)
    print("built-in server address(es) [%s]: %s" % (where, ", ".join(out) or "none - the app asks on its first screen"))
    return out


defaults = "/* written by tools/sync_shell.py from server.json / ROFPALYS_SERVERS: the server address(es) built into this app */\nwindow.RofpalysDefaults = %s;\n" % json.dumps({"servers": servers()})
for dst in (os.path.join(here, "android", "app", "src", "main", "assets", "shell"), os.path.join(here, "windows", "shell")):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    with open(os.path.join(dst, "defaults.js"), "w", encoding="utf-8") as f:
        f.write(defaults)
    print("copied to", dst)
