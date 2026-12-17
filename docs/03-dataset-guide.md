# 03 — Panduan Dataset & Korpus Referensi

Dokumen ini menetapkan kebijakan pemilihan dataset/korpus, prosedur pengolahan ke format referensi, strategi *holdout* anti-bias, dan aturan sitasi untuk presentasi.

---

## 1. Keputusan Dataset (Rekomendasi Utama)

**Keputusan yang Direkomendasikan: Leipzig Corpora Collection — Pasangan Domain Setara (*Apple-to-Apple*).**

Mengapa dipilih **Leipzig Corpora Collection** dengan domain setara?
1. **Metodologi Lebih Kuat**: Pada proyek versi lama, korpus Indonesia berasal dari *Wikipedia* sedangkan korpus Inggris berasal dari *News* (domain berbeda). Dengan menyamakan domain (**sama-sama News** atau **sama-sama Wikipedia**), perbandingan performa Bahasa Indonesia vs Bahasa Inggris di slide presentasi menjadi jauh lebih adil (*apple-to-apple*).
2. **Data Baru & Otentik**: Menggunakan paket korpus yang berbeda menghasilkan model statistik dan kurva evaluasi baru yang sepenuhnya otentik untuk proyek tim ini.
3. **Format Terstruktur & Cepat Diproses**: Format Leipzig (`nomor<TAB>kalimat`) bersih dari markup HTML dan dapat diproses oleh `build_reference.py` dalam hitungan detik.
4. **Sitasi Akademis Jelas**: Sumber berasal dari Universitas Leipzig (LREC 2012) yang diakui luas dalam riset NLP/komputasi bahasa.

### Pilihan Pasangan Korpus yang Disarankan

Unduh dari portal resmi Leipzig Corpora Collection: https://wortschatz.uni-leipzig.de/en/download/

| Prioritas | Bahasa Indonesia | Bahasa Inggris | Ukuran Disarankan | Alasan |
|---|---|---|---|---|
| **Pilihan 1 (Utama — News-to-News)** | Paket **News** terbaru (`Indonesian` → News) | Paket **News** terbaru (`English` → News) | `30K` kalimat *(atau `100K` untuk n-gram lebih kaya)* | Sama-sama gaya bahasa jurnalistik modern; struktur kalimat natural untuk uji enkripsi. |
| **Pilihan 2 (Alternatif — Wiki-to-Wiki)** | Paket **Wikipedia** terbaru (`Indonesian` → Wikipedia) | Paket **Wikipedia** terbaru (`English` → Wikipedia) | `30K` atau `100K` kalimat | Sama-sama gaya bahasa ensiklopedis formal; tersedia luas di katalog Leipzig. |
| **Fallback Aman (Jika waktu sangat mepet)** | `ind_wikipedia_2021_30K` | `eng_news_2023_30K` | `30K` kalimat | Sudah terbukti menghasilkan akurasi ~99–100% pada panjang 500–1000 huruf. |

> **Catatan Ukuran `30K` vs `100K`**: Paket `30K` (~3–4 MB) sudah sangat cukup untuk membangun tabel unigram, bigram, dan trigram yang akurat dengan waktu proses `< 5 detik`. Jika ingin model trigram lebih padat tanpa memberatkan laptop, `100K` (~10–14 MB) juga masih sangat ringan.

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
