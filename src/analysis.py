"""Modul analisis frekuensi huruf, n-gram, Chi-square, dan Index of Coincidence."""

from __future__ import annotations

import re
import string
from collections import Counter

ALPHABET: str = string.ascii_uppercase
_NON_ASCII_ALPHA_RE: re.Pattern[str] = re.compile(r"[^A-Za-z]+")
_ZERO_EXPECTED_EPSILON: float = 1e-9


def clean_text(text: str) -> str:
    """Menyaring hanya huruf ASCII A-Z dan mengonversinya menjadi huruf kapital."""
    return _NON_ASCII_ALPHA_RE.sub("", text).upper()


def letter_frequencies(text: str) -> dict[str, float]:
    """Mengembalikan persentase kemunculan tiap huruf A-Z (0.0-100.0)."""
    cleaned = clean_text(text)
    total = len(cleaned)
    if total == 0:
        return {ch: 0.0 for ch in ALPHABET}
    counts = Counter(cleaned)
    return {ch: (counts[ch] / total) * 100.0 for ch in ALPHABET}


def ngram_counts(text: str, n: int) -> Counter[str]:
    """Menghitung kemunculan n-gram (n >= 1) pada teks yang sudah dibersihkan."""
    if n < 1:
        raise ValueError("Nilai n untuk n-gram harus >= 1.")
    cleaned = clean_text(text)
    if len(cleaned) < n:
        return Counter()
    return Counter(cleaned[i : i + n] for i in range(len(cleaned) - n + 1))


def top_ngrams(text: str, n: int, k: int = 10) -> list[tuple[str, int]]:
    """Mengembalikan k n-gram terbanyak beserta jumlah kemunculannya."""
    if k < 0:
        raise ValueError("Nilai k harus >= 0.")
    counts = ngram_counts(text, n)
    if k == 0 or not counts:
        return []
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:k]


def chi_square(text: str, ref_unigram: dict[str, float]) -> float:
    """Menghitung statistik Chi-square frekuensi huruf teks terhadap referensi."""
    cleaned = clean_text(text)
    total = len(cleaned)
    if total == 0:
        return 0.0

    counts = Counter(cleaned)
    stat = 0.0
    for ch in ALPHABET:
        observed = counts[ch]
        expected = total * (ref_unigram.get(ch, 0.0) / 100.0)
        if expected > 0.0:
            diff = observed - expected
            stat += (diff * diff) / expected
        elif observed > 0:
            stat += (observed * observed) / _ZERO_EXPECTED_EPSILON
    return stat


def index_of_coincidence(text: str) -> float:
    """Menghitung Index of Coincidence (IC) teks (mengembalikan 0.0 jika huruf < 2)."""
    cleaned = clean_text(text)
    total = len(cleaned)
    if total < 2:
        return 0.0
    counts = Counter(cleaned)
    numerator = sum(count * (count - 1) for count in counts.values())
    return numerator / (total * (total - 1))
