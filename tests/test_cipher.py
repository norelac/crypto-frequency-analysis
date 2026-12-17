"""Unit test untuk modul src/cipher.py."""

from __future__ import annotations

import string

import pytest

from src.cipher import (
    caesar_decrypt,
    caesar_encrypt,
    generate_key,
    substitution_decrypt,
    substitution_encrypt,
    validate_key,
)


class TestCaesarCipher:
    def test_encrypt_basic_shift_3(self) -> None:
        assert caesar_encrypt("ABCXYZ", 3) == "DEFABC"

    def test_preserves_case_punctuation_digits_and_spaces(self) -> None:
        plaintext = "Halo Dunia! 123, Kriptografi-2026?"
        ciphertext = caesar_encrypt(plaintext, 5)
        assert ciphertext == "Mfqt Izsnf! 123, Pwnuytlwfkn-2026?"
        assert caesar_decrypt(ciphertext, 5) == plaintext

    def test_shift_zero_and_wrap_around(self) -> None:
        text = "Analisis Frekuensi 100%"
        assert caesar_encrypt(text, 0) == text
        assert caesar_encrypt(text, 26) == text
        assert caesar_encrypt(text, 29) == caesar_encrypt(text, 3)

    @pytest.mark.parametrize("shift", range(26))
    def test_round_trip_all_shifts(self, shift: int) -> None:
        text = "The Quick Brown Fox Jumps Over 13 Lazy Dogs!"
        encrypted = caesar_encrypt(text, shift)
        assert caesar_decrypt(encrypted, shift) == text

    def test_empty_and_non_alpha(self) -> None:
        assert caesar_encrypt("", 7) == ""
        assert caesar_decrypt("", 7) == ""
        assert caesar_encrypt("12345 !@#$%", 11) == "12345 !@#$%"

    def test_non_ascii_letters_preserved(self) -> None:
        text = "Café & naïve — 2026"
        encrypted = caesar_encrypt(text, 4)
        assert "é" in encrypted
        assert "ï" in encrypted
        assert caesar_decrypt(encrypted, 4) == text


class TestSubstitutionCipher:
    def test_validate_key_valid(self) -> None:
        assert validate_key(string.ascii_uppercase) is True
        assert validate_key(string.ascii_uppercase[::-1]) is True

    @pytest.mark.parametrize(
        "bad_key",
        [
            "",
            "ABC",
            string.ascii_lowercase,
            "A" * 26,
            string.ascii_uppercase[:-1] + "A",
            string.ascii_uppercase + "A",
            "ABCDEFGH1JKLMNOPQRSTUVWXYZ",
        ],
    )
    def test_validate_key_invalid(self, bad_key: str) -> None:
        assert validate_key(bad_key) is False

    def test_generate_key_is_valid_and_deterministic(self) -> None:
        key1 = generate_key(seed=42)
        key2 = generate_key(seed=42)
        key3 = generate_key(seed=99)

        assert validate_key(key1) is True
        assert key1 == key2
        assert key1 != key3

    def test_generate_key_without_seed(self) -> None:
        key = generate_key()
        assert validate_key(key) is True

    def test_key_index_contract(self) -> None:
        # Kontrak API: key[0] == 'Q' berarti plain 'A' dienkripsi menjadi 'Q'.
        key = "QWERTYUIOPASDFGHJKLZXCVBNM"
        assert validate_key(key) is True
        assert substitution_encrypt("A", key) == "Q"
        assert substitution_encrypt("a", key) == "q"
        assert substitution_decrypt("Q", key) == "A"
        assert substitution_decrypt("q", key) == "a"

    def test_round_trip_and_format_preservation(self) -> None:
        key = generate_key(seed=12345)
        plaintext = "Kriptografi klasik: Caesar & Substitusi (26 huruf)!\nBaris 2."
        ciphertext = substitution_encrypt(plaintext, key)
        assert ciphertext != plaintext
        assert substitution_decrypt(ciphertext, key) == plaintext

    def test_invalid_key_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            substitution_encrypt("HALO", "INVALID")
        with pytest.raises(ValueError):
            substitution_decrypt("HALO", "INVALID")
