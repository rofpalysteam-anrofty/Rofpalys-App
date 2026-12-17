# Rofpalys App

**Rofpalys** is a music player whose music server is *your own phone*. This repository is the **app side** of it:

| What | Where it comes from |
|------|---------------------|
| 📱 **Android app** (`Rofpalys.apk`) | built here by GitHub, from `android/` |
| 🖥️ **Windows app** (`Rofpalys-Windows.zip`) | built here by GitHub, from `windows/` |
| 🐧 **Termux (desktop) / Linux** with `git` | `termux/` (the whole Rofpalys, installed with `git clone`) |

The apps are small windows onto **Rofpalys Web of your own server**. The music, the accounts, the playlists and the chat stay on the phones that run the servers.

## How the pieces fit

```
  Phone A  ──  rofpalys server 1  ─┐                             ┌─ Rofpalys Web   the page (desktop / phone browser)
  Phone B  ──  rofpalys server 2  ─┴─ (both on = songs of both)  ┤                 + the download place of the apps
                                                                 └─ App (APK / Windows)  connects to the server
  This GitHub  ──  the code of the apps, builds them, hands out the downloads
```

* **Phone A / phone B → the servers.** Both run the same program (`rofpalys_server_1`, `rofpalys_server_2`). Both on → each shows the songs of **both** phones. Only one on →
  only the songs of that phone. Accounts and profiles are copied between the two, so one login works on both.
* **Rofpalys Web → the web version + the download place.** The *only* place with download buttons. A click goes **straight to the files of this repository's Release** -
  nobody has to open GitHub. The apps themselves have **no** download place.
* **This GitHub → the code, the build and the downloads** of the apps.

## Download

> Replace `USER/REPO` by this repository (the web page of your server shows the ready links).

| | Link |
|---|---|
| Android | [`Rofpalys.apk`](../../releases/latest/download/Rofpalys.apk) |
| Windows | [`Rofpalys-Windows.zip`](../../releases/latest/download/Rofpalys-Windows.zip) |
| All releases | [Releases](../../releases) |

**Android:** open the downloaded file → Android asks once to *allow installs from this browser* → *Install*. (Android never installs an app without that one tap.)
**Windows:** unzip → open `Rofpalys.exe` (Windows SmartScreen may warn: the program is not code-signed → *More info → Run anyway*). `Install.cmd` makes a Start-menu entry.
**First start:** type the address of your server - or **both** addresses (phone A and phone B) separated by a space. The app keeps them and uses the one that answers; when one
phone is off it switches to the other by itself. Then sign in with your e-mail or phone number + password (or create the account - free by default). There is **no access code**: only an account gets in.
When somebody makes an account the server can send one notice *"your account is now connected to this Gmail / phone number"* (see *Sign-up notice* below).

## Termux (desktop) - installed with git

```sh
pkg install -y git python
git clone --depth 1 https://github.com/USER/REPO.git ~/REPO
sh ~/REPO/termux/install.sh
```

Update later: `cd ~/REPO && git pull && sh termux/install.sh`. Details: [`termux/README.md`](termux/README.md).
Then: phone A `rofpalys server 1 --tunnel`, phone B `rofpalys server 2 --tunnel`, and on one of them `rofpalys server 1 add ADDRESS-OF-B KEY-OF-B`.

## Put this on YOUR GitHub (once)

1. On github.com make a **new repository** (any name; public repositories build for free).
2. Put **everything that is inside this folder** (`rofpalys_app/`) into it - upload the files on the GitHub page, or:
   ```sh
   cd rofpalys_app
   git init -b main && git add . && git commit -m "Rofpalys apps"
   git remote add origin https://github.com/USER/REPO.git
   git push -u origin main
   ```
   The hidden folder **`.github/workflows/`** must be included (it is what builds the apps). When you upload by the web page, drag the folder `.github` too.
3. The push starts the workflow **Rofpalys apps** by itself (or: *Actions → Rofpalys apps → Run workflow*). After about 5 minutes the **Release** has
   `Rofpalys.apk`, `Rofpalys-Windows.zip` and `SHA256SUMS.txt`.
4. Tell your servers where it is (on each phone):
   ```sh
   rofpalys server 1 github USER/REPO      # phone B:  rofpalys server 2 github USER/REPO
   ```
   The download buttons of the web page then point to `https://github.com/USER/REPO/releases/latest/download/…`.

If *Actions* is disabled, open the **Actions** tab once and press *I understand my workflows, go ahead and enable them*. If the Release step fails with a permission error:
*Settings → Actions → General → Workflow permissions → Read and write permissions*.

### The same link every time (fixed address)

`--tunnel` alone gives a **new** address each time the server starts. A fixed address stays the same after the server was off and on again:

```sh
rofpalys server 1 link ngrok my-domain.ngrok-free.dev [AUTHTOKEN]   # the domain of dashboard.ngrok.com > Domains
rofpalys server 1 link cloudflare music.your-domain.com [TOKEN]   # Cloudflare tunnel + a hostname of your own domain
rofpalys server 1 link own https://your-address                   # you run the tunnel yourself (Tailscale Funnel, a router ...)
rofpalys server 1 --tunnel                                         # now the address is always the same
```
Free ngrok: 1 GB data and 20,000 requests per month, ONE domain per ngrok account (phone A and phone B = two ngrok accounts), a one-time "Visit Site" page (again every 7 days). Music uses 1 GB quickly; when it is used up the address stops answering until next month.

Each phone has its **own** fixed address (A and B: two addresses); the apps keep both. Without a fixed address the app still finds the new one by itself as long as the *other* phone is on.

### Sign-up notice ("account connected to your Gmail / phone number")

```sh
rofpalys server 1 notify email YOU@gmail.com      # asks for a Gmail "app password" (2-step verification on, myaccount.google.com/apppasswords)
rofpalys server 1 notify sms on                   # SMS through the SIM of this phone: pkg install termux-api + the Termux:API app
rofpalys server 1 notify test SOMEONE@gmail.com   # try it
```
It is only a **notice** - nothing has to be answered and the account works at once; the e-mail address / phone number is **not verified**. At most one notice per address per day,
20 e-mails an hour and 20 SMS a day (every SMS is paid by your SIM). Without this setup nothing is sent and the page does not claim that it was.

### Keep the app updatable: the signing key (recommended, once)

Android installs a new APK **over** the old app only when both are signed with the **same key**. Without a key of yours, every build gets a throw-away key: the app installs fine,
but an update asks you to uninstall the old app first (your login stays on the server, nothing is lost).

```sh
python3 tools/make_keystore.py          # needs keytool (a JDK: Termux  pkg install openjdk-17)
```

It prints two values. Add them as repository secrets (*Settings → Secrets and variables → Actions*): `ROFPALYS_KEYSTORE_B64` and `ROFPALYS_KEYSTORE_PASSWORD`. Keep
`rofpalys-release.keystore` and `ROFPALYS-SECRETS.txt` safe and **never commit them** (`.gitignore` already excludes them).

### A new version

Change the number in [`VERSION`](VERSION) (e.g. `5.18.1`) and push: the workflow builds again and makes a new Release; the `…/releases/latest/download/…` links follow by themselves.

## Build it yourself (without GitHub)

| What | Needs | Command |
|------|-------|---------|
| Android, Gradle | JDK 17, Android SDK (platform 34, build-tools 34) | `cd android && gradle -ProfVersion=$(cat ../VERSION) assembleRelease` (it copies `../shell` by itself) |
| Android, no Gradle | JDK 17+, `aapt2`, `d8`, `apksigner`, an `android.jar` | `python3 android/build_apk.py` |
| Windows (from Linux / Termux / Windows) | Go 1.21+ and Python 3 | `python3 windows/build_windows.py --out dist` |

## What is in here

```
README.md  VERSION  .gitignore
.github/workflows/rofpalys-apps.yml   builds the APK + the Windows zip, makes the Release
android/                              the Android app (Java, a WebView + a "now playing" notification) - see android/README.md
windows/                              the Windows app (Go, one small exe that opens the page in an app window)
shell/                                the first screen of both apps (type the server address, "server not connected", failover between two servers)
tools/                                make_keystore.py (the signing key), sync_shell.py, make_icons.py
termux/                               install.sh (git installer) + player/ (the whole Rofpalys for Termux / Linux)
```

## Music keeps playing in the background (Android, Windows, web)

* **Android app:** the music goes on when you leave the app (Home / Back / another app / screen off). A **now playing notification** shows the Rofpalys logo, the cover,
  title, artist, a progress bar you can drag and the buttons previous / play-pause / next - also on the lock screen and for headsets; the music pauses when the headphones come out.
  The music **stops when you remove the app** from the list of recent apps (swipe it away) or swipe the paused notification. Android 13+ asks once to allow notifications - say yes.
* **Windows app:** the music goes on when the window is minimised; Windows shows title, artist and cover in its media panel (volume flyout, lock screen, media keys). Closing the window stops it.
* **Web page:** the browser shows the same media controls (title, artist, cover, seek) on the phone's notification shade / lock screen and on the computer; the tab keeps playing in the background.
  Closing the tab stops it.
* Not tested on a real phone or a real Windows PC yet (only the page logic is tested) - if the notification looks different on your phone, send a screenshot.

## Honest notes

* The apps only **show your own server**. If both servers are off the app says *"Sorry, the server is not connected."* and keeps trying (and tries the other phone).
* A **quick tunnel** (`--tunnel`) gets a new address every time the server starts. Type the new address in the app (*Change server*), or give the server a fixed address
  with `rofpalys server 1 link ...` (see above).
* The Android APK and the Windows exe are built by GitHub's machines from this source. The Windows exe is **not code-signed** (that costs money); every download has a SHA-256 in `SHA256SUMS.txt`.
* Privacy: the app keeps only the server address(es) and the language. Nothing is sent to anyone but your own server.

License: GPL-3.0-or-later · © rofpalys-nagiryu

---

# Bahasa Indonesia (ringkas)

**Rofpalys App** = kode aplikasi Android (APK) dan Windows. GitHub-mu yang membangunnya, lalu tombol **Unduh** di halaman web server-mu langsung mengarah ke file di sini
(tanpa membuka GitHub; Android tetap meminta satu ketukan "Pasang").

* **HP A / HP B → server** (`rofpalys server 1` / `rofpalys server 2`). Dua-duanya aktif → lagu dari kedua HP tampil. Satu aktif → hanya lagu HP itu.
* **Rofpalys Web → tampilan web + tempat unduh** (APK, Windows, Termux). Di dalam aplikasi **tidak ada** tempat unduh.
* **GitHub-mu → tempat kode aplikasi**, membangun APK + Windows otomatis.

**Pasang di GitHub-mu:** buat repository baru → masukkan **semua isi folder `rofpalys_app`** (termasuk folder tersembunyi `.github`) → push → tab *Actions* → *Rofpalys apps*
→ tunggu ±5 menit → *Releases* berisi `Rofpalys.apk` dan `Rofpalys-Windows.zip`. Lalu di tiap HP: `rofpalys server 1 github USER/REPO` (HP B: `server 2`).

**Termux (desktop) pakai git:**
```sh
pkg install -y git python
git clone --depth 1 https://github.com/USER/REPO.git ~/REPO
sh ~/REPO/termux/install.sh
```
Perbarui: `cd ~/REPO && git pull && sh termux/install.sh`.

**Kunci tanda tangan (disarankan):** `python3 tools/make_keystore.py` → tambahkan dua secret (`ROFPALYS_KEYSTORE_B64`, `ROFPALYS_KEYSTORE_PASSWORD`) di *Settings → Secrets and variables → Actions*.
Tanpa itu, tiap build memakai kunci sementara: aplikasi tetap terpasang, tetapi pembaruan meminta hapus aplikasi lama dulu.

**Di aplikasi** isi alamat server - boleh dua alamat (HP A dan HP B) dipisah spasi; aplikasi otomatis memakai yang menjawab.

**Tanpa kode akses:** masuk hanya dengan akun (Gmail atau nomor HP + kata sandi). Saat akun dibuat, server bisa mengirim satu pesan *"akunmu sudah terhubung ke Gmail / nomor HP ini"*:
`rofpalys server 1 notify email KAMU@gmail.com` (pakai *app password* Gmail) dan/atau `rofpalys server 1 notify sms on` (SMS lewat SIM HP ini + Termux:API). Ini hanya **pemberitahuan**, bukan verifikasi.

**Link tetap:** `rofpalys server 1 link ngrok DOMAINMU.ngrok-free.dev` (domain dari dashboard.ngrok.com > Domains; paket gratis: 1 GB data dan 20.000 request per bulan, 1 domain per akun ngrok, jadi HP A dan HP B butuh dua akun) atau `link cloudflare HOSTNAME TOKEN` atau `link own https://ALAMATMU`, lalu `rofpalys server 1 --tunnel`:
alamatnya selalu sama walau server dimatikan lalu dinyalakan lagi. Tiap HP punya alamat tetap sendiri; aplikasi menyimpan keduanya.

**Musik di latar belakang (5.19):** di Android musik tetap jalan saat keluar dari app; ada notifikasi ala Spotify (logo Rofpalys, cover, bar progres yang bisa digeser, tombol sebelumnya / putar-jeda / berikutnya, juga di layar kunci). Musik berhenti saat app digeser dari daftar aplikasi terakhir. Windows dan web menampilkan kontrol media yang sama (judul, artis, cover). Belum diuji di HP / PC asli.
