# Rofpalys 5.20.0 - pasang dan nyalakan

Alamat tetapmu (ngrok, tidak berubah walau server dimatikan lalu dinyalakan lagi):

| Untuk | Alamat |
|---|---|
| SERVER (dipakai APK Android dan aplikasi Windows, sudah tertanam di dalamnya) | `https://figment-oven-embark.ngrok-free.dev` |
| WEB (dibuka di browser) | `https://baggy-blame-stamp.ngrok-free.dev` |

Hanya HP A yang dipakai. HP B belum, jadi `rofpalys_server_2` boleh diabaikan.

## 1. Pasang Rofpalys (sekali saja, di Termux)

```sh
pkg install -y python
cd ~/rofpalys_5.20.0_full/anrofty_rofpalys      # folder tempat file ini berada
sh rofpalys install
```

Kalau Termux bertanya y/n, jawab `y`. Selesai? Buka sesi Termux baru (atau `export PATH=$HOME/.local/bin:$PATH`).
Lagu di folder Termux (misalnya `~/music_storage`) ditemukan sendiri.

## 2. Pasang ngrok (sekali saja)

Langkah resmi ngrok untuk Linux ARM64 (belum saya coba di HP-mu):

```sh
pkg install -y wget
cd ~
wget https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-arm64.tgz
tar xzf ngrok-v3-stable-linux-arm64.tgz -C $PREFIX/bin
ngrok version
```

## 3. Hubungkan alamat tetap (sekali saja)

Authtoken ada di dashboard ngrok (**Your Authtoken**). Authtoken adalah RAHASIA: ketik / tempel hanya di Termux,
jangan di chat dan jangan di GitHub.

```sh
# akun ngrok yang memiliki figment-oven-embark  ->  alamat SERVER
ngrok config add-authtoken TOKEN-AKUN-SERVER
rofpalys server 1 link ngrok figment-oven-embark.ngrok-free.dev

# akun ngrok yang memiliki baggy-blame-stamp    ->  alamat WEB (token ditanya, tidak tampil di layar)
rofpalys server 1 link web ngrok baggy-blame-stamp.ngrok-free.dev
```

Saat token ditanya, tempel authtoken akun yang memiliki `baggy-blame-stamp` (ia disimpan hanya untuk alamat web, dibaca hanya olehmu).
Hanya tekan Enter kalau kedua domain ternyata satu akun yang sama (paket gratis ngrok = satu domain per akun, jadi biasanya tidak).

## 4. Nyalakan semuanya (server + web + mode app)

```sh
termux-wake-lock                 # supaya HP tidak menidurkan Termux
rofpalys server 1 --tunnel
```

Di banner harus tertulis:
- `Web mode: On` dan `App mode: On`
- alamat SERVER `https://figment-oven-embark.ngrok-free.dev` (FIXED: it is the same every time)
- alamat WEB `https://baggy-blame-stamp.ngrok-free.dev`

Matikan (Ctrl+C) lalu nyalakan lagi: alamatnya tetap sama. Di latar belakang: `rofpalys server 1 --tunnel --daemon`
(`rofpalys server 1 status` / `rofpalys server 1 stop`).

- Browser membuka alamat WEB. Browser yang membuka alamat SERVER melihat halaman kecil yang menunjuk ke alamat web.
- Aplikasi Android / Windows dari GitHub-mu langsung terhubung ke alamat SERVER (tertanam), tanpa mengetik apa pun.
- Browser yang pertama kali membuka alamat ngrok melihat halaman "Visit Site" dari ngrok: klik sekali (berlaku 7 hari).
- Paket gratis ngrok: 1 GB data dan 20.000 permintaan per bulan PER AKUN. Musik lewat alamat server.

## 5. APK baru

Ambil `Rofpalys.apk` dari Releases di GitHub-mu. APK baru ini memakai kunci tanda tangan sementara, jadi kalau sudah ada
Rofpalys lama di HP: **copot dulu yang lama**, lalu pasang yang baru (akunmu ada di server, tidak hilang).
Supaya update berikutnya tidak perlu mencopot: tambahkan kunci tanda tangan (docs/SETUP.md, "signing key").

## 6. Setelah server jalan (di Termux, rahasia diketik di HP, bukan di chat)

```sh
rofpalys server 1 notify email                                   # Gmail pengirim: rofpalysteam@gmail.com + "app password" Gmail
rofpalys server 1 notify test EMAIL-TUJUAN
rofpalys server 1 github rofpalysteam-anrofty/Rofpalys-App       # untuk tombol Update di app
rofpalys server 1 account admin NAMAMU                           # hanya admin yang boleh menekan Update
rofpalys server 1 users setup                                    # register "User account": 3 sandi BARU buatanmu
```

Simpan salinan file `user_account.key` (ada di `~/.config/rofpalys/web/private/`).

## 7. Isi folder
- `rofpalys_center/ rofpalys_system/ ...` : pemutar + modul (dipasang oleh `rofpalys install`)
- `rofpalys_web/` : halaman web
- `rofpalys_server_1/` , `rofpalys_server_2/` : server HP A dan HP B
- `rofpalys_app/` : kode untuk GitHub-mu (APK Android + aplikasi Windows), TIDAK dipasang di HP
