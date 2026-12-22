# CekStruk

Mengubah foto struk belanja menjadi data yang siap dicatat. Hitungan di setiap struk diperiksa dengan kode, dan struk yang janggal ditahan sampai ada orang yang mengecek.

Dibuat untuk UMKM atau staf keuangan yang masih mengetik struk satu per satu.

![Halaman koreksi](hasil/layar.png)

Pada contoh di atas, angka 5 di harga item tercetak rusak dan terbaca sebagai 6. Pemeriksa menahannya karena jumlah item tidak sama dengan subtotal.

## Hasil

456 struk latih yang tidak ikut dipakai menyusun aturan:

<!-- latih -->
| Metode | Struk | Total benar | Item precision | Item recall | Salah baca yang ditandai | Lolos | Alarm palsu |
|---|---|---|---|---|---|---|---|
| Tesseract + aturan | 456 | 43,0% | 56,5% | 40,1% | 355 dari 358 | 3 | 12 dari 98 |
| RapidOCR + aturan | 456 | 92,1% | 88,0% | 86,9% | 102 dari 106 | 4 | 14 dari 350 |

Label CORD versi v0.1.
<!-- /latih -->

100 struk validasi:

<!-- validasi -->
| Metode | Struk | Total benar | Item precision | Item recall | Salah baca yang ditandai | Lolos | Alarm palsu |
|---|---|---|---|---|---|---|---|
| Tesseract + aturan | 96 | 33,3% | 49,4% | 35,2% | 79 dari 79 | 0 | 1 dari 17 |
| RapidOCR + aturan | 96 | 99,0% | 90,7% | 86,1% | 12 dari 14 | 2 | 3 dari 82 |

Label CORD versi v0.1.
<!-- /validasi -->

<!-- validasi-20 -->
20 struk validasi pertama:

| Metode | Struk | Total benar | Item precision | Item recall | Salah baca yang ditandai | Lolos | Alarm palsu |
|---|---|---|---|---|---|---|---|
| Tesseract + aturan | 20 | 35,0% | 54,5% | 51,4% | 14 dari 14 | 0 | 0 dari 6 |
| RapidOCR + aturan | 20 | 100,0% | 88,6% | 88,6% | 1 dari 2 | 1 | 0 dari 18 |
| Gemini (gemini-3.5-flash-lite) | 20 | 100,0% | 91,7% | 94,3% | 0 dari 0 | 0 | 0 dari 20 |

Label CORD versi v0.1.
<!-- /validasi-20 -->

<!-- uji -->
100 struk uji, dijalankan sekali setelah semua pengaturan selesai:

| Metode | Struk | Total benar | Item precision | Item recall | Salah baca yang ditandai | Lolos | Alarm palsu |
|---|---|---|---|---|---|---|---|
| RapidOCR + aturan | 94 | 88,3% | 86,2% | 87,7% | 19 dari 22 | 3 | 4 dari 72 |
| Gemini (gemini-3.5-flash-lite) | 94 | 98,9% | 90,2% | 97,4% | 0 dari 5 | 5 | 2 dari 89 |

Label CORD versi 2.0.0.
<!-- /uji -->

Arti kolom:

- **Total benar**: total sama persis dengan label.
- **Item precision dan recall**: item dianggap benar kalau harganya sama persis dan namanya mirip minimal 80%.
- **Salah baca yang ditandai**: struk dengan total, pajak, atau harga item yang salah, lalu berhasil ditahan pemeriksa.
- **Lolos**: struk salah baca yang tidak ditahan. Ini angka yang paling perlu ditekan.
- **Alarm palsu**: struk yang angkanya sudah benar tapi tetap ditahan.

Struk yang labelnya tidak punya total atau item tidak dihitung, jadi jumlahnya bisa kurang dari 100.

RapidOCR kelihatan hampir sempurna di validasi, tapi 96 struk itu sedikit. Patokan yang lebih aman adalah 92,1% dari 456 struk. Di kelompok itu pemeriksa menahan 102 dari 106 struk yang salah baca, dengan 14 alarm palsu dari 350 struk yang sudah benar.

Di 20 struk yang sama, RapidOCR dan Gemini sama-sama benar di semua total. Bedanya di harga item: Gemini benar di semua struk, RapidOCR salah di 2 struk dan salah satunya lolos dari pemeriksa. Item Gemini yang tidak cocok dengan label ada di 3 struk, tapi total, pajak, dan harganya tetap benar. Sampelnya baru 20, jadi ini gambaran awal. Pertimbangan lainnya, Gemini butuh internet, dibatasi kuota, dan fotonya dikirim ke Google, sedangkan RapidOCR jalan di laptop.

## Cara kerja

1. OCR membaca teks dan posisinya. Ada dua pilihan lokal, Tesseract dan RapidOCR.
2. Potongan teks disusun jadi baris. Kemiringan tiap potongan ikut dihitung supaya harga di kertas melengkung tetap jatuh di baris yang benar.
3. Aturan regex dan kata kunci memisahkan item, subtotal, diskon, layanan, pajak, pembulatan, dan total.
4. Semua angka diubah jadi bilangan bulat rupiah oleh satu fungsi yang sama.
5. Pemeriksa menghitung ulang struknya.
6. Halaman Streamlit menampilkan foto dan hasilnya berdampingan. Hanya struk yang disetujui yang bisa diunduh sebagai CSV.

Selain OCR, struk juga bisa dibaca dengan Gemini. Hasilnya tetap melewati langkah 4 sampai 6 yang sama.

## Pemeriksa hitungan

Versi pertama hanya punya dua syarat: jumlah item sama dengan subtotal, dan subtotal ditambah pajak sama dengan total. Waktu dicoba ke 771 label latih yang bacaannya sudah pasti benar, rumus itu hanya meloloskan 599 struk. Sisanya akan jadi alarm palsu.

Penyebabnya diskon per item, biaya layanan, pembulatan, subtotal yang tidak dicetak, dan harga yang sudah termasuk pajak. Setelah semua itu ditangani, 749 dari 771 lolos.

```
python -m struk.cek_rumus
```

Percobaan lain yang menentukan bentuk akhirnya, semuanya di data latih:

| Percobaan | Hasil | Keputusan |
|---|---|---|
| Matikan pendeteksi teks terbalik di RapidOCR | Total benar naik dari 88,8% ke 94,9% (98 struk). Teks pendek seperti `9.000` sering ikut terbalik jadi `000:6` | Dipakai |
| Cek uang tunai dikurangi kembalian | Hanya 1 salah baca tambahan yang tertangkap, tapi alarm palsu bertambah 8 (287 struk) | Tidak dipakai |
| Perbesar foto kecil sebelum OCR | Total benar tetap, recall item turun dari 89,3% ke 85,7% (39 struk) dan jauh lebih lambat | Tidak dipakai |

## Lima contoh gagal

Semuanya dari data validasi dengan RapidOCR.

| Struk | Yang terjadi | Penyebab | Ditahan? |
|---|---|---|---|
| <img src="hasil/gagal/00005.jpg" width="170"> | Item LE MINERAL 8.000 hilang, NET1 AMT 7.273 masuk sebagai item | Tinta pudar, `8,000` terbaca `B.000`. Kebetulan 7.273 + pajak 727 pas dengan total 8.000 | Tidak |
| <img src="hasil/gagal/00077.jpg" width="170"> | Pajak 5.272 tidak tercatat | Baris "Total Tax Included" dikira baris total. Harga sudah termasuk pajak, jadi hitungan tetap pas tanpa pajaknya | Tidak |
| <img src="hasil/gagal/00021.jpg" width="170"> | Total terbaca 194.726, seharusnya 224.908 | "Net Total" di struk ini adalah subtotal, tapi aturan menganggapnya total akhir | Ya |
| <img src="hasil/gagal/00051.jpg" width="170"> | Semua item hilang | "Round Wagyu" dikira baris pembulatan (rounding), sehingga daftar item dianggap sudah selesai | Ya |
| <img src="hasil/gagal/00039.jpg" width="170"> | Dua item pertama hilang | Cap merah menutupi nama item, OCR hanya menangkap harganya | Ya |

Dua contoh pertama menunjukkan batas pemeriksa ini. Kalau angka yang salah kebetulan tetap menjumlah dengan benar, kesalahannya tidak kelihatan dari hitungan. Karena itu struk yang hitungannya cocok pun tetap menunggu persetujuan.

## Menjalankan

Perlu Python 3.11 ke atas. Tesseract hanya perlu dipasang kalau mau memakai pembaca Tesseract.

```
pip install -r requirements.txt
streamlit run app.py
```

Tombol "Pakai struk contoh" memuat tiga foto dari CORD.

Untuk Gemini, salin `.env.example` menjadi `.env` lalu isi `GEMINI_API_KEY` dari [Google AI Studio](https://aistudio.google.com/apikey). Isi permintaan di paket gratis bisa dipakai Google untuk mengembangkan produknya, jadi evaluasi di sini hanya memakai foto CORD.

Mengulang evaluasi:

```
python -m struk.data --split validasi uji
python -m struk.evaluasi --metode tesseract rapidocr gemini --split validasi --n 20
python -m struk.evaluasi --metode tesseract rapidocr --split validasi
python -m struk.evaluasi --metode tesseract rapidocr gemini --split uji
```

Angka latih dan validasi di atas memakai label CORD v0 dari salinan docTR. Untuk mengulangnya persis:

```
python -m struk.data --split latih validasi --sumber doctr
python -m struk.evaluasi --split latih
python -m struk.evaluasi --split validasi
```

Tabel di README ini terisi sendiri dari hasilnya. Hasil OCR dan jawaban Gemini disimpan di `data/cache`, jadi kalau kuota habis tinggal jalankan perintah yang sama besoknya. Evaluasi data uji tidak akan diulang kalau hasilnya sudah ada.

Tes:

```
python -m pytest
```

## Isi folder

```
app.py               halaman koreksi
struk/ocr.py         Tesseract dan RapidOCR
struk/aturan.py      menyusun baris dan mengurai struk
struk/gemini.py      pembaca multimodal
struk/rupiah.py      menyamakan format angka
struk/periksa.py     pemeriksa hitungan
struk/ekspor.py      CSV dari struk yang disetujui
struk/data.py        mengunduh CORD
struk/label.py       mengubah label CORD ke format yang sama
struk/metrik.py      cara menilai
struk/evaluasi.py    menjalankan evaluasi dan mengisi tabel
struk/kembar.py      mencari foto yang sama di dua split
```

## Batasan

- Nama toko dan metode pembayaran tidak dibaca. Labelnya memang sudah dihapus dari CORD.
- Pemeriksa hanya melihat angka. Salah baca nama item tidak akan ditandai.
- Aturan kata kunci disusun dari struk restoran dan toko di Indonesia. Struk dengan susunan lain perlu dicek lagi.
- 13 dari 100 foto validasi CORD ternyata juga ada di data latih (`python -m struk.kembar`). Tanpa struk yang bocor ke data penyetelan, total benar RapidOCR tetap 98,9% (91 dari 92). Kalau dataset ini dipakai untuk melatih model, foto kembarnya perlu dibuang dulu.

## Data

[CORD](https://github.com/clovaai/cord) dari NAVER CLOVA, lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Foto di `contoh/` dan `hasil/gagal/` berasal dari dataset ini dan sudah dikecilkan.

Park, S., dkk. (2019). CORD: A Consolidated Receipt Dataset for Post-OCR Parsing. Document Intelligence Workshop at NeurIPS 2019.
