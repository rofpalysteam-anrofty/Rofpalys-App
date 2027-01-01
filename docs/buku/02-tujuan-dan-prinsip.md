# Bab 2 - Tujuan dan prinsip

> [Daftar isi buku](README.md) | Sebelumnya: [Sejarah](01-sejarah.md) | Berikutnya: [Cara kerja](03-cara-kerja.md)

## 2.1 Tujuan

Rofpalys dibuat untuk menjawab satu keinginan: **memutar musik milik sendiri dengan nyaman, di mana saja, tanpa bergantung pada layanan pihak lain.** Dari keinginan itu turun lima tujuan:

1. **Server musik pribadi di HP.** Lagu tetap berada di HP pemiliknya (folder Termux). HP itu menjalankan server kecil yang mengirim lagu ke pendengar. Tidak ada lagu yang diunggah ke "gudang musik" pihak ketiga.
2. **Satu perpustakaan, banyak pintu masuk.** Pustaka yang sama bisa dibuka dari browser (halaman **Rofpalys Web**), aplikasi **Android** (APK), aplikasi **Windows**, atau langsung dari pemutar Python di Termux/Linux (CLI, TUI, GUI).
3. **Tampilan yang indah, profesional, dan ringan.** Tampilan tidak boleh berat atau mudah mogok di HP biasa. Karena itu tema bawaan sekarang (**Laut**) datar tanpa blur, ada **mode Lite**, dan daftar panjang digambar sebagian-sebagian ([Bab 5](05-seri-dan-zip.md), seri 5.21).
4. **Terbuka dan gratis.** Berlisensi GPL-3.0-or-later; semua alat pendukungnya (terowongan Cloudflare, GitHub, GitHub Actions) bisa dipakai tanpa biaya.
5. **Bisa dipahami.** Pengembang ingin bisa menjelaskan *kenapa* dan *bagaimana* Rofpalys bekerja kalau ditanya "kok bisa bikin?". Buku ini adalah jawabannya: setiap bagian dijelaskan dari fungsi sampai cara kerjanya.

## 2.2 Prinsip desain

| Prinsip | Artinya dalam kode |
|---|---|
| **HP adalah server, rumah musik tetap di rumah** | Server (`rofpalys_server_1` / `_2`) hanya memakai pustaka standar Python; lagu dikirim lewat HTTP langsung dari HP ke pendengar. |
| **Tanpa kerangka kerja berat** | Halaman web memakai HTML/CSS/JavaScript biasa (tanpa framework dan tanpa langkah build), sehingga berkasnya bisa dibaca dan diubah langsung, dan halaman cepat dimuat. |
| **Ringan lebih penting daripada mewah** | Tema Laut tanpa blur dan tanpa lapisan bergerak yang besar; mode Lite otomatis di layar sentuh dan perangkat lemah; daftar 4000 lagu hanya menggambar ±500 baris pada satu waktu. |
| **Stabil dulu, baru indah** | Aplikasi Android membangun ulang WebView bila prosesnya mati, menyimpan catatan masalah, dan meminta izin agar musik tidak dihentikan Android di latar belakang. |
| **Hanya akun yang masuk** | Tidak ada kode akses/PIN. Masuk dengan e-mail atau nomor HP + kata sandi; kata sandi hanya disimpan sebagai hash scrypt. |
| **Rahasia diketik di HP, bukan di chat** | Token GitHub, sandi aplikasi Gmail, dan tiga sandi "User account" diketik sendiri oleh pemilik di Termux (perintah menanyakannya tanpa menampilkan), tidak pernah disimpan di repositori. |
| **Alamat server ditemukan sendiri** | Hanya *nama repositori* yang tertanam di app. Alamat terbaru dibaca dari `server.json` di GitHub, jadi pengguna tidak mengetik nama server. |
| **Jujur tentang apa yang sudah diuji** | Setiap rilis di [`CHANGELOG.md`](../../CHANGELOG.md) memisahkan "diuji otomatis di komputer" dari "belum dicoba di HP asli". |
| **Modular** | Setiap fitur punya berkas/folder sendiri; peluncur `rofpalys` menemukan dan menjalankan modul-modul itu. Dua server identik kecuali satu berkas peran. |

## 2.3 Apa yang *bukan* tujuan Rofpalys

Supaya tidak ada salah paham:

- **Bukan layanan streaming umum.** Terowongan sementara Cloudflare tidak berjanji apa pun dan dibatasi jumlah permintaan bersamaan; Rofpalys cocok untuk musik pribadi dan lingkaran kecil, bukan ribuan pendengar.
- **Bukan toko aplikasi.** APK dibangun di GitHub dan diunduh dari halaman Releases; ia ditandatangani dengan kunci sementara kecuali pemilik menambahkan kunci sendiri ([`docs/SETUP.md`](../SETUP.md), bagian *signing key*). Aplikasi Windows tidak ditandatangani kodenya, sehingga Windows memberi peringatan sekali.
- **Bukan sumber musik.** Rofpalys memutar file yang sudah ada di HP. Memastikan bahwa unduhan dan pemakaian musik itu sah menurut hukum dan ketentuan layanan sumbernya adalah tanggung jawab pemiliknya.
- **Bukan sistem keamanan setingkat bank.** Rahasia dijaga dengan cara yang masuk akal (hash scrypt, brankas tiga sandi, tanda tangan HMAC antar-server), tetapi catatan keamanan di bab-bab teknis menyebut batasnya secara terbuka.

## 2.4 Siapa yang dituju

- **Pemilik server** - orang yang punya koleksi lagu di HP dan mau mengoperasikan server kecil. Butuh Termux dan akun GitHub (gratis).
- **Pendengar** - orang yang diberi akses: cukup memasang APK/aplikasi Windows atau membuka halaman web, mendaftar akun, dan mendengarkan.
- **Pengembang/pembaca kode** - orang yang ingin mempelajari bagaimana pemutar musik, server HTTP sederhana, aplikasi WebView, dan alur rilis GitHub Actions dirangkai.

> Bab berikutnya: [Cara kerja](03-cara-kerja.md)
