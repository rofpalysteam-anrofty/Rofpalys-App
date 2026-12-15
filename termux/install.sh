#!/usr/bin/env sh
# Rofpalys for Termux (and any Linux) - installed from GIT.
#
#   first time:   pkg install -y git python
#                 git clone --depth 1 https://github.com/USER/REPO.git ~/REPO
#                 sh ~/REPO/termux/install.sh
#   update:       cd ~/REPO && git pull && sh termux/install.sh
#
# This script only starts the installer that is inside the repository (termux/player/): it installs what the player needs (python tkinter, mpv, ffmpeg ...),
# the modules, the command  rofpalys , the app icon, the web page (rofpalys_web) and the two servers (rofpalys_server_1 for phone A, rofpalys_server_2 for phone B).
# Your music, accounts, profiles and settings live in ~/.config/rofpalys - an update never touches them.
set -e
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PLAYER="$HERE/player"

if [ ! -f "$PLAYER/rofpalys_center/rofpalys.py" ]; then
  echo "The folder termux/player is missing in this repository (it comes with the release of Rofpalys)." >&2
  echo "Put the whole folder rofpalys_app on GitHub, with termux/player inside." >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  if command -v pkg >/dev/null 2>&1; then
    echo "[rofpalys] python is missing: pkg install -y python"
    pkg install -y python
  else
    echo "python3 is missing: install it with your package manager (apt install python3 ...), then run this again." >&2
    exit 1
  fi
fi

cd "$PLAYER"
python3 rofpalys_center/rofpalys.py install "$@"

echo
echo "[rofpalys] done. Phone A:  rofpalys server 1 --tunnel      Phone B:  rofpalys server 2 --tunnel      The window player:  rofpalys gui"
echo "[rofpalys] if 'rofpalys' is not found yet, open a new Termux session (or:  export PATH=\$HOME/.local/bin:\$PATH)."
