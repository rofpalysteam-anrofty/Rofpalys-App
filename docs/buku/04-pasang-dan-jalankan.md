# Bab 4 - Pasang dan jalankan

> [Daftar isi buku](README.md) | Sebelumnya: [Cara kerja](03-cara-kerja.md) | Berikutnya: [Seri dan zip](05-seri-dan-zip.md)

Bab ini adalah panduan langkah demi langkah: dari nol sampai server jalan di HP, APK terpasang, dan lagu terdengar. Semua perintah dijalankan di **Termux** (atau terminal Linux) kecuali dikatakan lain.

> **Aturan emas bab ini:** semua rahasia (token GitHub, *app password* Gmail, kata sandi register) **diketik sendiri di Termux**, yang menyembunyikan ketikan. Jangan pernah menempelkannya di chat, di isu GitHub, di tangkapan layar, atau di berkas repo. Kalau sudah terlanjur terlihat orang lain, buat yang baru dan cabut yang lama.

## 4.1 Yang dibutuhkan

| Kebutuhan | Keterangan |
|-----------|------------|
| HP Android + **Termux** | Termux dari F-Droid (versi Play Store sudah lama tidak diperbarui). |
| Python 3.8 atau lebih baru | `pkg install python` bila belum ada. Skrip `rofpalys install` juga mencarikannya. |
| Lagu | Berkas musik di penyimpanan HP. Folder Termux (misalnya `~/music_storage`) ditemukan otomatis. |
| `cloudflared` | Membuat alamat publik `https://....trycloudflare.com` gratis tanpa akun. |
| Akun GitHub | Untuk menyimpan kode, membangun APK/Windows, dan menulis alamat server (`server.json`). |

Komputer tidak wajib. Semua langkah bisa dilakukan dari HP.

## 4.2 Memasang Rofpalys

Ada dua jalan. Pilih salah satu.

### Jalan A - dari zip (paling mudah)

1. Unduh `rofpalys_<versi>_full.zip` dari folder [`zips/`](../../zips/README.md) di repo, atau dari halaman **Releases** (lihat [bab 5](05-seri-dan-zip.md#56-cara-memakai-zip)).
2. Ekstrak di Termux. Zip yang diunduh biasanya ada di folder Unduhan HP; beri Termux akses sekali dengan `termux-setup-storage`, lalu folder itu terlihat sebagai `~/storage/downloads`. Isi zip selalu diawali folder `anrofty_rofpalys/`:

   ```sh
   pkg install -y python unzip
   termux-setup-storage                       # sekali saja, jawab "Izinkan"
   mkdir -p ~/rofpalys_5.21.0 && cd ~/rofpalys_5.21.0
   unzip ~/storage/downloads/rofpalys_5.21.0_full.zip
   cd anrofty_rofpalys
   sh rofpalys install
   ```

3. Jawab `y` bila Termux bertanya. Setelah selesai, buka sesi Termux baru (atau jalankan `export PATH=$HOME/.local/bin:$PATH`). Sejak itu perintah `rofpalys` ada di mana saja.

### Jalan B - dengan git (untuk yang ingin selalu terbaru)

```sh
pkg install -y git python
git clone --depth 1 https://github.com/rofpalysteam-anrofty/Rofpalys-App.git ~/Rofpalys-App
sh ~/Rofpalys-App/termux/install.sh
```

Memperbarui nanti cukup `cd ~/Rofpalys-App && git pull && sh termux/install.sh`.

### Apa yang dilakukan `rofpalys install`

Satu perintah memasang **semuanya**: paket sistem sesuai distro Anda (Termux `pkg`, `apt`, `dnf`, `pacman`, `zypper`, dan lain-lain: tkinter, mpv, ffmpeg, yt-dlp, numpy), berkas program, perintah `rofpalys` di `PATH`, ikon aplikasi, dan pengunduh lirik. Ada saklar kecil bila hanya ingin sebagian:

```sh
rofpalys install --dry-run     # hanya menampilkan perintah sistem, tidak menjalankan
rofpalys install --no-system   # lewati paket sistem
rofpalys install --no-python   # lewati paket Python
rofpalys install --no-lyric    # lewati pengunduh lirik
rofpalys verify                # periksa semua berkas lengkap (menemukan salinan yang terpotong)
rofpalys doctor                # periksa pemutar, akses penyimpanan, alat; beri saran perbaikan
```

Data Anda (lagu, akun, profil, pengaturan) tinggal di `~/.config/rofpalys`. Memperbarui program **tidak pernah menyentuhnya**.

## 4.3 Mencoba pemutar dulu (tanpa server)

Sebelum menyalakan server, pastikan pemutarnya hidup:

```sh
rofpalys                 # antarmuka terminal untuk seluruh pustaka
rofpalys gui             # jendela grafis (perlu layar: Termux butuh python-tkinter + X11/VNC)
rofpalys scan            # memindai penyimpanan dan mencetak yang ditemukan
rofpalys lang id         # ganti bahasa (en id zh de ja ru)
```

Tombol di terminal dan jendela dijelaskan di bab 6 (sedang ditulis; lihat [daftar isi](README.md)). Kalau bagian ini sudah jalan, server pasti bisa menemukan lagu Anda.

## 4.4 Menyalakan server (cepat, hanya di jaringan lokal)

Cara tercepat untuk mencoba di rumah:

```sh
rofpalys server 1 --lan
```

Banner menampilkan alamat seperti `http://192.168.1.20:8780`. Buka dari HP/komputer lain di Wi-Fi yang sama, buat akun, selesai. Tanpa `--lan` server hanya bisa dibuka dari HP itu sendiri (`http://127.0.0.1:8780`).

> `http://` di Wi-Fi rumah **tidak terenkripsi**. Untuk dipakai dari luar rumah, gunakan alamat `https` lewat terowongan (bagian berikut).

## 4.5 Server dari mana saja: Cloudflare + GitHub

Inilah rangkaian yang dipakai sehari-hari. Alamat Cloudflare gratis **berganti tiap server dinyalakan**, jadi server menuliskan alamat barunya ke `server.json` di GitHub Anda, dan APK membacanya. Hasilnya: APK dipasang **sekali**, alamat boleh berganti terus.

### Langkah 1 - pasang `cloudflared`

```sh
pkg install -y cloudflared
cloudflared --version
```

Kalau `pkg` tidak menemukan paketnya atau `cloudflared --version` galat, catat pesan galatnya dan cari penyebabnya; jangan mengunduh biner dari sumber acak.

### Langkah 2 - buat token GitHub (rahasia)

Token ini mengizinkan server menulis `server.json`. Ada dua jenis yang berfungsi:

| Jenis | Cara membuat | Catatan |
|-------|--------------|---------|
| **Fine-grained** (disarankan) | GitHub > Settings > Developer settings > Personal access tokens > *Fine-grained tokens* > Generate. **Only select repositories** > pilih `Rofpalys-App`. **Contents = Read and write**, jangan centang lain. | Paling aman: hanya satu repo, hanya isi berkas. Punya masa berlaku. |
| **Classic** | *Tokens (classic)* dengan scope **`public_repo`** (repo publik) | Berfungsi, tetapi cakupannya lebih luas (semua repo publik Anda). Sebaiknya diganti fine-grained nanti. |

Salin token **hanya ke Termux** pada langkah berikutnya. Aktifkan 2FA di akun GitHub Anda.

### Langkah 3 - hubungkan

```sh
rofpalys server 1 link quick                                   # alamat SERVER = alamat Cloudflare sementara
rofpalys server 1 link web quick                               # alamat WEB terpisah (Cloudflare kedua)
rofpalys server 1 github rofpalysteam-anrofty/Rofpalys-App     # repo tempat alamat ditulis
rofpalys server 1 publish token                                # tempel token (tidak tampil di layar)
rofpalys server 1 publish check                                # periksa token (tidak mengubah apa pun di GitHub)
```

`publish check` harus menampilkan **`Write access     : YES`**. Bila `NO`, GitHub menuliskan alasannya, dan di bawahnya ada saran. Tiga penyebab yang paling sering:

1. **Token milik akun lain.** Buat token saat masuk sebagai pemilik repo (`rofpalysteam-anrofty`).
2. **Repository access** belum memilih `Rofpalys-App` (atau masih "Public repositories (read-only)").
3. **Contents** belum *Read and write*.

Perbaiki token (atau buat baru), ulangi `publish token` lalu `publish check`.

### Langkah 4 - nyalakan

```sh
termux-wake-lock                    # supaya Android tidak menidurkan Termux
rofpalys server 1 --tunnel
```

Banner yang benar memuat:

- `Web mode: On` dan `App mode: On`
- dua alamat `https://....trycloudflare.com` yang berbeda (SERVER dan WEB)
- `Publish : On`

Beberapa detik kemudian muncul `GitHub: published in rofpalysteam-anrofty/Rofpalys-App/server.json: https://...`. Pantau kapan saja dengan `rofpalys server 1 publish`.

Jalan di latar belakang:

```sh
rofpalys server 1 --tunnel --daemon
rofpalys server 1 status
rofpalys server 1 stop
```

Kalau muncul `GitHub: NOT published - ...`, pesan itu menjelaskan sebabnya dengan kata-kata GitHub sendiri. Perbaiki, lalu `rofpalys server 1 publish now` (server tidak perlu dimatikan).

## 4.6 Mengelola akun dan surel

```sh
rofpalys server 1 account list                 # semua akun (kode ID, [admin])
rofpalys server 1 account add NAMA-ATAU-EMAIL  # buat akun (juga di server tertutup)
rofpalys server 1 account reset NAMA [SANDI]   # atur ulang sandi
rofpalys server 1 account delete NAMA          # hapus (orangnya dikirimi surel pemberitahuan)
rofpalys server 1 account admin NAMA           # hanya admin yang boleh menekan Update di app
rofpalys server 1 --signup closed              # tutup pendaftaran bebas
```

> Pendaftaran bebas berarti **siapa pun yang tahu alamat Anda bisa membuat akun dan mendengar pustaka Anda**. Pakai `--signup closed` kalau itu bukan yang Anda mau.

Surel (pemberitahuan setelah daftar, kode lupa sandi 6 angka, "sandi diganti", "akun dihapus") dikirim lewat Gmail:

```sh
rofpalys server 1 notify email                   # pengirim bawaan; meminta "app password" Gmail (diketik tersembunyi)
rofpalys server 1 notify email ANDA@gmail.com    # atau Gmail Anda sendiri (verifikasi 2 langkah aktif)
rofpalys server 1 notify test TUJUAN@gmail.com   # coba kirim
```

*App password* dibuat di `myaccount.google.com/apppasswords`, disimpan di `~/.config/rofpalys/notify.json` (hanya terbaca pemilik), tidak pernah meninggalkan HP.

Register pribadi "User account" (terkunci tiga kata sandi) diatur dengan `rofpalys server 1 users setup`. **Simpan salinan `user_account.key`** (aman karena terkunci). Detail ada di bab 7 (sedang ditulis) dan di [`docs/SERVERS.md`](../SERVERS.md).

## 4.7 Memasang APK dan aplikasi Windows

1. Buka halaman **Releases** repo, versi terbaru. Unduh **`Rofpalys.apk`** (dan `Rofpalys-Windows.zip` untuk Windows). Cocokkan sidik jari dengan `SHA256SUMS.txt` bila ingin yakin.
2. **Bila sudah ada Rofpalys lama di HP, copot dulu.** APK dibangun dengan kunci tanda tangan sementara, sehingga Android menolak memperbarui di atas yang lama. Akun Anda ada di server, jadi tidak hilang.
3. Pasang APK, buka. Aplikasi membaca alamat terbaru dari GitHub dan masuk sendiri. Tidak ada yang perlu diketik.

Perilaku yang perlu diketahui:

- Server dimatikan lalu dinyalakan (alamat baru): app yang sedang terbuka menampilkan **"Maaf, server tidak terhubung."** beberapa detik, lalu pindah sendiri. Tombol **Update** mempercepatnya.
- Alamat yang Anda **ketik sendiri** di app (*Ganti server*) tidak pernah ditimpa GitHub. Tombol "Pakai server bawaan" mengembalikannya.
- Supaya pembaruan APK berikutnya **tidak perlu mencopot**, tambahkan kunci tanda tangan sendiri (langkah di [`docs/SETUP.md`](../SETUP.md), bagian *signing key*).

### Agar musik tidak berhenti di latar belakang (Android)

Beberapa HP (Samsung, Xiaomi, dan lain-lain) menghentikan aplikasi yang "diam". Sejak seri 5.21, **Pengaturan > Tetap memutar di latar belakang** menunjukkan apakah Rofpalys boleh mengabaikan penghematan baterai dan meminta izinnya dengan satu ketukan. Kalau aplikasi masih berhenti, buka **Pengaturan > Catatan masalah**: di sana tertulis apa yang terjadi (aplikasi ditutup Android untuk memori, notifikasi ditolak, dan sebagainya). Salin isinya saat melaporkan masalah.

## 4.8 Membuka dari browser

Alamat **WEB** tertulis di banner dan di `server.json` (kunci `web`). Alamat ini juga berganti tiap server dinyalakan. Browser yang membuka alamat SERVER hanya melihat halaman kecil yang menunjuk ke alamat web yang aktif. Untuk alamat web yang tetap, pakai domain sendiri atau ngrok (lihat bagian berikut).

## 4.9 Memperbarui tanpa APK baru

Setelah versi baru dirilis, dari app atau halaman web (akun **admin**): **Pengaturan > Tentang > Update**, atau di HP:

```sh
rofpalys server 1 update check
rofpalys server 1 update
```

Server mengunduh repo sebagai zip, mengambil **hanya** berkas halaman dan server, memeriksanya (ukuran, nama, semua berkas Python harus lolos kompilasi), mencadangkan yang diganti, lalu memulai ulang dirinya. Login tetap. Yang **tidak** bisa diubah lewat Update adalah bagian native (Java di APK, Go di Windows); untuk itu butuh APK/zip baru, dan halaman Pengaturan menyebutnya.

Cara lain: unduh zip versi baru dari [`zips/`](../../zips/README.md) dan jalankan `sh rofpalys install` lagi di folder hasil ekstraknya.

## 4.10 Dua server (HP A dan HP B)

Bila punya HP kedua sebagai cadangan:

```sh
# HP A
rofpalys server 1 --tunnel
# HP B
rofpalys server 2 --tunnel
# di HP A: beri tahu alamat dan kunci B (kunci ada di banner B, sekali saja)
rofpalys server 1 add ALAMAT-B KUNCI-B
```

Setelah itu keduanya menampilkan `There are now 2 rofpalys servers activated !`. Lagu kedua HP tampil dalam **satu pustaka**; akun dan profil disalin di antara keduanya, jadi satu login berlaku di dua server. Bila satu HP mati, aplikasi pindah ke yang lain. Penjelasan teknisnya ada di [bab 3](03-cara-kerja.md) dan [`docs/SERVERS.md`](../SERVERS.md).

## 4.11 Alamat tetap (opsional)

Alamat Cloudflare cepat (`--tunnel`) berganti tiap nyala. Bila ingin yang tidak berubah:

```sh
rofpalys server 1 link ngrok domain-anda.ngrok-free.dev       # ngrok: jalankan dulu  ngrok config add-authtoken TOKEN
rofpalys server 1 link cloudflare music.domain-anda.com TOKEN # terowongan Cloudflare + domain sendiri (domain berbayar)
rofpalys server 1 link own https://alamat-anda                # Anda menjalankan terowongan sendiri
rofpalys server 1 link web ngrok domain-web.ngrok-free.dev    # alamat WEB tetap terpisah
```

Batas ngrok gratis: 1 GB data dan 20.000 permintaan per bulan, satu domain per akun ngrok. Musik menghabiskan 1 GB dengan cepat; setelah habis, alamat berhenti menjawab sampai bulan berikutnya. Authtoken ngrok juga rahasia: diketik di HP, tidak di chat.

## 4.12 Bila ada yang tidak jalan

| Gejala | Penyebab yang paling mungkin | Tindakan |
|--------|------------------------------|----------|
| `Write access : NO` | Token salah akun, belum memilih repo, atau Contents belum *Read and write* | Ikuti saran di bawah hasil `publish check`, buat token baru, ulangi `publish token` |
| `GitHub: NOT published` | Token kedaluwarsa, repo salah, tidak ada internet | Baca pesan, perbaiki, `publish now` |
| App: "Maaf, server tidak terhubung." | Server mati, atau alamat baru belum sempat ditulis ke GitHub | Pastikan server hidup (`status`), tunggu atau tekan **Update** |
| Banner tidak menunjukkan alamat | `cloudflared` belum terpasang | `pkg install cloudflared` |
| Tidak ada lagu | Folder lagu tidak terbaca | `rofpalys scan`, `rofpalys doctor`; beri izin penyimpanan ke Termux (`termux-setup-storage`) |
| APK baru tidak mau terpasang di atas yang lama | Kunci tanda tangan sementara berbeda | Copot yang lama, pasang yang baru |
| Berkas terasa rusak/terpotong | Salinan tidak lengkap | `rofpalys verify`, lalu pasang ulang |
| Musik berhenti di latar belakang | Penghematan baterai | Pengaturan > Tetap memutar di latar belakang; lihat Catatan masalah |

Pertanyaan lain dikumpulkan di [bab 12 (Tanya jawab)](12-tanya-jawab.md).

## 4.13 Ringkasan satu layar

```sh
pkg install -y python cloudflared unzip          # sekali
mkdir -p ~/rofpalys_5.21.0 && cd ~/rofpalys_5.21.0
unzip ~/storage/downloads/rofpalys_5.21.0_full.zip && cd anrofty_rofpalys
sh rofpalys install                              # sekali
rofpalys server 1 link quick                     # sekali
rofpalys server 1 link web quick                 # sekali
rofpalys server 1 github rofpalysteam-anrofty/Rofpalys-App   # sekali
rofpalys server 1 publish token                  # sekali (diketik di Termux)
rofpalys server 1 publish check                  # harus "Write access : YES"
termux-wake-lock && rofpalys server 1 --tunnel   # tiap ingin dengar musik
```

Lalu pasang `Rofpalys.apk` dari Releases (copot yang lama dulu), buka, dan dengarkan.

> Bab berikutnya: [Seri dan zip](05-seri-dan-zip.md)
