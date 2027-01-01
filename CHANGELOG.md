# Changelog

All notable changes of the Rofpalys apps and of the Rofpalys that ships with them (the web page, the two servers, the Termux install).
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow `MAJOR.MINOR.PATCH` and the number in [`VERSION`](VERSION) is the number of the Release.
Each Release on GitHub shows the section of its own version below (the workflow fills it in from this file).

## [5.21.0] - 2027-01-01 - Laut look, a steadier app, every version as a zip, and the Rofpalys book

### Added
- **A new look, "Laut" (the sea), the new default.** Flat deep-sea teal surfaces with one turmeric accent, serif headlines, **no blur and no big moving layers** (light on the battery and the memory). The signature is the player: **Now Playing is a turntable** - the cover is a record that turns while the song plays, a tonearm moves over it as the song goes on, and thin rings around it are the "waves". Settings > *Cover as a record* turns it into a plain square cover. People who still had the old default (Aurora) move to Laut once; Aurora, Modern, Classic and Cyberpunk stay in Settings.
- **Android app: it does not freeze any more when the page process dies (needs the new APK).** If Android kills the WebView's render process, the app now builds a **new WebView** and opens the last page again (before, it kept using the dead one: a blank or frozen screen). Three deaths in a minute open the start page instead.
- **Android: the "Problem notes".** The app writes down what went wrong (a crash, Android closing the page or the screen to free memory, a notification that Android refused) in a small notebook that survives the crash. Settings > *Problem notes* shows it, copies it for a bug report, clears it.
- **Android: "Keep playing in the background".** Settings shows whether Rofpalys may ignore battery saving (phones such as Samsung and Xiaomi stop quiet apps) and asks Android for the permission with one tap.
- **A guard for the page:** errors of the page are noted (and sent to the app's notebook), a small "Reload" bar appears when errors pile up, and a **recovery screen** (Reload / Light mode / Change server) appears when the page stays empty for 15 seconds.
- **The zips of every version are in the repository:** the folder [`zips/`](zips/README.md) holds `rofpalys_<version>_full.zip` of 5.18.0, 5.19.0, 5.20.0 - 5.20.4 and this version, with SHA-256 sums. `tools/build_full_zip.py` builds one from the working tree or from any tag, and the Release now carries the full zip too.
- **The Rofpalys book** ([`docs/buku/`](docs/buku/README.md), Bahasa Indonesia; the English README tells the same story): history (from the developer's own words), purpose and principles, how it works, a step-by-step install guide, **every series 5.9 - 5.21 with what it does, how it works and which packages it holds**, a Q&A from real problems and a glossary. Chapters on the Python packages, the server, the web page, the apps, security and building are still being written.

### Changed
- **Lighter by default on phones:** Lite mode now turns on by itself for touch screens, "data saver", weak devices (2 cores or fewer) and after Android reports low memory. In Lite there is no blur, the Now Playing canvas draws at 30 frames per second at normal resolution, and the page polls the server only while it is visible.
- **Long lists are drawn in pieces:** a library of 4000 songs draws the first rows at once and the rest while you scroll (instead of all rows at once); rows outside the screen cost nothing (`content-visibility`).
- The Now Playing visualiser is fainter in Laut, and the progress of the song is exposed to the look as `--prog` for the tonearm.
- The servers accept the new settings (`theme` = `laut`, `disc`).

### Fixed
- The notification and the media service no longer crash the service when Android refuses to start a foreground service at that moment (the error is noted, a simple notification is tried, otherwise the service stops quietly).
- The WebView state is no longer put into Android's saved state (it could be larger than Android allows and crash the app when it went to the background); only the address of the page is saved.

### Notes
- **A new APK is needed for the Android fixes** (and it is signed with a throw-away key until a signing key is added: remove the old app first; your account is on the server). The web look and the page fixes also come through the in-app **Update** / `rofpalys server N update`.
- **Honest limits:** the causes of the freezes were found by reading the code and the page was measured in a desktop browser (4000 songs, the CPU slowed 4 times: a frame took 17 ms in Laut and 51 - 78 ms in Aurora). **None of it was run on a real phone** - the Java is compiled by the workflow, not by the author's machine. Please tell what you see (Settings > Problem notes is made for that).
- Older zips (5.9 - 5.17) are not in the repository: their code was never committed. The book tells their story from the developer's notes.

## [5.20.4] - 2026-12-29 - When GitHub says no, the server says why (`publish check`)

### Added
- **`rofpalys server N publish check`:** looks at the GitHub token without changing anything: which account it belongs to, the repository, and **whether it may write** (and if not: GitHub's own reason and what to change in the token). The write permission is tried with a request that GitHub must refuse in any case (a wrong file version): *409* means "may write", *403* means "may not".

### Changed
- The line `GitHub: NOT published - ...` now holds **GitHub's own message** (for example "Resource not accessible by personal access token") instead of a guess.
- A write that GitHub refuses for a missing permission (HTTP 403) is tried **once**; before, every 403 was tried again for about 7 minutes. Only "too many requests" (rate limit), GitHub problems (5xx) and a missing network are tried again.
- `publish token` tells you to run `publish check` right after.

### Notes
- The Android and Windows apps are **the same as in 5.20.3** (nothing in the first screen changed): an installed 5.20.3 APK keeps working, no new APK is needed. The server updates with `rofpalys server 1 update` or the new zip.
- Tested with a fake GitHub API (write allowed / read-only token / token of another account / rate limit / bad token / repository not found) and a fake cloudflared; the real GitHub answer to the permission test request is documented behaviour but **not** tried here.

## [5.20.3] - 2026-12-28 - A new Cloudflare address at every start, and the apps find it by themselves

### Added
- **`rofpalys server N publish`:** every time the server starts, it writes its address (and the web address) into **`server.json` of your GitHub repository** (a commit through the GitHub API with a token that you type on the phone: *Contents = Read and write* for that one repository, kept in a file only you can read, never printed). `publish`, `publish token`, `publish now`, `publish off`. The commit says `[skip ci]` and the workflow ignores `server.json`, so nothing is built again.
- **`rofpalys server N link web quick`:** a second Cloudflare quick tunnel for the web page, so the apps (SERVER address) and browsers (WEB address) have **two different addresses** without an account or a domain. Both tunnels start at the same time.
- **The apps read the newest address from GitHub** (only the name of the repository is built in: `RofpalysDefaults.repo`, written by `tools/sync_shell.py`): when they open and again every few seconds while no server answers. All known addresses are asked at the same time. **No server answers → "Sorry, the server is not connected." with the button Update**: it asks GitHub again (the raw file and the API, the newer wins). An address that the person typed is never replaced; only `https://` addresses of the file are used.

### Changed
- `link web quick` now means "a second quick address" (before it removed the web address; use `link web off` for that).
- The built-in fixed address list in `server.json` is empty now (the ngrok addresses of 5.20.1 / 5.20.2 are not used while the server runs on Cloudflare); fixed addresses still work (`link ngrok|cloudflare|own`) and are published too.
- The Indonesian guide `docs/PASANG.id.md` is for Cloudflare + GitHub (the old ngrok download address `bin.equinox.io` could not be reached any more).
- The Android and Windows apps changed (first screen): a new APK / Windows zip is needed; the server and the web page also update through the in-app Update.

### Fixed
- A line of cloudflared's own log that names `https://api.trycloudflare.com` could have been taken for the address of the tunnel; it is skipped now.
- The workflow checks that the GitHub repository (where the apps look for the address) is inside the APK.

### Notes
- Quick Cloudflare addresses have no guarantee from Cloudflare (for trying out). `server.json` is public: whoever can write to the repository decides where the apps connect - use 2FA and a token that only has *Contents* of this repository.
- Tested with a fake cloudflared + a fake GitHub API (publish, restart with new addresses, wrong token, address roles) and the app logic in a browser; **not** with the real Cloudflare, the real GitHub write or a real phone.
- A new APK is signed with a throw-away key until a signing key is added (docs/SETUP.md): remove the old app first, then install the new one.

## [5.20.2] - 2026-12-27 - The server address is really inside the Android app

### Fixed
- **The APK of 5.20.1 did not contain the built-in server address:** the Gradle step that copies the first screen overwrote the file with the server address by an empty placeholder. The Windows app of 5.20.1 was right. Now the copy keeps the written file, `android/build_apk.py` writes it too, and **the workflow stops the build when the address inside the APK is not the one from `server.json`**.

### Notes
- Use 5.20.2: its APK and Windows app both open the server of `server.json` by themselves. The 5.20.1 APK still works and asks for an address on its first screen.
- Nothing else changed in the servers or in the web page except the number (and the page cache).
- Remember: a new APK is signed with a throw-away key until a signing key is added (docs/SETUP.md) - remove the old app first, then install the new one.

## [5.20.1] - 2026-12-27 - The fixed server address is built into the apps

### Added
- **The owner's fixed addresses are built into the apps:** `server.json` now holds the SERVER address (`figment-oven-embark.ngrok-free.dev`) that the Android and the Windows app open by themselves - no first screen, nobody types a server name - and the WEB address for browsers (`baggy-blame-stamp.ngrok-free.dev`).
- **`docs/PASANG.id.md`** (Indonesian): install on Termux, ngrok, `link ngrok` / `link web ngrok`, start server + web, the new APK.

### Changed
- The workflow no longer fails when the number in `VERSION` is already a **locked (immutable) Release**: the files of that Release stay as they are and the log says so. Change the number in `VERSION` to publish new files.
- The apps and servers report 5.20.1; the page cache is renewed. Nothing else in the servers or the web page changed.

### Notes
- **Known problem:** the Android APK of 5.20.1 does NOT contain the address (fixed in 5.20.2); the Windows app of 5.20.1 does.
- Release 5.20.0 is locked by GitHub (immutable releases), so its APK cannot get the address afterwards - that is why the number is 5.20.1. The 5.20.0 APK still works and asks for an address on its first screen; Settings > About tells it that a newer app exists.
- A new APK is signed with a throw-away key until a signing key is added (docs/SETUP.md): remove the old app first, then install the new one. The accounts are on the server and stay.
- Not yet tried on a real phone, a real Windows PC or the real ngrok addresses (tested with a stand-in for ngrok and the two domain names as `Host` names).

## [5.20.0] - 2026-12-27 - Aurora look, two addresses, Gmail mails, ID codes and Update inside the app

### Added
- **A new look, "Aurora":** transparent glass panels over a soft moving light, a floating dock on the phone, one calm accent colour - not like other music apps and light on the battery
  (a **Lite** mode switches the blur and the animation off; it turns on by itself on weak or touch devices).
- **A separate address for the apps and for the web page.** `rofpalys server N link ...` is now the **server address** (built into the apps); `rofpalys server N link web ngrok|cloudflare|own ...` is the **web address** for browsers.
  A browser that opens the server address sees a small page that points to the web address; the apps are recognised and get their page at once. (Courtesy gate, not a lock.)
- **The server address is built into the apps** (Android and Windows): put it in `server.json` (or the repository variable `ROFPALYS_SERVERS`) and the first screen is skipped - nobody types a server name.
- **Mails through Gmail** (English): a notice after sign-up, **forgot password → 6-digit code by e-mail → new password** (10 minutes, 5 tries, once), "your password was changed" and **"your account was deleted"**.
  `rofpalys server N notify email` uses `rofpalysteam@gmail.com` as the sender for now (the app password is typed on the phone).
- **"User account" - a private register that exists only on the server**: name, e-mail / phone, IP address, time of sign-up, browser / app and later events, locked with **three passwords** (`rofpalys server N users setup | list | show | delete | passwords`).
  The running server can only add records; the people's passwords are never in it. Deleting an account there deletes the Rofpalys account and e-mails the person.
- **ID code for Rofpalys Chat:** every account has a **9-digit ID code**; contacts are added by typing it (Chat → Add contact; Copy and *New code* included). Wrong codes are slowed down.
- **Update from GitHub inside the app** (Settings → About, and `rofpalys server N update`): loads the newest web and server files of **your** GitHub without a new APK and **without signing anybody out**;
  only an admin account (`rofpalys server N account admin NAME`) can press it; every change is checked, backed up and the server restarts itself. Needs `rofpalys server N github USER/REPO`.
- **The library scans itself** whenever the app or the page is opened (and after more than 5 minutes away) - quietly, no notification.
- **Android:** a wider permission list (Notifications, Music and audio, Photos and videos, Nearby devices, Microphone, Camera), a more complete **media session** (local playback attributes, session activity, stop action,
  richer metadata) so phones such as Samsung can list Rofpalys in their media output panel, a second request for the notification permission when music starts, and a **Media controls** row in Settings.

### Changed
- **Removed everything "Premium"** (texts and features).
- **Removed *Scan library*** from Settings (it is automatic now) and **the member list of Chat** (contacts are added with the ID code).
- Windows and Android builds read the server address from `server.json` / `ROFPALYS_SERVERS` (`tools/sync_shell.py`).
- Every e-mail is in English (the sign-up notice was in the language of the page before).

### Notes
- All of this is tested by automated tests on a computer (accounts, the register, the mails with a fake mail server, the two addresses, the ID codes, Update including a real restart with a stand-in for GitHub, the page in a browser at desktop and phone size).
  It has **not yet been tried on a real phone, a real Windows PC, a real Gmail, a real ngrok / Cloudflare address or the real GitHub download.** The Android Java changes are compiled by the workflow (a Samsung "Output media" listing cannot be tested without the phone).
- The apps still show the page in a WebView (Android) / the system browser in an app window (Windows); they now use their own built-in server address.
- **Update** runs code from your own GitHub repository on your phone, and cannot change the native part of the apps - a changed Java / Go file still needs a new APK / zip (the Settings page says so).
- ngrok free: 1 GB / 20,000 requests a month and one domain per account - a separate web address needs a second ngrok account (or a second hostname on a Cloudflare tunnel).
- The people's passwords are stored only as scrypt hashes and cannot be shown by anybody; a forgotten password is solved with the e-mailed code.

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
