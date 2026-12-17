# 02 — Arsitektur Sistem & Kontrak Antar Modul

Dokumen ini mendefinisikan arsitektur teknis, alur data, skema file JSON, dan *signature* fungsi publik yang menjadi **kontrak kerja** antara Anggota A dan Anggota B agar pengembangan dapat berjalan paralel tanpa saling menunggu.

---

## 1. Diagram Arsitektur & Batas Kepemilikan Modul

```mermaid
flowchart LR
    subgraph Area_B["Kepemilikan Anggota B (Data Pipeline & UI)"]
        CORPUS["data/corpus/ (Korpus Mentah)"] --> BUILD["scripts/build_reference.py"]
        BUILD --> REF_JSON["data/ref_id.json & ref_en.json"]
        BUILD --> HOLDOUT["data/samples/holdout_*.txt"]
        REF_JSON --> REF_MOD["src/reference.py"]
        UI["src/app.py (Streamlit 4 Tab)"]
    end

    subgraph Area_A["Kepemilikan Anggota A (Core Engine & Evaluasi)"]
        CIPHER["src/cipher.py"]
        ANALYSIS["src/analysis.py"]
        CRACKER["src/cracker.py"]
        EVAL["scripts/evaluate.py"]
    end

    REF_MOD --> CRACKER
    REF_MOD --> UI
    CIPHER --> CRACKER
    ANALYSIS --> CRACKER
    CIPHER --> UI
    ANALYSIS --> UI
    CRACKER --> UI
    HOLDOUT --> EVAL
    CIPHER --> EVAL
    CRACKER --> EVAL
    EVAL --> RESULTS["results/*.csv & *.png"]
    RESULTS --> UI
```

---

## 2. Prinsip Desain

1. **Pemisahan Core vs UI**: `src/cipher.py`, `src/analysis.py`, `src/reference.py`, dan `src/cracker.py` adalah modul Python murni dan tidak boleh meng-import `streamlit`.
2. **Single Source of Truth untuk Pembersihan Teks**: Fungsi `clean_text(text: str) -> str` (mengambil hanya huruf `A–Z` dalam huruf besar) didefinisikan satu kali di `src/analysis.py` dan digunakan ulang oleh modul lain.
3. **Kunci Substitusi Terstandar**:
   - Kunci berupa string sepanjang 26 karakter berisi permutasi unik `A–Z`.
   - Indeks `i` (0 = `'A'`, ..., 25 = `'Z'`) menyatakan **huruf ciphertext** untuk **huruf plaintext** ke-`i`.
   - Contoh: jika `key[0] == 'Q'`, maka huruf plain `'A'` dienkripsi menjadi `'Q'`.
4. **Determinisme**: Semua fungsi stokastik (`generate_key`, `hill_climb`, `evaluate.py`) menerima `seed: int | None = None`.

---

## 3. Kontrak Skema Data Referensi (`data/ref_<lang>.json`)

Dihasilkan oleh `scripts/build_reference.py` dan divalidasi oleh `src/reference.py`:

```json
{
  "lang": "id",
  "source": "ind_news_2023_30K",
  "total_letters": 2450120,
  "unigram": {
    "A": 19.42,
    "B": 2.61,
    "...": 0.0
  },
  "bigram": {
    "AN": -3.14,
    "NG": -3.28
  },
  "trigram": {
    "ANG": -4.61,
    "YAN": -4.95
  },
  "bigram_floor": -12.85,
  "trigram_floor": -15.40
}
```

**Aturan Validasi Wajib (`validate_reference`):**
- Field wajib: `lang`, `unigram`, `bigram`, `trigram`, `bigram_floor`, `trigram_floor`.
- `unigram` memuat tepat 26 kunci huruf `A–Z` dengan total persentase mendekati `100.0` (toleransi `±0.5`).
- Seluruh nilai log-probabilitas `bigram`, `trigram`, `bigram_floor`, dan `trigram_floor` bernilai `<= 0.0`.

---

## 4. Kontrak Fungsi Publik (`src/`)

### A. `src/reference.py` *(Anggota B)*
```python
def reference_path(lang: str) -> Path:
    """Mengembalikan path file JSON referensi untuk bahasa 'id' atau 'en'."""

def validate_reference(data: dict) -> None:
    """Memvalidasi struktur & nilai JSON referensi; raise ValueError jika tidak valid."""

def load_reference(lang: str) -> dict:
    """Memuat dan memvalidasi data referensi bahasa ('id' atau 'en')."""
```

### B. `src/cipher.py` *(Anggota A)*
```python
def caesar_encrypt(text: str, shift: int) -> str:
    """Enkripsi Caesar (shift 0-25), menjaga huruf besar/kecil dan non-alfabet."""

def caesar_decrypt(text: str, shift: int) -> str:
    """Dekripsi Caesar (shift 0-25)."""

def validate_key(key: str) -> bool:
    """Mengembalikan True jika key adalah permutasi valid 26 huruf A-Z."""

def generate_key(seed: int | None = None) -> str:
    """Menghasilkan kunci substitusi acak 26 huruf A-Z (reproducible bila seed diisi)."""

def substitution_encrypt(text: str, key: str) -> str:
    """Enkripsi substitusi monoalfabetik, menjaga kapitalisasi dan tanda baca."""

def substitution_decrypt(text: str, key: str) -> str:
    """Dekripsi substitusi monoalfabetik."""
```

### C. `src/analysis.py` *(Anggota A)*
```python
def clean_text(text: str) -> str:
    """Menyaring hanya huruf ASCII A-Z dan mengonversinya menjadi huruf kapital."""

def letter_frequencies(text: str) -> dict[str, float]:
    """Mengembalikan persentase kemunculan tiap huruf A-Z (0.0-100.0)."""

def ngram_counts(text: str, n: int) -> Counter[str]:
    """Menghitung kemunculan n-gram (n >= 1) pada teks yang sudah dibersihkan."""

def top_ngrams(text: str, n: int, k: int = 10) -> list[tuple[str, int]]:
    """Mengembalikan k n-gram terbanyak beserta jumlah kemunculannya."""

def chi_square(text: str, ref_unigram: dict[str, float]) -> float:
    """Menghitung statistik Chi-square frekuensi huruf teks terhadap referensi."""

def index_of_coincidence(text: str) -> float:
    """Menghitung Index of Coincidence (IC) teks (mengembalikan 0.0 jika huruf < 2)."""
```

### D. `src/cracker.py` *(Anggota A)*
```python
def score_text(text: str, lang: str, bigram_weight: float = 0.2) -> float:
    """Menghitung skor log-probabilitas teks berdasarkan model bigram & trigram referensi."""

def crack_caesar(ciphertext: str, lang: str) -> tuple[int, str]:
    """Memecahkan Caesar Cipher; mengembalikan (best_shift, plaintext)."""

def frequency_guess(ciphertext: str, lang: str) -> str:
    """Menghasilkan tebakan kunci 26 huruf berbasis urutan frekuensi unigram."""

def hill_climb(
    ciphertext: str,
    lang: str,
    restarts: int = 20,
    iterations: int = 3000,
    seed: int | None = None,
) -> tuple[str, str, float]:
    """Memecahkan substitusi acak via Hill Climbing; mengembalikan (best_key, plaintext, best_score)."""

def detect_language(ciphertext: str) -> str:
    """Mendeteksi bahasa ciphertext ('id' atau 'en') dengan membandingkan skor pemecahan."""
```

---

## 5. Kontrak Output Evaluasi (`results/`)

`scripts/evaluate.py` *(Anggota A)* menghasilkan tiga artefak yang langsung dibaca oleh Tab 4 Streamlit *(Anggota B)*:

1. **`results/evaluation.csv`** — Kolom:
   `lang,length,sample_id,seed,method,accuracy,seconds`
2. **`results/summary.csv`** — Kolom:
   `lang,length,method,mean_accuracy,std_accuracy,mean_seconds`
3. **`results/accuracy_vs_length.png`** — Grafik 2 kurva/panel (ID & EN) membandingkan *Frekuensi* vs *Hill Climbing* pada panjang `50, 100, 200, 500, 1000`.
