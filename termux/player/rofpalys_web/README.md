# Rofpalys Web

The **web version** of Rofpalys: a music web site whose "server" is your own phone, and the **download place** of the apps. This folder holds only what the *page* needs
(HTML, CSS, JavaScript, translations, logo). The programs that run on the phones are in `rofpalys_server_1/` (phone A) and `rofpalys_server_2/` (phone B); the code of the
Android / Windows apps is in `rofpalys_app/` (the folder you put on YOUR GitHub).

```
Phone A  ->  rofpalys_server_1   rofpalys server 1 --tunnel        the server of the phone in use
Phone B  ->  rofpalys_server_2   rofpalys server 2 --tunnel        the server of the phone that is kept (2nd / backup server)
Rofpalys Web (this folder)       the page: songs, player, Chat, Sound Studio ... AND the only download place: Android APK, Windows, Termux (git)
Your GitHub  <-  rofpalys_app    the code of the apps; GitHub builds the APK + Windows zip; the download buttons of the page go to its Releases
```

* **Both servers on:** every listener sees the songs of **both** phones in one library (a song of the other phone streams through the server you opened).
  **Only one on:** only the songs of that phone. Accounts and profiles are copied between the two, so one login works on both. Chat is not copied (it stays on the server it was written on).
* **Only an account gets in** (e-mail / Gmail or phone number + password). There is **no access code**. People make an account for free on the sign-in page (the owner can close that: `--signup closed`).
* **Downloads exist only here, on the web page** (*App Rofpalys* in the profile menu): one tap starts the download straight from the Releases of your GitHub, nobody has to open GitHub.
  Inside the apps there is **no** download place.

```
rofpalys server 1 [--lan] [--tunnel] [--daemon]    start phone A  (phone B: rofpalys server 2 ...; rofpalys web = server 1)
rofpalys server 1 add ADDRESS-OF-B KEY-OF-B        two phones: tell this one where the other is (the key is in the banner of the other one, only the first time)
rofpalys server 1 link ngrok|cloudflare|own ...    a FIXED public address (the same after off and on again)
rofpalys server 1 notify email YOU@gmail.com       the message "your account is now connected to this Gmail / phone number" (and: notify sms on)
rofpalys server 1 github USER/REPO                 where your apps are built (the download buttons)
rofpalys server 1 account list | add | reset | delete    the accounts
rofpalys server 1 servers | key | remove | status | stop | --help
```

The window has the same switches: menu `...` > **Web Player and Remote (browser)** (start on this phone / on Wi-Fi, stop, open, copy link).

The banner of a running server (an example for phone A with both servers on):

```
Rofpalys Web and Rofpalys App
Open :        http://127.0.0.1:8780   https://something.trycloudflare.com
Web mode :    On
App mode :    On
Add server :  https://address-of-the-other-server
There are now 2 rofpalys servers activated !
```
Phone B (the second / backup server) says `This server has been designated as a 2nd server, or backup server.` while the other one is not added yet.

## Two servers, step by step

1. Phone A: `rofpalys server 1 --tunnel`. Phone B: `rofpalys server 2 --tunnel`. Each prints its address and its **link key**.
2. On phone A: `rofpalys server 1 add ADDRESS-OF-B KEY-OF-B`. (B learns A's address by itself.) From then on both show `There are now 2 rofpalys servers activated !`.
3. Server A off, then on again (it may get a new address): start it again and, if the address changed, type it into the other one: `rofpalys server 2 add NEW-ADDRESS-OF-A` - **no key** is needed for a server that is already known.
   (Even without that, the other server learns the new address by itself the moment A is back and calls it.)
4. `rofpalys server 1 remove` forgets the other server; adding it again needs its key again.

The two servers talk only with **signed calls** (HMAC-SHA256 with a secret made from the link key; the key itself is never sent). Plain `http://` between two phones on the same Wi-Fi is not encrypted; an https tunnel address is.

## The Rofpalys app (Android and Windows)

The app is the same web player in a shell of its own: on Android a WebView with a "now playing" notification and lock-screen controls (the music keeps playing with the screen off); on Windows a small window with Rofpalys.exe. **The server stays on your phone.** The first screen of the app asks for the server address (or **both** addresses of phone A and B) and shows

> Sorry, the server is not connected. Rofpalys is still in DEV development. Currently, Rofpalys is still using HP as the server. Rofpalys is currently on HP, and Rofpalys is being built on HP. Enjoy!

whenever no server answers. The app only stores the address(es); the account, library, playlists, likes and chat stay on the servers, so the same account shows the same data on every device.

* **Download (web page only):** open the address of your server in a browser, sign in, *App Rofpalys* → **Download APK** / **Download for Windows** / the **Termux (desktop)** command (`git clone` + `install.sh`). The links go to `https://github.com/USER/REPO/releases/latest/download/...`; set the repository once with `rofpalys server 1 github USER/REPO`. Android asks once to allow installs from the browser, then *Install* (it can never install silently). The Windows exe is not code-signed: SmartScreen shows "unknown publisher" - More info > Run anyway.
* **The APK is not built here** (it needs the Android SDK): put the folder `rofpalys_app/` on your GitHub; its workflow builds the APK and the Windows zip and makes a Release. Steps: `rofpalys_app/docs/SETUP.md`.
* The logo of the page and of both apps comes from one file, `static/img/logo-mark.svg`. To change it: replace the file and run `python3 rofpalys_app/tools/make_icons.py` (needs rsvg-convert), then `python3 rofpalys_app/tools/sync_shell.py`.

### Accounts

* Sign up / sign in with an **e-mail address (Gmail or any other) or a phone number** plus a password (8+ characters; the most common weak ones are refused). Passwords are stored as scrypt hashes, never as text. "Remember me" keeps the login on that device.
* **The address / number is not verified.** "Sign up with Google" is not available (the "or sign up with" buttons only switch between e-mail and phone). When somebody makes an account the server sends **one notice** "your account is now connected to this e-mail address / phone number" - if the owner set it up (`notify email ...` through a Gmail app password, `notify sms on` through the SIM of the phone with Termux:API). It is a notice only; nothing has to be answered; at most one per address per day. Without that setup nothing is sent and the page does not say so.
* **Forgot password** is handled by the owner of the phone: `rofpalys server 1 account reset NAME [NEW-PASSWORD]` (a new password is made and shown when you leave it out), `account delete NAME` removes the account and its profile, `account list` shows them all, `account add NAME-or-E-MAIL-or-PHONE` makes one (also on a closed server).
* Wrong passwords slow the account down after 5 tries; one network address can make 6 new accounts per hour.
* **With free registration anybody who has your address can make an account and listen to your library.** Use `--signup closed` when that is not what you want (then you make the accounts: `account add`), and do not hand the address to strangers.

### A fixed address

A quick tunnel (`--tunnel`) gets a **new address every time it starts**, and the apps (and the saved sign-in, the chat device key and the pinned friend keys, which belong to one address) have to be given the new one. A fixed address stays the same after the server was off and on again:

```
rofpalys server 1 link ngrok my-domain.ngrok-free.dev [AUTHTOKEN]   the domain of dashboard.ngrok.com > Domains (free: 1 GB data / 20,000 requests per month, 1 domain per account)
rofpalys server 1 link cloudflare music.your-domain.com [TOKEN]   a Cloudflare tunnel (Zero Trust > Networks > Tunnels) + a hostname of your own domain
rofpalys server 1 link own https://your-address                   you run the tunnel / proxy yourself (Tailscale Funnel, a router, a VPS)
rofpalys server 1 --tunnel                                         now the address is always the same     (rofpalys server 1 link quick = back to a new address)
```
Each phone has its own fixed address; the apps keep both. (Tested with fake `ngrok` / `cloudflared` programs only: the real services were not reachable from where this was written.)

## What the page can do

* Home (greeting, quick tiles, chips All / Music / Novel / Audiobooks, Recently Played, Recommended for You, mixes), Search, Library (playlists, artists, albums, songs), artist / album / playlist / genre pages, Liked songs, Recent, Queue, "Listening now" (who else is listening and to what). The lists show names and covers only: no counts of songs / artists / minutes (the numbers are in **Statistics**).
* Now Playing in full screen: cover, karaoke lyrics (synced when the lyrics are, plain otherwise), **lyrics translation**, visualizer (bars / wave / ring), queue with drag and drop.
* **Sound Studio** (sidebar, profile menu, or the sliders button of the player): 15 presets - Normal, Bass, Super Bass, Vocal, Slowed, Slowed + Reverb, Super Slowed, Ultra Slowed, Treble, Lo-Fi, Nightcore, 8D, Cinema, Club, Acoustic; **Tone** (bass, mid, treble, gain, speed with or without pitch, pitch in semitones, stereo width, reverb with room size, 8D, lo-fi, night mode); **Voice** (Normal, Alien, Robot, Man, Woman, Child, Monster, Ghost, Radio, Megaphone, Underwater, Stadium echo). It runs in the browser / app (Web Audio) on top of the 10-band equaliser; the choice is saved with the profile.
* **Statistics** (profile menu): listening time today / this week / all time with a 14-day chart (counted while music really plays, kept on the server per profile), the library in numbers, most played songs and artists.
* Crossfade, sleep timer, sound quality (original / high / normal / low - the phone converts with ffmpeg and keeps a cache), keyboard shortcuts, Media Session (lock-screen controls).
* Three looks (Classic, Modern, Cyberpunk), six languages (en, id, zh, de, ja, ru; **English is the default**, a saved choice wins), installable as an app (PWA, needs https or localhost), reduced-motion support.
* **Novel and Audiobooks** are placeholders: they show "Sorry, the model is under development, please wait for the next update!".
* Every listener has a profile: favourites, playlists, history, listening time and settings are kept on the phone in `~/.config/rofpalys/web/`.

### Lyrics translation

In the lyrics panel the **translate** button puts a translation under every line (6 target languages). The lyric text - nothing else, no account, no file name - is sent to **Google Translate's public endpoint** (MyMemory as the backup) from the phone, so the phone needs internet and the page asks before the first use. Finished translations stay in a cache on the phone: the same song in the same language is never sent twice. The translations are machine translations, not always right.

### Rofpalys Chat (accounts only)

Chat like a messenger: friends (add one with its **9-digit ID code** - there is no member list), group chats, group playlists. **Messages are end-to-end encrypted: the phone that runs the server only keeps locked data it cannot read.**

* Every account has a key pair made **in the browser / app** (ECDH P-256). The private key is locked with your **vault passphrase** (PBKDF2-SHA256, 600 000 rounds, then AES-256-GCM) before it goes to the server, so a new device can fetch it and open it with the passphrase. On the device that made it a second copy is kept as a non-extractable key in the browser. **If you forget the passphrase nobody can recover old messages**, not even you or the owner of the server; you can reset the vault, and the old messages stay locked.
* A message is encrypted with a random key (AES-256-GCM); that key is wrapped separately for each person in the chat (ephemeral ECDH + HKDF). The server checks the shape only and stores the envelope. People who join a group later cannot read what was written before they joined.
* **Safety numbers** (the lock in the chat header) are the same on both sides when nobody is in between; keys that are met once are pinned, and a **changed key shows a warning** until you accept it.
* What the server (the phone) **can** see: who talks to whom, when, the size of a message, group names and members, group playlists, invitations. What it cannot see: the text. There is **no forward secrecy** (one long-lived key pair per account, no ratchet), and at the very first contact the server could in theory hand out a false public key - compare the safety numbers once to be sure. Web Crypto needs a secure origin: use the https tunnel or `localhost`; on plain `http://192.168...` (`--lan`) the chat says "needs a secure connection".
* Limits: 1000 characters a message, 200 messages kept per chat, 30 people in a group, 20 groups, 200 friends, a rate limit per account. The data is in `~/.config/rofpalys/web/chat.json` (readable by you only).

## Folders (the 4 folders of the project)

```
rofpalys_web/            this folder: the page and the download place
  static/                the web site: HTML, CSS, JavaScript (no framework, no build step, no CDN), i18n/*.json, img/, manifest, service worker
  downloads.json         where the download buttons point (your GitHub; `rofpalys server N github USER/REPO` overrides it)
  DEV.md  README.md
rofpalys_server_1/       the server of phone A - Python, standard library only (3.8+); it serves ../rofpalys_web/static
rofpalys_server_2/       the server of phone B - the same program (only rofpalys_web_role.py differs: the number, the name "phone B")
    rofpalys_web_server.py    the CLI (start | stop | status | account | notify | link | add | servers ...) and the HTTP handler
    rofpalys_web_fleet.py     the two servers: pairing with the link key, signed calls, the merged library, copying accounts and profiles
    rofpalys_web_config.py    web.json: port, signing secret, signup mode, fixed link, GitHub
    rofpalys_web_auth.py      login (signed cookies), slow-down for wrong passwords, host check
    rofpalys_web_accounts.py  accounts.json: Gmail / phone + password (scrypt), sessions, limits, the owner commands
    rofpalys_web_notify.py    the mails (Gmail / SMTP): sign-up notice, forgot-password code, "account deleted"; SMS through Termux:API
    rofpalys_web_vault.py     the private register "User account" (sealed records, locked with 3 passwords; the server can only write)
    rofpalys_web_update.py    Update from GitHub: check, download, validate, back up, restart
    rofpalys_web_downloads.py the GitHub links of the download place
    rofpalys_web_apps.py      a file added by hand (only a fallback when no GitHub is set)
    rofpalys_web_chat.py      chat.json: friends, groups, locked messages (no plaintext), group playlists
    rofpalys_web_library.py   the song list (ids, tags, covers) from the Rofpalys library scan
    rofpalys_web_stream.py    streaming with HTTP Range, ffmpeg conversion + cache
    rofpalys_web_lyrics.py    lyrics worker + translation (the CyroKayAI lyric modules and rofpalys_lyrictrans.py)
    rofpalys_web_profile.py   profiles, listening time, "listening now", Sound Studio settings check
rofpalys_app/            the code you put on YOUR GITHUB: android/ windows/ shell/ tools/ termux/ .github/workflows/  (see its README.md)
```

`rofpalys install` copies the folders `rofpalys_web`, `rofpalys_server_1` and `rofpalys_server_2` next to the other Rofpalys files (`rofpalys_app` is for GitHub only, it is not installed); `rofpalys verify` checks that no file is missing or cut off.

## Safety

* **Only this phone can reach it** until you say `--lan` or `--tunnel`.
* **An account is always needed** (there is no access code). After a correct password the browser gets a signed cookie (HttpOnly, SameSite=Strict); it dies when the account is deleted or its password is changed / reset. Wrong passwords are slowed down per account and address, and globally.
* Songs are named by short ids, never by file paths; only songs of your library can be played. No directory listing, no way to read other files.
* A page of another web site cannot use it: every command needs a custom header, JSON, and a matching Origin. A request that arrives under a web name instead of an address is refused (DNS rebinding) unless you allow that name with `--allow-host` (a fixed `link` does it for you). A strict Content-Security-Policy is sent (no inline script, no external resources).
* The number of open streams is limited (`--max-streams`), the body of a request is limited, the pace of conversions is limited.
* Download buttons for single songs are off unless you start with `--allow-download`.
* The link key of the two servers, the signing secret, the fixed-link token and the mail login are files readable by you only (`~/.config/rofpalys/`); the apps' signing key is never inside a served folder.

**Plain HTTP on Wi-Fi is not encrypted.** Use `--lan` on a network you trust. For people anywhere, use `--tunnel` (https from cloudflared / ngrok) or your own https reverse proxy. Anybody who has an account can listen to your library: close the sign-up (`--signup closed`) when you only want people you know, and remove accounts with `account delete`.

## Termux notes

* The server asks Android for a wake lock (`termux-wake-lock`, part of Termux) so that it keeps running with the screen off. Turn battery optimisation off for Termux.
* With `--daemon` the banner (addresses, link key, tunnel address) is written to the log: `cat ~/.cache/rofpalys/web.log` (or `rofpalys server 1 servers`, `rofpalys server 1 key`).
* Streaming costs mobile data on the phone's side: with `--tunnel` every listener pulls the songs through your connection. "Normal" or "low" quality converts to a smaller file first.
* Phones that run a browser with the screen locked may stop the page's audio (iOS especially); the Sound Studio, the equaliser and the visualizer need WebAudio, which iOS pauses in the background. The Android app keeps its own foreground service; effects with the screen off have not been tested on every device.
* Sound Studio voices that change the pitch use an AudioWorklet (needs https or localhost); on plain http a simpler fallback is used.
