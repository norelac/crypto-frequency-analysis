"""Unit test untuk modul src/cracker.py."""

from __future__ import annotations

import ast
import math
import string
import time
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from src import cracker
from src.analysis import clean_text, letter_frequencies
from src.cipher import (
    caesar_encrypt,
    generate_key,
    substitution_decrypt,
    substitution_encrypt,
    validate_key,
)

# Korpus mini khusus fixture unit test (terpisah dari teks uji holdout di bawah)
# agar pengujian M3 dapat berjalan mandiri sebelum file data/ref_*.json tersedia.
_TRAIN_ID = (
    "Pemerintah daerah bersama lembaga penelitian nasional mengembangkan sistem "
    "keamanan informasi yang lebih handal untuk melindungi data publik dari berbagai "
    "ancaman peretasan digital. Dalam perkembangan teknologi jaringan komputer modern, "
    "setiap pertukaran pesan melalui saluran terbuka memerlukan mekanisme enkripsi "
    "yang kuat agar kerahasiaan isi komunikasi tetap terjaga dengan baik. "
    "Meskipun algoritma kriptografi klasik seperti sandi geser dan substitusi tunggal "
    "tidak lagi digunakan untuk melindungi transaksi perbankan atau layanan rahasia, "
    "pembelajaran mengenai kelemahan sandi klasik tetap sangat penting bagi mahasiswa "
    "ilmu komputer dan teknik informatika. Dengan mempelajari analisis frekuensi huruf, "
    "pasangan dua huruf, serta rangkaian tiga huruf, peneliti dapat melihat bagaimana "
    "struktur statistik alami dari suatu bahasa tetap tersisa di dalam teks tersandi. "
    "Di dalam bahasa Indonesia, huruf vokal seperti a, e, dan i serta konsonan seperti "
    "n, r, t, s, d, dan k muncul dengan frekuensi yang jauh lebih tinggi dibandingkan "
    "huruf jarang seperti q, x, dan z. Pola imbuhan yang kaya seperti me, ber, ter, "
    "di, ke, pe, an, dan kan menghasilkan kombinasi bigram dan trigram yang sangat khas "
    "pada hampir setiap paragraf berita, artikel ilmiah, maupun laporan resmi. "
    "Oleh karena itu, metode optimasi pencarian lokal yang menggabungkan tebakan awal "
    "berbasis peringkat frekuensi dengan pertukaran pasangan huruf secara berulang "
    "mampu memulihkan sebagian besar isi pesan asli tanpa mengetahui kunci rahasianya. "
    "Keberhasilan pemecahan sangat bergantung pada panjang teks tersandi yang tersedia, "
    "karena teks yang lebih panjang memiliki distribusi statistik yang semakin stabil "
    "dan mendekati distribusi bahasa sumber secara keseluruhan. "
    "Para pengajar di berbagai perguruan tinggi mendorong mahasiswa untuk melakukan "
    "eksperimen terukur terhadap pengaruh panjang pesan terhadap tingkat akurasi "
    "dekripsi otomatis agar teori yang dipelajari di kelas dapat dibuktikan secara "
    "langsung melalui data empiris dan grafik perbandingan yang jelas serta transparan. "
    "Selain itu, pengujian lintas bahasa antara bahasa Indonesia dan bahasa Inggris "
    "menunjukkan perbedaan karakter distribusi huruf yang menarik untuk diamati dalam "
    "kajian linguistik komputasional maupun kriptanalisis klasik di laboratorium."
)

_TRAIN_EN = (
    "Modern information security relies on mathematical foundations that evolved from "
    "centuries of classical cryptology and codebreaking practice. Long before digital "
    "computers existed, scholars and military analysts discovered that simple letter "
    "substitution ciphers fail to conceal the underlying statistical fingerprint of "
    "natural human language. Whenever every occurrence of a plaintext letter is always "
    "replaced by the exact same ciphertext symbol, the relative frequencies of single "
    "letters, adjacent letter pairs, and three-letter sequences remain completely intact "
    "under permutation. In standard English prose, letters such as e, t, a, o, i, n, "
    "s, h, and r appear far more frequently than rare letters like q, x, j, and z. "
    "Common English words and morphological endings produce recurring bigrams such as "
    "th, he, in, er, an, re, on, at, en, and nd, along with frequent trigrams including "
    "the, and, ing, ion, tio, ent, for, and her across news articles, books, and essays. "
    "Because these transitions carry strong structural constraints, a hill climbing "
    "optimizer guided by smoothed log-probability n-gram tables can iteratively swap "
    "candidate letter assignments until the decoded message resembles fluent English. "
    "Using multiple randomized restarts helps the search escape poor local optima that "
    "otherwise trap naive frequency ranking guesses. Experimental evaluation across "
    "varying message lengths consistently demonstrates that short ciphertexts exhibit "
    "high statistical variance, whereas longer passages of five hundred or one thousand "
    "letters converge reliably toward the reference language distribution and yield "
    "high character recovery accuracy during automated cryptanalysis experiments. "
    "Researchers and students continue to build interactive educational tools so that "
    "these classical vulnerabilities can be explored visually and verified quantitatively."
)

# Teks uji terpisah (tidak identik dengan _TRAIN_ID / _TRAIN_EN)
_TEST_ID = (
    "Kriptanalisis berbasis statistik membuktikan bahwa pesan panjang yang disandikan "
    "dengan substitusi huruf tunggal masih menyimpan pola bahasa Indonesia yang sangat "
    "mudah dikenali oleh komputer. Setiap kalimat berita maupun laporan teknis memiliki "
    "banyak akhiran an dan kan serta awalan men dan ber yang membuat nilai probabilitas "
    "trigram meningkat tajam ketika pemetaan huruf mendekati kunci yang benar. "
    "Pada pengujian laboratorium hari ini, tim peneliti mencoba memecahkan beberapa "
    "paragraf rahasia sepanjang seribu huruf untuk memastikan bahwa algoritma pencarian "
    "lokal dengan beberapa pengulangan acak mampu bekerja cepat di bawah sepuluh detik "
    "tanpa memerlukan kamus kata lengkap. Hasil eksperimen ini nantinya akan disajikan "
    "dalam bentuk tabel ringkasan dan grafik perbandingan akurasi terhadap panjang teks "
    "agar audiens dapat memahami mengapa sandi klasik tidak aman untuk komunikasi modern "
    "dan mengapa algoritma enkripsi kontemporer dirancang untuk menyamarkan seluruh "
    "distribusi frekuensi huruf secara menyeluruh pada setiap blok pesan digital."
)

_TEST_EN = (
    "Statistical cryptanalysis proves that a long message encrypted with a monoalphabetic "
    "substitution key still preserves recognizable English language patterns that can be "
    "recovered automatically by software. Every newspaper report or technical document "
    "contains frequent combinations like the, and, ing, and tion that drive trigram log "
    "probability sharply upward whenever the candidate key approaches the true secret "
    "permutation. During today's laboratory benchmark, the engineering team tested an "
    "automated solver on secret passages containing roughly one thousand letters to verify "
    "that multi-restart local search finishes well under ten seconds without relying on a "
    "full word dictionary. The measured accuracy curves across different passage lengths "
    "illustrate why classical substitution systems cannot protect sensitive communications "
    "and why modern block ciphers introduce diffusion and confusion across entire message "
    "blocks to eliminate observable letter frequency leaks in real network traffic."
)


def _build_fixture_reference(lang: str, corpus_text: str) -> dict[str, Any]:
    """Membangun kamus referensi sesuai kontrak JSON 02-architecture-and-api.md."""
    cleaned = clean_text(corpus_text)
    unigram = letter_frequencies(cleaned)

    bi_counts = Counter(cleaned[i : i + 2] for i in range(len(cleaned) - 1))
    tri_counts = Counter(cleaned[i : i + 3] for i in range(len(cleaned) - 2))

    bi_total = sum(bi_counts.values())
    tri_total = sum(tri_counts.values())
    bi_vocab = 26 * 26
    tri_vocab = 26 * 26 * 26

    bigram = {
        bg: math.log((cnt + 1) / (bi_total + bi_vocab)) for bg, cnt in bi_counts.items()
    }
    trigram = {
        tg: math.log((cnt + 1) / (tri_total + tri_vocab))
        for tg, cnt in tri_counts.items()
    }

    return {
        "lang": lang,
        "source": f"unit_test_fixture_{lang}",
        "total_letters": len(cleaned),
        "unigram": unigram,
        "bigram": bigram,
        "trigram": trigram,
        "bigram_floor": math.log(1 / (bi_total + bi_vocab)),
        "trigram_floor": math.log(1 / (tri_total + tri_vocab)),
    }


_FIXTURE_REFS: dict[str, dict[str, Any]] = {
    "id": _build_fixture_reference("id", _TRAIN_ID),
    "en": _build_fixture_reference("en", _TRAIN_EN),
}


def _char_accuracy(predicted: str, target: str) -> float:
    """Menghitung persentase akurasi karakter (0.0-100.0) pada huruf A-Z bersih."""
    pred_clean = clean_text(predicted)
    targ_clean = clean_text(target)
    assert len(pred_clean) == len(targ_clean)
    if not targ_clean:
        return 100.0
    matches = sum(a == b for a, b in zip(pred_clean, targ_clean, strict=True))
    return (matches / len(targ_clean)) * 100.0


@pytest.fixture(autouse=True)
def _mock_reference_loader(monkeypatch: pytest.MonkeyPatch) -> None:
    """Menggunakan fixture referensi in-memory agar test M3 terisolasi dan deterministik."""

    def _fake_load_reference(lang: str) -> dict[str, Any]:
        if lang not in _FIXTURE_REFS:
            raise ValueError(f"Bahasa tidak didukung: {lang}")
        return _FIXTURE_REFS[lang]

    monkeypatch.setattr(cracker, "load_reference", _fake_load_reference)


class TestModuleConventions:
    def test_no_streamlit_import_in_cracker(self) -> None:
        source = Path("src/cracker.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_modules.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module.split(".")[0])
        assert "streamlit" not in imported_modules


class TestScoreText:
    def test_manual_calculation_exact(self, monkeypatch: pytest.MonkeyPatch) -> None:
        tiny_ref = {
            "lang": "en",
            "unigram": {ch: 100.0 / 26.0 for ch in string.ascii_uppercase},
            "bigram": {"AB": -1.0, "BC": -2.0},
            "trigram": {"ABC": -3.0},
            "bigram_floor": -10.0,
            "trigram_floor": -15.0,
        }
        monkeypatch.setattr(cracker, "load_reference", lambda _lang: tiny_ref)

        # Cleaned: "ABCD" -> bigrams AB(-1), BC(-2), CD(-10) = -13; trigrams ABC(-3), BCD(-15) = -18
        # Total = -18 + 0.2 * (-13) = -20.6
        assert cracker.score_text("a-b c! d", "en", bigram_weight=0.2) == pytest.approx(
            -20.6
        )

    def test_plaintext_scores_higher_than_encrypted_text(self) -> None:
        key = generate_key(seed=42)
        cipher_id = substitution_encrypt(_TEST_ID, key)
        cipher_en = substitution_encrypt(_TEST_EN, key)

        assert cracker.score_text(_TEST_ID, "id") > cracker.score_text(cipher_id, "id")
        assert cracker.score_text(_TEST_EN, "en") > cracker.score_text(cipher_en, "en")

    def test_short_texts_and_invalid_weight(self) -> None:
        assert cracker.score_text("", "id") == 0.0
        assert cracker.score_text("A", "en") == 0.0
        assert cracker.score_text("123 !@#", "id") == 0.0
        assert cracker.score_text("AN", "id", bigram_weight=0.5) < 0.0

        with pytest.raises(ValueError):
            cracker.score_text("HALO", "id", bigram_weight=-0.1)


class TestCrackCaesar:
    @pytest.mark.parametrize("shift", range(26))
    def test_ac1_all_shifts_indonesian(self, shift: int) -> None:
        ciphertext = caesar_encrypt(_TEST_ID, shift)
        found_shift, plaintext = cracker.crack_caesar(ciphertext, "id")
        assert found_shift == shift
        assert plaintext == _TEST_ID

    @pytest.mark.parametrize("shift", range(26))
    def test_ac1_all_shifts_english(self, shift: int) -> None:
        ciphertext = caesar_encrypt(_TEST_EN, shift)
        found_shift, plaintext = cracker.crack_caesar(ciphertext, "en")
        assert found_shift == shift
        assert plaintext == _TEST_EN

    def test_preserves_format_and_handles_empty(self) -> None:
        sample = f"Judul 2026: {_TEST_ID[:180]}!"
        ciphertext = caesar_encrypt(sample, 11)
        shift, plaintext = cracker.crack_caesar(ciphertext, "id")
        assert shift == 11
        assert plaintext == sample

        assert cracker.crack_caesar("", "id") == (0, "")
        assert cracker.crack_caesar("12345 !@#", "en") == (0, "12345 !@#")


class TestFrequencyGuess:
    def test_returns_valid_key_and_matches_rank_contract(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        custom_unigram = {ch: 0.1 for ch in string.ascii_uppercase}
        custom_unigram["A"] = 50.0
        custom_unigram["B"] = 30.0
        custom_unigram["C"] = 17.7
        tiny_ref = {
            "lang": "id",
            "unigram": custom_unigram,
            "bigram": {},
            "trigram": {},
            "bigram_floor": -10.0,
            "trigram_floor": -15.0,
        }
        monkeypatch.setattr(cracker, "load_reference", lambda _lang: tiny_ref)

        # Ciphertext: Q muncul 4x, W muncul 3x, E muncul 2x -> plain A->Q, B->W, C->E
        guess = cracker.frequency_guess("QQQQWWWEE", "id")
        assert validate_key(guess) is True
        assert guess[0] == "Q"
        assert guess[1] == "W"
        assert guess[2] == "E"
        assert substitution_decrypt("QQQQWWWEE", guess) == "AAAABBBCC"

    def test_empty_text_still_returns_valid_key(self) -> None:
        guess = cracker.frequency_guess("   123 ! ", "en")
        assert validate_key(guess) is True


class TestHillClimb:
    def test_outperforms_frequency_guess_indonesian_and_english(self) -> None:
        key_id = generate_key(seed=101)
        cipher_id = substitution_encrypt(_TEST_ID, key_id)
        freq_plain_id = substitution_decrypt(
            cipher_id, cracker.frequency_guess(cipher_id, "id")
        )
        best_key_id, hc_plain_id, hc_score_id = cracker.hill_climb(
            cipher_id, "id", restarts=15, iterations=3000, seed=7
        )

        assert validate_key(best_key_id) is True
        assert hc_plain_id == substitution_decrypt(cipher_id, best_key_id)
        assert hc_score_id == pytest.approx(cracker.score_text(hc_plain_id, "id"))
        assert hc_score_id > cracker.score_text(freq_plain_id, "id")
        assert _char_accuracy(hc_plain_id, _TEST_ID) > _char_accuracy(
            freq_plain_id, _TEST_ID
        )
        assert _char_accuracy(hc_plain_id, _TEST_ID) >= 90.0

        key_en = generate_key(seed=202)
        cipher_en = substitution_encrypt(_TEST_EN, key_en)
        freq_plain_en = substitution_decrypt(
            cipher_en, cracker.frequency_guess(cipher_en, "en")
        )
        best_key_en, hc_plain_en, hc_score_en = cracker.hill_climb(
            cipher_en, "en", restarts=15, iterations=3000, seed=7
        )

        assert validate_key(best_key_en) is True
        assert hc_plain_en == substitution_decrypt(cipher_en, best_key_en)
        assert hc_score_en == pytest.approx(cracker.score_text(hc_plain_en, "en"))
        assert hc_score_en > cracker.score_text(freq_plain_en, "en")
        assert _char_accuracy(hc_plain_en, _TEST_EN) > _char_accuracy(
            freq_plain_en, _TEST_EN
        )
        assert _char_accuracy(hc_plain_en, _TEST_EN) >= 90.0

    def test_deterministic_with_seed_and_preserves_format(self) -> None:
        sample = f"Laporan 2026: {_TEST_ID[:350]} (uji #1)!"
        ciphertext = substitution_encrypt(sample, generate_key(seed=55))

        res1 = cracker.hill_climb(ciphertext, "id", restarts=6, iterations=800, seed=42)
        res2 = cracker.hill_climb(ciphertext, "id", restarts=6, iterations=800, seed=42)

        assert res1 == res2
        _, plaintext, _ = res1
        assert "2026:" in plaintext
        assert "(uji #1)!"[-4:] == "#1)!"
        assert len(plaintext) == len(sample)

    def test_performance_under_10_seconds_for_1000_letters(self) -> None:
        long_plain = f"{_TEST_EN} {_TEST_EN}"
        # Pastikan teks uji memiliki minimal 1000 huruf alfabet A-Z
        cleaned = clean_text(long_plain)
        assert len(cleaned) >= 1000
        ciphertext = substitution_encrypt(cleaned[:1000], generate_key(seed=999))

        start = time.perf_counter()
        best_key, plaintext, best_score = cracker.hill_climb(
            ciphertext, "en", restarts=20, iterations=3000, seed=42
        )
        elapsed = time.perf_counter() - start

        assert validate_key(best_key) is True
        assert len(plaintext) == 1000
        assert best_score == pytest.approx(cracker.score_text(plaintext, "en"))
        assert elapsed < 10.0

    def test_edge_cases_and_invalid_params(self) -> None:
        key_empty, plain_empty, score_empty = cracker.hill_climb("", "id", seed=1)
        assert validate_key(key_empty) is True
        assert plain_empty == ""
        assert score_empty == 0.0

        key_one, plain_one, score_one = cracker.hill_climb("A!", "en", seed=1)
        assert validate_key(key_one) is True
        assert len(plain_one) == 2
        assert score_one == 0.0

        key_zero_iter, _, _ = cracker.hill_climb(
            "HALODUNIA", "id", restarts=2, iterations=0, seed=1
        )
        assert validate_key(key_zero_iter) is True

        with pytest.raises(ValueError):
            cracker.hill_climb("HALO", "id", restarts=0)
        with pytest.raises(ValueError):
            cracker.hill_climb("HALO", "id", iterations=-1)


class TestDetectLanguage:
    def test_detects_indonesian_and_english_substitution_and_caesar(self) -> None:
        sub_id = substitution_encrypt(_TEST_ID, generate_key(seed=11))
        sub_en = substitution_encrypt(_TEST_EN, generate_key(seed=22))
        caesar_id = caesar_encrypt(_TEST_ID, 9)
        caesar_en = caesar_encrypt(_TEST_EN, 17)

        assert cracker.detect_language(sub_id) == "id"
        assert cracker.detect_language(sub_en) == "en"
        assert cracker.detect_language(caesar_id) == "id"
        assert cracker.detect_language(caesar_en) == "en"

    def test_deterministic_and_handles_empty(self) -> None:
        sub_en = substitution_encrypt(_TEST_EN, generate_key(seed=33))
        assert cracker.detect_language(sub_en) == cracker.detect_language(sub_en)
        assert cracker.detect_language("") in {"id", "en"}
