"""Modul pemuat dan validator data referensi statistik bahasa."""

from __future__ import annotations

import json
import math
import string
from pathlib import Path
from typing import Any

SUPPORTED_LANGS: frozenset[str] = frozenset({"id", "en"})
REQUIRED_FIELDS: frozenset[str] = frozenset(
    {
        "lang",
        "unigram",
        "bigram",
        "trigram",
        "bigram_floor",
        "trigram_floor",
    }
)
_ALPHABET_SET: frozenset[str] = frozenset(string.ascii_uppercase)
_PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
_UNIGRAM_SUM_TOLERANCE: float = 0.5


def _is_real_number(value: object) -> bool:
    """Mengembalikan True jika value adalah int/float berhingga (bukan bool)."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _validate_ngram_table(table: object, expected_len: int, label: str) -> None:
    """Memvalidasi tabel log-probabilitas bigram atau trigram."""
    if not isinstance(table, dict):
        raise ValueError(f"Field '{label}' harus berupa dictionary.")  # noqa: TRY004

    for gram, log_prob in table.items():
        if (
            not isinstance(gram, str)
            or len(gram) != expected_len
            or any(ch not in _ALPHABET_SET for ch in gram)
        ):
            raise ValueError(
                f"Kunci '{gram}' pada '{label}' harus berupa {expected_len} huruf kapital A-Z."
            )
        if not _is_real_number(log_prob) or float(log_prob) > 0.0:
            raise ValueError(
                f"Nilai log-probabilitas '{gram}' pada '{label}' harus <= 0.0."
            )


def reference_path(lang: str) -> Path:
    """Mengembalikan path file JSON referensi untuk bahasa 'id' atau 'en'."""
    if not isinstance(lang, str) or lang not in SUPPORTED_LANGS:
        raise ValueError(f"Bahasa tidak didukung: {lang!r}. Pilih 'id' atau 'en'.")
    return _PROJECT_ROOT / "data" / f"ref_{lang}.json"


def validate_reference(data: dict[str, Any]) -> None:
    """Memvalidasi struktur & nilai JSON referensi; raise ValueError jika tidak valid."""
    if not isinstance(data, dict):
        raise ValueError("Data referensi harus berupa dictionary.")  # noqa: TRY004

    missing = sorted(REQUIRED_FIELDS - set(data.keys()))
    if missing:
        raise ValueError(f"Field wajib referensi tidak lengkap: {', '.join(missing)}.")

    lang = data["lang"]
    if not isinstance(lang, str) or lang not in SUPPORTED_LANGS:
        raise ValueError(f"Field 'lang' tidak valid: {lang!r}.")

    unigram = data["unigram"]
    if not isinstance(unigram, dict) or set(unigram.keys()) != _ALPHABET_SET:
        raise ValueError("Field 'unigram' harus memuat tepat 26 kunci huruf A-Z.")

    unigram_total = 0.0
    for letter, pct in unigram.items():
        if not _is_real_number(pct):
            raise ValueError(f"Nilai unigram '{letter}' harus berupa angka berhingga.")
        pct_float = float(pct)
        if pct_float < 0.0 or pct_float > 100.0:
            raise ValueError(
                f"Nilai unigram '{letter}' harus berada pada rentang 0.0-100.0."
            )
        unigram_total += pct_float

    if abs(unigram_total - 100.0) > _UNIGRAM_SUM_TOLERANCE:
        raise ValueError(
            f"Total persentase unigram ({unigram_total:.4f}) harus mendekati 100.0 (±{_UNIGRAM_SUM_TOLERANCE})."
        )

    for floor_key in ("bigram_floor", "trigram_floor"):
        floor_val = data[floor_key]
        if not _is_real_number(floor_val) or float(floor_val) > 0.0:
            raise ValueError(f"Field '{floor_key}' harus bernilai <= 0.0.")

    _validate_ngram_table(data["bigram"], 2, "bigram")
    _validate_ngram_table(data["trigram"], 3, "trigram")

    if "total_letters" in data:
        total_letters = data["total_letters"]
        if (
            not isinstance(total_letters, int)
            or isinstance(total_letters, bool)
            or total_letters < 0
        ):
            raise ValueError("Field 'total_letters' harus berupa integer >= 0.")


def load_reference(lang: str) -> dict[str, Any]:
    """Memuat dan memvalidasi data referensi bahasa ('id' atau 'en')."""
    path = reference_path(lang)
    if not path.is_file():
        raise FileNotFoundError(f"File referensi tidak ditemukan: {path}")

    try:
        raw_text = path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Gagal membaca JSON referensi '{path}': {exc}") from exc

    validate_reference(data)
    if data["lang"] != lang:
        raise ValueError(
            f"Ketidakcocokan bahasa pada '{path}': diharapkan '{lang}', ditemukan '{data['lang']}'."
        )
    return data
