# Sumber Korpus Referensi

Dokumen ini mencatat metadata resmi korpus **News-to-News** dari **Leipzig Corpora Collection** yang digunakan untuk membangun model statistik bahasa (`data/ref_id.json` dan `data/ref_en.json`) serta data uji *holdout* (`data/samples/holdout_id.txt` dan `data/samples/holdout_en.txt`).

---

## 1. Metadata Paket Korpus Mentah

| Atribut | Bahasa Indonesia (`id`) | Bahasa Inggris (`en`) |
|---|---|---|
| **Nama Paket** | `ind_news_2024_30K` | `eng_news_2025_30K` |
| **Domain** | News (Berita) | News (Berita) |
| **File Kalimat** | `data/corpus/ind_news_2024_30K/ind_news_2024_30K-sentences.txt` | `data/corpus/eng_news_2025_30K/eng_news_2025_30K-sentences.txt` |
| **Tanggal Build Korpus** *(dari `-meta.txt`)* | `2025-02-13` | `2026-02-11` |
| **Jumlah Baris / Kalimat** | `30.000` | `30.000` |
| **Ukuran File (`-sentences.txt`)** | `3.643.466` byte | `3.768.112` byte |
| **Word Tokens / Word Types** *(dari `-meta.txt`)* | `560.195` / `53.364` | `668.689` / `75.320` |
| **Portal Unduh Resmi** | https://wortschatz.uni-leipzig.de/en/download/ | https://wortschatz.uni-leipzig.de/en/download/ |
| **Tanggal Pengolahan** | `2026-12-17` | `2026-12-17` |

---

## 2. Ringkasan Hasil Pemrosesan (`scripts/build_reference.py`)

Pemisahan data dilakukan secara deterministik dengan mengambil **90% kalimat awal (`27.000` kalimat)** untuk statistik referensi dan **10% kalimat terakhir (`3.000` kalimat)** sebagai *holdout* uji bebas kebocoran data.

| Metrik Output | Bahasa Indonesia (`id`) | Bahasa Inggris (`en`) |
|---|---|---|
| **File Referensi JSON** | `data/ref_id.json` (`360.480` byte) | `data/ref_en.json` (`381.642` byte) |
| **File Holdout** | `data/samples/holdout_id.txt` (`3.000` baris, `340.077` byte) | `data/samples/holdout_en.txt` (`3.000` baris, `356.432` byte) |
| **Total Huruf Latih (`total_letters`)** | `2.568.937` | `2.554.800` |
| **Jumlah Bigram / Trigram Unik** | `662` / `10.362` | `667` / `11.028` |
| **6 Huruf Tertinggi (Unigram)** | `A` (18.99%), `N` (10.04%), `E` (8.02%), `I` (8.01%), `R` (5.23%), `T` (5.09%) | `E` (12.06%), `T` (8.94%), `A` (8.59%), `I` (7.47%), `O` (7.30%), `N` (7.19%) |

---

## 3. Sitasi Resmi

> D. Goldhahn, T. Eckart & U. Quasthoff: *Building Large Monolingual Dictionaries at the Leipzig Corpora Collection: From 100 to 200 Languages*. In: Proceedings of the 8th International Language Resources and Evaluation (LREC 2012), 2012.  
> Sumber: https://wortschatz.uni-leipzig.de/en/download/
