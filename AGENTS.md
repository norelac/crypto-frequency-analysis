# AGENTS.md — Panduan Kerja untuk AI Coding Agent

Baca seluruh dokumentasi di `docs/` (terutama `docs/01-prd.md`, `docs/02-architecture-and-api.md`, dan `docs/05-timeline-and-tasks.md`) sebelum menulis atau mengubah kode.

---

## 1. Aturan Kerja Wajib

1. Kerjakan tugas pada `docs/05-timeline-and-tasks.md` **berurutan per milestone**. Pastikan milestone sebelumnya teruji sebelum lanjut.
2. Patuhi **kontrak fungsi dan skema JSON** di `docs/02-architecture-and-api.md` agar integrasi antara Anggota A dan Anggota B tidak rusak.
3. Jangan menambah fitur di luar lingkup `docs/01-prd.md` tanpa persetujuan tim.
4. **Jangan mengarang data.** Frekuensi referensi wajib dihitung dari korpus nyata via `scripts/build_reference.py`, dan hasil evaluasi wajib berasal dari eksekusi nyata `scripts/evaluate.py`.
5. Jika korpus mentah belum tersedia di `data/corpus/`, berhenti dan minta anggota tim mengunduhnya terlebih dahulu.
6. Laporkan hasil evaluasi apa adanya, termasuk bila target akurasi belum tercapai pada kasus tertentu.
7. Setelah menyelesaikan setiap perubahan, wajib jalankan:
   ```bash
   ruff format .
   ruff check .
   pytest -q
   ```

---

## 2. Konvensi Kode

- **Python 3.11+**, sertakan *type hints* pada semua fungsi publik dan docstring ringkas.
- Nama file, fungsi, kelas, dan variabel dalam **Bahasa Inggris**. Teks UI Streamlit, pesan pengguna, dan dokumentasi dalam **Bahasa Indonesia**.
- Modul inti di `src/` (`cipher.py`, `analysis.py`, `reference.py`, `cracker.py`) **dilarang** meng-import `streamlit`.
- Gunakan satu fungsi `clean_text` terpusat di `src/analysis.py` (hindari duplikasi antar modul).
- Semua fungsi yang memakai keacakan (*randomness*) wajib menerima parameter `seed: int | None = None`.

---

## 3. Penggunaan Graphify (Opsional)

Jika tim mengaktifkan **Graphify** untuk navigasi codebase & dokumentasi:
- Jalankan `/graphify .` setelah kode fondasi (Hari 2–3) atau setelah perubahan struktur besar untuk memperbarui peta dependensi.
- Jangan meng-commit cache internal Graphify yang besar ke Git (tambahkan output sementara ke `.gitignore`, kecuali ringkasan yang memang ingin disimpan untuk dokumentasi).
- Untuk proyek kecil (< 15 file), tetap verifikasi detail implementasi dengan membaca file sumber secara langsung.
