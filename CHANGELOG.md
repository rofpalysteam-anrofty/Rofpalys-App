# Changelog

All notable changes of the Rofpalys apps and of the Rofpalys that ships with them (the web page, the two servers, the Termux install).
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow `MAJOR.MINOR.PATCH` and the number in [`VERSION`](VERSION) is the number of the Release.
Each Release on GitHub shows the section of its own version below (the workflow fills it in from this file).

## [5.19.0] - 2026-12-18 - Media notification and background playback

### Added
- **Android: a "now playing" notification like a music app.** It shows the Rofpalys logo, the cover, the title and artist, a progress bar you can drag, and the buttons
  previous / play-pause / next - in the notification shade, on the lock screen and for headsets and car controls (Android media session).
- **Android: the music keeps playing in the background** (Home, Back, another app, screen off) - a foreground media service with a wake lock and a Wi-Fi lock.
- **Android: the music stops when you remove the app** from the list of recent apps (swipe it away), and pauses when the headphones are pulled out.
- **Windows: the music keeps playing when the window is minimised or hidden** (Chromium background throttling is switched off); Windows shows title, artist and cover in its media panel and reacts to the media keys.
- **Web: the same controls in the browser** (title, artist, cover, seek in the phone's notification shade / lock screen and on the computer); the tab keeps playing in the background.
- The app lets the notification seek (`seek:` command of the bridge) and hands the cover over to it once per song.

### Changed
- **Fixed links with ngrok:** the server now starts ngrok with `--url=https://HOST` (new ngrok versions) and falls back to `--domain=` for old ones.
- **ngrok free plan:** the "Visit Site" warning page no longer hides the server from the apps - the app screen and the web page send the header `ngrok-skip-browser-warning`,
  and the server answers the CORS pre-flight of `/app/*`. `rofpalys server N link ngrok` now prints the limits of the free plan (1 GB data and 20,000 requests per month, one domain per account).
- **Release process:** the workflow builds on every push to `main` (no `paths` filter), gets the Android SDK from the GitHub machine, and writes the release notes of every version from `CHANGELOG.md`.
- **Project page:** new README (English and Bahasa Indonesia), screenshots, this changelog, the GPL-3.0 `LICENSE` file and the `docs/` folder.

### Fixed
- The notification small icon is now a proper white silhouette of the logo (it was a plain note symbol).

### Notes
- Version 5.18.1 (the ngrok fixes) was never published on its own; it is part of this release.
- The notification and the background playback are written and the page logic is tested by automated browser tests, but they have **not yet been tried on a real phone or a real Windows PC**.
  If something looks or behaves differently on your device, please open an issue with a screenshot.

## [5.18.0] - 2026-12-16 - First release: apps, two servers, accounts only

### Added
- **Android app** (`Rofpalys.apk`, Java, a WebView): the first screen asks for the address of **your** server - or **both** addresses (phone A and phone B, separated by a space), keeps them
  and switches to the other one when one does not answer. When no server answers it says *"Sorry, the server is not connected. ..."* and keeps trying.
- **Windows app** (`Rofpalys-Windows.zip`, Go): one small `Rofpalys.exe` that opens Rofpalys Web in an app window, with `Install.cmd` / `Uninstall.cmd`.
- **Two servers - phone A and phone B** (`rofpalys server 1`, `rofpalys server 2`): both on = the songs of both phones in one library; only one on = only its songs.
  Accounts and profiles are copied between them; the two talk with signed calls (HMAC-SHA256). `rofpalys server 1 add ADDRESS-OF-B KEY-OF-B` joins them.
- **Rofpalys Web = the download place** (*App Rofpalys*): Android APK, Windows zip and the Termux (git) command; the buttons go straight to the Releases of your GitHub
  (`rofpalys server 1 github USER/REPO`), nobody has to open GitHub. The apps themselves have no download place.
- **Termux (desktop) / Linux install with git:** `git clone` + `sh termux/install.sh` installs the whole Rofpalys; `git pull` updates it.
- **Fixed link for a server:** `rofpalys server N link ngrok|cloudflare|own ...` - the same address after the server was off and on again.
- **GitHub Actions workflow** that builds the APK and the Windows zip and publishes them as a Release (`Rofpalys.apk`, `Rofpalys-Windows.zip`, `SHA256SUMS.txt`).
- **Optional signing key** (`tools/make_keystore.py` + two repository secrets) so that a new APK installs over the old app.
- **"Your account is now connected" notice** by e-mail (Gmail app password) and/or SMS (SIM of the phone with Termux:API) when somebody makes an account. It is only a notice, the address is not verified.
- Four project folders: `rofpalys_web`, `rofpalys_server_1`, `rofpalys_server_2` and `rofpalys_app` (this repository).

### Changed
- **Only an account gets in** (e-mail / Gmail or phone number + password, free registration by default; the owner can close it with `--signup closed`).

### Removed
- The access code (PIN). There is no access code any more.
