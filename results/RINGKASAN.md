# Ringkasan Hasil Evaluasi Empiris

Dokumen ini merangkum hasil eksekusi nyata pipeline evaluasi `scripts/evaluate.py --seed 42` (`N=20` sampel *holdout non-overlapping* per konfigurasi panjang dan bahasa, menggunakan `restarts=20`, `iterations=3000`) dari [`results/summary.csv`](summary.csv) dan [`results/evaluation.csv`](evaluation.csv).

---

## 1. Konfigurasi Eksperimen

* **Sumber Data Uji:** [`data/samples/holdout_id.txt`](../data/samples/holdout_id.txt) (`ind_news_2024_30K`) dan [`data/samples/holdout_en.txt`](../data/samples/holdout_en.txt) (`eng_news_2025_30K`) — 10% kalimat terakhir (`3.000` kalimat per bahasa) yang sepenuhnya terpisah dari data latih `ref_*.json`.
* **Panjang Teks Uji:** `50, 100, 200, 500, 1000` huruf alfabet `A–Z`.
* **Metode yang Dibandingkan:**
  1. `frequency`: Tebakan pemetaan tunggal berbasis peringkat frekuensi unigram (`frequency_guess`).
  2. `hill_climb`: Optimasi *Hill Climbing* multi-restart berbasis skor bigram + trigram (`hill_climb`).
* **Total Pengukuran:** `2 bahasa × 5 panjang × 20 sampel × 2 metode = 400 baris` pada [`evaluation.csv`](evaluation.csv).

---

## 2. Tabel Ringkasan Akurasi & Waktu Komputasi (`summary.csv`)

### A. Bahasa Indonesia (`id`)

| Panjang (huruf) | Frekuensi Mean ± SD (%) | Frekuensi Mean Waktu (dtk) | Hill Climbing Mean ± SD (%) | Hill Climbing Min–Max (%) | Hill Climbing Mean Waktu (dtk) | Sampel `>= 90%` (HC) |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 27.50 ± 10.46 | 0.0263 | 62.40 ± 19.32 | 12.00 – 80.00 | 0.3169 | 0 / 20 |
| 100 | 30.25 ± 11.58 | 0.0301 | 80.00 ± 16.27 | 39.00 – 100.00 | 0.6533 | 7 / 20 |
| 200 | 31.40 ± 6.89 | 0.0279 | 97.18 ± 5.65 | 75.00 – 100.00 | 1.1516 | 19 / 20 |
| 500 | 40.31 ± 9.84 | 0.0298 | **99.62 ± 0.53** | 98.40 – 100.00 | 1.9600 | **20 / 20** |
| 1000 | 42.16 ± 10.70 | 0.0317 | **99.96 ± 0.08** | 99.70 – 100.00 | 2.9551 | **20 / 20** |

### B. Bahasa Inggris (`en`)

| Panjang (huruf) | Frekuensi Mean ± SD (%) | Frekuensi Mean Waktu (dtk) | Hill Climbing Mean ± SD (%) | Hill Climbing Min–Max (%) | Hill Climbing Mean Waktu (dtk) | Sampel `>= 90%` (HC) |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 16.00 ± 12.65 | 0.0344 | 40.10 ± 27.29 | 0.00 – 96.00 | 0.3985 | 1 / 20 |
| 100 | 13.85 ± 10.75 | 0.0302 | 63.55 ± 27.70 | 20.00 – 100.00 | 0.5763 | 5 / 20 |
| 200 | 22.40 ± 12.77 | 0.0293 | 98.48 ± 3.17 | 86.50 – 100.00 | 1.0731 | 19 / 20 |
| 500 | 27.41 ± 15.47 | 0.0306 | **99.72 ± 0.80** | 96.80 – 100.00 | 2.1955 | **20 / 20** |
| 1000 | 31.01 ± 10.51 | 0.0290 | **99.86 ± 0.58** | 97.40 – 100.00 | 3.1424 | **20 / 20** |

![Grafik Perbandingan Akurasi vs Panjang Teks](accuracy_vs_length.png)

---

## 3. Temuan Utama & Evaluasi Kriteria Penerimaan

1. **Hill Climbing Mengungguli Tebakan Frekuensi di Seluruh Panjang Teks:**
   * Pencocokan peringkat unigram saja (`frequency`) hanya mencapai rata-rata **27.50% – 42.16%** (ID) dan **13.85% – 31.01%** (EN), karena banyak huruf memiliki frekuensi berdekatan dan mudah tertukar tanpa informasi konteks transisi huruf.
   * Dengan memanfaatkan skor log-probabilitas bigram + trigram serta *multi-restart*, `hill_climb` melonjak hingga rata-rata **97.18% (ID)** dan **98.48% (EN)** pada `200` huruf, serta hampir sempurna pada `>= 500` huruf.
2. **Pencapaian AC2 (`>= 90%` pada panjang `>= 500` huruf):**
   * **Tercapai 100% pada seluruh sampel uji (`40 / 40` sampel per bahasa untuk panjang `500` dan `1000`):**
     * ID `500`: **99.62%** (`20/20` sampel `>= 90%`, min `98.40%`), ID `1000`: **99.96%** (`20/20` sampel `>= 90%`, min `99.70%`).
     * EN `500`: **99.72%** (`20/20` sampel `>= 90%`, min `96.80%`), EN `1000`: **99.86%** (`20/20` sampel `>= 90%`, min `97.40%`).
3. **Performa Waktu Komputasi (NFR `< 10 detik` pada 1.000 huruf):**
   * Rata-rata waktu `hill_climb` pada `1000` huruf adalah **2.9551 detik** (maks `3.9972` dtk) untuk ID dan **3.1424 detik** (maks `3.6484` dtk) untuk EN — jauh di bawah batas `10 detik`.

---

## 4. Keterbatasan yang Teramati

1. **Teks Pendek (`50` dan `100` huruf):**
   * Akurasi `hill_climb` menurun menjadi **62.40% ± 19.32%** (ID, `50` huruf) dan **40.10% ± 27.29%** (EN, `50` huruf) dengan variansi tinggi (`std_accuracy` hingga `27.70%` pada EN `100` huruf).
   * Hal ini disebabkan distribusi huruf pada potongan teks sangat pendek belum konvergen ke pola statistik bahasa alami, sehingga beberapa huruf bahkan tidak muncul atau memiliki peringkat frekuensi yang menyimpang.
2. **Local Optimum & Tanpa Kamus Kata Penuh:**
   * Pada panjang `200` huruf, `1 / 20` sampel di masing-masing bahasa masih berada sedikit di bawah `90%` (min `75.00%` ID dan `86.50%` EN) karena kombinasi huruf jarang/nama diri pada berita dan *local optimum* pencarian lokal.
   * Untuk kasus teks pendek/ambigu di aplikasi interaktif, pengguna dapat melakukan koreksi akhir menggunakan **Editor Pemetaan Manual** pada Tab 3 Streamlit.
