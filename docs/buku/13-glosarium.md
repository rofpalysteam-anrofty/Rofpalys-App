# Bab 13 - Glosarium

> [Daftar isi buku](README.md) | Sebelumnya: [Tanya jawab](12-tanya-jawab.md)

Istilah-istilah yang muncul di buku ini, diurutkan menurut abjad, dengan penjelasan yang sependek mungkin.

| Istilah | Arti |
|---------|------|
| **2FA** | Verifikasi dua langkah untuk login. Aktifkan di GitHub dan Google. |
| **Aurora** | Tampilan seri 5.20: panel kaca transparan di atas cahaya bergerak. Masih tersedia sebagai tema. |
| **Alamat SERVER / WEB** | Dua alamat terpisah di satu server: SERVER untuk APK/Windows, WEB untuk browser. |
| **APK** | Berkas pemasang aplikasi Android (`Rofpalys.apk`). |
| **App password (Gmail)** | Sandi khusus aplikasi yang dibuat di `myaccount.google.com/apppasswords`; dipakai server untuk mengirim surel. Rahasia. |
| **Append-only** | Log yang hanya bisa ditambah, tidak diubah. Dipakai oleh statistik dan register. |
| **Banner** | Tulisan yang dicetak server saat dinyalakan: alamat, mode, status publish. |
| **CI / workflow** | Rangkaian langkah otomatis di GitHub Actions yang membangun APK dan zip Windows lalu menerbitkan Release. |
| **CLI / TUI** | Antarmuka di terminal. TUI = CLI bergaya layar penuh. |
| **Cloudflare quick tunnel** | Terowongan gratis tanpa akun yang memberi alamat `https://....trycloudflare.com` baru setiap dibuat. |
| **cloudflared** | Program Cloudflare yang membuat terowongan itu. |
| **CyroKayAI** | "Otak" lirik Rofpalys: mengenali lagu, mencari lirik, menyinkronkan dengan rekaman, dan belajar. |
| **Daemon** | Server yang berjalan di latar belakang (`--daemon`). |
| **ffmpeg** | Alat konversi audio/video. Dipakai server untuk mengubah format yang tidak didukung browser. |
| **Fine-grained token** | Token GitHub yang dibatasi ke repositori dan izin tertentu. Disarankan. |
| **Foreground service** | Layanan Android yang berjalan dengan notifikasi tetap; cara musik bertahan di latar belakang. |
| **GPL-3.0-or-later** | Lisensi perangkat lunak bebas Rofpalys. |
| **GUI** | Antarmuka jendela grafis (Tk). |
| **HMAC-SHA256** | Tanda tangan yang dipakai dua server untuk saling percaya tanpa mengirim kunci. |
| **HTTP Range** | Fitur HTTP untuk meminta sepotong berkas; membuat lagu bisa diloncat-loncat. |
| **Immutable release** | Fitur GitHub: rilis yang sudah terbit tidak bisa diubah. |
| **Kunci tautan (link key)** | Rahasia yang dipakai untuk menghubungkan dua server. Ada di banner server lawan, dipakai sekali. |
| **Kunci tanda tangan (keystore)** | Kunci yang menandatangani APK. Tanpa kunci tetap, update APK butuh copot dulu. Jangan dicommit. |
| **Laut** | Tampilan bawaan seri 5.21: teal laut dalam, aksen kunyit, Now Playing berupa piringan hitam. |
| **Lite mode** | Mode ringan: tanpa blur, animasi dikurangi, polling hanya saat terlihat. Menyala otomatis di perangkat lemah. |
| **LRC** | Format lirik bertanda waktu. |
| **Manifest (`PROJ_MANIFEST`)** | Daftar ukuran dan sidik jari tiap berkas program; dipakai `rofpalys verify` untuk menemukan berkas yang terpotong. |
| **MediaSession** | Antarmuka Android (dan Web) yang menampilkan judul, sampul, dan tombol di notifikasi dan layar kunci. |
| **mpv** | Pemutar audio yang dipakai mesin Rofpalys. |
| **Musixmatch** | Sumber lirik utama Rofpalys. |
| **ngrok** | Layanan terowongan alternatif yang bisa memberi domain tetap (paket gratis terbatas). |
| **Now Playing** | Layar lagu yang sedang diputar. Di Laut berbentuk piringan hitam. |
| **Paths-ignore** | Daftar berkas yang tidak memicu build di workflow (mis. `server.json`, `zips/**`). |
| **Problem notes (Catatan masalah)** | Catatan di app Android tentang crash dan penutupan paksa; bertahan setelah crash; bisa disalin untuk laporan. |
| **Publish** | Server menulis alamat barunya ke `server.json` di GitHub. |
| **PWA / service worker** | Halaman web yang bisa dipasang seperti aplikasi dan menyimpan berkasnya di perangkat (cache) agar cepat. |
| **Register "User account"** | Berkas pribadi di server berisi data pendaftaran, terkunci tiga kata sandi. |
| **Release** | Halaman versi di GitHub berisi APK, zip Windows, zip penuh, dan `SHA256SUMS.txt`. |
| **Render process (WebView)** | Proses yang menggambar halaman di WebView. Bila dimatikan Android, app harus membuat WebView baru. |
| **Scrypt** | Fungsi hash kata sandi yang sengaja lambat dan memakan memori agar sulit ditebak. |
| **Seri** | Dua angka pertama versi (mis. 5.20): satu babak fitur. |
| **server.json** | Berkas publik di repo berisi alamat server terbaru; dibaca aplikasi. |
| **SHA-256** | Sidik jari berkas; cocokkan dengan `SHA256SUMS.txt` untuk memastikan unduhan utuh. |
| **Shell (aplikasi)** | Layar sambung server yang dibundel di APK/Windows (folder `shell/`). |
| **Tag** | Penanda versi di Git (`v5.20.4`). Zip lama dibangun ulang dari tag. |
| **Termux** | Terminal Linux untuk Android tempat Rofpalys berjalan. |
| **Token (GitHub)** | Kunci yang mengizinkan server menulis `server.json`. Rahasia; diketik hanya di Termux. |
| **Tonearm** | Lengan piringan hitam di Now Playing (Laut) yang bergeser mengikuti kemajuan lagu. |
| **WebView** | Komponen Android yang menampilkan halaman web di dalam aplikasi. APK Rofpalys adalah cangkang WebView. |
| **Zip penuh** | `rofpalys_<versi>_full.zip`: seluruh proyek untuk satu versi, dipasang dengan `sh rofpalys install`. |

> [Kembali ke daftar isi](README.md)
