# Bab 1 - Sejarah Rofpalys

> [Daftar isi buku](README.md) | Bab berikutnya: [Tujuan dan prinsip](02-tujuan-dan-prinsip.md)

Bab ini menceritakan dari mana Rofpalys datang: dari sebuah percobaan kecil di Termux sampai menjadi pemutar musik dengan server sendiri, halaman web, aplikasi Android, aplikasi Windows, dan arsip rilis di GitHub.

## 1.1 Awal mula

Rofpalys berawal dari pengembangnya yang mencoba **mengunduh file musik di Termux** (terminal Linux di Android). Ia mengunduh musik dari YouTube, memutarnya, lalu merasa bahwa cara itu **terlalu sederhana dan masih kurang**: lagu hanya berupa file di folder, tanpa tampilan yang enak, tanpa lirik, tanpa daftar putar, tanpa cara mendengarkannya dari perangkat lain.

Dari rasa kurang itu muncul pertanyaan yang menjadi benih seluruh proyek:

> *"Bagaimana kalau ini dijadikan seperti server dan aplikasi musik?"*

Maksudnya: HP yang menyimpan lagu menjadi **server musik pribadi** (seperti "toko musik" yang hanya melayani pemiliknya), dan musik itu didengarkan lewat **aplikasi** yang rapi (APK di Android, aplikasi di Windows, atau cukup browser). Sejak saat itu pengembang mulai mengembangkan **Rofpalys**.

Pada layar beranda versi awalnya tertulis kalimat yang masih bisa dijadikan patokan tanggal lahir proyek: *"Rofpalys was founded on November 1, 2026"* (Rofpalys didirikan pada 1 November 2026), dengan catatan bahwa waktu itu Rofpalys belum dirilis resmi untuk umum.

## 1.2 Garis waktu

Garis waktu di bawah disusun dari catatan permintaan pengembang selama proyek berjalan dan dari [`CHANGELOG.md`](../../CHANGELOG.md). Tanggal berasal dari catatan itu. **Kode untuk seri 5.9 sampai 5.17 tidak pernah dimasukkan ke repositori ini** (repositori GitHub ini baru dibuat pada pertengahan Desember 2026), jadi untuk masa itu yang tersedia hanya cerita, bukan zip. Lihat [Bab 5](05-seri-dan-zip.md).

| Kapan | Apa yang terjadi |
|---|---|
| **1 Nov 2026** | Rofpalys "didirikan": pemutar musik berbasis Python untuk Termux, mulai dari file `rofpalys.py` (peluncur), mesin pemutar, GUI (Tk) dan TUI/CLI. |
| **Nov 2026** (awal) | Lirik: dibuat "otak" lirik bernama **CyroKayAI** (sinkronisasi lirik dengan lagu, bagian melodi ditandai 🎶/🎵, rantai penyedia lirik). Lalu **Statistik**, tiga tema warna (**Classic**, **Modern**, **Cyberpunk**), dan versi **5.9** dengan Palet Perintah (Ctrl+K), Mix Pintar, Rewind, Target harian + lencana, dan Remote Web. |
| **Nov 2026** (tengah) | Struktur folder dirapikan di bawah `anrofty_rofpalys`; lirik distandarkan ke Musixmatch dan dipaksa mengikuti rekaman; enam bahasa (EN, ID, ZH, DE, JA, RU) dan terjemahan lirik. Pada **17 Nov** pengembang mengirim sketsa tampilan baru (sidebar, chip tab, banner "Welcome to RofPalys"). |
| **20-21 Nov 2026** | Perombakan GUI bergaya Spotify: kartu persegi untuk lagu/mix/artis, halaman artis, sidebar yang bisa dilipat, Pengaturan baru, mode Now Playing, playlist dengan nama dan sampul sendiri. Hasilnya menjadi versi **5.13.0**. |
| **24-25 Nov 2026** | Logo neon baru (piringan hitam + equalizer + not musik), dukungan banyak distro Linux, dan perintah `rofpalys install` yang juga memasang paket sistem. Hasilnya versi **5.14.0**, lalu **5.15.0** (lirik di Home diperbaiki, GUI dan CLI dipercantik). |
| **2-8 Des 2026** | **Remote Web** diubah menjadi **pemutar web** ala Spotify Web: server di HP (Termux) dan tampilan berupa website. Lahirlah folder `rofpalys_web` dan perintah `rofpalys web`. Hasilnya versi **5.16.0**. |
| **11-14 Des 2026** | Rofpalys dijadikan **aplikasi**: APK Android dan aplikasi Windows; masuk dengan akun (Gmail atau nomor HP); Rofpalys Chat; Sound Studio. Empat folder proyek (web, app, server 1, server 2) dan dua HP (A dipakai, B cadangan). |
| **16 Des 2026** | Repositori GitHub dibuat dan **5.18.0** menjadi rilis pertama di GitHub. GitHub sendiri yang membangun APK. |
| **18 Des 2026** | **5.19.0**: notifikasi media seperti Spotify dan musik tetap jalan di latar belakang. README dan halaman Releases dirapikan. |
| **25-27 Des 2026** | **5.20.0** (tampilan Aurora, dua alamat, email Gmail, kode ID Chat, tombol Update di dalam app), lalu **5.20.1** dan **5.20.2** (alamat server tertanam di app). |
| **28 Des 2026** | **5.20.3**: server memakai alamat sementara Cloudflare dan **menulis alamat barunya sendiri ke GitHub**; app membacanya dari sana. |
| **29 Des 2026** | **5.20.4**: `publish check` menjelaskan kenapa GitHub menolak. Setelah token diganti, server berhasil menulis `server.json` ke GitHub untuk pertama kalinya. |
| **1 Jan 2027** | **5.21.0**: tampilan baru **Laut**, perbaikan agar app tidak mudah mogok, arsip zip semua seri, dan buku ini. |

## 1.3 Pelajaran dari perjalanan

Beberapa keputusan desain lahir dari masalah nyata yang dialami selama pengembangan. Mengetahuinya membantu memahami kenapa kodenya berbentuk seperti sekarang.

1. **Server di HP berarti alamat selalu berubah.** HP tidak punya alamat internet tetap. Awalnya dicoba alamat tetap lewat ngrok, tetapi unduhan ngrok di HP gagal (waktu habis), dan paket gratisnya terbatas. Jalan keluarnya: memakai **terowongan sementara Cloudflare** (gratis, tanpa akun) yang alamatnya **baru setiap server dinyalakan**, lalu membuat server **menulis alamat barunya ke `server.json` di GitHub**, dan app **membaca alamat itu dari GitHub**. Hasilnya app tetap tersambung walau alamat berganti, tanpa APK baru.
2. **GitHub bisa menolak, dan harus bisa menjelaskan kenapa.** Saat pertama kali server mencoba menulis ke GitHub, hasilnya "tidak boleh menulis" dan pesan lama tidak menjelaskan sebabnya. Dari situ lahir `publish check` (5.20.4): ia menampilkan akun pemilik token, repositori, dan apakah token boleh menulis. Penyebabnya ternyata token berbutir halus (*fine-grained*) tanpa izin **Contents: Read and write**; setelah diganti token klasik dengan scope `public_repo`, penulisan berhasil.
3. **Aplikasi yang "sering mogok" tidak boleh dibiarkan.** Setelah semua fungsi jalan, keluhan terbesar adalah APK yang sering macet, terutama saat berada di latar belakang. Maka 5.21.0 memusatkan perhatian pada **kestabilan dan keringanan**: WebView dibangun ulang bila prosesnya mati, catatan masalah di dalam app, izin hemat baterai, daftar panjang digambar sebagian-sebagian, dan tampilan **Laut** yang datar tanpa blur.
4. **Rilis di GitHub bisa terkunci.** Rilis yang sudah terbit tidak bisa diubah isinya (fitur *immutable releases*). Karena itu setiap perbaikan APK harus memakai nomor versi baru, dan karena itu pula zip tiap versi disimpan di folder `zips/` repositori.

## 1.4 Siapa yang mengerjakan

Rofpalys dikembangkan oleh pengembang yang menyebut dirinya **Anrofty** (nama itu tampil di aplikasi: *Rofpalys by Anrofty*), di bawah organisasi GitHub `rofpalysteam-anrofty`. Kode dan dokumentasi dikerjakan **bersama asisten AI Claude** (buatan Anthropic): pengembang menentukan arah dan menguji di HP-nya, asisten menulis dan menguji kode dengan uji otomatis di komputer. Karena itu setiap catatan rilis di [`CHANGELOG.md`](../../CHANGELOG.md) menyebut dengan jujur apa yang sudah diuji otomatis dan apa yang **belum pernah dicoba di HP asli**.

## 1.5 Lisensi

Rofpalys berlisensi **GPL-3.0-or-later** (lihat berkas [`LICENSE`](../../LICENSE)): siapa pun boleh memakai, mempelajari, mengubah, dan membagikannya, selama turunannya tetap terbuka dengan lisensi yang sama.

> Bab berikutnya: [Tujuan dan prinsip](02-tujuan-dan-prinsip.md)
