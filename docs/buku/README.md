# Buku Rofpalys

**Penjelasan lengkap tentang Rofpalys: sejarah, tujuan, cara kerja, setiap seri, dan cara memasangnya.**
Versi buku: 5.21.0 (1 Januari 2027) | Bahasa: Indonesia | Lisensi: GPL-3.0-or-later

[README utama (English)](../../README.md) | [README Indonesia](../../README.id.md) | [Semua zip](../../zips/README.md) | [CHANGELOG](../../CHANGELOG.md)

---

## Tentang buku ini

Rofpalys adalah pemutar musik pribadi: program Python di HP (Termux) yang sekaligus menjadi **server musik**, dengan halaman web, aplikasi Android, dan aplikasi Windows sebagai "pengeras suaranya". Buku ini menjelaskan proyek itu dari awal: dari mana ia datang, untuk apa dibuat, bagaimana bagian-bagiannya bekerja, apa isi tiap seri dan tiap package, dan bagaimana memasangnya sendiri.

Buku ini ditulis jujur. Kalau sesuatu **sudah diuji di komputer tetapi belum di HP asli**, buku ini menyebutnya. Kalau sebuah zip lama **tidak ada**, buku ini berkata tidak ada.

## Daftar isi

| Bab | Judul | Isi | Status |
|----:|-------|-----|--------|
| 1 | [Sejarah](01-sejarah.md) | Dari percobaan mengunduh musik di Termux sampai server dan aplikasi; garis waktu; pelajaran | tersedia |
| 2 | [Tujuan dan prinsip](02-tujuan-dan-prinsip.md) | Untuk apa Rofpalys ada, apa yang sengaja tidak dilakukan | tersedia |
| 3 | [Cara kerja](03-cara-kerja.md) | Peta besar, alur server dinyalakan, app dibuka, lagu diputar, rilis | tersedia |
| 4 | [Pasang dan jalankan](04-pasang-dan-jalankan.md) | Langkah demi langkah: Termux, Cloudflare, token, APK, akun, surel | tersedia |
| 5 | [Seri dan zip](05-seri-dan-zip.md) | Fungsi, cara kerja, dan package tiap seri (5.9 sampai 5.21) + semua zip | tersedia |
| 6 | Package pemutar (Python) | `rofpalys_center`, `_system`, `_gui_*`, `cyrokayAI`, analytics, media, bahasa | sedang ditulis |
| 7 | Server | akun, streaming, pustaka, chat, surel, register, Update, publish, dua server | sedang ditulis |
| 8 | Halaman web | berkas HTML/CSS/JS, tema Laut dan Aurora, Sound Studio, i18n | sedang ditulis |
| 9 | Aplikasi | Android (Java), Windows (Go), cangkang `shell/` | sedang ditulis |
| 10 | Keamanan dan privasi | akun, token, register, chat, Update, batas yang jujur | sedang ditulis |
| 11 | Membangun dan merilis | workflow GitHub, kunci tanda tangan, versi, zip | sedang ditulis |
| 12 | [Tanya jawab](12-tanya-jawab.md) | Pertanyaan yang benar-benar muncul selama pengembangan | tersedia |
| 13 | [Glosarium](13-glosarium.md) | Arti semua istilah | tersedia |

Bab 6 sampai 11 akan menyusul pada pembaruan berikutnya; daftar ini hanya menautkan bab yang sudah ada.

## Jalur baca cepat

- **"Saya ingin tahu ini apa."** Bab [1](01-sejarah.md), [2](02-tujuan-dan-prinsip.md), lalu [3](03-cara-kerja.md).
- **"Saya ingin memasangnya sekarang."** Langsung [bab 4](04-pasang-dan-jalankan.md); bila macet, [bab 12](12-tanya-jawab.md).
- **"Saya ingin tahu apa bedanya tiap versi / mengunduh versi tertentu."** [Bab 5](05-seri-dan-zip.md) dan [`zips/`](../../zips/README.md).
- **"Ada istilah yang tidak saya mengerti."** [Bab 13](13-glosarium.md).
- **"Saya ingin tahu yang belum teruji."** Bagian *Notes* di [CHANGELOG](../../CHANGELOG.md) dan [bab 12](12-tanya-jawab.md).

## Rofpalys dalam satu gambar

```
   LAGU DI HP (Termux)                    INTERNET                       PENDENGAR
 +----------------------+                                         +---------------------+
 |  rofpalys_server_1   |--- cloudflared -->  https://....  ----->|  APK Android        |
 |  (Python, HTTP Range)|                                         |  Aplikasi Windows   |
 |        |             |                      GitHub             |  Browser (web)      |
 |   pemutar + lirik    |--- server.json --> (alamat terbaru) --->|  membaca alamat     |
 +----------------------+                                         +---------------------+
```

Lagu **tidak pernah meninggalkan HP** kecuali dialirkan ke pendengar yang masuk dengan akun. GitHub hanya menyimpan kode dan satu berkas kecil berisi alamat.

## Cara memakai buku ini

- Bab-bab saling menaut; kotak `>` di atas dan di bawah tiap bab memuat navigasi.
- Perintah yang berbentuk blok kode dijalankan di Termux kecuali dikatakan lain.
- Kata **uji** selalu dijelaskan: "diuji otomatis di komputer" berbeda dengan "dicoba di HP asli".
- **Rahasia** (token GitHub, *app password*, sandi register, authtoken ngrok) diketik sendiri di Termux dan **tidak pernah** ditempel di chat, isu, atau berkas repositori.

## Tentang penulisan

Kode dan dokumentasi Rofpalys dikerjakan oleh pengembang **Anrofty** bersama Claude (asisten AI dari Anthropic). Cerita asal-usul pada bab 1 memakai kata-kata pengembang sendiri; bagian teknis disusun dari kode di repositori. Bila ada yang keliru, buka *Issue* di GitHub.
