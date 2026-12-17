# Crypto Frequency Analysis

Aplikasi berbasis Python dan Streamlit untuk mendemonstrasikan **kriptanalisis analisis frekuensi** pada cipher substitusi klasik (**Caesar Cipher** dan **Monoalphabetic Substitution Cipher**) untuk teks **Bahasa Indonesia** dan **Bahasa Inggris**.

Proyek ini dibangun ulang secara kolaboratif oleh tim 2 orang dengan arsitektur modular, kontrak antar-modul yang jelas, pengujian otomatis, dan evaluasi empiris yang *reproducible*.

---

## Ringkasan Fitur

1. **Enkripsi & Dekripsi (`src/cipher.py`)**: Caesar (shift `0–25`) dan Substitusi Acak (permutasi `A–Z` dengan `seed` opsional), mempertahankan kapitalisasi, spasi, angka, dan tanda baca.
2. **Referensi Statistik Korpus (`scripts/build_reference.py`, `src/reference.py`)**: Perhitungan unigram (%), bigram, dan trigram (log-probabilitas dengan *add-one smoothing*) dari korpus nyata, lengkap dengan pemisahan 10% data *holdout*.
3. **Analisis Frekuensi (`src/analysis.py`)**: Distribusi huruf, top bigram/trigram, *Chi-square*, dan *Index of Coincidence (IC)*.
4. **Pemecahan Otomatis (`src/cracker.py`)**: *Chi-square scanning* (Caesar), tebakan frekuensi awal + **Hill Climbing** multi-restart berbasis skor n-gram (Substitusi), serta deteksi bahasa otomatis (ID/EN).
5. **Antarmuka Interaktif (`src/app.py`)**: Aplikasi web Streamlit 4 tab (*Enkripsi*, *Analisis*, *Pecahkan + Editor Pemetaan Manual*, dan *Evaluasi*).
6. **Evaluasi Kuantitatif (`scripts/evaluate.py`)**: Benchmark akurasi karakter terhadap panjang teks (`50, 100, 200, 500, 1000` huruf) lengkap dengan keluaran CSV dan grafik PNG untuk bahan presentasi.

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

## Struktur Direktori Target

```text
crypto-frequency-analysis/
├── docs/                  # Dokumentasi spesifikasi, arsitektur, dataset, tim, dan timeline
├── data/
│   ├── corpus/            # Korpus mentah (diabaikan oleh git / .gitignore)
│   ├── samples/           # Data holdout uji (holdout_id.txt, holdout_en.txt)
│   ├── ref_id.json        # Referensi statistik Bahasa Indonesia
│   ├── ref_en.json        # Referensi statistik Bahasa Inggris
│   └── SUMBER_KORPUS.md   # Metadata & sitasi korpus terpilih
├── src/
│   ├── __init__.py
│   ├── cipher.py          # Enkripsi & dekripsi Caesar dan Substitusi
│   ├── analysis.py        # Frekuensi huruf, n-gram, Chi-square, IC
│   ├── reference.py       # Loader & validator JSON referensi
│   ├── cracker.py         # Auto-crack Caesar, frequency guess, Hill Climbing, detect_language
│   └── app.py             # Antarmuka web Streamlit (4 Tab)
├── scripts/
│   ├── build_reference.py # Membangun ref_*.json & holdout dari korpus
│   └── evaluate.py        # Benchmark akurasi vs panjang teks + plot PNG
├── tests/                 # Unit & integration test (pytest)
├── results/               # Hasil evaluasi nyata (CSV, PNG, RINGKASAN.md)
├── AGENTS.md              # Panduan kerja untuk AI coding agent
├── requirements.txt
└── README.md
```

---

## Prasyarat & Perintah Dasar

- **Python**: 3.11+
- **Dependensi**: `streamlit`, `pandas`, `matplotlib`, `pytest`, `ruff`

```bash
# Setup environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt

# Jalankan pengujian & linting
pytest -q
ruff check .

# Jalankan aplikasi web
streamlit run src/app.py
```
