# Bab 3 - Cara kerja (gambaran besar)

> [Daftar isi buku](README.md) | Sebelumnya: [Tujuan dan prinsip](02-tujuan-dan-prinsip.md) | Berikutnya: [Pasang dan jalankan](04-pasang-dan-jalankan.md)

Bab ini menjelaskan Rofpalys dari ketinggian: bagian-bagiannya, siapa berbicara dengan siapa, dan apa yang terjadi langkah demi langkah pada tiga peristiwa penting (server dinyalakan, app dibuka, lagu diputar). Rinciannya per berkas ada di bab teknis.

## 3.1 Peta besar

```
        HP PEMILIK (Termux)                              INTERNET                         PENDENGAR
 +-----------------------------------+                                          +-----------------------------+
 | folder lagu (~/music_storage ...) |                                          |  APK Android  (Java, WebView)|
 |        |                          |                                          |  Aplikasi Windows (Go)       |
 |  rofpalys_server_1  (Python)      |   cloudflared      +-----------------+   |  Browser  (halaman web)      |
 |   - perpustakaan + sampul + tag   |<== alamat SERVER ==|                 |<=>|                              |
 |   - streaming lagu (HTTP Range)   |                    |   Cloudflare    |   +-----------------------------+
 |   - akun, profil, chat, lirik     |<== alamat WEB =====|  (terowongan    |
 |   - halaman web  rofpalys_web     |                    |   sementara)    |
 |   - menulis server.json ----------+--------+           +-----------------+
 +-----------------------------------+        |
            ^                                 v
            |                       +------------------------+      app membaca alamat terbaru
            +-- dua server saling --|  GITHUB  (repositori)  |<---- dari server.json, dan mengunduh
                tahu (HMAC)         |  server.json, Releases |      APK / zip dari Releases
                                    |  GitHub Actions (build)|
                                    +------------------------+
```

Tiga hal penting dari gambar itu:

1. **Isi musik tidak lewat GitHub.** GitHub hanya menyimpan *kode*, *rilis* (APK, zip), dan satu berkas kecil `server.json` yang berisi alamat server saat ini. Lagu mengalir langsung dari HP ke pendengar lewat terowongan.
2. **Dua alamat, dua tugas.** Alamat **SERVER** dipakai aplikasi (APK dan Windows); alamat **WEB** dipakai browser. Browser yang membuka alamat SERVER hanya melihat halaman kecil yang menunjuk ke alamat WEB (pintu sopan, bukan kunci).
3. **Alamat sementara itu berganti-ganti, dan itu tidak masalah**, karena server menuliskan alamat barunya ke GitHub setiap kali dinyalakan dan app membacanya dari sana.

## 3.2 Komponen dan tugasnya

| Komponen | Lokasi di repositori | Bahasa | Tugas |
|---|---|---|---|
| **Pemutar desktop** (CLI/TUI/GUI) | `termux/player/` (`rofpalys_center`, `rofpalys_system`, `rofpalys_gui_*`, `cyrokayAI`, `rofpalys_analytics`, `rofpalys_additional_media`, `rofpalys_language`) | Python | Memutar lagu langsung di Termux/Linux memakai mpv/ffmpeg, menampilkan lirik, statistik, tema, 6 bahasa. |
| **Server** (HP A dan HP B) | `termux/player/rofpalys_server_1/`, `rofpalys_server_2/` | Python (pustaka standar) | Melayani pustaka lagu, streaming, akun, profil, chat, lirik, pembaruan, dan menulis `server.json` ke GitHub. |
| **Halaman web** | `termux/player/rofpalys_web/` | HTML, CSS, JavaScript | Tampilan pemutar: beranda, pencarian, pustaka, Now Playing, lirik, Sound Studio, Chat, Pengaturan. Dilayani oleh server; juga dibuka oleh app. |
| **Aplikasi Android** | `android/` | Java | Cangkang WebView + layanan pemutaran latar belakang + notifikasi media. |
| **Aplikasi Windows** | `windows/` | Go | Satu `Rofpalys.exe` yang membuka halaman di jendela aplikasi; kunci media dan latar belakang. |
| **Layar sambung** | `shell/` | HTML, JS | Layar pertama app: mencari alamat server (tertanam di APK dan Windows). |
| **Alat dan rilis** | `tools/`, `.github/workflows/` | Python, YAML | Membangun APK dan zip Windows, kunci penandatangan, catatan rilis, zip penuh. |
| **Dokumen** | `docs/`, `README*.md`, `CHANGELOG.md` | Markdown | Buku ini dan panduan pasang. |

## 3.3 Alur 1 - server dinyalakan

Perintah: `rofpalys server 1 --tunnel`

1. **Peluncur** `rofpalys` menjalankan modul server (`rofpalys_server_1/rofpalys_web_server.py`).
2. Server membaca **konfigurasi** (`~/.config/rofpalys/web.json`: port bawaan **8780**, batas aliran bersamaan, dan lain-lain) dan menyiapkan folder data (akun, profil, chat).
3. Server **memindai folder lagu** dan membangun indeks (judul, artis, album, sampul) - diam-diam, tanpa notifikasi. Ini juga terjadi lagi tiap kali app/halaman dibuka.
4. Server membuka **port HTTP lokal** dan mulai melayani halaman, API, dan aliran lagu.
5. Karena ada `--tunnel`, server menjalankan **`cloudflared`** (terowongan sementara Cloudflare) - satu untuk alamat SERVER, satu lagi untuk alamat WEB - lalu **membaca alamat `https://....trycloudflare.com`** dari log cloudflared.
6. Server mencetak **banner**: alamat, `Web mode`, `App mode`, `Publish`, dan bila dua server hidup, `There are now 2 rofpalys servers activated !`.
7. Bila **publish** aktif (token GitHub sudah disimpan), sebuah utas latar belakang menulis alamat baru ke **`server.json`** di repositori lewat API GitHub (satu commit otomatis). Bila gagal karena batas permintaan atau jaringan, ia mencoba lagi dengan jeda yang makin panjang; bila GitHub menolak karena izin, ia berhenti dan menampilkan **pesan GitHub sendiri** (lihat `publish check`).
8. Bila ada server kedua (HP B), kedua server saling memberi tahu alamat dan **menggabungkan pustaka**; panggilan antar-server **ditandatangani** (HMAC-SHA256).

## 3.4 Alur 2 - app dibuka

Berlaku untuk APK dan aplikasi Windows (keduanya memakai layar sambung yang sama).

1. App membuka **layar sambung** (`shell/`). Yang tertanam hanya **nama repositori GitHub** dan daftar alamat bawaan (bila ada).
2. App membaca **`server.json`** dari GitHub (berkas mentah dan API; yang lebih baru menang) dan menggabungkannya dengan alamat yang pernah diketik/tersimpan. Hanya alamat `https://` dari berkas yang dipakai; alamat yang diketik pengguna **tidak pernah diganti**.
3. App menanyai **semua alamat sekaligus**; yang pertama menjawab dipakai. Pada Android, kalau satu server mati, app pindah ke yang lain.
4. App dikenali server dari `User-Agent` `RofpalysApp/<versi>`; server langsung memberi halaman pemutar (browser biasa di alamat SERVER hanya diarahkan ke alamat WEB).
5. Halaman pemutar dimuat di WebView (Android) atau jendela aplikasi (Windows). Pengguna **masuk atau mendaftar**; akun ada di server, bukan di app.
6. Bila **tidak ada server yang menjawab**, layar menampilkan *"Maaf, server tidak terhubung."* dengan tombol **Update** (membaca ulang GitHub). App juga mencoba lagi sendiri tiap beberapa detik, sehingga begitu server hidup lagi dan alamat barunya sudah ada di GitHub, app langsung tersambung.

## 3.5 Alur 3 - sebuah lagu diputar

1. Halaman memuat **pustaka** dari server (daftar lagu, artis, album) dan profil pengguna (favorit, playlist, riwayat).
2. Pengguna mengetuk lagu. Pemutar halaman (`player.js`) meminta berkas audio dari server lewat HTTP.
3. Server mengirim lagu **per potongan** dengan dukungan **`Range`** (supaya bisa maju/mundur), dan bila format lagu tidak bisa diputar peramban/WebView, mengubahnya dengan **ffmpeg** (mp3 atau aac) sambil mengirimkan bagian yang sudah jadi.
4. Audio melewati rantai **Web Audio** di halaman (Sound Studio: bass, vokal, slowed, nightcore, 8D, dan seterusnya) lalu keluar ke speaker.
5. Halaman mengumumkan lagu ke sistem lewat **MediaSession**: judul, artis, sampul, tombol, dan posisi muncul di panel notifikasi/kunci layar.
6. Di **Android**, halaman juga memberi tahu app (jembatan `RofpalysApp.nowPlaying`), dan **PlaybackService** menampilkan notifikasi media berlogo Rofpalys serta menjaga musik tetap jalan di latar belakang (kunci bangun + kunci Wi-Fi). Di **Windows**, pembatasan latar belakang Chromium dimatikan agar musik tetap jalan saat jendela diminimalkan.
7. Lirik dimuat dari server (yang mengambilnya dari penyedia lirik) dan disinkronkan dengan posisi lagu; terjemahan lirik muncul di bawah baris asli bila bahasa dipilih.
8. Pemutaran dicatat ke **statistik** profil (lagu paling sering, waktu dengar).

## 3.6 Alur 4 - rilis baru sampai ke pengguna

1. Pengembang mengubah kode dan **menaikkan nomor di `VERSION`**, lalu mendorong ke cabang `main`.
2. **GitHub Actions** (`.github/workflows/rofpalys-apps.yml`) membangun **APK** (dengan Gradle/SDK Android) dan **zip Windows** (kompilasi silang Go), membuat **zip penuh**, menghitung **SHA-256**, dan menerbitkan **Release** `vX.Y.Z` dengan catatan dari `CHANGELOG.md`.
3. Pemilik server memperbarui server dengan **`rofpalys server 1 update`** (atau tombol **Update** di Pengaturan > Tentang oleh akun admin): server mengunduh berkas web dan server terbaru dari GitHub, **memeriksanya terhadap manifes**, mencadangkan yang lama, menerapkannya, dan restart sendiri **tanpa mengeluarkan siapa pun dari akunnya**.
4. Perubahan pada bagian **native** (Java Android, Go Windows) tidak bisa lewat Update; untuk itu pengguna memasang APK/zip baru dari Releases. Nomor `NATIVE` di server memberi tahu app kapan ia harus diganti.

## 3.7 Dua server, satu perpustakaan

Pemilik boleh memakai dua HP: **A** (dipakai) dan **B** (cadangan).

- Dua-duanya hidup: pendengar melihat lagu **kedua HP** dalam satu pustaka; lagu HP lain dialirkan lewat server yang sedang dibuka.
- Satu hidup: hanya lagu HP itu.
- **Akun dan profil disalin** antar-server supaya satu login berlaku di keduanya; chat tidak disalin.
- Server tahu satu sama lain lewat `rofpalys server 1 add ALAMAT-B KUNCI-B`; setelah saling kenal, alamat baru yang berubah dipelajari otomatis.

Detail perintah dan langkah: [`docs/SERVERS.md`](../SERVERS.md).

## 3.8 Akun dan privasi dalam satu halaman

- **Daftar gratis** dengan e-mail (Gmail) atau nomor HP + kata sandi; pemilik bisa menutup pendaftaran.
- Kata sandi **tidak disimpan**; yang disimpan hanya hash **scrypt**. Lupa sandi diselesaikan dengan **kode 6 digit lewat e-mail** (berlaku 10 menit, 5 percobaan, sekali pakai).
- Setiap akun punya **kode ID 9 angka** untuk menambah kontak di Rofpalys Chat.
- Data akun lengkap (nama, e-mail/HP, IP, waktu daftar, dan seterusnya) ada di register **"User account"** yang **hanya ada di server** dan **dikunci dengan tiga sandi** yang diketik pemiliknya; server yang berjalan hanya bisa *menambah* catatan, tidak bisa membukanya.
- Menghapus akun di register itu menghapus akun Rofpalys dan mengirim e-mail "akun telah dihapus".

## 3.9 Mengapa HTML + Java/Go "cangkang", bukan aplikasi native penuh

Antarmuka utama **dilayani server**, bukan dikemas di dalam APK. Akibatnya:

- Perubahan tampilan (seperti tema Laut) sampai ke semua pengguna lewat **Update** server, tanpa APK baru.
- Satu kode tampilan untuk browser, Android, dan Windows.
- Yang native hanya hal yang tidak bisa dilakukan halaman: layanan latar belakang, notifikasi media, izin, jembatan ke sistem.

Harga yang dibayar: tampilan bergantung pada WebView/Chromium di perangkat, sehingga **ketahanan WebView** menjadi masalah nyata (bab 5, seri 5.21).

> Bab berikutnya: [Pasang dan jalankan](04-pasang-dan-jalankan.md)
