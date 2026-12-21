# 05 — Timeline Pengerjaan & Daftar Tugas (Target: Tanggal 21)

Dokumen ini berisi jadwal harian dari **Hari 1 (Tgl 17)** hingga **Hari 5 (Tgl 21)** serta checklist milestone bertanda kepemilikan **`[A]`** (Iqbal), **`[B]`** (Delvia), dan **`[Shared]`**.

---

## 1. Ringkasan Roadmap Harian (Tgl 17 – 21)

| Hari / Tanggal | Fokus Utama | Aktivitas Anggota A (Iqbal) | Aktivitas Anggota B (Delvia) | Checkpoint Akhir Hari |
|---|---|---|---|---|
| **Hari 1 (Tgl 17)** | Setup, Dataset & Fondasi | Setup repo bersama; bangun `src/cipher.py`, `src/analysis.py`, dan unit test-nya. | Setup repo bersama; unduh korpus Leipzig; bangun `build_reference.py`, `src/reference.py`, hasilkan `ref_id.json`, `ref_en.json`, `holdout_*.txt` + test. | PR fondasi di-merge ke `main`. `ref_*.json` valid (`E` tertinggi EN, `A` tertinggi ID). `pytest -q` lulus. |
| **Hari 2 (Tgl 18)** | Mesin Cracker & UI Awal | Bangun `src/cracker.py` (`crack_caesar`, `frequency_guess`, `hill_climb`, `detect_language`) + unit test; verifikasi AC1 (Caesar 100%) & kecepatan `< 10 dtk`. | Bangun `src/app.py` Tab 1 (Enkripsi), Tab 2 (Analisis + grafik batang & top n-gram), dan kerangka Tab 3 (Editor Pemetaan Manual + deteksi bentrok). | `cracker.py` lulus tes & cepat. Tab 1–2 Streamlit berjalan lokal. |
| **Hari 3 (Tgl 19)** | Integrasi Penuh & Evaluasi | Bangun `scripts/evaluate.py` + test; jalankan evaluasi `--quick` lalu penuh (`N=20`) → hasilkan `evaluation.csv`, `summary.csv`, `accuracy_vs_length.png`. | Hubungkan Tab 3 dengan `cracker.py` (auto-crack, deteksi bahasa, swap, reset); bangun Tab 4 (Evaluasi) membaca `results/` + `tests/test_app.py`. | **Integrasi End-to-End Selesai.** Aplikasi 4 tab jalan lancar; CSV & grafik PNG nyata terbentuk. *(Opsional: jalankan Graphify untuk peta arsitektur).* |
| **Hari 4 (Tgl 20)** | QA, Dokumentasi & **Pembuatan PPT** | Cross-review UI; uji edge case (teks kosong, 1 huruf, simbol/angka, seed deterministik); susun slide PPT bagian algoritma & evaluasi. | Cross-review cracker; rapikan `README.md`, `data/SUMBER_KORPUS.md`, `results/RINGKASAN.md`; susun slide PPT bagian korpus & alur demo. | **Code Freeze & PPT Final (Malam Tgl 20).** `pytest -q` 100% lulus, `ruff check .` bersih, deck PPT 100% siap. |
| **Hari 5 (Tgl 21)** | Final Check & Siap Demo | Uji *fresh clone* di laptop presentasi; latihan Q&A teknis algoritma & metrik. | Uji *fresh clone* + demo `streamlit run src/app.py`; siapkan sampel teks demo (ID & EN) + screenshot/rekaman cadangan. | **Siap Kumpul & Presentasi.** Seluruh AC1–AC5 terpenuhi. |

> **Pelacakan Progres Interaktif:** Gunakan spreadsheet [`docs/WBS_dan_Timeline_Proyek.xlsx`](WBS_dan_Timeline_Proyek.xlsx) (berisi sheet `Dashboard`, `WBS_Tracker`, `Timeline_Gantt`, dan `Branch_Plan`) untuk memantau progres harian Iqbal & Delvia.

> **Rencana Kompresi (Jika Mulai Tgl 18):** Gabungkan Hari 1 dan Hari 2 dengan memanfaatkan pasangan korpus fallback yang sudah diketahui formatnya agar integrasi tetap selesai di Tgl 19 malam dan Code Freeze tetap di Tgl 20 malam.

---

## 2. Checklist Milestone Detail

Centang `[x]` setelah lulus tes dan PR di-merge ke `main`.

### M0 — Setup Proyek *(Hari 1)*
- [x] `[Shared]` Buat repository GitHub baru (`norelac/crypto-frequency-analysis`) dan struktur folder (`src/`, `scripts/`, `tests/`, `data/`, `results/`, `docs/`).
- [x] `[Shared]` Buat `requirements.txt` dan `.gitignore` (abaikan `data/corpus/`, `.venv/`, `__pycache__/`, cache Graphify).
- [x] `[Shared]` Finalisasi nama Anggota B (Delvia) dan sepakati kontrak API di `docs/02-architecture-and-api.md`.
- **Selesai jika:** `pip install -r requirements.txt` dan `pytest -q` berjalan tanpa error.

### M1 — Pipeline Data & Referensi *(Hari 1)*
- [x] `[B]` Unduh korpus ID & EN dari Leipzig Corpora Collection ke `data/corpus/`.
- [x] `[B]` Implementasi `scripts/build_reference.py` (`--format leipzig|plain`, 10% holdout, add-one smoothing).
- [x] `[B]` Implementasi `src/reference.py` (`load_reference`, `validate_reference`) + `tests/test_reference.py`.
- [x] `[B]` Hasilkan `data/ref_id.json`, `data/ref_en.json`, `data/samples/holdout_id.txt`, `data/samples/holdout_en.txt`, dan catat metadata di `data/SUMBER_KORPUS.md`.
- **Selesai jika:** Tes lulus; unigram tertinggi EN = `E`, ID = `A`.

### M2 — Modul Cipher & Analisis *(Hari 1)*
- [x] `[A]` Implementasi `src/cipher.py` (Caesar, Substitusi acak dengan `seed`, preservasi case & tanda baca) + `tests/test_cipher.py`.
- [x] `[A]` Implementasi `src/analysis.py` (`clean_text`, `letter_frequencies`, `ngram_counts`, `top_ngrams`, `chi_square`, `index_of_coincidence`) + `tests/test_analysis.py`.
- **Selesai jika:** Round-trip enkripsi-dekripsi lulus dan hitungan manual statistik cocok.

### M3 — Mesin Pemecah / Cracker *(Hari 2)*
- [x] `[A]` Implementasi `crack_caesar(ciphertext, lang)` memakai Chi-square.
- [x] `[A]` Implementasi `frequency_guess(ciphertext, lang)` berbasis peringkat unigram.
- [x] `[A]` Implementasi `hill_climb(ciphertext, lang, restarts, iterations, seed)` berbasis skor bigram + trigram.
- [x] `[A]` Implementasi `detect_language(ciphertext)`.
- [x] `[A]` Tulis `tests/test_cracker.py` dan verifikasi kecepatan 1.000 huruf `< 10 detik`.
- **Selesai jika:** AC1 (Caesar 100%) tercapai dan Hill Climbing mengungguli `frequency_guess`.

### M4 — Aplikasi Streamlit 4 Tab *(Hari 2 – Hari 3)*
- [x] `[B]` Bangun Tab 1 (Enkripsi) & Tab 2 (Analisis: bar chart perbandingan frekuensi, top bigram/trigram, Chi-square, IC).
- [x] `[B]` Bangun Tab 3 (Pecahkan: auto-crack, deteksi bahasa, editor pemetaan manual, deteksi bentrok huruf, swap & reset).
- [x] `[B]` Bangun Tab 4 (Evaluasi: tabel ringkasan dan grafik dari `results/`).
- [x] `[B]` Tulis `tests/test_app.py` (uji fungsi helper UI & pemetaan manual).
- **Selesai jika:** `streamlit run src/app.py` berjalan lancar tanpa error dan keempat tab teruji manual (ID & EN).

### M5 — Evaluasi Empiris *(Hari 3)*
- [x] `[A]` Implementasi `scripts/evaluate.py` (mode `--quick` dan penuh `N=20`, panjang `50/100/200/500/1000`, seed tetap) + `tests/test_evaluate.py`.
- [x] `[A]` Jalankan evaluasi nyata pada data holdout → hasilkan `results/evaluation.csv`, `results/summary.csv`, dan `results/accuracy_vs_length.png`.
- **Selesai jika:** Seluruh file hasil evaluasi terbuat dari eksekusi nyata dan AC2 diukur secara transparan.

### M6 — Finalisasi, QA & Presentasi *(Hari 4 – Hari 5)*
- [x] `[B]` Buat `results/RINGKASAN.md` (tabel otomatis dari `summary.csv`, temuan utama, keterbatasan) dan finalisasi `README.md`.
- [x] `[Shared]` Cross-review seluruh PR, jalankan `ruff format .`, `ruff check .`, dan `pytest -q` hingga 100% bersih.
- [ ] `[Shared]` *(Opsional)* Jalankan Graphify untuk meninjau grafik dependensi dan bahan visual arsitektur.
- [ ] `[Shared]` Finalisasi slide presentasi, uji *fresh clone* di laptop demo, dan gladi bersih tanya-jawab.
- **Selesai jika:** AC1–AC5 terpenuhi dan Code Freeze selesai pada malam Tgl 20.
