<div align="center">

<img src="docs/logo.png" alt="Logo Rofpalys" width="120">

# Rofpalys

**Musikmu. HP-mu adalah servernya.**

Pemutar musik dengan halaman web, aplikasi Android dan aplikasi Windows - lagu, akun, dan playlist tetap ada di HP *milikmu sendiri*.

[![Build](https://github.com/rofpalysteam-anrofty/Rofpalys-App/actions/workflows/rofpalys-apps.yml/badge.svg)](https://github.com/rofpalysteam-anrofty/Rofpalys-App/actions/workflows/rofpalys-apps.yml)
[![Release](https://img.shields.io/github/v/release/rofpalysteam-anrofty/Rofpalys-App?label=release&color=2ad18c)](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/latest)
[![Unduhan](https://img.shields.io/github/downloads/rofpalysteam-anrofty/Rofpalys-App/total?color=2ad18c)](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases)
[![Lisensi](https://img.shields.io/badge/lisensi-GPL--3.0--or--later-blue)](LICENSE)

[**Unduh**](#unduh) &nbsp;·&nbsp; [Tangkapan layar](#tangkapan-layar) &nbsp;·&nbsp; [Sejarah](#sejarah-singkat) &nbsp;·&nbsp; [Cara kerja](#cara-kerja) &nbsp;·&nbsp; [Versi dan semua zip](#versi-dan-semua-zip) &nbsp;·&nbsp; [**Buku Rofpalys**](docs/buku/README.md) &nbsp;·&nbsp; [Changelog](CHANGELOG.md) &nbsp;·&nbsp; [English](README.md)

</div>

---

## Apa itu Rofpalys?

Rofpalys memutar musik yang ada di **HP-mu**. Server kecil berjalan di Termux pada HP itu dan menampilkan perpustakaan musikmu sebagai halaman web; **aplikasi Android** dan **aplikasi Windows**
hanyalah jendela ke halaman itu. Tidak ada layanan cloud milik kami: musik, akun, playlist, dan chat tetap di HP yang menjalankan server.

Repository ini adalah **sisi aplikasi** Rofpalys: kode aplikasi Android dan Windows, workflow GitHub yang membangunnya lalu menaruhnya di [Release](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases),
dan pemasang Termux (desktop) yang membawa seluruh Rofpalys (halaman web + server).

## Sejarah singkat

Rofpalys berawal dari pengembangnya yang mencoba **mengunduh file musik di Termux** - musik dari YouTube, lalu memutarnya di HP. Hasilnya jalan, tetapi terasa **terlalu sederhana dan masih kurang**.
Maka muncul pertanyaan: *bagaimana kalau ini dijadikan server dan aplikasi musik?* HP yang menyimpan lagu menjadi **server**, dan musiknya didengar lewat **aplikasi** (APK Android, aplikasi Windows, atau browser).
Pertanyaan itu berkembang menjadi Rofpalys: pemutar Python (terminal dan jendela), pemutar web, aplikasi, dua server, akun, workflow GitHub yang membangun semuanya, dan server yang menulis alamatnya sendiri ke GitHub.
Ceritanya lengkap dengan garis waktu sejak **1 November 2026** ada di [bab 1 buku](docs/buku/01-sejarah.md).

## Buku Rofpalys

Buku panjang berbahasa sederhana yang menjelaskan Rofpalys dari ujung ke ujung: sejarah, tujuan, cara kerja, cara memasang, dan **setiap seri beserta fungsi, cara kerja, dan package-nya**.

| Bab | |
|---|---|
| [**Daftar isi**](docs/buku/README.md) | semua bab dan jalur baca |
| [1 - Sejarah](docs/buku/01-sejarah.md) · [2 - Tujuan dan prinsip](docs/buku/02-tujuan-dan-prinsip.md) · [3 - Cara kerja](docs/buku/03-cara-kerja.md) | cerita, alasan, gambaran besar |
| [4 - Pasang dan jalankan](docs/buku/04-pasang-dan-jalankan.md) | Termux, Cloudflare, token, APK, akun, surel |
| [5 - Seri dan zip](docs/buku/05-seri-dan-zip.md) | tiap seri 5.9 - 5.21: fungsi, cara kerja, package; semua zip |
| [12 - Tanya jawab](docs/buku/12-tanya-jawab.md) · [13 - Glosarium](docs/buku/13-glosarium.md) | pertanyaan nyata, arti istilah |

Bab 6 - 11 (package Python, server, halaman web, aplikasi, keamanan, membangun dan merilis) masih ditulis.

## Tangkapan layar

<div align="center">

<img src="docs/screenshots/welcome.jpg" alt="Layar selamat datang" width="49%"> <img src="docs/screenshots/home.jpg" alt="Beranda dengan daily mix dan pemutar" width="49%">
<img src="docs/screenshots/songs.jpg" alt="Daftar lagu" width="49%"> <img src="docs/screenshots/sound-studio.jpg" alt="Sound Studio dengan 15 preset" width="49%">

<img src="docs/screenshots/phone-home.jpg" alt="HP: beranda" width="22%"> <img src="docs/screenshots/phone-songs.jpg" alt="HP: lagu" width="22%"> <img src="docs/screenshots/phone-sound-studio.jpg" alt="HP: Sound Studio" width="22%">

<sub>Gambar memakai perpustakaan demo berisi nada uji buatan (nama, artis, dan cover-nya karangan), di halaman web - aplikasi menampilkan halaman yang sama.</sub>

</div>

## Fitur

- 🎵 **Pemutar musik lengkap** - perpustakaan, pencarian, playlist, lagu favorit, daily mix, antrean, acak / ulang, lirik gaya karaoke (dengan terjemahan), dan pemutar layar penuh.
- 🎛️ **Sound Studio** - 15 preset (Bass, Super Bass, Vocal, Slowed, Slowed + Reverb, Lo-Fi, Nightcore, 8D, Cinema, Club ...) plus pengaturan nada dan suara.
- 🔔 **Berjalan di latar belakang** seperti aplikasi musik - notifikasi berlogo Rofpalys dengan cover, judul, artis, bar progres, dan tombol sebelumnya / putar-jeda / berikutnya, juga di layar kunci. Musik berhenti saat aplikasi digeser dari daftar aplikasi. *(5.19.0)*
- 📱 **Dua HP, satu perpustakaan** - server di HP A dan di HP B: keduanya aktif → lagu keduanya tampil; satu aktif → hanya lagu HP itu. Login berlaku di keduanya.
- 👤 **Hanya lewat akun** - masuk dengan e-mail / Gmail atau nomor HP + kata sandi. Tanpa kode akses. Pemilik bisa menutup pendaftaran.
- 💬 **Chat** antar pengguna servermu - tambah kontak dengan **kode ID 9 angka** (tidak ada daftar anggota) *(5.20.0)* · 📊 **Statistik** waktu mendengarkan · 🌍 **Enam bahasa** (English, Bahasa Indonesia, 中文, Deutsch, 日本語, Русский).
- 🖥️ **Di mana saja** - aplikasi Android, aplikasi Windows, browser apa pun, dan seluruhnya bisa dipasang di Termux / Linux lewat `git`.
- 🔗 **Link yang selalu sama** (opsional) - ngrok, tunnel Cloudflare, atau alamatmu sendiri - dengan **alamat terpisah untuk aplikasi** dan untuk **halaman web**; alamat server sudah tertanam di aplikasi, jadi tidak ada yang mengetik nama server. *(5.20.0)*
- 🌊 **Tampilan bawaan baru "Laut"** - teal laut dalam yang datar, satu aksen kunyit, judul berhuruf serif, **tanpa blur dan tanpa lapisan besar yang bergerak**. **Now Playing berupa piringan hitam**: sampul berputar saat lagu diputar dan jarum bergeser mengikuti lagu. *(5.21.0)*
- 🛟 **Aplikasi Android yang lebih tenang** - bila Android mematikan proses halaman, app membuat yang baru; "Catatan masalah" di Pengaturan; izin satu ketukan agar musik tetap jalan di latar belakang; mode ringan menyala sendiri di HP lemah; daftar panjang digambar sebagian-sebagian. *(5.21.0, butuh APK baru - belum dicoba di HP asli)*
- 🗂️ **Setiap versi sebagai zip** - [`zips/`](zips/README.md) berisi `rofpalys_<versi>_full.zip` untuk 5.18.0 - 5.21.0 beserta sidik jari SHA-256. *(5.21.0)*
- ✨ **Tampilan "Aurora"** - panel kaca transparan di atas cahaya lembut yang bergerak, ringan di baterai (mode *Lite* mematikan efeknya). *(5.20.0)*
- 🔑 **Lupa kata sandi lewat e-mail** - Rofpalys mengirim kode dari sebuah Gmail, lalu kamu membuat kata sandi baru; ada e-mail setelah daftar dan saat akun dihapus; register pribadi **"User account"** (3 kata sandi) hanya ada di server. Tidak ada Premium. *(5.20.0)*
- ⬇️ **Update dari GitHub di dalam aplikasi** - tanpa APK baru dan tanpa keluar akun (untuk halaman dan server; bagian asli aplikasi tetap butuh APK baru). *(5.20.0)*
- 🔄 **Perpustakaan memindai sendiri** secara diam-diam setiap aplikasi dibuka - tombol *Pindai koleksi* sudah tidak ada. *(5.20.0)*

## Unduh

Setiap Release berisi file di bawah. Yang terbaru selalu ada di link ini:

| Platform | File | |
|---|---|---|
| 📱 **Android** 7.0+ | `Rofpalys.apk` | [**Unduh**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/latest/download/Rofpalys.apk) |
| 📦 **Satu zip per versi** | seluruh proyek, dipasang dengan `sh rofpalys install` | [**zips/**](zips/README.md) |
| 🖥️ **Windows** 10 / 11 | `Rofpalys-Windows.zip` | [**Unduh**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/latest/download/Rofpalys-Windows.zip) |
| 🐧 **Termux / Linux** | seluruh Rofpalys, dipasang lewat `git` | [lihat di bawah](#termux--linux-dengan-git) |
| Semua versi | dengan catatan dan `SHA256SUMS.txt` | [**Releases**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases) |

**Alamat server menemukan dirinya sendiri:** aplikasi Android dan Windows hanya mengenal *nama repository ini*. Server pemiliknya menulis alamat (barunya) ke [`server.json`](server.json) di sini setiap kali dinyalakan (`rofpalys server 1 publish`); app membacanya saat dibuka, jadi tidak ada yang mengetik nama server dan alamat baru **tidak butuh APK baru**. Kalau server sedang mati, app memberi tahu dan punya tombol **Update**. Semuanya hanya aktif selama HP pemilik menjalankan server (alamat sementara Cloudflare: baru di setiap start; alamat web untuk browser ada di file yang sama).

**Android:** buka file → Android meminta sekali *izinkan pemasangan dari browser ini* → *Pasang*. **Windows:** ekstrak zip → buka `Rofpalys.exe` (SmartScreen bisa memperingatkan karena program belum ditandatangani: *Info lebih lanjut → Tetap jalankan*).

> **Memperbarui aplikasi Android:** APK baru terpasang di atas yang lama hanya jika keduanya ditandatangani dengan kunci yang sama. Selama pemilik repository belum menambahkan kunci tanda tangan
> ([docs/SETUP.md](docs/SETUP.md#keep-the-app-updatable-the-signing-key)), setiap build memakai kunci sementara dan pembaruan meminta hapus aplikasi lama dulu. Login-mu tetap di server - tidak ada yang hilang.

### Termux / Linux dengan git

```sh
pkg install -y git python
git clone --depth 1 https://github.com/rofpalysteam-anrofty/Rofpalys-App.git ~/Rofpalys-App
sh ~/Rofpalys-App/termux/install.sh
```

Perbarui nanti: `cd ~/Rofpalys-App && git pull && sh termux/install.sh`.

## Mulai cepat

1. **Jalankan server di HP-mu** (Termux): `rofpalys server 1 --tunnel`. Banner menampilkan alamat (`https://….trycloudflare.com`) dan kunci link.
2. **Buka alamat itu** di browser mana pun untuk memakai Rofpalys Web - atau pasang **aplikasi** dari [Unduh](#unduh), isi alamat di layar pertama, lalu masuk (atau buat akun gratis).
3. *(Opsional)* **HP kedua sebagai cadangan:** `rofpalys server 2 --tunnel` di HP B, lalu di HP A `rofpalys server 1 add ALAMAT-B KUNCI-B`. Di aplikasi boleh mengisi kedua alamat, dipisah spasi.

Daftar perintah lengkap (bahasa Inggris): [docs/SERVERS.md](docs/SERVERS.md).

## Cara kerja

```
  HP A ── rofpalys server 1 ─┐                           ┌─ Rofpalys Web   halaman web (browser di HP atau komputer)
  HP B ── rofpalys server 2 ─┴─ keduanya aktif = lagu ───┤                 + tempat unduh aplikasi
                                 kedua HP tampil         └─ Aplikasi (APK Android / Windows)   membuka halaman server-mu
  Repository ini ── kode aplikasi, membangunnya, dan membagikan unduhan (Releases)
```

- **Server** (HP A / B) menyimpan musik, akun, playlist, dan chat. Keduanya saling bicara dengan panggilan bertanda tangan (HMAC-SHA256) dan menyalin akun serta profil, sehingga satu login berlaku di keduanya.
- **Rofpalys Web** adalah halaman webnya, dan **satu-satunya** tempat tombol unduh: satu klik langsung ke file Release - tidak perlu membuka GitHub. Di dalam aplikasi tidak ada tempat unduh.
- **Aplikasi** hanyalah cangkang kecil di sekitar halaman. Layar pertama meminta alamat server (atau kedua alamat) dan menampilkan *"Sorry, the server is not connected."* bila tidak ada server yang menjawab.
- **Repository ini** membangun APK Android dan zip Windows di GitHub (Actions) lalu menerbitkannya sebagai Release.

## Versi dan semua zip

Setiap versi punya Release sendiri dengan catatan dan file-nya. Riwayat lengkap ada di [Changelog](CHANGELOG.md) (bahasa Inggris), cerita tiap seri di [bab 5 buku](docs/buku/05-seri-dan-zip.md), dan **setiap versi sebagai satu zip** di [`zips/`](zips/README.md) (ukuran dan SHA-256 ada di sana).

| Versi | Tanggal | Yang baru | Zip penuh |
|---|---|---|---|
| [**5.21.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.21.0) | 2027-01-01 | Tampilan bawaan baru **Laut** (datar, ringan, piringan hitam di Now Playing); aplikasi Android lebih tenang (proses halaman dibuat ulang setelah dimatikan, Catatan masalah, izin latar belakang, mode ringan otomatis di HP lemah); daftar panjang digambar sebagian-sebagian; semua versi sebagai zip; Buku Rofpalys | [zip](zips/rofpalys_5.21.0_full.zip) |
| [**5.20.4**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.4) | 2026-12-29 | Kalau GitHub menolak alamat server, log menampilkan alasan asli GitHub; perintah baru `publish check` menunjukkan token milik siapa dan boleh menulis atau tidak (app tidak berubah) | [zip](zips/rofpalys_5.20.4_full.zip) |
| [**5.20.3**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.3) | 2026-12-28 | Alamat sementara Cloudflare: server menulis alamat barunya ke `server.json` di GitHub setiap dinyalakan, app membacanya (tombol **Update**), tanpa APK baru tiap restart | [zip](zips/rofpalys_5.20.3_full.zip) |
| [**5.20.2**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.2) | 2026-12-27 | Alamat server tertanam benar-benar ada di aplikasi Android (5.20.1 hanya di aplikasi Windows); build memeriksanya | [zip](zips/rofpalys_5.20.2_full.zip) |
| [**5.20.1**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.1) | 2026-12-27 | Alamat server tetap milik pemilik tertanam di aplikasi Android dan Windows; alamat web; panduan pasang bahasa Indonesia | [zip](zips/rofpalys_5.20.1_full.zip) |
| [**5.20.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.20.0) | 2026-12-27 | Tampilan kaca "Aurora", alamat server dan web terpisah (tertanam di aplikasi), e-mail Gmail + lupa kata sandi lewat kode, register pribadi "User account", kode ID untuk Chat, Update dari GitHub di dalam aplikasi, pindai perpustakaan otomatis diam-diam, izin Android lebih lengkap dan sesi media lebih kuat, tanpa Premium | [zip](zips/rofpalys_5.20.0_full.zip) |
| [**5.19.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.19.0) | 2026-12-18 | Notifikasi sedang-diputar berlogo Rofpalys (ala aplikasi musik), musik jalan di latar belakang dan berhenti saat aplikasi digeser, perbaikan ngrok, halaman proyek baru | [zip](zips/rofpalys_5.19.0_full.zip) |
| [**5.18.0**](https://github.com/rofpalysteam-anrofty/Rofpalys-App/releases/tag/v5.18.0) | 2026-12-16 | Rilis pertama: aplikasi Android dan Windows, dua server (HP A / B), hanya lewat akun, tempat unduh, link tetap, pemasangan Termux lewat git | [zip](zips/rofpalys_5.18.0_full.zip) |

Seri 5.9 - 5.17 (masa hanya-Termux dan aplikasi awal) diceritakan di buku, tetapi **zip-nya tidak ada di repository ini**: kodenya tidak pernah di-commit sebelum 5.18.0, jadi tidak ada yang bisa dibangun ulang dengan jujur.

Membuat versi baru: ubah angka di [`VERSION`](VERSION), tambahkan bagian di [`CHANGELOG.md`](CHANGELOG.md), lalu push - workflow membangunnya dan membuat Release ([docs/SETUP.md](docs/SETUP.md#making-a-new-version)).

## Dokumentasi

| | |
|---|---|
| [docs/PASANG.id.md](docs/PASANG.id.md) | **bahasa Indonesia:** pasang di Termux, ngrok, alamat tetap, menyalakan server + web, APK baru |
| [docs/SERVERS.md](docs/SERVERS.md) | dua server, semua perintah, link tetap (ngrok / Cloudflare / sendiri), alamat web vs alamat server, e-mail Gmail, lupa kata sandi, register "User account", kode ID, Update, izin |
| [docs/SETUP.md](docs/SETUP.md) | memasang proyek di GitHub-mu, kunci tanda tangan, membuat versi, membangun tanpa GitHub |
| [docs/buku/](docs/buku/README.md) | **Buku Rofpalys** (bahasa Indonesia): sejarah, tujuan, cara kerja, pemasangan, semua seri |
| [zips/](zips/README.md) | setiap versi sebagai satu zip dengan SHA-256 |
| [android/README.md](android/README.md) | aplikasi Android · [termux/README.md](termux/README.md) pemasangan Termux |

## Catatan jujur

- **5.21.0 (jujur):** penyebab aplikasi mogok ditemukan dengan membaca kode, dan halaman diukur di browser **komputer** (4000 lagu, CPU diperlambat 4 kali: satu frame 17 ms di Laut, 51 - 78 ms di Aurora). **Belum ada yang dijalankan di HP asli**, dan Java Android dikompilasi oleh workflow, bukan di mesin penulisnya. Perbaikan pada aplikasinya butuh APK baru (copot yang lama dulu); **Pengaturan > Catatan masalah** ada untuk laporan.
- Aplikasi hanya **menampilkan server milikmu sendiri**. Bila kedua server mati, aplikasi menampilkan *"Sorry, the server is not connected."* dan terus mencoba.
- Tunnel cepat (`--tunnel`) mendapat **alamat baru setiap server dinyalakan**. Untuk alamat yang tetap pakai link tetap (`rofpalys server 1 link ...`, lihat [docs/SERVERS.md](docs/SERVERS.md#a-fixed-address)).
  ngrok gratis: 1 GB data dan 20.000 request per bulan, 1 domain per akun (HP A dan HP B butuh dua akun).
- APK Android dan exe Windows dibangun oleh GitHub dari kode ini. Exe Windows **belum ditandatangani** (berbayar); SHA-256 tiap file ada di `SHA256SUMS.txt`.
- E-mail / nomor HP pada akun **tidak diverifikasi** saat daftar (kode lupa kata sandi hanya membuktikan seseorang bisa membaca kotak surat itu *nanti*); dengan pendaftaran gratis siapa pun yang tahu alamatmu bisa membuat akun - tutup dengan `--signup closed` bila tidak mau.
- **Kata sandi pengguna tidak pernah disimpan dalam bentuk terbaca** - bahkan tidak di register pribadi "User account" (hanya hash scrypt bergaram), jadi tidak ada yang bisa membacanya, termasuk pemilik.
- Rofpalys masih dalam pengembangan ("DEV") dan berjalan di HP. Notifikasi dan pemutaran latar belakang 5.19.0 serta **semua yang baru di 5.20.0** (e-mail Gmail, dua alamat, Update dari GitHub, sesi media yang lebih kuat untuk *Output media* Samsung, izin) sudah diuji dengan tes otomatis di komputer,
  tetapi **belum di HP asli, PC Windows asli, Gmail, ngrok, atau GitHub asli** - laporan dan tangkapan layar sangat membantu.
- Aplikasi Android masih menampilkan halaman Rofpalys lewat WebView dan aplikasi Windows membukanya di jendela aplikasi browser sistem; sekarang keduanya berbicara ke **alamat server sendiri** yang tertanam di dalamnya.
- **Update** mengambil file dari repository GitHub-mu sendiri dan **menjalankannya di HP-mu** - arahkan hanya ke repository yang kamu kendalikan. Update tidak bisa mengubah bagian asli aplikasi (itu tetap butuh APK baru).
- Privasi: aplikasi hanya menyimpan alamat server dan bahasa, dan tidak mengirim apa pun ke siapa pun selain servermu sendiri.

## Lisensi

[GPL-3.0-or-later](LICENSE) · Copyright (C) 2026 rofpalys-nagiryu
