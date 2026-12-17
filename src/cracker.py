"""Modul pemecahan otomatis untuk Caesar Cipher dan Substitusi Monoalfabetik."""

from __future__ import annotations

import random
import string
from collections import Counter
from itertools import pairwise
from typing import Any

from src.analysis import chi_square, clean_text
from src.cipher import caesar_decrypt, substitution_decrypt

try:
    from src.reference import load_reference as _reference_loader
except ImportError:
    _reference_loader = None  # type: ignore[assignment]

ALPHABET: str = string.ascii_uppercase
_ALPHABET_SIZE: int = 26
_DEFAULT_BIGRAM_WEIGHT: float = 0.2
_IMPROVEMENT_EPSILON: float = 1e-9
_DETECT_RESTARTS: int = 8
_DETECT_ITERATIONS: int = 2000


def load_reference(lang: str) -> dict[str, Any]:
    """Memuat data referensi bahasa melalui modul src.reference."""
    if _reference_loader is None:
        from src.reference import load_reference as loader

        return loader(lang)
    return _reference_loader(lang)


def _key_to_inverse(key: str) -> list[int]:
    """Mengonversi kunci (plain -> cipher) menjadi tabel invers (cipher_idx -> plain_idx)."""
    inv = [0] * _ALPHABET_SIZE
    for plain_idx, cipher_ch in enumerate(key):
        inv[ord(cipher_ch) - 65] = plain_idx
    return inv


def _inverse_to_key(inv: list[int]) -> str:
    """Mengonversi tabel invers (cipher_idx -> plain_idx) kembali ke kunci 26 huruf."""
    key_chars = [""] * _ALPHABET_SIZE
    for cipher_idx, plain_idx in enumerate(inv):
        key_chars[plain_idx] = ALPHABET[cipher_idx]
    return "".join(key_chars)


def _build_scoring_arrays(
    ref: dict[str, Any], bigram_weight: float
) -> tuple[list[float], list[float]]:
    """Membangun tabel array datar bigram (berbobot) dan trigram untuk evaluasi cepat."""
    bigram_floor = float(ref["bigram_floor"]) * bigram_weight
    bigram_arr = [bigram_floor] * (_ALPHABET_SIZE * _ALPHABET_SIZE)
    for bg, val in ref["bigram"].items():
        if len(bg) == 2:
            c1 = ord(bg[0]) - 65
            c2 = ord(bg[1]) - 65
            if 0 <= c1 < _ALPHABET_SIZE and 0 <= c2 < _ALPHABET_SIZE:
                bigram_arr[c1 * _ALPHABET_SIZE + c2] = float(val) * bigram_weight

    trigram_floor = float(ref["trigram_floor"])
    trigram_arr = [trigram_floor] * (_ALPHABET_SIZE * _ALPHABET_SIZE * _ALPHABET_SIZE)
    for tg, val in ref["trigram"].items():
        if len(tg) == 3:
            c1 = ord(tg[0]) - 65
            c2 = ord(tg[1]) - 65
            c3 = ord(tg[2]) - 65
            if (
                0 <= c1 < _ALPHABET_SIZE
                and 0 <= c2 < _ALPHABET_SIZE
                and 0 <= c3 < _ALPHABET_SIZE
            ):
                trigram_arr[(c1 * _ALPHABET_SIZE + c2) * _ALPHABET_SIZE + c3] = float(
                    val
                )

    return bigram_arr, trigram_arr


def _index_cipher_ngrams(
    cleaned: str,
) -> tuple[
    list[tuple[int, int, int]],
    list[tuple[int, int, int, int]],
    list[list[tuple[int, int, int]]],
    list[list[tuple[int, int, int, int]]],
    set[int],
]:
    """Mengindeks bigram & trigram unik ciphertext serta daftar adjacensi per huruf."""
    indices = [ord(ch) - 65 for ch in cleaned]
    present = set(indices)

    bi_counts: Counter[tuple[int, int]] = Counter(pairwise(indices))
    tri_counts: Counter[tuple[int, int, int]] = Counter(
        zip(indices, indices[1:], indices[2:], strict=False)
    )

    unique_bi = [(c1, c2, cnt) for (c1, c2), cnt in bi_counts.items()]
    unique_tri = [(c1, c2, c3, cnt) for (c1, c2, c3), cnt in tri_counts.items()]

    bi_by_c: list[list[tuple[int, int, int]]] = [[] for _ in range(_ALPHABET_SIZE)]
    for item in unique_bi:
        c1, c2, _ = item
        bi_by_c[c1].append(item)
        if c2 != c1:
            bi_by_c[c2].append(item)

    tri_by_c: list[list[tuple[int, int, int, int]]] = [
        [] for _ in range(_ALPHABET_SIZE)
    ]
    for item in unique_tri:
        c1, c2, c3, _ = item
        tri_by_c[c1].append(item)
        if c2 != c1:
            tri_by_c[c2].append(item)
        if c3 != c1 and c3 != c2:
            tri_by_c[c3].append(item)

    return unique_bi, unique_tri, bi_by_c, tri_by_c, present


def _full_score(
    inv: list[int],
    unique_bi: list[tuple[int, int, int]],
    unique_tri: list[tuple[int, int, int, int]],
    bigram_arr: list[float],
    trigram_arr: list[float],
) -> float:
    """Menghitung skor penuh dari tabel invers menggunakan array n-gram datar."""
    total = 0.0
    for c1, c2, cnt in unique_bi:
        total += cnt * bigram_arr[inv[c1] * 26 + inv[c2]]
    for c1, c2, c3, cnt in unique_tri:
        total += cnt * trigram_arr[(inv[c1] * 26 + inv[c2]) * 26 + inv[c3]]
    return total


def _score_text_with_ref(text: str, ref: dict[str, Any], bigram_weight: float) -> float:
    """Menghitung skor log-probabilitas teks menggunakan kamus referensi yang sudah dimuat."""
    cleaned = clean_text(text)
    length = len(cleaned)
    if length < 2:
        return 0.0

    bigram_table: dict[str, float] = ref["bigram"]
    trigram_table: dict[str, float] = ref["trigram"]
    bigram_floor = float(ref["bigram_floor"])
    trigram_floor = float(ref["trigram_floor"])

    bigram_score = sum(
        bigram_table.get(cleaned[i : i + 2], bigram_floor) for i in range(length - 1)
    )
    trigram_score = sum(
        trigram_table.get(cleaned[i : i + 3], trigram_floor) for i in range(length - 2)
    )
    return trigram_score + bigram_weight * bigram_score


def _frequency_guess_with_unigram(
    ciphertext: str, ref_unigram: dict[str, float]
) -> str:
    """Menghasilkan tebakan kunci 26 huruf dari kamus frekuensi unigram referensi."""
    cleaned = clean_text(ciphertext)
    counts = Counter(cleaned)

    cipher_ranked = sorted(ALPHABET, key=lambda ch: (-counts[ch], ch))
    ref_ranked = sorted(ALPHABET, key=lambda ch: (-ref_unigram.get(ch, 0.0), ch))

    plain_to_cipher = dict(zip(ref_ranked, cipher_ranked, strict=True))
    return "".join(plain_to_cipher[ch] for ch in ALPHABET)


def score_text(
    text: str, lang: str, bigram_weight: float = _DEFAULT_BIGRAM_WEIGHT
) -> float:
    """Menghitung skor log-probabilitas teks berdasarkan model bigram & trigram referensi."""
    if bigram_weight < 0.0:
        raise ValueError("bigram_weight harus bernilai >= 0.0.")

    ref = load_reference(lang)
    return _score_text_with_ref(text, ref, bigram_weight)


def crack_caesar(ciphertext: str, lang: str) -> tuple[int, str]:
    """Memecahkan Caesar Cipher; mengembalikan (best_shift, plaintext)."""
    ref = load_reference(lang)
    if not clean_text(ciphertext):
        return 0, ciphertext

    ref_unigram: dict[str, float] = ref["unigram"]
    best_shift = 0
    best_plaintext = ciphertext
    best_chi = float("inf")

    for shift in range(_ALPHABET_SIZE):
        candidate = caesar_decrypt(ciphertext, shift)
        stat = chi_square(candidate, ref_unigram)
        if stat < best_chi:
            best_chi = stat
            best_shift = shift
            best_plaintext = candidate

    return best_shift, best_plaintext


def frequency_guess(ciphertext: str, lang: str) -> str:
    """Menghasilkan tebakan kunci 26 huruf berbasis urutan frekuensi unigram."""
    ref = load_reference(lang)
    return _frequency_guess_with_unigram(ciphertext, ref["unigram"])


def hill_climb(
    ciphertext: str,
    lang: str,
    restarts: int = 20,
    iterations: int = 3000,
    seed: int | None = None,
) -> tuple[str, str, float]:
    """Memecahkan substitusi acak via Hill Climbing; mengembalikan (best_key, plaintext, best_score)."""
    if restarts < 1:
        raise ValueError("restarts harus bernilai >= 1.")
    if iterations < 0:
        raise ValueError("iterations harus bernilai >= 0.")

    ref = load_reference(lang)
    base_key = _frequency_guess_with_unigram(ciphertext, ref["unigram"])
    cleaned = clean_text(ciphertext)
    if len(cleaned) < 2:
        plaintext = substitution_decrypt(ciphertext, base_key)
        return base_key, plaintext, 0.0

    bigram_arr, trigram_arr = _build_scoring_arrays(ref, _DEFAULT_BIGRAM_WEIGHT)
    unique_bi, unique_tri, bi_by_c, tri_by_c, present = _index_cipher_ngrams(cleaned)

    active_pairs = [
        (i, j)
        for i in range(_ALPHABET_SIZE)
        for j in range(i + 1, _ALPHABET_SIZE)
        if i in present or j in present
    ]

    rng = random.Random(seed)
    base_inv = _key_to_inverse(base_key)
    perturbed_restarts = min(4, max(0, restarts - 1) // 3)

    best_inv = base_inv[:]
    best_score = _full_score(best_inv, unique_bi, unique_tri, bigram_arr, trigram_arr)

    for restart_idx in range(restarts):
        if restart_idx == 0:
            inv = base_inv[:]
        elif restart_idx <= perturbed_restarts:
            inv = base_inv[:]
            swap_count = rng.randint(3, 6)
            for _ in range(swap_count):
                i, j = rng.sample(range(_ALPHABET_SIZE), 2)
                inv[i], inv[j] = inv[j], inv[i]
        else:
            inv = list(range(_ALPHABET_SIZE))
            rng.shuffle(inv)

        inv26 = [p * 26 for p in inv]
        inv676 = [p * 676 for p in inv]
        evals = 0

        while evals < iterations:
            improved = False
            pairs = active_pairs[:]
            rng.shuffle(pairs)

            for ca, cb in pairs:
                if evals >= iterations:
                    break
                evals += 1

                bi_a = bi_by_c[ca]
                bi_b = bi_by_c[cb]
                tri_a = tri_by_c[ca]
                tri_b = tri_by_c[cb]

                old_part = 0.0
                for c1, c2, cnt in bi_a:
                    old_part += cnt * bigram_arr[inv26[c1] + inv[c2]]
                for c1, c2, cnt in bi_b:
                    if c1 != ca and c2 != ca:
                        old_part += cnt * bigram_arr[inv26[c1] + inv[c2]]
                for c1, c2, c3, cnt in tri_a:
                    old_part += cnt * trigram_arr[inv676[c1] + inv26[c2] + inv[c3]]
                for c1, c2, c3, cnt in tri_b:
                    if c1 != ca and c2 != ca and c3 != ca:
                        old_part += cnt * trigram_arr[inv676[c1] + inv26[c2] + inv[c3]]

                inv[ca], inv[cb] = inv[cb], inv[ca]
                inv26[ca], inv26[cb] = inv26[cb], inv26[ca]
                inv676[ca], inv676[cb] = inv676[cb], inv676[ca]

                new_part = 0.0
                for c1, c2, cnt in bi_a:
                    new_part += cnt * bigram_arr[inv26[c1] + inv[c2]]
                for c1, c2, cnt in bi_b:
                    if c1 != ca and c2 != ca:
                        new_part += cnt * bigram_arr[inv26[c1] + inv[c2]]
                for c1, c2, c3, cnt in tri_a:
                    new_part += cnt * trigram_arr[inv676[c1] + inv26[c2] + inv[c3]]
                for c1, c2, c3, cnt in tri_b:
                    if c1 != ca and c2 != ca and c3 != ca:
                        new_part += cnt * trigram_arr[inv676[c1] + inv26[c2] + inv[c3]]

                if new_part - old_part > _IMPROVEMENT_EPSILON:
                    improved = True
                else:
                    inv[ca], inv[cb] = inv[cb], inv[ca]
                    inv26[ca], inv26[cb] = inv26[cb], inv26[ca]
                    inv676[ca], inv676[cb] = inv676[cb], inv676[ca]

            if not improved:
                break

        exact_score = _full_score(inv, unique_bi, unique_tri, bigram_arr, trigram_arr)
        if exact_score > best_score:
            best_score = exact_score
            best_inv = inv[:]

    best_key = _inverse_to_key(best_inv)
    plaintext = substitution_decrypt(ciphertext, best_key)
    final_score = _score_text_with_ref(plaintext, ref, _DEFAULT_BIGRAM_WEIGHT)
    return best_key, plaintext, final_score


def detect_language(ciphertext: str) -> str:
    """Mendeteksi bahasa ciphertext ('id' atau 'en') dengan membandingkan skor pemecahan."""
    _, _, score_id = hill_climb(
        ciphertext,
        "id",
        restarts=_DETECT_RESTARTS,
        iterations=_DETECT_ITERATIONS,
        seed=0,
    )
    _, _, score_en = hill_climb(
        ciphertext,
        "en",
        restarts=_DETECT_RESTARTS,
        iterations=_DETECT_ITERATIONS,
        seed=0,
    )
    return "id" if score_id >= score_en else "en"
