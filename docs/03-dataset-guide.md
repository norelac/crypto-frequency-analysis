# 03 — Panduan Dataset & Korpus Referensi

Dokumen ini menetapkan kebijakan pemilihan dataset/korpus, prosedur pengolahan ke format referensi, strategi *holdout* anti-bias, dan aturan sitasi untuk presentasi.

---

## 1. Keputusan Final Dataset: News-to-News (Leipzig Corpora Collection)

**Keputusan Resmi Tim:** Menggunakan pasangan korpus **News-to-News** dari **Leipzig Corpora Collection** (Bahasa Indonesia *News* & Bahasa Inggris *News*, ukuran setara `30K` atau `100K` kalimat).

Mengapa dipilih **News-to-News**?
1. **Setara (*Apple-to-Apple*)**: Domain Bahasa Indonesia dan Bahasa Inggris sama-sama berita jurnalistik modern, sehingga perbandingan akurasi antar bahasa jauh lebih adil untuk dijelaskan di presentasi.
2. **Bahasa Alami & Minim Bias Template**: Berbeda dengan korpus Wikipedia yang sering memuat kalimat template berulang (*stub* desa/biografi) dan nama tokoh/tempat asing, teks berita lebih representatif terhadap kalimat umum yang dipakai saat demo live dan lebih stabil pada teks pendek (`50–200` huruf).
3. **Otentik & Cepat Diproses**: Menghasilkan model statistik dan hasil evaluasi baru yang sepenuhnya otentik dengan format Leipzig (`nomor<TAB>kalimat`) yang bersih dan mudah diproses.
4. **Sitasi Akademis Jelas**: Sumber berasal dari Universitas Leipzig (LREC 2012).

### Spesifikasi Unduhan Korpus

Unduh dari portal resmi Leipzig Corpora Collection: https://wortschatz.uni-leipzig.de/en/download/

| Status | Bahasa Indonesia | Bahasa Inggris | Ukuran | Catatan |
|---|---|---|---|---|
| **Keputusan Utama (News-to-News)** | `Indonesian` → paket **News** terbaru | `English` → paket **News** terbaru | `30K` *(atau `100K` untuk n-gram lebih kaya)* | Pilihan utama tim; pastikan ukuran kalimat ID dan EN sama. |
| **Cadangan (Jika News tidak tersedia di ukuran sama)** | `Indonesian` → paket **Wikipedia** | `English` → paket **Wikipedia** | `30K` atau `100K` | Hanya dipakai bila katalog News sedang tidak lengkap. |

> **Catatan Ukuran `30K` vs `100K`**: Paket `30K` (~3–4 MB) sudah sangat cukup untuk membangun tabel unigram, bigram, dan trigram yang akurat dengan waktu proses `< 5 detik`. Jika ingin model trigram lebih padat tanpa memberatkan laptop, `100K` (~10–14 MB) juga masih sangat ringan.

> **Alasan Siap Pakai untuk Slide Presentasi:** *"Kami menggunakan pasangan korpus berita (News-to-News) dari Leipzig Corpora Collection agar domain Bahasa Indonesia dan Bahasa Inggris setara (apple-to-apple), mencerminkan penggunaan bahasa alami modern, serta meminimalkan bias nama asing dan kalimat template yang sering muncul di korpus ensiklopedia."*

---

## 2. Aturan Pemisahan Data (Anti Data Leakage)

Agar hasil evaluasi akurasi jujur dan tidak *overfitting* terhadap teks yang sama:
- **90% kalimat awal** dipakai oleh `scripts/build_reference.py` untuk membangun `data/ref_id.json` dan `data/ref_en.json`.
- **10% kalimat terakhir** otomatis dipisahkan ke `data/samples/holdout_id.txt` dan `data/samples/holdout_en.txt` sebagai sumber teks uji bagi `scripts/evaluate.py`.
- **Validasi Kewajaran Wajib** setelah build selesai:
  - Bahasa Inggris (`ref_en.json`): huruf dengan frekuensi tertinggi harus **`E`** (~12%), diikuti `T`, `A`, `O`, `I`, `N`.
  - Bahasa Indonesia (`ref_id.json`): huruf dengan frekuensi tertinggi harus **`A`** (~18–20%), diikuti `N`, `E`, `I`, `R`, `T`.

---

## 3. Langkah Eksekusi (Dikerjakan Anggota B di Hari 1)

1. Unduh file `.tar.gz` korpus ID dan EN dari https://wortschatz.uni-leipzig.de/en/download/.
2. Ekstrak file `*-sentences.txt` ke folder `data/corpus/` *(folder ini wajib masuk `.gitignore` agar file mentah berukuran besar tidak ikut ter-commit)*.
3. Jalankan script pembangun referensi:
   ```bash
   python scripts/build_reference.py \
     --corpus data/corpus/<nama_file_id>-sentences.txt \
     --format leipzig \
     --lang id \
     --out data/ref_id.json

   python scripts/build_reference.py \
     --corpus data/corpus/<nama_file_en>-sentences.txt \
     --format leipzig \
     --lang en \
     --out data/ref_en.json
   ```
4. Catat nama paket korpus, jumlah baris terverifikasi, ukuran byte, URL unduh, dan tanggal unduh di `data/SUMBER_KORPUS.md`.

---

## 4. Sitasi Wajib untuk Slide & Laporan

Cantumkan sitasi berikut apabila menggunakan korpus dari Leipzig Corpora Collection:

> D. Goldhahn, T. Eckart & U. Quasthoff: *Building Large Monolingual Dictionaries at the Leipzig Corpora Collection: From 100 to 200 Languages*. In: Proceedings of the 8th International Language Resources and Evaluation (LREC 2012), 2012.  
> Sumber: https://wortschatz.uni-leipzig.de/en/download/
