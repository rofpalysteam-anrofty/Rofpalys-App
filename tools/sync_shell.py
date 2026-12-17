#!/usr/bin/env python3
"""Copy the shared first screen (shell/) into the Android project assets and the Windows build folder.   python3 tools/sync_shell.py"""
import os, shutil
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(here, "shell")
for dst in (os.path.join(here, "android", "app", "src", "main", "assets", "shell"), os.path.join(here, "windows", "shell")):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    print("copied to", dst)
