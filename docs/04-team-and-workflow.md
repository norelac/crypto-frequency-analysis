# 04 — Pembagian Peran Tim, Alur Kerja Git & Tooling

Dokumen ini mengatur pembagian tanggung jawab yang seimbang (50:50), alur kolaborasi Git agar minim konflik, pembagian materi presentasi, serta panduan penggunaan **Graphify**.

---

## 1. Struktur Tim & Pembagian Jobdesk

| Peran | Anggota | Fokus Utama | Kepemilikan File |
|---|---|---|---|
| **Anggota A** *(Core Crypto, Cracker & Evaluation Lead)* | **Iqbal** | Algoritma cipher, analisis statistik, mesin pemecah Hill Climbing, dan benchmark evaluasi. | `src/cipher.py`, `src/analysis.py`, `src/cracker.py`, `scripts/evaluate.py`, `tests/test_cipher.py`, `tests/test_analysis.py`, `tests/test_cracker.py`, `tests/test_evaluate.py` |
| **Anggota B** *(Data Pipeline, UI Streamlit & Docs Lead)* | **Delvia** | Akuisisi korpus, builder referensi n-gram, antarmuka Streamlit 4 tab, dan dokumentasi hasil. | `scripts/build_reference.py`, `src/reference.py`, `src/app.py`, `tests/test_reference.py`, `tests/test_app.py`, `data/SUMBER_KORPUS.md`, `results/RINGKASAN.md`, `README.md` |

### Rincian Tanggung Jawab

#### Anggota A — Iqbal
1. Membangun modul `src/cipher.py` (Caesar + Substitusi acak dengan `seed`, menjaga tanda baca/kapitalisasi).
2. Membangun modul `src/analysis.py` (unigram, bigram, trigram, Chi-square, IC, serta `clean_text` terpusat).
3. Membangun modul `src/cracker.py` (`crack_caesar`, `frequency_guess`, `hill_climb` multi-restart, `detect_language`) dan memastikan pemecahan 1.000 huruf berjalan `< 10 detik`.
4. Membangun `scripts/evaluate.py` dan menjalankan evaluasi penuh (20 sampel × 5 panjang × 2 bahasa × 2 metode) untuk menghasilkan CSV dan grafik PNG.

#### Anggota B — Delvia
1. Mengunduh korpus pilihan, membangun `scripts/build_reference.py` dan `src/reference.py`, menghasilkan `ref_id.json`, `ref_en.json`, dan file `holdout_*.txt`.
2. Membangun `src/app.py` (Streamlit 4 tab):
   - Tab 1: Enkripsi interaktif.
   - Tab 2: Analisis frekuensi + grafik batang ciphertext vs referensi + tabel n-gram + Chi-square & IC.
   - Tab 3: Pemecahan otomatis + **Editor Pemetaan Manual** (dengan deteksi huruf bentrok/duplikat, tombol *Terapkan Tebakan*, *Tukar Dua Huruf*, dan *Reset*).
   - Tab 4: Visualisasi hasil evaluasi dari `results/`.
3. Menyusun `data/SUMBER_KORPUS.md`, `results/RINGKASAN.md` (berdasarkan angka nyata `summary.csv`), dan melengkapi `README.md`.

### Tanggung Jawab Bersama (*Shared*)
- Setup awal repository GitHub, `.gitignore`, `requirements.txt`, dan finalisasi kontrak API (Hari 1).
- **Cross-Review PR**: Setiap anggota wajib me-review PR partner sebelum di-merge ke `main` agar keduanya menguasai keseluruhan sistem.
- Uji coba skenario demo live, verifikasi `pytest -q` & `ruff check .`, dan gladi bersih presentasi.

---

## 2. Pembagian Materi Presentasi & Demo

| Bagian Presentasi | Pembawa Materi | Poin Kunci yang Dijelaskan |
|---|---|---|
| 1. Latar Belakang & Teori Kriptanalisis | **Anggota A (Iqbal)** | Cara kerja cipher substitusi, mengapa pola frekuensi huruf & n-gram bocor, rumus Chi-square & Index of Coincidence. |
| 2. Dataset & Model Statistik Bahasa | **Anggota B (Delvia)** | Sumber korpus Leipzig (domain setara), cara hitung unigram/bigram/trigram + *add-one smoothing*, serta *holdout split* 10% anti-bias. |
| 3. Algoritma Pemecahan | **Anggota A (Iqbal)** | Mengapa tebakan frekuensi saja tidak cukup, cara kerja Hill Climbing + multi-restart, dan deteksi bahasa otomatis. |
| 4. Live Demo Aplikasi Streamlit | **Anggota B (Delvia)** *(dibantu Iqbal untuk tanya-jawab teknis)* | Demo 4 tab (enkripsi contoh teks ID & EN → analisis bar chart → auto-crack → koreksi manual huruf bentrok). |
| 5. Hasil Evaluasi & Keterbatasan | **Iqbal & Delvia (Bergantian)** | Grafik akurasi vs panjang teks, pencapaian AC1 & AC2, serta keterbatasan pada teks pendek (`< 100` huruf). |

---

## 3. Alur Kerja Git Kolaboratif (Anti-Konflik)

1. **Branch `main` selalu bersih dan lulus tes.** Jangan push langsung kode eksperimental ke `main`.
2. **Penamaan Branch per Fitur**:
   - Anggota A (Iqbal): `feat/cipher-analysis`, `feat/cracker-engine`, `feat/evaluation-pipeline`
   - Anggota B (Delvia): `feat/reference-pipeline`, `feat/streamlit-ui`, `docs/final-documentation`
3. **Checklist Wajib Sebelum Membuat Pull Request**:
   ```bash
   ruff format .
   ruff check .
   pytest -q
   ```
4. **Aturan Sinkronisasi Harian**:
   - Selalu jalankan `git pull origin main` sebelum mulai bekerja atau sebelum merge branch.
   - Jangan mengubah file di luar area kepemilikan tanpa koordinasi terlebih dahulu.
   - Pastikan `data/corpus/`, `.venv/`, `__pycache__/`, dan cache lokal masuk ke `.gitignore`.

---

## 4. Panduan Penggunaan Graphify (Opsional — Rekomendasi Praktis)

**Graphify** (`Graphify-Labs/graphify`, paket PyPI `graphifyy`) adalah tool *knowledge graph* lokal berbasis *tree-sitter AST* yang memetakan kode dan dokumen menjadi grafik dependensi interaktif (`graph.html`, `GRAPH_REPORT.md`, `graph.json`).

### Kapan Graphify Bermanfaat untuk Proyek Ini?
- **Visualisasi Arsitektur & Onboarding Partner**: Setelah modul fondasi selesai (Hari 2–3), Graphify menghasilkan `graph.html` interaktif yang menunjukkan relasi antar fungsi (`app.py` → `cracker.py` → `analysis.py` / `reference.py` / `cipher.py`). Sangat membantu saat persiapan Q&A dosen maupun untuk screenshot diagram arsitektur di slide.
- **Efisiensi Konteks AI Coding Assistant**: Jika kalian memakai agen AI (Claude Code, Cursor, Codex, Antigravity, Gemini CLI), skill `/graphify` membantu agen langsung memahami struktur & hubungan antar-dokumen `docs/` dan `src/`.

### Batasan & Saran Penggunaan
- Karena proyek ini berukuran ringkas (~7–8 file Python utama), **Graphify sifatnya opsional (*nice-to-have*)** — jangan menghabiskan waktu Hari 1 untuk setup tooling sebelum kode inti berjalan.
- **Waktu terbaik menjalankan Graphify**: Akhir Hari 2 atau Hari 3 setelah modul `src/` terintegrasi.
- **Cara pasang cepat (di laptop lokal masing-masing)**:
  ```bash
  uv tool install graphifyy   # atau: pip install graphifyy
  graphify install            # mendaftarkan skill ke AI coding assistant
  ```
- Tambahkan folder output sementara Graphify ke `.gitignore` agar repository tetap bersih; simpan hanya ringkasan/visualisasi bila diperlukan untuk presentasi.
