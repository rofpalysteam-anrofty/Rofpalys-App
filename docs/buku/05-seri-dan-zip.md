# Bab 5 - Seri dan zip

> [Daftar isi buku](README.md) | Sebelumnya: [Pasang dan jalankan](04-pasang-dan-jalankan.md) | Berikutnya: [Tanya jawab](12-tanya-jawab.md)

Bab ini adalah **katalog semua seri Rofpalys**. Untuk setiap seri dijelaskan tiga hal: **fungsi** (apa yang bisa dilakukan pengguna), **cara kerja** (apa yang terjadi di baliknya), dan **package** (folder/berkas apa yang ada di dalam zip-nya). Di bagian akhir ada tabel **semua zip yang bisa diunduh** dan cara memakainya.

## 5.1 Membaca nomor versi

Nomor versi berbentuk `MAJOR.MINOR.PATCH`, misalnya `5.20.4`:

- **Seri** = dua angka pertama (`5.20`). Satu seri adalah satu "babak" fitur: misalnya seri 5.20 adalah babak Aurora, alamat server, surel Gmail, dan Update di dalam app.
- **Angka ketiga** = perbaikan dalam seri itu (`5.20.1`, `5.20.2`, ...). Fitur besar tidak ditambah di sini.
- Nomor versi tersimpan di berkas [`VERSION`](../../VERSION) dan dipakai oleh pemutar, server, halaman web, APK, aplikasi Windows, dan workflow GitHub. Satu angka, satu kebenaran.
- GitHub mengunci rilis yang sudah terbit (*immutable releases*), jadi **setiap perubahan yang ingin dirilis selalu butuh nomor baru**. Itulah sebabnya ada banyak zip dan banyak angka ketiga.

## 5.2 Isi sebuah zip penuh

Semua zip bernama `rofpalys_<versi>_full.zip` dan memakai susunan yang sama:

```
anrofty_rofpalys/
|-- rofpalys                     pembungkus: "sh rofpalys install" (mencari Python, lalu menjalankan peluncur)
|-- requirements.txt             paket Python opsional
|-- BACA_DULU.md                 panduan pasang singkat (mulai 5.20.1)
|-- rofpalys_center/             peluncur rofpalys.py: semua perintah, install, verify, manifest berkas
|-- rofpalys_system/             mesin pemutar, TUI (terminal), kontrol, statistik-insight, lirik
|-- rofpalys_gui_center/         jendela grafis (Tk): kerangka dan dasar
|-- rofpalys_gui_system/         19 halaman/fitur GUI: Beranda, Telusur, Antrean, Pengaturan, ...
|-- cyrokayAI/                   "otak" lirik: sinkronisasi, mendengarkan, belajar, penyedia lirik
|-- rofpalys_analytics/          pencatat statistik (log append-only), agregat, ekspor
|-- rofpalys_additional_media/   pustaka media, playlist, antrean, alarm, efek, spektrum, tema, logo
|-- rofpalys_language/           enam bahasa: en, id, zh, de, ja, ru
|-- rofpalys_web/                pemutar web: static/ (HTML, CSS, JS, i18n, service worker)
|-- rofpalys_server_1/           server HP A (Python, pustaka standar)
|-- rofpalys_server_2/           server HP B (sama dengan server 1 kecuali satu berkas peran)
`-- rofpalys_app/                isi repo GitHub: shell/, android/, windows/, tools/, workflow, README, CHANGELOG
```

Yang dipasang di HP oleh `sh rofpalys install` adalah semua folder **kecuali** `rofpalys_app/` (itu kode untuk GitHub, tempat APK dan aplikasi Windows dibangun). Bab 6 sampai 9 (sedang ditulis, lihat [daftar isi](README.md)) akan membahas isi tiap folder lebih dalam.

### Daftar package

| Package | Isi singkat | Dari seri |
|---------|-------------|-----------|
| `rofpalys_center` | peluncur `rofpalys.py`, semua subperintah, instalasi lintas distro, manifest | awal |
| `rofpalys_system` | `engine` (mesin putar), `tui` (terminal), `control`, `insight`, `lyrics`, `lyrictrans`, `switch` | awal |
| `rofpalys_gui_center` | `gui`, `gui_base` (jendela Tk) | awal |
| `rofpalys_gui_system` | 19 modul GUI: browse, dialogs, effects, goals, home, lyrics, lyricview, mixes, palette, playlists, queue, remote, rewind, settings, sleep, stats, stats_charts, template, theme | 5.9 dan seterusnya |
| `cyrokayAI` | `clock`, `ears`, `learn`, `lyric`, `memory`, `providers`, `text`, `turbo`, `view`, `warp` | sebelum 5.9 |
| `rofpalys_analytics` | `analytics`, `calc`, `text` | sebelum 5.9 |
| `rofpalys_additional_media` | alarm, effects, library, logo, media, playlists, queue, sleep, spectrum, stats, theme | awal |
| `rofpalys_language` | mesin i18n + de, id, ja, ru, zh | sebelum 5.11 |
| `rofpalys_web` | pemutar web (bab 8, sedang ditulis) | 5.16 |
| `rofpalys_server_1`, `rofpalys_server_2` | server: akun, streaming, pustaka, chat, surel, register, Update, publish | 5.16 (dipecah dua pada 5.18) |
| `rofpalys_app` | `shell/`, `android/`, `windows/`, `tools/`, workflow CI | 5.18 |

## 5.3 Katalog seri

Bagian ini bercerita dari yang tertua. Untuk seri 5.9 sampai 5.17 **tidak ada zip di repositori** (lihat [5.5](#55-kenapa-zip-59-sampai-517-tidak-ada)); ceritanya disusun dari catatan permintaan pengembang.

### Fondasi (sebelum 5.9) - pemutar, lirik, statistik, tema

**Fungsi.** Pemutar musik untuk Termux dan Linux dengan dua wajah: **terminal (CLI/TUI)** dan **jendela grafis (GUI)**. Lirik yang tersinkron dengan lagu, statistik pemakaian lengkap, dan tiga tema warna (Classic cokelat, Modern, Cyberpunk neon).

**Cara kerja.**
- `rofpalys.py` adalah *bos*: ia mencari dan menjalankan berkas-berkas lain, jadi perintahnya cukup `rofpalys`.
- Mesin putar memakai pemutar sistem (mpv) dan ffmpeg; TUI dan GUI hanya "remote" untuk mesin yang sama.
- **CyroKayAI** adalah otak lirik: ia mengenali pembuat lagu, mencari lirik (rantai penyedia: Musixmatch sebagai sumber utama, lalu `syncedlyrics`, `lrcdl`, `lyriq`, `librelyrics`), lalu **memaksa lirik mengikuti rekaman** (misalnya lagu 5:30 dengan lirik 5:25 digeser dan diregangkan), menandai bagian instrumental dengan 🎶/🎵, dan "belajar" dari koreksi manual.
- Statistik dicatat di log yang hanya bisa ditambah (*append-only*), lalu diagregasi untuk grafik dan ekspor.

**Package.** `rofpalys_center`, `rofpalys_system`, `rofpalys_gui_center`, `rofpalys_gui_system`, `cyrokayAI`, `rofpalys_analytics`, `rofpalys_additional_media`.

### Seri 5.9 - lima fitur pilihan (awal November 2026)

**Fungsi.** Lima fitur yang dipilih pengembang: **Palet Perintah** (`Ctrl+K`: cari lagu, artis, halaman, aksi), **Mix Pintar** (daftar putar dari kebiasaan mendengar), **Rewind** (rekap bulanan/tahunan + ekspor), **Target harian + lencana**, dan **Remote Web** (mengendalikan pemutar dari browser HP dengan token).

**Cara kerja.** Setiap fitur adalah modul GUI terpisah (`rofpalys_gui_palette.py`, `_mixes.py`, `_rewind.py`, `_goals.py`, `_remote.py`) yang dimuat oleh daftar fitur `rofpalys features`. Data kebiasaan dibaca dari statistik lewat `rofpalys_insight.py`. Remote Web adalah server HTTP kecil di HP yang meneruskan perintah ke mesin putar.

**Package.** Menambah lima modul `rofpalys_gui_*` di atas dan `rofpalys_insight.py`.

### Seri 5.10 sampai 5.12 (akhir November 2026) - rapi, satu peluncur, enam bahasa

**Fungsi.** Semua berkas ditata rapi di bawah folder akar `anrofty_rofpalys`; ikon aplikasi membuka **GUI langsung** (dengan tombol `GUI | CLI`, dan mengetik `7y` di terminal kembali ke GUI); lirik distandarkan ke **Musixmatch**; **enam bahasa** (EN, ID, ZH, DE, JA, RU) benar-benar mengubah seluruh tampilan; dan **terjemahan lirik** muncul di bawah baris asli.

**Cara kerja.** Pemuat mengenali pohon folder baru; empat berkas peluncur ikon (peluncur, logo SVG, `.desktop`, skrip pasang) digabung ke `rofpalys` sebagai subperintah `rofpalys app`; i18n memakai kamus per bahasa di `rofpalys_language`; terjemahan lirik berjalan di `lyrictrans` dan hasilnya digambar di bawah baris lirik.

**Package.** Lahirnya `rofpalys_language` dan pembagian folder (`rofpalys_center` ... `rofpalys_additional_media`).

> Catatan: pada masa ini ada beberapa rilis kecil (5.9.x, 5.10, 5.11, 5.12); bab ini mengelompokkannya karena catatan kerja tidak mencatat isi tiap nomor secara terpisah.

### Seri 5.13.0 (21 November 2026) - tampilan ala Spotify

**Fungsi.** Perombakan GUI: chip atas **Home / Songs / Mix / Artists / Playlists / Favorites**, kartu persegi, halaman artis, sidebar yang bisa dilipat, Pengaturan profesional, Now Playing dengan sampul persegi besar dan **Sound Effects** baru (suara karakter, booster bass), serta playlist yang bisa diberi nama dan sampul sendiri.

**Cara kerja.** Semua halaman dibuat dari komponen tema (`rofpalys_gui_template`, `_theme`) sehingga satu ganti tema mengubah bentuk dan warna sekaligus. Pustaka hanya membaca musik dari Termux.

**Package.** Modul GUI bertambah sampai 19 di `rofpalys_gui_system` (home, browse, playlists, settings, effects, ...).

### Seri 5.14.0 (25 November 2026) - logo baru dan banyak distro

**Fungsi.** Logo neon baru (piringan hitam + equalizer + not bercahaya). **`rofpalys install`** memasang semuanya dalam satu perintah dan jalan di Termux, Ubuntu, Mint, Debian, Fedora, Arch, Manjaro, Pop!_OS, Zorin, openSUSE, elementary, Kali, MX, EndeavourOS, Rocky, Linux Lite.

**Cara kerja.** Pemasang mendeteksi distro dan manajer paketnya (`pkg`, `apt`, `dnf`, `pacman`, `zypper`...) lalu memasang python, mpv, ffmpeg, yt-dlp, tkinter, numpy; juga memasang berkas, perintah di `PATH`, ikon, dan pengunduh lirik. `--dry-run` hanya menampilkan perintahnya.

### Seri 5.15.0 (25 November 2026) - perapian

**Fungsi.** Lirik tidak lagi muncul di Home (hanya di Now Playing); GUI dan mode CLI dipercantik dan diuji penuh.

### Seri 5.16.0 (2 sampai 8 Desember 2026) - lahirnya pemutar web

**Fungsi.** Remote Web berubah menjadi **pemutar web ala Spotify Web**: server di HP, tampilan berupa website, lagu dialirkan dari HP ke browser pendengar. Perintah `rofpalys web`; akses awalnya dengan kode PIN.

**Cara kerja.** Folder `rofpalys_web` berisi `server/` (Python, pustaka standar saja: HTTP, JSON, HMAC) dan `static/` (HTML, CSS, JS murni tanpa kerangka kerja). Audio dilayani dengan **HTTP Range** agar bisa diputar-loncat; ffmpeg mengonversi format yang tidak didukung browser. Halaman dibuat **PWA** (manifest + service worker).

**Package.** `rofpalys_web` (server + static).

### Seri 5.17.0 (11 sampai 14 Desember 2026) - Rofpalys menjadi aplikasi

**Fungsi.** Rilis pertama yang punya **aplikasi**: APK Android dan aplikasi Windows, **masuk dengan akun** (Gmail atau nomor HP + kata sandi, data tersinkron per akun), kartu **"App Rofpalys - Download"** di halaman web, mode server khusus app, **Rofpalys Chat** (pesan dikunci: server hanya menyimpan data acak yang hanya bisa dibuka penerima), dan **Sound Studio** berbasis WebAudio (15 preset: normal, bass, super bass, vocal, slowed, slowed + reverb, super slowed, ultra slowed, treble, lo-fi, nightcore, 8D, cinema, club, acoustic, ditambah Tone dan Suara seperti alien atau robot). Tulisan jumlah lagu/artis/durasi dihapus dari tampilan; waktu pemakaian hanya ada di Statistik.

**Cara kerja.** Server web mendapat lapisan **akun** (hash kata sandi scrypt) dan titik masuk `/app` untuk aplikasi. APK adalah cangkang Java dengan WebView yang menampilkan halaman dari server; bila server mati ia menampilkan "Sorry, the server is not connected." dan mencoba lagi. Chat dikunci di sisi klien (bab 10 tentang keamanan sedang ditulis).

**Package.** `rofpalys_web` bertambah (akun, chat, studio, statistik web) dan lahir kerangka `android/` dan `windows/`. Kodenya menjadi bagian 5.18.0, tetapi zip 5.17.0 sendiri tidak ada di repositori (lihat [5.5](#55-kenapa-zip-59-sampai-517-tidak-ada)).

### Seri 5.18.0 (16 Desember 2026) - rilis pertama di GitHub

**Fungsi.** Rilis pertama di repositori GitHub: **APK Android**, **aplikasi Windows**, **dua server** (HP A dan HP B), **hanya akun** yang bisa masuk (kode PIN dihapus), pemberitahuan "akun Anda telah terhubung" lewat Gmail/SMS, halaman web sebagai tempat unduh app, instalasi Termux lewat git, alamat tetap opsional (ngrok/Cloudflare/sendiri), dan workflow GitHub yang membangun semuanya.

**Cara kerja.**
- **APK** = cangkang Java dengan WebView. Layar pertama meminta alamat server (atau dua alamat, A dan B); bila tidak ada yang menjawab, tampil "Sorry, the server is not connected." dan app mencoba lagi.
- **Dua server** menjalankan program yang sama. Keduanya bicara dengan panggilan bertanda tangan **HMAC-SHA256** (rahasia dari kunci tautan; kunci tidak pernah dikirim). Pustaka kedua HP digabung; akun dan profil disalin supaya satu login berlaku di keduanya.
- **Workflow** membangun APK dan zip Windows dan menerbitkan Release dengan `SHA256SUMS.txt`.

**Package.** 185 berkas: `rofpalys_web` 40, `rofpalys_server_1` 15, `rofpalys_server_2` 15, `rofpalys_app` 54 (android 28, windows 13, shell 4, tools 3, workflow, README, dll).

### Seri 5.19.0 (18 Desember 2026) - notifikasi dan latar belakang

**Fungsi.** Notifikasi "sedang diputar" ala aplikasi musik (logo Rofpalys, sampul, judul, bilah kemajuan yang bisa digeser, tombol sebelumnya/putar-jeda/berikutnya; di layar kunci dan untuk headset), musik **tetap jalan di latar belakang**, berhenti bila app digeser dari daftar terbaru, dan jeda saat headphone dicabut. Windows: tetap memutar saat jendela diminimalkan dan memakai tombol media. Web: kontrol yang sama di browser lewat Media Session. Workflow membangun tiap dorongan ke `main`, dan catatan rilis ditulis dari `CHANGELOG.md`. README profesional (Inggris dan Indonesia), `LICENSE` GPL-3.0.

**Cara kerja.**
- `PlaybackService` adalah **layanan latar depan** (*foreground service*) dengan *wake lock* dan *Wi-Fi lock*, serta **MediaSession** Android untuk notifikasi dan kontrol eksternal.
- Jembatan JavaScript memberi app judul, artis, sampul, dan posisi; perintah `seek:` dari notifikasi dikirim balik ke halaman.
- Di web, Media Session API memberi kontrol yang sama di notifikasi browser.

**Package.** 190 berkas (`rofpalys_app` 59; Java `MainActivity`, `PlaybackService` berubah).

### Seri 5.20.0 (27 Desember 2026) - Aurora, dua alamat, Gmail, Update

**Fungsi.** Tampilan **Aurora** (panel kaca transparan di atas cahaya lembut yang bergerak, dok mengambang di HP, mode **Lite** otomatis di perangkat lemah); **dua alamat terpisah** untuk app (alamat SERVER) dan browser (alamat WEB); alamat server **tertanam di app**; **surel Gmail** (pemberitahuan daftar, kode lupa sandi 6 angka, "sandi diganti", "akun dihapus"); register pribadi **"User account"** terkunci tiga kata sandi; **kode ID 9 angka** untuk menambah kontak Chat; **Update dari GitHub di dalam app** tanpa APK baru dan tanpa keluar akun; pemindaian pustaka otomatis; izin Android lebih lengkap dan *media session* lebih utuh; tulisan "Premium" dihapus.

**Cara kerja.**
- Server membedakan app dan browser dari **alamat yang diketik** (header `Host`), dari *user agent* `RofpalysApp/...`, dari `?app=` atau dari cookie. Ini "tata tertib", bukan kunci.
- **Register** memakai kotak tersegel X25519 + scrypt: server yang berjalan hanya memegang kunci **publik**, jadi hanya bisa menambah catatan, tidak bisa membaca. Kunci privat terkunci tiga lapis sandi.
- **Update** mengunduh repo sebagai zip, mengambil **hanya** berkas halaman dan server, memeriksa (ukuran, nama, kompilasi Python), mencadangkan yang diganti, menulis, lalu memulai ulang server; gagal menulis berarti dikembalikan.

**Package.** 214 berkas. Baru: `aurora.css`, `aurora.js`, `update.js` (web); `rofpalys_web_update.py`, `rofpalys_web_vault.py` (server); `docs/SERVERS.md`, `docs/SETUP.md`, `CHANGELOG.md`, `server.json`, `shell/defaults.js`.

### Seri 5.20.1 dan 5.20.2 (27 Desember 2026) - alamat tertanam

**Fungsi.** 5.20.1: alamat server tetap **tertanam di APK dan aplikasi Windows**, sehingga layar alamat dilewati. 5.20.2: perbaikan agar alamat itu benar-benar ada di dalam APK (diperiksa pada hasil build). Zip mulai memuat `BACA_DULU.md` (panduan pasang singkat).

**Cara kerja.** `tools/sync_shell.py` menulis daftar alamat dari `server.json` atau variabel repositori `ROFPALYS_SERVERS` ke `shell/defaults.js` sebelum build, lalu menyalinnya ke APK dan ke aplikasi Windows.

**Package.** 216 berkas (tambahan `docs/PASANG.id.md`).

### Seri 5.20.3 (28 Desember 2026) - alamat baru setiap nyala, ditemukan sendiri

**Fungsi.** Server memakai **alamat sementara Cloudflare** (gratis, tanpa akun), dan setiap dinyalakan ia **menulis alamat barunya ke `server.json` di GitHub**. App membacanya dan menyambung sendiri; bila server sempat mati, app menampilkan "Maaf, server tidak terhubung." dengan tombol **Update**, lalu pindah sendiri ke alamat baru.

**Cara kerja.** `rofpalys_web_publish.py` memakai API GitHub (`PUT /contents/server.json`) dengan token di berkas yang hanya terbaca pemilik. Commit otomatis memuat penanda lewati-CI dan `server.json` ada di `paths-ignore` workflow, jadi **tidak ada build ulang**. App membaca `server.json` dengan parameter `?t=` yang berubah (GitHub menyimpan berkas itu di cache sekitar 5 menit) dan API GitHub bila `raw` tidak menjawab. Alamat yang diketik sendiri oleh pengguna tidak pernah ditimpa.

**Package.** 218 berkas (tambahan `rofpalys_web_publish.py` di kedua server).

### Seri 5.20.4 (29 Desember 2026) - GitHub menolak? Server menjelaskan kenapa

**Fungsi.** `rofpalys server N publish check`: menampilkan akun pemilik token, repositori, dan apakah token boleh menulis, lengkap dengan alasan GitHub dan saran perbaikan. Permintaan yang ditolak karena izin tidak diulang-ulang.

**Cara kerja.** Izin diuji dengan tulisan yang **pasti ditolak GitHub** (nomor versi berkas sengaja salah); GitHub memeriksa izin lebih dulu, sehingga *conflict* berarti "boleh menulis" dan *forbidden* berarti "tidak boleh". Tidak ada yang berubah di repo. Setelah pengguna mengganti token, server berhasil menulis `server.json` ke GitHub untuk pertama kali.

**Package.** 218 berkas (`docs/PASANG.id.md` diperbarui).

### Seri 5.21.0 (1 Januari 2027) - Laut, app yang lebih tenang, zip semua seri, dan buku

**Fungsi.** Tampilan baru **Laut** (bawaan): permukaan teal laut dalam yang datar, satu aksen kunyit, judul berhuruf serif, **tanpa blur dan tanpa lapisan besar yang bergerak**; **Now Playing berupa piringan hitam** yang berputar saat lagu diputar dengan lengan tonearm yang bergerak mengikuti kemajuan lagu. Android: **WebView dibangun ulang** bila prosesnya mati, **Catatan masalah**, **izin hemat baterai** untuk musik di latar belakang, penjaga kesalahan di halaman dengan layar pemulihan. Mode **Lite otomatis** di layar sentuh dan perangkat lemah; daftar panjang digambar sebagian-sebagian. Folder `zips/` dan **buku ini**.

**Cara kerja.**
- **Mogok** pada app WebView biasanya punya tiga sebab: proses render WebView dimatikan Android (layar kosong/macet), memori habis saat di latar belakang, dan layanan latar depan yang ditolak sistem. Karena itu `MainActivity` membuat WebView baru dan membuka halaman terakhir saat render mati (tiga kali dalam semenit membuka halaman awal), memberi prioritas render saat lagu diputar, tidak menyimpan keadaan WebView di *Bundle* (batas Binder), masuk Lite saat `onTrimMemory`, dan `PlaybackService.showSafe()` mencoba notifikasi sederhana bila yang lengkap ditolak. Semua dicatat ke `Problems` yang bertahan setelah crash.
- **Ringan:** `content-visibility: auto` membuat baris di luar layar tidak dihitung; 4000 lagu tidak digambar sekaligus; halaman hanya bertanya ke server saat terlihat; Lite mematikan blur dan menurunkan kanvas visualisasi ke 30 fps.
- Angka ukur di peramban komputer (4000 lagu, CPU diperlambat 4 kali): median satu frame **17 ms di Laut** (60 fps) dibanding 51-78 ms di Aurora. **Tidak diukur di HP asli.**

**Package.** Baru: `laut.css`, `perf.css`, `guard.js` (web); `App.java`, `Problems.java` (Android); `tools/build_full_zip.py`; `docs/buku/`; `zips/`. Server menerima setelan baru (`theme = laut`, `disc`).

## 5.4 Semua zip yang bisa diunduh

Semua zip ada di folder [`zips/`](../../zips/README.md). Tabel berikut memberi tautan langsung; ukuran dan sidik jari SHA-256 ada di [`zips/README.md`](../../zips/README.md) dan [`zips/SHA256SUMS.txt`](../../zips/SHA256SUMS.txt).

| Versi | Tanggal | Isi utama | Zip |
|-------|---------|-----------|-----|
| 5.21.0 | 2027-01-01 | Laut, stabilitas, buku, zip semua seri | [rofpalys_5.21.0_full.zip](../../zips/rofpalys_5.21.0_full.zip) |
| 5.20.4 | 2026-12-29 | `publish check` | [rofpalys_5.20.4_full.zip](../../zips/rofpalys_5.20.4_full.zip) |
| 5.20.3 | 2026-12-28 | Cloudflare + alamat ditulis ke GitHub | [rofpalys_5.20.3_full.zip](../../zips/rofpalys_5.20.3_full.zip) |
| 5.20.2 | 2026-12-27 | alamat benar-benar di dalam APK | [rofpalys_5.20.2_full.zip](../../zips/rofpalys_5.20.2_full.zip) |
| 5.20.1 | 2026-12-27 | alamat tertanam di app | [rofpalys_5.20.1_full.zip](../../zips/rofpalys_5.20.1_full.zip) |
| 5.20.0 | 2026-12-27 | Aurora, dua alamat, Gmail, Update | [rofpalys_5.20.0_full.zip](../../zips/rofpalys_5.20.0_full.zip) |
| 5.19.0 | 2026-12-18 | notifikasi dan latar belakang | [rofpalys_5.19.0_full.zip](../../zips/rofpalys_5.19.0_full.zip) |
| 5.18.0 | 2026-12-16 | rilis pertama di GitHub | [rofpalys_5.18.0_full.zip](../../zips/rofpalys_5.18.0_full.zip) |
| 5.9 sampai 5.17.0 | Nov sampai Des 2026 | lihat 5.3 | tidak ada di repositori (lihat 5.5) |

Zip 5.18.0 sampai 5.20.4 **dibangun ulang dari kode tiap tag** Git (`python3 tools/build_full_zip.py --ref vX.Y.Z`), jadi isinya adalah kode persis pada tag itu, tetapi bukan berkas zip yang dulu dikirim lewat percakapan (susunan dan isinya sama, urutan/waktu berkas bisa berbeda). Zip 5.21.0 dibangun dari kode yang sama dengan yang dicommit, dan **Release 5.21.0 di GitHub juga melampirkannya**.

## 5.5 Kenapa zip 5.9 sampai 5.17 tidak ada

Repositori GitHub ini baru dibuat pada pertengahan Desember 2026, saat 5.18.0 dirilis. Kode seri 5.9 sampai 5.17.0 hanya pernah ada sebagai zip yang dikirim lewat percakapan dan di folder HP pengembang; **tidak pernah dimasukkan ke repositori**, sehingga tidak ada tag Git untuknya dan tidak ada cara membangunnya ulang dengan jujur. Membuat zip tiruan dan menamainya 5.9 akan berbohong tentang isinya, jadi itu tidak dilakukan.

Kalau pengembang masih menyimpan zip lama itu, cara menambahkannya dengan benar: taruh di `zips/arsip/` dan tambahkan barisnya di `zips/README.md` dengan keterangan "arsip, bukan dibangun ulang". Ceritanya tetap ada di bab ini.

## 5.6 Cara memakai zip

### Memasang dari zip di Termux

Lihat [bab 4, bagian 4.2](04-pasang-dan-jalankan.md#42-memasang-rofpalys). Ringkasnya: ekstrak, masuk ke `anrofty_rofpalys`, jalankan `sh rofpalys install`.

### Memeriksa keutuhan unduhan

```sh
sha256sum rofpalys_5.21.0_full.zip        # cocokkan dengan zips/SHA256SUMS.txt
unzip -t rofpalys_5.21.0_full.zip         # semua berkas harus "OK"
rofpalys verify                           # setelah dipasang: semua berkas lengkap
```

### Membangun zip sendiri

```sh
python3 tools/build_full_zip.py                       # dari isi folder sekarang (versi dari berkas VERSION)
python3 tools/build_full_zip.py --ref v5.20.3         # dari sebuah tag Git
python3 tools/build_full_zip.py --all-tags            # semua tag sekaligus
python3 tools/build_full_zip.py --out zips            # folder tujuan (bawaan: zips)
```

Zip dibuat **deterministik**: waktu berkas diambil dari waktu commit, urutan berkas tetap, sehingga membangun dua kali dari kode yang sama memberi zip yang sama. `zips/SHA256SUMS.txt` diperbarui dan diurutkan otomatis.

### Membandingkan dua seri

```sh
git diff --stat v5.20.3 v5.20.4
git diff --name-status v5.19.0 v5.20.0 | grep -v screenshots
```

> Bab berikutnya: [Tanya jawab](12-tanya-jawab.md)
