# Rofpalys for Termux (desktop) - installed with git

The full Rofpalys for a phone with Termux (and any Linux): the window player (`rofpalys gui`, needs termux-x11 / a desktop), the terminal player, the web page
and **the two servers** (phone A = `rofpalys server 1`, phone B = `rofpalys server 2`). `termux/player/` is a copy of the whole Rofpalys release; `install.sh` runs its installer.

```sh
# first time (Termux)
pkg install -y git python
git clone --depth 1 https://github.com/USER/REPO.git ~/REPO
sh ~/REPO/termux/install.sh

# later: update
cd ~/REPO && git pull && sh termux/install.sh
```

Replace `USER/REPO` with your GitHub repository (the web page of your server shows the ready command with the right name: *App Rofpalys → Termux (desktop)*).

* `rofpalys install` (that is what `install.sh` runs) looks at the system, installs what is missing (python tkinter, mpv, ffmpeg, ...), copies the modules, makes the command
  `rofpalys` and the app icon. Run `rofpalys doctor` to check.
* Your songs, accounts, profiles and settings are in `~/.config/rofpalys` - an update never touches them.
* Phone A: `rofpalys server 1 --tunnel` - phone B: `rofpalys server 2 --tunnel` - then `rofpalys server 1 add ADDRESS-OF-B KEY-OF-B`
  (the key is shown in the banner of phone B). With both on, the songs of both phones are shown together.
* Without Termux (a normal Linux PC): the same commands work after `sh termux/install.sh`.
