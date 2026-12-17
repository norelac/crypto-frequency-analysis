"""Unit test untuk modul src/analysis.py."""

from __future__ import annotations

import string
from collections import Counter

import pytest

from src.analysis import (
    chi_square,
    clean_text,
    index_of_coincidence,
    letter_frequencies,
    ngram_counts,
    top_ngrams,
)
from src.cipher import caesar_encrypt, generate_key, substitution_encrypt


class TestCleanText:
    def test_filters_non_ascii_alpha_and_uppercases(self) -> None:
        assert clean_text("Halo, Dunia! 123\n\tCafé ß") == "HALODUNIACAF"

    def test_empty_and_symbols_only(self) -> None:
        assert clean_text("") == ""
        assert clean_text("12345 !@#$%^&*()") == ""


class TestLetterFrequencies:
    def test_exact_percentages_and_all_26_keys(self) -> None:
        freqs = letter_frequencies("AAABb!")
        assert list(freqs.keys()) == list(string.ascii_uppercase)
        assert freqs["A"] == pytest.approx(60.0)
        assert freqs["B"] == pytest.approx(40.0)
        assert freqs["Z"] == pytest.approx(0.0)
        assert sum(freqs.values()) == pytest.approx(100.0)

    def test_empty_text_returns_all_zeros(self) -> None:
        freqs = letter_frequencies("123 !@#")
        assert len(freqs) == 26
        assert all(value == 0.0 for value in freqs.values())


class TestNgrams:
    def test_ngram_counts_unigram_bigram_trigram(self) -> None:
        assert ngram_counts("a-b a!b", 1) == Counter({"A": 2, "B": 2})
        assert ngram_counts("a-b a!b", 2) == Counter({"AB": 2, "BA": 1})
        assert ngram_counts("a-b a!b", 3) == Counter({"ABA": 1, "BAB": 1})

    def test_ngram_counts_shorter_than_n(self) -> None:
        assert ngram_counts("AB", 3) == Counter()
        assert ngram_counts("", 2) == Counter()

    def test_ngram_counts_invalid_n(self) -> None:
        with pytest.raises(ValueError):
            ngram_counts("HALO", 0)
        with pytest.raises(ValueError):
            ngram_counts("HALO", -2)

    def test_top_ngrams_order_and_limit(self) -> None:
        result = top_ngrams("BANANA", 2, k=2)
        assert result == [("AN", 2), ("NA", 2)]

        full_result = top_ngrams("BANANA", 2, k=10)
        assert full_result == [("AN", 2), ("NA", 2), ("BA", 1)]

    def test_top_ngrams_k_zero_and_invalid(self) -> None:
        assert top_ngrams("BANANA", 2, k=0) == []
        with pytest.raises(ValueError):
            top_ngrams("BANANA", 2, k=-1)


class TestChiSquare:
    def test_manual_calculation_exact(self) -> None:
        ref = {ch: 0.0 for ch in string.ascii_uppercase}
        ref["A"] = 50.0
        ref["B"] = 50.0

        # Teks "AAAB": N=4, O_A=3, E_A=2 -> 0.5; O_B=1, E_B=2 -> 0.5; total = 1.0
        assert chi_square("a-a a b!", ref) == pytest.approx(1.0)
        # Distribusi identik dengan referensi -> Chi-square = 0.0
        assert chi_square("AABB", ref) == pytest.approx(0.0)

    def test_uniform_reference_manual(self) -> None:
        ref = {ch: 100.0 / 26.0 for ch in string.ascii_uppercase}
        # Setiap huruf muncul tepat 1 kali -> O_c = E_c = 1 -> Chi-square = 0.0
        assert chi_square(string.ascii_uppercase, ref) == pytest.approx(0.0)

    def test_empty_text_returns_zero(self) -> None:
        ref = {ch: 100.0 / 26.0 for ch in string.ascii_uppercase}
        assert chi_square("   123! ", ref) == 0.0

    def test_observed_letter_with_zero_expected_penalized(self) -> None:
        ref = {ch: 0.0 for ch in string.ascii_uppercase}
        ref["A"] = 100.0
        assert chi_square("AZ", ref) > chi_square("AA", ref)


class TestIndexOfCoincidence:
    def test_short_text_returns_zero(self) -> None:
        assert index_of_coincidence("") == 0.0
        assert index_of_coincidence("A") == 0.0
        assert index_of_coincidence("123 A !") == 0.0

    def test_manual_calculations(self) -> None:
        # Semua huruf sama: 4*3 / (4*3) = 1.0
        assert index_of_coincidence("AAAA") == pytest.approx(1.0)
        # Semua huruf berbeda: 0 / (26*25) = 0.0
        assert index_of_coincidence(string.ascii_uppercase) == pytest.approx(0.0)
        # "AABBC": N=5, num = 2*1 + 2*1 + 1*0 = 4, den = 5*4 = 20 -> 0.2
        assert index_of_coincidence("a-a b b c!") == pytest.approx(0.2)

    def test_invariant_under_monoalphabetic_ciphers(self) -> None:
        text = (
            "Analisis frekuensi adalah metode kriptanalisis klasik untuk memecahkan "
            "cipher substitusi berdasarkan pola kemunculan huruf pada bahasa alami."
        )
        base_ic = index_of_coincidence(text)
        caesar_ic = index_of_coincidence(caesar_encrypt(text, 13))
        sub_ic = index_of_coincidence(substitution_encrypt(text, generate_key(seed=7)))

        assert caesar_ic == pytest.approx(base_ic)
        assert sub_ic == pytest.approx(base_ic)
