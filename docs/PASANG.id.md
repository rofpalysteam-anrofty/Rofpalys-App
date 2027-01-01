# Rofpalys 5.21.0 - pasang dan nyalakan (Cloudflare)

> Versi buku yang lebih lengkap: [docs/buku/04-pasang-dan-jalankan.md](https://github.com/rofpalysteam-anrofty/Rofpalys-App/blob/main/docs/buku/04-pasang-dan-jalankan.md). Setiap versi juga tersedia sebagai zip di [zips/](https://github.com/rofpalysteam-anrofty/Rofpalys-App/tree/main/zips).

## Cara kerjanya (singkat)

1. Server jalan di HP-mu (Termux). Cloudflare memberi **dua alamat** gratis tanpa akun: alamat **SERVER** (untuk APK Android dan aplikasi Windows)
   dan alamat **WEB** (untuk browser). Kedua alamat itu **acak dan baru setiap server dinyalakan**.
2. Setiap server dinyalakan, **server menulis kedua alamat barunya sendiri ke file `server.json` di GitHub-mu** (satu commit otomatis).
3. APK dan aplikasi Windows tidak menyimpan alamat acak itu. Yang tertanam hanya **nama repo GitHub-mu**. Setiap dibuka, app membaca alamat terbaru dari `server.json`
   lalu menyambung sendiri. **Tidak perlu APK baru setiap server dinyalakan ulang.**
4. Kalau server sempat mati, app menampilkan **"Maaf, server tidak terhubung."** dengan tombol **Update**. Ia juga mencoba sendiri tiap beberapa detik; begitu server hidup lagi
   dan alamat barunya sudah ada di GitHub, app langsung tersambung ke alamat terbaru.

Hanya HP A yang dipakai (`rofpalys server 1`). `rofpalys_server_2` boleh diabaikan.

## 1. Pasang Rofpalys (sekali saja, di Termux)

```sh
pkg install -y python unzip
# zip penuh diekstrak ke folder ini; di dalamnya selalu ada anrofty_rofpalys/
mkdir -p ~/rofpalys_5.21.0 && cd ~/rofpalys_5.21.0
unzip ~/storage/downloads/rofpalys_5.21.0_full.zip      # (jalankan termux-setup-storage sekali, bila belum)
cd anrofty_rofpalys
sh rofpalys install
```

Kalau Termux bertanya y/n, jawab `y`. Selesai? Buka sesi Termux baru (atau `export PATH=$HOME/.local/bin:$PATH`).
Lagu di folder Termux (misalnya `~/music_storage`) ditemukan sendiri.

## 2. Pasang cloudflared (sekali saja)

```sh
pkg install -y cloudflared
cloudflared --version
```

Kalau `pkg` bilang paket tidak ditemukan, atau `cloudflared --version` error, tulis pesan errornya di chat. Jangan unduh lewat `wget` dari sumber lain tanpa bertanya dulu.

## 3. Buat token GitHub (sekali saja, RAHASIA)

Token ini yang mengizinkan server menulis alamat barunya ke `server.json`. Ada dua jenis yang berfungsi: **fine-grained** (disarankan, langkah di bawah) dan **classic** dengan scope `public_repo` (berfungsi juga, tetapi cakupannya lebih luas: semua repo publik Anda; ganti ke fine-grained bila sempat). Buat di browser (github.com):

1. **Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token**
2. Nama bebas (misalnya `rofpalys-server`). **Repository access: Only select repositories** > pilih **Rofpalys-App** saja.
3. **Permissions > Repository permissions > Contents = Read and write**. Jangan centang yang lain.
4. Pilih masa berlaku (kalau token kedaluwarsa, server berhenti menulis alamat; buat token baru lalu ulangi langkah 4 bagian `publish token`).
5. **Generate token**, salin. Tempel **hanya di Termux** (langkah 4). Jangan di chat, jangan di GitHub, jangan difoto.

## 4. Hubungkan (sekali saja)

```sh
rofpalys server 1 link quick                                      # alamat SERVER = alamat Cloudflare sementara (menghapus alamat ngrok tetap yang dulu sempat disimpan)
rofpalys server 1 link web quick                                  # alamat WEB terpisah dari alamat SERVER (dua alamat Cloudflare)
rofpalys server 1 github rofpalysteam-anrofty/Rofpalys-App        # repo tempat alamat ditulis (dan tempat tombol Update server)
rofpalys server 1 publish token                                   # tempel token dari langkah 3 (tidak tampil di layar)
rofpalys server 1 publish check                                   # cek token (tidak mengubah apa pun di GitHub): milik akun mana, boleh menulis atau tidak
```

`publish check` harus menampilkan `Write access     : YES`. Kalau `NO`, GitHub sendiri menuliskan alasannya, dan di bawahnya ada apa yang harus diperbaiki, misalnya:
- *token milik akun lain* → buat token saat login ke akun GitHub pemilik repo (`rofpalysteam-anrofty`);
- *Repository access* di token belum memilih **Rofpalys-App** (atau masih "Public repositories (read-only)");
- *Contents* belum **Read and write**.

Kalau token tidak bisa diubah, buat token baru, lalu ulangi `publish token` dan `publish check`.

## 5. Nyalakan

```sh
termux-wake-lock                 # supaya HP tidak menidurkan Termux
rofpalys server 1 --tunnel
```

Di banner harus tertulis:
- `Web mode: On` dan `App mode: On`
- alamat **SERVER** `https://....trycloudflare.com` dan alamat **WEB** `https://....trycloudflare.com` (dua alamat yang berbeda)
- `Publish : On`

Beberapa detik kemudian muncul baris `GitHub: published in rofpalysteam-anrofty/Rofpalys-App/server.json: https://...`.
Cek kapan saja: `rofpalys server 1 publish` (menampilkan repo, token, hasil terakhir, dan isi `server.json` di GitHub sekarang).

Kalau muncul `GitHub: NOT published - ...`, pesannya menjelaskan sebabnya dengan kata-kata GitHub sendiri (token salah / kedaluwarsa, tidak boleh menulis, nama repo salah, tidak ada internet).
Untuk "tidak boleh menulis" jalankan `rofpalys server 1 publish check`. Server tidak mengulang-ulang permintaan yang ditolak karena izin; kalau GitHub membatasi jumlah permintaan, server menunggu dan mencoba lagi sendiri.
Perbaiki, lalu `rofpalys server 1 publish now` (tidak perlu menghidupkan ulang server).

Di latar belakang: `rofpalys server 1 --tunnel --daemon` (`rofpalys server 1 status` / `rofpalys server 1 stop`).

## 6. APK dan aplikasi Windows

Ambil `Rofpalys.apk` (dan `Rofpalys-Windows.zip`) dari **Releases > v5.21.0** di GitHub-mu. APK ini memakai kunci tanda tangan sementara, jadi kalau sudah ada
Rofpalys lama di HP: **copot dulu yang lama**, lalu pasang yang baru (akunmu ada di server, tidak hilang).
Supaya update berikutnya tidak perlu mencopot: tambahkan kunci tanda tangan (docs/SETUP.md, "signing key").

**APK baru dibutuhkan untuk perbaikan aplikasi mogok (5.21.0).** Tampilan baru (Laut) dan perbaikan halaman datang lewat **Update** (`rofpalys server 1 update`), tetapi perbaikan di dalam aplikasi itu sendiri (WebView dibangun ulang setelah dimatikan Android, Catatan masalah, izin latar belakang) hanya ada di APK baru.

Buka app: ia membaca alamat terbaru dari GitHub dan langsung masuk. Tidak ada yang perlu diketik.

Di **Pengaturan** ada dua baris baru (Android): **Tetap memutar di latar belakang** (izinkan agar Samsung/Xiaomi tidak menghentikan musik) dan **Catatan masalah** (Lihat / Salin / Hapus; salin isinya bila app mogok lagi dan kirim sebagai laporan). Belum diuji di HP asli oleh pembuat kode.

- Server dimatikan lalu dinyalakan lagi (alamat baru): app yang sedang terbuka menampilkan layar "Maaf, server tidak terhubung." setelah beberapa detik, lalu pindah sendiri ke alamat baru.
  Kalau tidak mau menunggu, tekan **Update**.
- Server belum menulis alamat ke GitHub (misalnya baru dinyalakan): layar yang sama; app mencoba lagi sendiri.
- Alamat yang kamu ketik sendiri di app (Ganti server) tidak pernah diganti oleh GitHub. Tombol "Pakai server bawaan" mengembalikannya.

## 7. Web (browser)

Alamat WEB ada di banner dan di `server.json` (kunci `web`) di GitHub-mu. **Alamatnya juga berubah tiap server dinyalakan**, jadi ini belum "alamat tetap".
Browser yang membuka alamat SERVER melihat halaman kecil yang menunjuk ke alamat web yang sedang aktif.
Kalau nanti butuh alamat web yang tetap: domain sendiri (Cloudflare) atau ngrok (`docs/SERVERS.md`, bagian "A fixed address").

## Catatan jujur

- Alamat acak Cloudflare ("quick tunnel") gratis tanpa akun, tetapi **tanpa jaminan** dari Cloudflare (untuk percobaan; maksimal 200 permintaan bersamaan). Cukup untuk musik pribadi; bukan untuk banyak orang.
- `server.json` itu **publik**: alamat server terlihat siapa saja (sama dengan alamat yang dipakai app). **Siapa pun yang bisa menulis ke repo-mu menentukan ke mana app menyambung.**
  Aktifkan 2FA di akun GitHub-mu dan jangan bagikan token. Token di Termux hanya mengizinkan Contents di repo ini dan tersimpan di file yang hanya bisa kamu baca (`~/.config/rofpalys/web/private/github_token`).
  Cabut kapan saja di GitHub (Settings > Developer settings) atau dengan `rofpalys server 1 publish off`.
- Setiap server dinyalakan = satu commit otomatis di `main` (`server 1 address: ... [skip ci]`). Commit itu **tidak membangun ulang APK** (workflow mengabaikannya).
  Sebelum `git push` dari komputer: `git pull --rebase` dulu, karena server menambah commit.
- Belum diuji di HP asli: Cloudflare asli, GitHub asli, dan APK di perangkatmu. Yang sudah diuji: logika publish, logika app, dan server dengan Cloudflare + GitHub tiruan.

## 8. Setelah server jalan (di Termux, rahasia diketik di HP, bukan di chat)

```sh
rofpalys server 1 notify email                                   # Gmail pengirim: rofpalysteam@gmail.com + "app password" Gmail
rofpalys server 1 notify test EMAIL-TUJUAN
rofpalys server 1 account admin NAMAMU                           # hanya admin yang boleh menekan Update di app
rofpalys server 1 users setup                                    # register "User account": 3 sandi BARU buatanmu
```

Simpan salinan file `user_account.key` (ada di `~/.config/rofpalys/web/private/`).

## 9. (Opsional) Alamat tetap lewat ngrok

Kalau nanti mau alamat yang tidak berubah: pasang ngrok (unduh dari `https://ngrok.com/download`, pilih Linux ARM64; unduhan lewat `wget` dari `bin.equinox.io` sudah tidak bisa dijangkau),
lalu `ngrok config add-authtoken TOKEN`, `rofpalys server 1 link ngrok DOMAIN`, dan `rofpalys server 1 link web ngrok DOMAIN-WEB`. Server tetap menulis alamatnya ke `server.json`.
Detail dan batas paket gratis: `docs/SERVERS.md`.

## 10. Isi folder
- `rofpalys_center/ rofpalys_system/ ...` : pemutar + modul (dipasang oleh `rofpalys install`)
- `rofpalys_web/` : halaman web
- `rofpalys_server_1/` , `rofpalys_server_2/` : server HP A dan HP B
- `BACA_DULU.md` : berkas ini
- `rofpalys_app/` : kode untuk GitHub-mu (APK Android + aplikasi Windows), TIDAK dipasang di HP
