"""Modul enkripsi dan dekripsi untuk Caesar Cipher dan Substitusi Monoalfabetik."""

from __future__ import annotations

import random
import string

ALPHABET: str = string.ascii_uppercase
ALPHABET_LOWER: str = string.ascii_lowercase
_ALPHABET_SET: frozenset[str] = frozenset(ALPHABET)


def caesar_encrypt(text: str, shift: int) -> str:
    """Enkripsi Caesar (shift 0-25), menjaga huruf besar/kecil dan non-alfabet."""
    normalized_shift = shift % 26
    if normalized_shift == 0:
        return text
    shifted_upper = ALPHABET[normalized_shift:] + ALPHABET[:normalized_shift]
    shifted_lower = (
        ALPHABET_LOWER[normalized_shift:] + ALPHABET_LOWER[:normalized_shift]
    )
    table = str.maketrans(ALPHABET + ALPHABET_LOWER, shifted_upper + shifted_lower)
    return text.translate(table)


def caesar_decrypt(text: str, shift: int) -> str:
    """Dekripsi Caesar (shift 0-25)."""
    return caesar_encrypt(text, -shift)


def validate_key(key: str) -> bool:
    """Mengembalikan True jika key adalah permutasi valid 26 huruf A-Z."""
    return isinstance(key, str) and len(key) == 26 and set(key) == _ALPHABET_SET


def generate_key(seed: int | None = None) -> str:
    """Menghasilkan kunci substitusi acak 26 huruf A-Z (reproducible bila seed diisi)."""
    rng = random.Random(seed)
    letters = list(ALPHABET)
    rng.shuffle(letters)
    return "".join(letters)


def substitution_encrypt(text: str, key: str) -> str:
    """Enkripsi substitusi monoalfabetik, menjaga kapitalisasi dan tanda baca."""
    if not validate_key(key):
        raise ValueError("Kunci substitusi harus berupa permutasi unik 26 huruf A-Z.")
    table = str.maketrans(ALPHABET + ALPHABET_LOWER, key + key.lower())
    return text.translate(table)


def substitution_decrypt(text: str, key: str) -> str:
    """Dekripsi substitusi monoalfabetik."""
    if not validate_key(key):
        raise ValueError("Kunci substitusi harus berupa permutasi unik 26 huruf A-Z.")
    table = str.maketrans(key + key.lower(), ALPHABET + ALPHABET_LOWER)
    return text.translate(table)
