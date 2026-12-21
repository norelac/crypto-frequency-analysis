# Crypto Frequency Analysis

Aplikasi berbasis Python dan Streamlit untuk mendemonstrasikan **kriptanalisis analisis frekuensi** pada cipher substitusi klasik (**Caesar Cipher** dan **Monoalphabetic Substitution Cipher**) untuk teks **Bahasa Indonesia** dan **Bahasa Inggris**.

Proyek ini dibangun secara kolaboratif oleh tim 2 orang (**Iqbal** & **Delvia**) dengan arsitektur modular, kontrak antar-modul yang jelas, pengujian otomatis, dan evaluasi empiris yang *reproducible*.

---

## Ringkasan Fitur

1. **Enkripsi & Dekripsi (`src/cipher.py`)**: Caesar (shift `0–25`) dan Substitusi Acak (permutasi `A–Z` dengan `seed` opsional), mempertahankan kapitalisasi, spasi, angka, dan tanda baca.
2. **Referensi Statistik Korpus (`scripts/build_reference.py`, `src/reference.py`)**: Perhitungan unigram (%), bigram, dan trigram (log-probabilitas dengan *add-one smoothing*) dari korpus berita Leipzig (*News-to-News* 30K), lengkap dengan pemisahan 10% data *holdout*.
3. **Analisis Frekuensi (`src/analysis.py`)**: Distribusi huruf, top bigram/trigram, *Chi-square*, dan *Index of Coincidence (IC)*.
4. **Pemecahan Otomatis (`src/cracker.py`)**: *Chi-square scanning* (Caesar), tebakan frekuensi awal + **Hill Climbing** multi-restart berbasis skor n-gram (Substitusi), serta deteksi bahasa otomatis (ID/EN).
5. **Antarmuka Interaktif (`src/app.py`)**: Aplikasi web Streamlit 4 tab (*Enkripsi*, *Analisis*, *Pecahkan + Editor Pemetaan Manual real-time dengan deteksi bentrok*, dan *Evaluasi*).
6. **Evaluasi Kuantitatif (`scripts/evaluate.py`)**: Benchmark akurasi karakter terhadap panjang teks (`50, 100, 200, 500, 1000` huruf) lengkap dengan keluaran CSV, grafik PNG, dan laporan ringkasan nyata.

---

## Hasil Evaluasi Singkat (`N=20`, `--seed 42`)

Berdasarkan eksekusi nyata `scripts/evaluate.py` pada data *holdout* (`3.000` kalimat uji per bahasa):

| Bahasa | Panjang | Frekuensi (Mean) | Hill Climbing (Mean ± SD) | Waktu HC (Mean) |
|---|---:|---:|---:|---:|
| Indonesia (`id`) | 200 | 31.40% | 97.18% ± 5.65% | 1.1516s |
| Indonesia (`id`) | 500 | 40.31% | **99.62% ± 0.53%** | 1.9600s |
| Indonesia (`id`) | 1000 | 42.16% | **99.96% ± 0.08%** | 2.9551s |
| Inggris (`en`) | 200 | 22.40% | 98.48% ± 3.17% | 1.0731s |
| Inggris (`en`) | 500 | 27.41% | **99.72% ± 0.80%** | 2.1955s |
| Inggris (`en`) | 1000 | 31.01% | **99.86% ± 0.58%** | 3.1424s |

Lihat laporan lengkap (termasuk panjang `50` & `100` huruf serta keterbatasan pada teks pendek) di [`results/RINGKASAN.md`](results/RINGKASAN.md).

---

## Indeks Dokumentasi

Seluruh spesifikasi proyek tersimpan di folder `docs/`:

| Dokumen | Deskripsi |
|---|---|
| [`docs/01-prd.md`](docs/01-prd.md) | Product Requirements Document: tujuan, lingkup, kebutuhan fungsional/non-fungsional, dan kriteria penerimaan. |
| [`docs/02-architecture-and-api.md`](docs/02-architecture-and-api.md) | Arsitektur sistem, struktur direktori target, skema JSON referensi, dan kontrak fungsi antar modul. |
| [`docs/03-dataset-guide.md`](docs/03-dataset-guide.md) | Keputusan dataset/korpus, panduan unduh Leipzig Corpora, aturan *holdout split*, dan sitasi resmi. |
| [`docs/04-team-and-workflow.md`](docs/04-team-and-workflow.md) | Pembagian peran & jobdesk tim, standar Git kolaborasi, pembagian presentasi, dan panduan penggunaan Graphify. |
| [`docs/05-timeline-and-tasks.md`](docs/05-timeline-and-tasks.md) | Timeline pengerjaan harian (Tgl 17–21) dan daftar tugas milestone bertanda `[A]`, `[B]`, dan `[Shared]`. |
| [`docs/WBS_dan_Timeline_Proyek.xlsx`](docs/WBS_dan_Timeline_Proyek.xlsx) | Spreadsheet WBS, tracker progres otomatis (Dashboard), Gantt chart harian Tgl 17–21 (PPT Tgl 20), & rencana branch Git. |

---

## Struktur Direktori

```text
crypto-frequency-analysis/
├── docs/                        # Dokumentasi spesifikasi, arsitektur, dataset, tim, dan timeline
├── data/
│   ├── corpus/                  # Korpus mentah Leipzig (diabaikan oleh .gitignore)
│   ├── samples/                 # Data holdout uji (holdout_id.txt, holdout_en.txt)
│   ├── ref_id.json              # Referensi statistik Bahasa Indonesia (ind_news_2024_30K)
│   ├── ref_en.json              # Referensi statistik Bahasa Inggris (eng_news_2025_30K)
│   └── SUMBER_KORPUS.md         # Metadata & sitasi korpus terpilih
├── src/
│   ├── __init__.py
│   ├── cipher.py                # Enkripsi & dekripsi Caesar dan Substitusi
│   ├── analysis.py              # Frekuensi huruf, n-gram, Chi-square, IC
│   ├── reference.py             # Loader & validator JSON referensi
│   ├── cracker.py               # Auto-crack Caesar, frequency guess, Hill Climbing, detect_language
│   └── app.py                   # Antarmuka web Streamlit (4 Tab)
├── scripts/
│   ├── build_reference.py       # Membangun ref_*.json & holdout dari korpus
│   └── evaluate.py              # Benchmark akurasi vs panjang teks + plot PNG
├── tests/                       # Unit & integration test (pytest)
├── results/                     # Hasil evaluasi nyata (CSV, PNG, RINGKASAN.md)
├── AGENTS.md                    # Panduan kerja untuk AI coding agent
├── requirements.txt
└── README.md
```

---

## Prasyarat & Perintah Dasar

- **Python**: 3.11+
- **Dependensi**: `streamlit`, `pandas`, `matplotlib`, `pytest`, `ruff`

```bash
# 1. Setup environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt

# 2. Jalankan pengujian & linting
ruff format --check src scripts tests
ruff check .
pytest -q

# 3. Jalankan aplikasi web Streamlit
streamlit run src/app.py
```

### Reproduksi Pipeline Data & Evaluasi (Opsional)

```bash
# Bangun ulang model referensi (membutuhkan file *-sentences.txt di data/corpus/)
python scripts/build_reference.py --corpus data/corpus/ind_news_2024_30K/ind_news_2024_30K-sentences.txt --format leipzig --lang id --out data/ref_id.json
python scripts/build_reference.py --corpus data/corpus/eng_news_2025_30K/eng_news_2025_30K-sentences.txt --format leipzig --lang en --out data/ref_en.json

# Uji cepat evaluasi (N=3) atau evaluasi penuh (N=20)
python scripts/evaluate.py --quick --seed 42
python scripts/evaluate.py --seed 42
```

---

## Tim & Sitasi Korpus

- **Anggota A (Core Crypto, Cracker & Evaluation Lead):** Iqbal
- **Anggota B (Data Pipeline, UI Streamlit & Docs Lead):** Delvia

> D. Goldhahn, T. Eckart & U. Quasthoff: *Building Large Monolingual Dictionaries at the Leipzig Corpora Collection: From 100 to 200 Languages*. In: Proceedings of the 8th International Language Resources and Evaluation (LREC 2012), 2012.  
> Detail metadata korpus: [`data/SUMBER_KORPUS.md`](data/SUMBER_KORPUS.md)