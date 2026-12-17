# 01 — Product Requirements Document (PRD)

**Proyek:** Aplikasi Analisis Frekuensi untuk Memecahkan Cipher Substitusi  
**Konteks:** Proyek Kriptografi (Analisis Frekuensi pada Algoritma Substitusi)  
**Tim:** 2 Orang (Anggota A: Iqbal, Anggota B: Delvia)

---

## 1. Ringkasan Eksekutif

Aplikasi ini dirancang untuk mendemonstrasikan bagaimana **serangan analisis frekuensi** (*frequency analysis attack*) dapat memecahkan cipher substitusi klasik — yaitu **Caesar Cipher** dan **Monoalphabetic Substitution Cipher** — pada teks **Bahasa Indonesia** dan **Bahasa Inggris**.

Selain berfungsi sebagai alat interaktif untuk demo langsung, aplikasi ini menyediakan pipeline evaluasi terukur untuk membuktikan hubungan antara **panjang ciphertext** dengan **tingkat akurasi pemecahan**.

---

## 2. Tujuan (Goals)

- **G1 — Pembuktian Teori**: Mendemonstrasikan secara visual dan kuantitatif bahwa cipher substitusi mempertahankan jejak statistik bahasa asli.
- **G2 — Alat Interaktif**: Menyediakan antarmuka web sederhana untuk melakukan enkripsi, analisis statistik teks, pemecahan otomatis, dan koreksi pemetaan manual.
- **G3 — Bukti Empiris**: Menghasilkan data evaluasi nyata (CSV dan grafik akurasi vs panjang teks) yang *reproducible* untuk bahan presentasi.

---

## 3. Di Luar Lingkup (Non-Goals)

- Cipher polialfabetik (Vigenere, Playfair, Enigma) maupun cipher modern (AES, RSA).
- Manajemen akun pengguna, autentikasi, basis data, atau deployment ke server produksi.
- Bahasa selain Bahasa Indonesia dan Bahasa Inggris.
- Pemecahan berbasis kamus kata penuh (*dictionary/NLP language model*).

---

## 4. Target Pengguna

1. **Dosen Penguji & Audiens Presentasi**: Melihat demo langsung cara kerja analisis frekuensi dan mengevaluasi hasil eksperimen.
2. **Tim Pengembang (Mahasiswa)**: Memahami alur kriptanalisis secara menyeluruh dari data mentah hingga antarmuka visual.

---

## 5. Kebutuhan Fungsional (Functional Requirements)

### FR1 — Modul Cipher (`src/cipher.py`)
- **Caesar Cipher**: Enkripsi dan dekripsi dengan pergeseran (`shift`) bernilai `0–25`.
- **Substitusi Acak**: Generator kunci permutasi 26 huruf unik (`A–Z`) dengan parameter `seed` opsional, serta fungsi enkripsi dan dekripsi.
- **Preservasi Format**: Mempertahankan huruf kapital/kecil, spasi, angka, dan tanda baca; hanya huruf alfabet `A–Z` yang disubstitusi.

### FR2 — Modul Analisis Frekuensi (`src/analysis.py`)
- Menghitung frekuensi unigram (persentase huruf `A–Z`), bigram, dan trigram dari teks masukan.
- Menampilkan perbandingan distribusi frekuensi ciphertext terhadap frekuensi referensi bahasa terpilih.
- Menghitung statistik pendukung:
  - **Chi-square** ($\chi^2$) terhadap referensi unigram.
  - **Index of Coincidence (IC)** untuk mengindikasikan sifat monoalfabetik teks.

### FR3 — Modul Pemecahan Otomatis (`src/cracker.py`)
- **Caesar**: Menguji seluruh 26 kemungkinan *shift* dan memilih *shift* dengan nilai *Chi-square* terkecil.
- **Substitusi Monoalfabetik**:
  1. *Initial guess* berdasarkan pencocokan peringkat frekuensi huruf ciphertext vs referensi.
  2. Optimasi **Hill Climbing**: menukar dua huruf pada kunci secara iteratif, menerima perubahan apabila skor log-probabilitas n-gram (bigram + trigram) meningkat, dengan mekanisme *multi-restart* acak (`seed` dapat dikontrol).
- **Deteksi Bahasa Otomatis**: Mengevaluasi ciphertext terhadap model ID dan EN, lalu memilih bahasa dengan skor terbaik.

### FR4 — Antarmuka Web & Editor Pemetaan Manual (`src/app.py`)
Aplikasi Streamlit terdiri dari **4 tab**:
1. **Tab Enkripsi**: Input teks, pilih Caesar/Substitusi, atur shift/seed/kunci, tampilkan ciphertext.
2. **Tab Analisis**: Input ciphertext, pilih bahasa referensi, tampilkan grafik batang (*bar chart*) perbandingan frekuensi ciphertext vs referensi, tabel top bigram/trigram, nilai Chi-square, dan IC.
3. **Tab Pecahkan**:
   - Mode bahasa manual atau deteksi otomatis.
   - Tombol pemecahan otomatis (Caesar / Substitusi).
   - **Editor Pemetaan Manual**: tabel pemetaan huruf cipher → plain yang dapat diubah pengguna dengan pembaruan plaintext secara langsung (*real-time*).
   - Tombol bantu: *Terapkan Tebakan Otomatis*, *Tukar Dua Huruf*, dan *Reset*.
   - Indikator visual untuk huruf yang sudah dipetakan dan peringatan bila terjadi **bentrok/duplikasi** huruf plaintext.
4. **Tab Evaluasi**: Menampilkan tabel ringkasan dan grafik hasil eksperimen dari folder `results/`.

### FR5 — Pipeline Evaluasi (`scripts/evaluate.py`)
- Mengambil sampel teks uji dari data *holdout* dengan panjang `50, 100, 200, 500, 1000` huruf untuk masing-masing bahasa (ID & EN).
- Mengenkripsi dengan kunci substitusi acak menggunakan `seed` tetap (`N=20` sampel per konfigurasi; tersedia mode `--quick` dengan `N=3` untuk uji cepat).
- Membandingkan 2 metode: *Tebakan Frekuensi Saja* vs *Hill Climbing*.
- Metrik utama: **Akurasi Karakter** (% huruf plaintext yang berhasil didekripsi dengan tepat) dan waktu komputasi (detik).
- Menghasilkan: `results/evaluation.csv`, `results/summary.csv`, dan grafik `results/accuracy_vs_length.png`.

### FR6 — Pipeline Referensi Statistik (`scripts/build_reference.py`, `src/reference.py`)
- Membaca korpus berformat Leipzig (`nomor<TAB>kalimat`) maupun teks biasa (`--format plain`).
- Menyisihkan **10% kalimat terakhir** sebagai *holdout* (`data/samples/holdout_<lang>.txt`) agar evaluasi bebas dari kebocoran data (*data leakage*).
- Menghitung unigram (%), bigram, dan trigram (log-probabilitas dengan *add-one smoothing*) lalu menyimpan ke `data/ref_id.json` dan `data/ref_en.json`.

---

## 6. Kebutuhan Non-Fungsional (NFR)

- **Lingkungan**: Python 3.11+, dependensi minimal (`streamlit`, `pandas`, `matplotlib`, `pytest`, `ruff`).
- **Modularitas**: Seluruh logika inti di `src/` terpisah dari UI Streamlit sehingga 100% dapat diuji dengan `pytest`.
- **Reproducibility**: Eksperimen evaluasi dan generator kunci mendukung `seed` deterministik.
- **Performa**: Pemecahan teks substitusi sepanjang 1.000 huruf selesai dalam waktu `< 10 detik` pada laptop standar.
- **Kualitas Kode**: Seluruh kode lolos `ruff check .` dan `pytest -q`.

---

## 7. Kriteria Penerimaan (Acceptance Criteria)

- **AC1**: Caesar Cipher pada teks Bahasa Indonesia dan Inggris (`>= 100` huruf) dipecahkan dengan akurasi **100%**.
- **AC2**: Substitusi acak pada teks `>= 500` huruf dengan Hill Climbing mencapai akurasi karakter **`>= 90%`** pada mayoritas seed uji *(jika hasil berbeda, laporkan angka aktual secara transparan)*.
- **AC3**: Seluruh tes unit dan integrasi (`pytest -q`) lulus tanpa error, dan `ruff check .` bersih.
- **AC4**: `streamlit run src/app.py` berjalan lancar dan seluruh 4 tab berfungsi pada uji manual teks Indonesia maupun Inggris.
- **AC5**: `scripts/evaluate.py` menghasilkan CSV dan grafik PNG dari eksekusi nyata yang siap digunakan pada slide presentasi.

---

## 8. Risiko & Keterbatasan yang Perlu Dijelaskan di Presentasi

1. **Teks Pendek (`< 100` huruf)**: Distribusi huruf belum konvergen ke pola bahasa sehingga akurasi menurun drastis. Ini adalah karakteristik inheren analisis frekuensi, bukan bug program.
2. **Local Optimum pada Hill Climbing**: Optimasi lokal dapat terjebak pada pemetaan suboptimal; dimitigasi melalui inisialisasi frekuensi + *multi-restart*.
3. **Tanpa Kamus Kata**: Skor murni berasal dari n-gram huruf sehingga kata asing/nama diri yang jarang muncul dapat memengaruhi akurasi pada teks pendek.
