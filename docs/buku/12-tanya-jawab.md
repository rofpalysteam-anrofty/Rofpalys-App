# Bab 12 - Tanya jawab

> [Daftar isi buku](README.md) | Sebelumnya: [Seri dan zip](05-seri-dan-zip.md) | Berikutnya: [Glosarium](13-glosarium.md)

Pertanyaan di bawah diambil dari hal-hal yang **benar-benar ditanyakan atau dialami** selama Rofpalys dikembangkan. Jawabannya memisahkan apa yang sudah **diuji** dan apa yang **belum** (misalnya belum dicoba di HP asli).

## A. Dasar

**Apa itu Rofpalys?**
Pemutar musik pribadi: program Python di HP Anda (lewat Termux) yang memutar lagu di terminal atau jendela, **dan** menjadi server musik yang bisa didengarkan lewat halaman web, APK Android, atau aplikasi Windows. Ceritanya ada di [bab 1](01-sejarah.md), konsepnya di [bab 2](02-tujuan-dan-prinsip.md).

**Gratis?**
Ya. Lisensinya GPL-3.0-or-later. Alamat Cloudflare sementara gratis tanpa akun. Yang berbayar hanya bila Anda **memilih** domain sendiri atau paket ngrok berbayar.

**Perlu komputer?**
Tidak. Semuanya bisa dilakukan dari HP. Komputer hanya berguna untuk menyunting kode atau membuka aplikasi Windows.

**Kenapa servernya di HP, bukan di layanan cloud?**
Karena tujuannya musik **pribadi**: lagu Anda tetap di HP Anda, tidak diunggah ke mana pun. Konsekuensinya HP harus menyala dan terhubung internet saat Anda ingin mendengar, dan alamatnya berubah-ubah (lihat pertanyaan berikut).

**Apakah lagu saya dikirim ke GitHub?**
Tidak. GitHub hanya menyimpan **kode** dan berkas kecil `server.json` yang berisi **alamat** server (bukan lagu, bukan akun). Lagu dialirkan langsung dari HP ke pendengar.

**Apakah bisa dipakai di iPhone?**
Tidak ada aplikasi iOS. Halaman web bisa dibuka di Safari, tetapi pemutaran di latar belakang dan notifikasi tidak dijamin di iOS. Ini belum diuji.

## B. Alamat dan server

**Kenapa alamat server berubah tiap dinyalakan?**
Alamat `trycloudflare.com` adalah terowongan sementara: gratis, tanpa akun, tetapi baru setiap kali dibuat. Rofpalys mengatasinya dengan menulis alamat baru ke `server.json` di GitHub Anda, dan aplikasi membacanya saat dibuka ([bab 3](03-cara-kerja.md), [bab 4](04-pasang-dan-jalankan.md#45-server-dari-mana-saja-cloudflare--github)).

**Kenapa tidak pakai ngrok saja agar alamatnya tetap?**
Bisa (`rofpalys server 1 link ngrok DOMAIN`). Tetapi pada percobaan di HP pengembang, unduhan ngrok gagal karena waktu habis, dan paket gratisnya terbatas (1 GB data, 20.000 permintaan per bulan, satu domain per akun). Musik menghabiskan 1 GB dengan cepat. Karena itu jalur bawaan adalah Cloudflare + `server.json`.

**Server dimatikan, apakah app rusak?**
Tidak. App menampilkan **"Maaf, server tidak terhubung."** dengan tombol **Update**, mencoba lagi sendiri, dan pindah ke alamat baru begitu server hidup dan menulis alamat barunya.

**Apakah browser juga otomatis menemukan alamat baru?**
Tidak sepenuhnya. Alamat **WEB** juga berganti; browser yang membuka alamat SERVER hanya melihat halaman kecil yang menunjuk ke alamat web yang sedang aktif. Alamat web yang benar-benar tetap butuh domain sendiri atau ngrok.

## C. GitHub dan token

**`publish check` menampilkan `Write access : NO`. Kenapa?**
GitHub menolak token itu menulis ke repo. Tiga sebab paling umum: (1) token dibuat di akun lain, bukan pemilik repo; (2) *Repository access* token belum memilih `Rofpalys-App`; (3) izin **Contents** belum *Read and write*. Hasil perintah itu menuliskan alasan GitHub dan saran perbaikan. Ini pernah terjadi pada pengembang dan selesai setelah token diganti.

**Token classic atau fine-grained?**
Keduanya berfungsi. Classic dengan scope `public_repo` dipakai pengembang dan terbukti menulis `server.json`. **Fine-grained** lebih aman karena hanya satu repo dan hanya Contents; disarankan sebagai pengganti.

**Bolehkah saya mengirim token ke Claude atau menempelnya di chat?**
Jangan. Token, *app password* Gmail, authtoken ngrok, dan kata sandi register **diketik sendiri di Termux**, yang menyembunyikan ketikan. Siapa pun yang memegang token bisa mengubah ke mana aplikasi Anda menyambung. Kalau sudah terlanjur terlihat orang lain atau ada di tangkapan layar: **cabut di GitHub dan buat baru**.

**Setiap server dinyalakan ada commit "address" di repo saya. Normal?**
Ya. Satu commit otomatis per nyala (bila alamat berubah). Commit itu memuat penanda lewati-CI dan `server.json` ada di `paths-ignore` workflow, jadi tidak memicu build APK. Sebelum `git push` dari komputer, jalankan `git pull --rebase` karena server menambah commit.

**Kenapa rilis tidak bisa diubah, dan kenapa nomor versinya terus naik?**
GitHub memiliki fitur *immutable releases*: berkas rilis yang sudah terbit tidak bisa diganti dan tag tidak bisa dipakai ulang. Setiap perbaikan yang ingin dirilis perlu nomor baru.

## D. Aplikasi Android

**Kenapa harus mencopot APK lama sebelum memasang yang baru?**
APK dibangun dengan **kunci tanda tangan sementara** yang berbeda tiap build. Android hanya mau memperbarui aplikasi bila kuncinya sama, jadi yang lama harus dicopot. Akun Anda ada di server sehingga tidak hilang. Bila Anda menambahkan kunci tanda tangan sendiri ([`docs/SETUP.md`](../SETUP.md)), pembaruan berikutnya bisa langsung di atas yang lama.

**Aplikasinya sering mogok. Apa yang sudah dilakukan?**
Seri 5.21.0 memusatkan perhatian pada ini. Penyebab yang ditemukan **dengan membaca kode** (belum direproduksi di HP): WebView yang prosesnya dimatikan Android tidak dibangun ulang sehingga layar kosong/macet; keadaan WebView yang terlalu besar disimpan ke *Bundle* saat pindah latar belakang; layanan musik yang ditolak sistem membuat crash; dan halaman yang berat (blur, animasi, daftar lagu sekaligus). Perbaikannya: WebView dibangun ulang, hanya alamat halaman yang disimpan, notifikasi cadangan yang sederhana, mode **Lite** otomatis, daftar digambar sebagian-sebagian, dan tampilan **Laut** yang ringan. Perbaikan native butuh **APK baru**; perbaikan halaman datang lewat Update. Lihat [bab 5, seri 5.21](05-seri-dan-zip.md).

**Saya sudah pasang APK baru tetapi masih mogok. Apa yang harus dikirim?**
Buka **Pengaturan > Catatan masalah**, ketuk **Salin**, dan kirim teksnya beserta tipe HP dan versi Android. Catatan itu berisi apa yang terjadi (misalnya "Android menutup halaman untuk memori"), sehingga penyebabnya bisa dicari, tidak ditebak. Perlu diingat: perbaikan 5.21.0 **belum diuji di HP asli** oleh pembuatnya.

**Musik berhenti saat saya keluar dari app.**
Dua kemungkinan: (1) Android menghentikan app demi baterai; buka **Pengaturan > Tetap memutar di latar belakang** dan izinkan; di Samsung/Xiaomi periksa juga pengaturan baterai sistem untuk Rofpalys; (2) Anda menggeser app dari daftar terbaru, yang **memang** menghentikan musik (disengaja sejak 5.19.0).

**Rofpalys tidak muncul di panel "Output media" Samsung.**
Panel itu mendaftar aplikasi yang sedang memutar dengan *media session* aktif dan, pada Android 13 ke atas, biasanya hanya bila izin notifikasi diberikan. Sesi media Rofpalys sudah dilengkapi pada 5.20.0, tetapi **belum dicoba di Samsung A07 asli**.

**Kenapa app butuh izin Mikrofon dan Kamera?**
Keduanya hanya dideklarasikan agar tampil di halaman izin Android; **tidak ada fitur yang memakainya saat ini**. Izin Kontak, Lokasi, dan Telepon sengaja tidak diminta.

## E. Akun, surel, keamanan

**Siapa yang bisa mendengar musik saya?**
Siapa pun yang **tahu alamat server dan punya akun**. Pendaftaran secara bawaan bebas. Jalankan `rofpalys server 1 --signup closed` bila ingin menutupnya, lalu buat akun dengan `account add`.

**Apakah kata sandi saya bisa dilihat pemilik server?**
Tidak. Kata sandi disimpan sebagai hash **scrypt** bertambah garam; tidak ada yang bisa membacanya, termasuk pemilik. Kata sandi yang lupa diatasi dengan kode 6 angka lewat surel atau `account reset`.

**Apakah surel saya diverifikasi saat daftar?**
Tidak. Surel setelah daftar hanya **pemberitahuan** bahwa akun terhubung ke alamat itu; akun langsung berfungsi. Karena itu alamat tidak boleh dianggap terbukti milik orangnya.

**Apa isi "User account"?**
Register pribadi di server: nama, surel/nomor, alamat IP, waktu daftar, browser/app, dan peristiwa sesudahnya. Terkunci tiga kata sandi; server yang berjalan hanya bisa **menambah** catatan. Bukan daftar kata sandi pengguna. Lihat [`docs/SERVERS.md`](../SERVERS.md).

**Apakah chat terenkripsi?**
Pesan dikunci sehingga server hanya menyimpan data acak yang hanya bisa dibuka penerima (rancangan dan batasnya dijelaskan di bab keamanan yang akan datang). Chat **tidak disalin** antar server.

**"Update" menjalankan kode dari GitHub di HP saya. Amankah?**
Hanya sejauh repo GitHub Anda aman. Karena itu: arahkan hanya ke repo yang Anda kendalikan, aktifkan 2FA, jangan bagikan token. Update hanya mengambil berkas halaman dan server (bukan skrip), memeriksanya, mencadangkan, dan memulihkan bila gagal menulis.

## F. Tampilan dan kinerja

**Bagaimana mengganti tampilan (Laut, Aurora, dan lainnya)?**
**Pengaturan > Tema.** Laut adalah bawaan sejak 5.21.0; pengguna Aurora dipindahkan ke Laut satu kali dan bisa kembali kapan saja.

**Tampilan terasa berat atau patah-patah.**
Nyalakan **Mode ringan** (Pengaturan; di buku ini disebut Lite). Lite mematikan blur, menurunkan visualisasi ke 30 fps, dan mengurangi pekerjaan di latar belakang. Ia juga **menyala sendiri** di layar sentuh, perangkat dengan 2 inti CPU atau kurang, mode hemat data, dan setelah Android melaporkan memori rendah.

**Apakah angka kinerja itu nyata?**
Angka itu (median satu frame 17 ms di Laut, 51-78 ms di Aurora dengan 4000 lagu dan CPU diperlambat 4 kali) diukur di **Chromium di komputer**, bukan di HP. Gunakan sebagai perbandingan relatif.

**Bisakah piringan hitam dimatikan?**
Ya: **Pengaturan > Sampul sebagai piringan** (sampul kembali menjadi persegi).

## G. Proyek

**Bagaimana melapor masalah atau meminta fitur?**
Buka *Issue* di GitHub repositori. Sertakan versi (lihat **Tentang**), tipe HP, apa yang dilakukan, dan teks **Catatan masalah** bila ada. Jangan sertakan token atau kata sandi.

**Kenapa buku ini berbahasa Indonesia?**
Karena pengembangnya menulis dan berpikir dalam bahasa Indonesia. README utama tersedia dalam bahasa Inggris dan Indonesia; terjemahan Inggris bab-bab buku bisa menyusul.

**Siapa yang menulis kodenya?**
Pengembang (Anrofty) mengarahkan proyek, menentukan fitur, dan menguji; kode dan dokumentasi dikerjakan bersama Claude (asisten AI dari Anthropic). Jujur soal itu penting: beberapa bagian sudah diuji otomatis di komputer tetapi **belum di HP asli**, dan catatan rilis menyebutnya.

**Bolehkah saya memodifikasi dan membagikan Rofpalys?**
Boleh, sesuai GPL-3.0-or-later: turunan harus tetap terbuka dengan lisensi yang sama.

**Bolehkah memakai Rofpalys untuk mengunduh musik dari YouTube?**
Rofpalys punya perintah `rofpalys yt URL` (memakai `yt-dlp`). Apa yang boleh diunduh bergantung pada hukum hak cipta di negara Anda dan syarat layanan situs sumber. Gunakan untuk konten yang Anda berhak mengunduh, dan jangan membagikan pustaka musik berhak cipta ke orang lain lewat server Anda.

> Bab berikutnya: [Glosarium](13-glosarium.md)
