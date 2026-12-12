# KenKonveksi | Dashboard analisis usaha

Versi pembanding untuk dijalankan secara lokal. Gunakan Python 3.11 atau 3.12. Ekstrak ZIP terlebih dahulu. Buka folder yang berisi app.py di VS Code, pilih Terminal → New Terminal.

## Windows

Jalankan perintah ini satu per satu. Internet diperlukan saat instalasi pertama.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Untuk membuka lagi, cukup gunakan perintah terakhir. Jika perintah py tidak dikenali, coba python untuk membuat virtual environment. Buka http://localhost:8501 atau alamat Local URL yang tampil di terminal. Tekan Ctrl+C untuk berhenti.

## macOS dan Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Cara membandingkan hasil

| Halaman | Coba | Hasil dengan CSV bawaan |
|---|---|---|
| Ringkasan | Kosongkan semua filter | Rp153.868.000 dari 13 pesanan, 1.175 potong, rata-rata Rp11.836.000 |
| Ringkasan | Pilih Bordir | Rp1.527.000 dari 4 pesanan dan 0 potong pakaian |
| Produk dan bahan | Reset filter dan pilih semua kategori | Twill 342 potong dan Fleece 320 potong, masing-masing 3 pesanan |
| Riwayat harga | Pilih Windbreaker | PS006 30 potong × Rp130.000 dan PS005 35 potong × Rp120.000. Acuan simulasi Rp130.000 |
| Simulasi margin | Pilih Cotton Poplin, isi HPP 80000, jumlah 30, harga 100000, target 25% | Laba kotor Rp600.000, margin 20%, harga minimum Rp106.667 |
| Simulasi margin | Ubah harga menjadi 110000 | Laba kotor Rp900.000 dan margin 27,27% |

## Memperbarui data

Buka Perbarui transaksi di panel kiri. Unduh contoh CSV, pertahankan nama kolom dan gunakan angka rupiah tanpa pemisah. Unggah seluruh riwayat yang ingin ditampilkan. Centang label simulasi untuk data sintetis. Unggahan berlaku selama sesi dan menggantikan data tampilan. Hapus unggahan untuk kembali ke data bawaan. Katalog dan aturan harga berasal dari folder data.

## Membaca angka

- Nilai transaksi menjumlahkan subtotal semua baris terpilih. Rata-rata membagi nilai tersebut dengan jumlah ID pesanan unik yang terpilih. Filter layanan membatasi subtotal pada layanan itu saja. Gunakan periode bulanan karena tanggal nota tidak lengkap.
- Volume menghitung produksi dan stok. Frekuensi menghitung ID pesanan unik per bahan. Bahan mengikuti katalog. PR006, PR007, dan PR022 punya catatan perbedaan bahan. Periksa terutama 303 potong PR007 sebelum merencanakan pembelian kain.
- Harga nota menggabungkan baris berdasarkan pesanan, produk, layanan, dan penyedia kain. Harga historis dapat berbeda dari harga penawaran. Status estimasi pasar menunjukkan acuan dari pembanding eksternal.
- Simulasi memakai produksi dengan kain konveksi, untuk satu warna dan sebelum bordir. HPP berasal dari input pengguna. Margin kotor = (harga jual − HPP) / harga jual. Harga minimum dibulatkan ke atas dan batas HPP ke bawah.
- app.py mengatur halaman, filter dan grafik. analisis.py memuat validasi data dan rumus. Untuk mencoba desain lain, mulai dengan warna HIJAU dan BIRU di app.py.

## Penggunaan dalam proyek tim

Folder ini dapat diuji terpisah dari versi tim. Untuk memakai folder data yang sudah ada di ai-ml/data, letakkan app.py dan analisis.py di ai-ml/ atau sesuaikan DATA di analisis.py. Versi lokal ini memuat transaksi usaha. Koordinasikan akses pemilik dengan tim Full-Stack sebelum menghubungkan dashboard ke halaman admin. Dokumentasikan URL dan cara pembaruan data setelah deployment.
