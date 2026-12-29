<div align="center">

<img src="docs/logo.png" alt="Rofpalys logo" width="120">

# Rofpalys

**Your music. Your phone is the server.**

A music player with a web page, an Android app and a Windows app - the songs, accounts and playlists stay on *your own* phone.

[![Build](https://github.com/rofpalysteam-anrofty/Rofpalys-App/actions/workflows/rofpalys-apps.yml/badge.svg)](https://github.com/rofpalysteam-anrofty/Rofpalys-App/actions/workflows/rofpalys-apps.yml)
[![Release](https://img.shields.io/github/v/release/rofpalysteam-anrofty/Rofpalys-App?label=release&color=2ad18c)](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/rofpalysteam-anrofty/Rofpalys-App/total?color=2ad18c)](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases)
[![License](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platforms](https://img.shields.io/badge/platforms-Android%20%C2%B7%20Windows%20%C2%B7%20Web%20%C2%B7%20Termux-555)

[**Download**](#download) &nbsp;·&nbsp; [Screenshots](#screenshots) &nbsp;·&nbsp; [How it works](#how-it-works) &nbsp;·&nbsp; [Versions](#versions) &nbsp;·&nbsp; [Docs](docs/) &nbsp;·&nbsp; [Changelog](CHANGELOG.md) &nbsp;·&nbsp; [Bahasa Indonesia](README.id.md)

</div>

---

## What is Rofpalys?

Rofpalys plays the music that is on **your phone**. A small server runs in Termux on that phone and shows your library as a web page; the **Android app** and the **Windows app** are
simple windows onto that page. Nothing goes to a cloud service of ours - the music, the accounts, the playlists and the chat stay on the phones that run the servers.

This repository is the **app side** of Rofpalys: the code of the Android and Windows apps, the GitHub workflow that builds them and puts them in a [Release](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases),
and the Termux (desktop) installer that carries the whole Rofpalys (web page + servers).

## Screenshots

<div align="center">

<img src="docs/screenshots/welcome.jpg" alt="Welcome screen with free registration and sign in" width="49%"> <img src="docs/screenshots/home.jpg" alt="Home with daily mixes and the player bar" width="49%">
<img src="docs/screenshots/songs.jpg" alt="Song list" width="49%"> <img src="docs/screenshots/sound-studio.jpg" alt="Sound Studio with 15 presets" width="49%">

<img src="docs/screenshots/phone-home.jpg" alt="Phone: home" width="22%"> <img src="docs/screenshots/phone-songs.jpg" alt="Phone: songs" width="22%"> <img src="docs/screenshots/phone-sound-studio.jpg" alt="Phone: Sound Studio" width="22%">

<sub>Screenshots use a demo library of generated test tones (the names, artists and covers are made up), in the web page - the apps show the same page.</sub>

</div>

## Features

- 🎵 **A full music player** - library, search, playlists, liked songs, daily mixes, a queue, shuffle / repeat, karaoke-style lyrics (with translation) and a full-screen player.
- 🎛️ **Sound Studio** - 15 presets (Bass, Super Bass, Vocal, Slowed, Slowed + Reverb, Lo-Fi, Nightcore, 8D, Cinema, Club ...) plus tone and voice controls.
- 🔔 **Plays in the background** like a music app - a notification with the Rofpalys logo, cover, title, artist, a progress bar and previous / play-pause / next, also on the lock screen. The music stops when you swipe the app away. *(5.19.0)*
- 📱 **Two phones, one library** - run a server on phone A and one on phone B: with both on you see the songs of both; with one on, only its songs. Logins work on both.
- 👤 **Accounts only** - sign in with an e-mail / Gmail or a phone number + password. No access code. The owner can close registration.
- 💬 **Chat** between the people of your server - add a contact with its **9-digit ID code**, there is no list of members. *(5.20.0)*
- 📊 **Statistics** of your listening time.
- 🌍 **Six languages** - English, Bahasa Indonesia, 中文, Deutsch, 日本語, Русский.
- 🖥️ **Everywhere** - Android app, Windows app, any browser, and the whole thing installs on Termux / Linux with `git`.
- 🔗 **A link that stays the same** (optional) - ngrok, a Cloudflare tunnel or an address of your own - with a **separate address for the apps** and one for the **web page**, built into the apps so nobody types a server name. *(5.20.0)* - or a new Cloudflare address at every start that the server publishes to GitHub for the apps *(5.20.3)*
- ✨ **A new look - "Aurora"** - transparent glass panels over a soft moving light, light on the phone's battery (a *Lite* mode switches the effects off). *(5.20.0)*
- 🔑 **Forgot password by e-mail** - Rofpalys e-mails a code from a Gmail, then you choose a new password; a mail is sent after sign-up and when an account is deleted; a private register **"User account"** (3 passwords) exists only on the server. There is no Premium. *(5.20.0)*
- ⬇️ **Update from GitHub inside the app** - no new APK, no sign-out (for the page and the server; the native part of an app still needs a new APK). *(5.20.0)*
- 🔄 **The library scans itself** quietly whenever the app is opened - there is no *Scan library* button any more. *(5.20.0)*

## Download

Every Release has the files below. The newest ones are always at these links:

| Platform | File | |
|---|---|---|
| 📱 **Android** 7.0+ | `Rofpalys.apk` | [**Download**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/latest/download/Rofpalys.apk) |
| 🖥️ **Windows** 10 / 11 | `Rofpalys-Windows.zip` | [**Download**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/latest/download/Rofpalys-Windows.zip) |
| 🐧 **Termux / Linux** | the whole Rofpalys, installed with `git` | [see below](#termux--linux-with-git) |
| All versions | with notes and `SHA256SUMS.txt` | [**Releases**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases) |

**The server address finds itself:** the Android and Windows apps only know the *name of this repository*. The owner's server writes its (new) address into [`server.json`](server.json) here every time it starts (`rofpalys server 1 publish`); the apps read it when they open, so nobody types a server name and a new address needs **no new APK**. When the server was off, the app says so and has a button **Update**. Everything is online only while the owner's phone runs the server (a Cloudflare quick address: new at every start; the web address for browsers is in the same file).

**Android:** open the file → Android asks once to *allow installs from this browser* → *Install*. **Windows:** unzip → open `Rofpalys.exe` (SmartScreen may warn because the program is not code-signed: *More info → Run anyway*).

> **Updating the Android app:** a new APK installs over the old one only when both are signed with the same key. Until the owner of this repository has added a signing key
> ([docs/SETUP.md](docs/SETUP.md#keep-the-app-updatable-the-signing-key)), every build gets a throw-away key and an update asks you to remove the old app first. Your login stays on the server - nothing is lost.

### Termux / Linux with git

```sh
pkg install -y git python
git clone --depth 1 https://github.com/rofpalysteam-anrofty/Rofpalys-App.git ~/Rofpalys-App
sh ~/Rofpalys-App/termux/install.sh
```

Update later: `cd ~/Rofpalys-App && git pull && sh termux/install.sh`. More: [termux/README.md](termux/README.md).

## Quick start

1. **Start the server on your phone** (Termux): `rofpalys server 1 --tunnel`. The banner shows the address (`https://….trycloudflare.com`) and a link key.
2. **Open that address** in any browser to use Rofpalys Web - or install the **app** from [Download](#download), type the address on its first screen and sign in (or make a free account).
3. *(Optional)* **A second phone as a backup:** `rofpalys server 2 --tunnel` on phone B, then on phone A `rofpalys server 1 add ADDRESS-OF-B KEY-OF-B`. In the app you can type both addresses, separated by a space.

The full list of commands: [docs/SERVERS.md](docs/SERVERS.md).

## How it works

```
  Phone A ── rofpalys server 1 ─┐                              ┌─ Rofpalys Web   the page (browser on a phone or a computer)
  Phone B ── rofpalys server 2 ─┴─ both on = songs of both ────┤                 + the download place of the apps
                                                               └─ Apps (Android APK / Windows)   open the page of your server
  This repository ── the code of the apps, builds them, hands out the downloads (Releases)
```

- **The servers** (phone A / B) hold the music, the accounts, the playlists and the chat. They talk to each other with signed calls (HMAC-SHA256) and copy accounts and profiles, so one login works on both.
- **Rofpalys Web** is the page. It is also the *only* place with download buttons: a click goes straight to the files of the Release - nobody has to open GitHub. The apps have no download place.
- **The apps** are small shells around the page. The first screen asks for the server address (or both addresses) and says *"Sorry, the server is not connected."* when no server answers.
- **This repository** builds the Android APK and the Windows zip on GitHub (Actions) and publishes them as a Release.

## Versions

Every version has its own Release with notes and the files. The full history is in the [Changelog](CHANGELOG.md).

| Version | Date | What is new |
|---|---|---|
| [**5.20.4**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.4) | 2026-12-29 | When GitHub refuses the server's address, the log shows GitHub's own reason; new `publish check` shows whose token it is and whether it may write (apps unchanged) |
| [**5.20.3**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.3) | 2026-12-28 | Cloudflare quick addresses: the server writes its new address into `server.json` of GitHub at every start, the apps read it (button **Update**), no new APK per restart |
| [**5.20.2**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.2) | 2026-12-27 | The built-in server address is really inside the Android app (5.20.1 had it only in the Windows app); the build checks it |
| [**5.20.1**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.1) | 2026-12-27 | The owner's fixed server address is built into the Android and Windows apps; web address; Indonesian setup guide |
| [**5.20.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.0) | 2026-12-27 | New "Aurora" glass look, separate server / web addresses built into the apps, Gmail mails + forgot password by code, private "User account" register, ID codes for Chat, Update from GitHub inside the app, automatic quiet library scan, wider Android permissions and a stronger media session, no Premium |
| [**5.19.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.19.0) | 2026-12-18 | Now-playing notification with the Rofpalys logo (like a music app), music keeps playing in the background and stops when the app is swiped away, ngrok fixes, new project page |
| [**5.18.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.18.0) | 2026-12-16 | First release: Android and Windows apps, two servers (phone A / B), accounts only, download place, fixed links, Termux install with git |

To make a new version: change the number in [`VERSION`](VERSION), add a section to [`CHANGELOG.md`](CHANGELOG.md) and push - the workflow builds it and makes the Release ([docs/SETUP.md](docs/SETUP.md#making-a-new-version)).

## Documentation

| | |
|---|---|
| [docs/SERVERS.md](docs/SERVERS.md) | the two servers, every command, fixed links (ngrok / Cloudflare / own), the web address vs the server address, the Gmail mails, forgot password, the "User account" register, ID codes, Update, permissions |
| [docs/SETUP.md](docs/SETUP.md) | put the project on your own GitHub, the signing key, making a version, building without GitHub |
| [android/README.md](android/README.md) | the Android app: how it is built, files, safety notes |
| [termux/README.md](termux/README.md) | the Termux (desktop) install |
| [CHANGELOG.md](CHANGELOG.md) | what changed in each version |

## What is in this repository

```
README.md · README.id.md · CHANGELOG.md · LICENSE · VERSION
.github/workflows/rofpalys-apps.yml   builds the APK and the Windows zip, makes the Release
android/                              the Android app (Java: a WebView, a media notification and a background service)
windows/                              the Windows app (Go: one small exe that opens the page in an app window)
shell/                                the first screen of both apps (server address, "server not connected", switching between two servers)
tools/                                make_keystore.py · sync_shell.py · make_icons.py · release_notes.py
termux/                               install.sh and player/ (the whole Rofpalys: web page + servers + player, for Termux / Linux)
docs/                                 the guides and the pictures of this page
```

## Build it yourself

| What | Needs | Command |
|------|-------|---------|
| Android (Gradle) | JDK 17, Android SDK (platform 34, build-tools 34) | `cd android && gradle -ProfVersion=$(cat ../VERSION) assembleRelease` |
| Android (no Gradle) | JDK 17+, `aapt2`, `d8`, `apksigner`, an `android.jar` | `python3 android/build_apk.py` |
| Windows (from Linux / Termux / Windows) | Go 1.21+ and Python 3 | `python3 windows/build_windows.py --out dist` |

## Status and honest notes

- The apps only **show your own server**. When both servers are off the app says *"Sorry, the server is not connected."* and keeps trying.
- A quick tunnel (`--tunnel`) gets a **new address each time** the server starts. For an address that never changes use a fixed link ([docs/SERVERS.md](docs/SERVERS.md#a-fixed-address)).
- The Android APK and the Windows exe are built by GitHub from this source. The Windows exe is **not code-signed** (that costs money); the SHA-256 of every file is in `SHA256SUMS.txt`.
- The e-mail / phone number of an account is **not verified** at sign-up (the forgot-password code only proves that someone can read that mailbox *later*); with free registration anybody who knows your address can make an account - close it with `--signup closed` if that is not what you want.
- The people's **passwords are never stored in a readable form** - not even in the private "User account" register (only salted scrypt hashes exist), so nobody, including the owner, can read them.
- Rofpalys is still in development ("DEV") and runs on a phone. The notification and the background playback of 5.19.0 and **everything new in 5.20.0** (the Gmail mails, the two addresses, Update from GitHub, the stronger media session for Samsung's *Output media*, the permissions) are tested by automated tests
  on a computer, but **not yet on a real phone, a real Windows PC, a real Gmail, ngrok or GitHub** - reports and screenshots are welcome.
- The Android app still shows the Rofpalys page in a WebView and the Windows app opens it in an app window of the system browser; they now talk to a **server address of their own** that is built into them.
- **Update** loads files from your own GitHub repository and **runs them on your phone** - point it only at a repository you control. It cannot change the native part of the apps (a new APK is still needed for that).
- Privacy: the apps keep only the server address(es) and the language, and send nothing to anyone except your own server.

## License

[GPL-3.0-or-later](LICENSE) · Copyright (C) 2026 rofpalys-nagiryu
