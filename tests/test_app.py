"""Unit test untuk helper UI dan pemetaan manual pada src/app.py."""

from __future__ import annotations

import string
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.figure
import matplotlib.pyplot as plt
import pytest

from src import app
from src.cipher import (
    caesar_encrypt,
    generate_key,
    substitution_decrypt,
    substitution_encrypt,
    validate_key,
)


class TestMappingHelpers:
    def test_empty_mapping_has_all_26_letters_blank(self) -> None:
        mapping = app.empty_mapping()
        assert list(mapping.keys()) == list(string.ascii_uppercase)
        assert all(val == "" for val in mapping.values())

    def test_caesar_shift_to_key_matches_caesar_encrypt(self) -> None:
        key = app.caesar_shift_to_key(7)
        assert validate_key(key) is True
        sample = "Halo Dunia 2026!"
        assert substitution_encrypt(sample, key) == caesar_encrypt(sample, 7)

    def test_key_and_cipher_mapping_round_trip(self) -> None:
        key = generate_key(seed=42)
        mapping = app.key_to_cipher_mapping(key)

        assert mapping[key[0]] == "A"
        assert app.cipher_mapping_to_key(mapping) == key

        with pytest.raises(ValueError):
            app.key_to_cipher_mapping("INVALID")

    def test_cipher_mapping_to_key_returns_none_when_incomplete_or_colliding(
        self,
    ) -> None:
        incomplete = app.key_to_cipher_mapping(generate_key(seed=10))
        incomplete["A"] = ""
        assert app.cipher_mapping_to_key(incomplete) is None

        colliding = app.key_to_cipher_mapping(generate_key(seed=10))
        colliding["A"] = colliding["B"]
        assert app.cipher_mapping_to_key(colliding) is None


class TestCollisionAndSwap:
    def test_find_mapping_collisions_ignores_empty_and_flags_duplicates(self) -> None:
        mapping = app.empty_mapping()
        assert app.find_mapping_collisions(mapping) == {}

        mapping["Q"] = "A"
        mapping["W"] = "A"
        mapping["Z"] = "B"
        mapping["X"] = "B"
        assert app.find_mapping_collisions(mapping) == {
            "A": ["Q", "W"],
            "B": ["X", "Z"],
        }

    def test_swap_cipher_mappings_is_pure_and_swaps_targets(self) -> None:
        original = app.empty_mapping()
        original["Q"] = "A"
        original["W"] = "E"

        swapped = app.swap_cipher_mappings(original, "q", "w")
        assert swapped["Q"] == "E"
        assert swapped["W"] == "A"
        assert original["Q"] == "A"

        with pytest.raises(ValueError):
            app.swap_cipher_mappings(original, "1", "A")


class TestApplyMappingAndCoverage:
    def test_apply_cipher_mapping_matches_substitution_decrypt_and_preserves_format(
        self,
    ) -> None:
        key = generate_key(seed=77)
        plaintext = "Kriptografi 2026: Uji Coba!"
        ciphertext = substitution_encrypt(plaintext, key)
        mapping = app.key_to_cipher_mapping(key)

        assert app.apply_cipher_mapping(ciphertext, mapping) == plaintext
        assert app.apply_cipher_mapping(ciphertext, mapping) == substitution_decrypt(
            ciphertext, key
        )

    def test_apply_cipher_mapping_with_unmapped_placeholder(self) -> None:
        mapping = app.empty_mapping()
        mapping["X"] = "H"
        result_keep = app.apply_cipher_mapping("Xy!", mapping)
        result_masked = app.apply_cipher_mapping(
            "Xy!", mapping, unmapped_placeholder="_"
        )
        assert result_keep == "Hy!"
        assert result_masked == "H_!"

    def test_mapping_coverage_counts_active_and_total(self) -> None:
        mapping = app.empty_mapping()
        mapping["A"] = "E"
        mapping["Z"] = "Q"
        mapped_present, total_present, mapped_all = app.mapping_coverage(
            "A-B-A!", mapping
        )
        assert mapped_present == 1
        assert total_present == 2
        assert mapped_all == 2


class TestDataAndChartHelpers:
    def test_load_holdout_sample_deterministic_and_fallback(
        self, tmp_path: Path
    ) -> None:
        assert (
            app.load_holdout_sample("id", samples_dir=tmp_path)
            == app.DEMO_SAMPLES["id"]
        )

        holdout = tmp_path / "holdout_en.txt"
        holdout.write_text("Line one.\nLine two.\nLine three.\n", encoding="utf-8")
        sample1 = app.load_holdout_sample(
            "en", num_sentences=2, seed=5, samples_dir=tmp_path
        )
        sample2 = app.load_holdout_sample(
            "en", num_sentences=2, seed=5, samples_dir=tmp_path
        )
        assert sample1 == sample2
        assert len(sample1.splitlines()) == 1
        assert "Line" in sample1

    def test_build_frequency_chart_returns_figure(self) -> None:
        cipher_freqs = {ch: 100.0 / 26.0 for ch in string.ascii_uppercase}
        ref_unigram = {ch: 100.0 / 26.0 for ch in string.ascii_uppercase}
        fig = app.build_frequency_chart(cipher_freqs, ref_unigram, "id")
        try:
            assert isinstance(fig, matplotlib.figure.Figure)
            assert len(fig.axes) == 1
        finally:
            plt.close(fig)

    def test_build_frequency_chart_sorted_mirror_mode(self) -> None:
        cipher_freqs = {ch: 0.0 for ch in string.ascii_uppercase}
        cipher_freqs["Q"] = 50.0
        cipher_freqs["Z"] = 30.0
        cipher_freqs["M"] = 20.0

        ref_unigram = {ch: 0.0 for ch in string.ascii_uppercase}
        ref_unigram["A"] = 45.0
        ref_unigram["N"] = 35.0
        ref_unigram["E"] = 20.0

        fig = app.build_frequency_chart(
            cipher_freqs, ref_unigram, "id", sort_by_freq=True
        )
        try:
            assert isinstance(fig, matplotlib.figure.Figure)
            assert len(fig.axes) == 2
            top_labels = [tick.get_text() for tick in fig.axes[0].get_xticklabels()]
            bottom_labels = [tick.get_text() for tick in fig.axes[1].get_xticklabels()]
            assert top_labels[:3] == ["Q", "Z", "M"]
            assert bottom_labels[:3] == ["A", "N", "E"]
            assert bool(fig.axes[1].yaxis_inverted()) is True
        finally:
            plt.close(fig)

    def test_build_frequency_chart_sorted_zero_freqs_deterministic(self) -> None:
        zeros = {ch: 0.0 for ch in string.ascii_uppercase}
        fig = app.build_frequency_chart(zeros, zeros, "en", sort_by_freq=True)
        try:
            assert len(fig.axes) == 2
            top_labels = [tick.get_text() for tick in fig.axes[0].get_xticklabels()]
            bottom_labels = [tick.get_text() for tick in fig.axes[1].get_xticklabels()]
            assert top_labels == list(string.ascii_uppercase)
            assert bottom_labels == list(string.ascii_uppercase)
        finally:
            plt.close(fig)

    def test_evaluation_loaders_handle_missing_invalid_and_valid(
        self, tmp_path: Path
    ) -> None:
        assert app.load_evaluation_summary(tmp_path) is None
        assert app.evaluation_plot_path(tmp_path) is None

        (tmp_path / "summary.csv").write_text("bad_col\n1\n", encoding="utf-8")
        assert app.load_evaluation_summary(tmp_path) is None

        (tmp_path / "summary.csv").write_text(
            "lang,length,method,mean_accuracy,std_accuracy,mean_seconds\n"
            "id,500,hill_climb,95.5,2.1,1.2\n",
            encoding="utf-8",
        )
        (tmp_path / "accuracy_vs_length.png").write_bytes(b"png")

        df = app.load_evaluation_summary(tmp_path)
        assert df is not None
        assert len(df) == 1
        assert float(df.iloc[0]["mean_accuracy"]) == pytest.approx(95.5)
        assert app.evaluation_plot_path(tmp_path) == tmp_path / "accuracy_vs_length.png"


class TestStreamlitAppSmoke:
    def test_app_renders_all_tabs_and_crack_editor_flow(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_path = Path(__file__).resolve().parent.parent / "src" / "app.py"
        at = AppTest.from_file(app_path, default_timeout=20)
        at.run()
        assert len(at.exception) == 0
        assert len(at.title) == 1
        assert len(at.subheader) == 4

        # Jalankan pemecahan otomatis (Caesar cepat) lalu terapkan ke editor manual
        method_box = next(
            box for box in at.selectbox if box.label == "Metode Pemecahan Otomatis"
        )
        method_box.select("Caesar Cipher").run()

        crack_btn = next(btn for btn in at.button if btn.label == "Pecahkan Otomatis")
        crack_btn.click().run()
        assert len(at.exception) == 0

        apply_btn = next(
            btn for btn in at.button if btn.label == "Terapkan Tebakan Otomatis"
        )
        apply_btn.click().run()
        assert len(at.exception) == 0
        assert any(val != "" for val in at.session_state["manual_mapping"].values())

        swap_btn = next(btn for btn in at.button if btn.label == "Tukar Dua Huruf")
        swap_btn.click().run()
        assert len(at.exception) == 0

        reset_btn = next(btn for btn in at.button if btn.label == "Reset")
        reset_btn.click().run()
        assert len(at.exception) == 0
        assert all(val == "" for val in at.session_state["manual_mapping"].values())

    def test_sending_new_ciphertext_clears_stale_auto_crack_state(self) -> None:
        from streamlit.testing.v1 import AppTest

        app_path = Path(__file__).resolve().parent.parent / "src" / "app.py"
        at = AppTest.from_file(app_path, default_timeout=20)
        at.run()
        assert len(at.exception) == 0

        # Pastikan seluruh 26 widget selectbox editor manual ter-render pada layout 4x7
        selectbox_labels = {box.label for box in at.selectbox}
        for ch in string.ascii_uppercase:
            assert f"Pemetaan {ch}" in selectbox_labels

        method_box = next(
            box for box in at.selectbox if box.label == "Metode Pemecahan Otomatis"
        )
        method_box.select("Caesar Cipher").run()

        crack_btn = next(btn for btn in at.button if btn.label == "Pecahkan Otomatis")
        crack_btn.click().run()
        assert at.session_state["last_auto_result"] is not None
        assert at.session_state["last_auto_key"] != ""

        send_tab1_btn = next(
            btn
            for btn in at.button
            if btn.label == "Kirim Ciphertext ke Tab Analisis & Pecahkan →"
        )
        send_tab1_btn.click().run()
        assert len(at.exception) == 0
        assert at.session_state["last_auto_result"] is None
        assert at.session_state["last_auto_key"] == ""

        # Uji juga tombol kirim dari Tab 2 ("Kirim ke Tab Pecahkan →")
        crack_btn = next(btn for btn in at.button if btn.label == "Pecahkan Otomatis")
        crack_btn.click().run()
        assert at.session_state["last_auto_result"] is not None

        send_tab2_btn = next(
            btn for btn in at.button if btn.label == "Kirim ke Tab Pecahkan →"
        )
        send_tab2_btn.click().run()
        assert len(at.exception) == 0
        assert at.session_state["last_auto_result"] is None
        assert at.session_state["last_auto_key"] == ""
