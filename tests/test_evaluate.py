"""Unit & integration test untuk pipeline evaluasi scripts/evaluate.py."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scripts import evaluate as ev
from src.analysis import clean_text
from src.cipher import caesar_encrypt
from src.cracker import crack_caesar


class TestCharacterAccuracy:
    def test_exact_partial_and_zero_accuracy(self) -> None:
        assert ev.character_accuracy("Halo Dunia!", "halo dunia.") == pytest.approx(
            100.0
        )
        assert ev.character_accuracy("AAAA", "AABB") == pytest.approx(50.0)
        assert ev.character_accuracy("ABCD", "WXYZ") == pytest.approx(0.0)
        assert ev.character_accuracy("123 !@#", "") == pytest.approx(100.0)

    def test_length_mismatch_raises(self) -> None:
        with pytest.raises(ValueError):
            ev.character_accuracy("ABC", "ABCD")


class TestDeriveSampleSeed:
    def test_deterministic_and_unique(self) -> None:
        s1 = ev.derive_sample_seed(42, "id", 100, 1)
        s2 = ev.derive_sample_seed(42, "id", 100, 1)
        s3 = ev.derive_sample_seed(42, "en", 100, 1)
        s4 = ev.derive_sample_seed(42, "id", 200, 1)
        s5 = ev.derive_sample_seed(42, "id", 100, 2)

        assert s1 == s2
        assert len({s1, s3, s4, s5}) == 4


class TestExtractHoldoutSamples:
    def test_extracts_exact_non_overlapping_samples(self, tmp_path: Path) -> None:
        lines = [f"Kalimat berita ke-{i}: " + ("abcdefghij" * 3) for i in range(1, 25)]
        holdout_file = tmp_path / "holdout_id.txt"
        holdout_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        samples = ev.extract_holdout_samples(
            holdout_file, lengths=[30, 50], n_samples=2
        )
        assert set(samples.keys()) == {30, 50}
        assert len(samples[30]) == 2
        assert len(samples[50]) == 2

        for length, items in samples.items():
            for text in items:
                assert len(clean_text(text)) == length

        # Pastikan nomor kalimat antar sampel berbeda (non-overlapping)
        all_samples = samples[30] + samples[50]
        assert len(set(all_samples)) == 4

    def test_missing_or_insufficient_holdout_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            ev.extract_holdout_samples(tmp_path / "missing.txt", [50], 1)

        tiny = tmp_path / "tiny.txt"
        tiny.write_text("Kalimat sangat pendek.\n", encoding="utf-8")
        with pytest.raises(ValueError):
            ev.extract_holdout_samples(tiny, [500], 2)


class TestBuildSummaryAndPlot:
    def test_summary_exact_columns_and_stats(self) -> None:
        df = pd.DataFrame(
            [
                {
                    "lang": "id",
                    "length": 100,
                    "sample_id": 1,
                    "seed": 1,
                    "method": "frequency",
                    "accuracy": 20.0,
                    "seconds": 0.01,
                },
                {
                    "lang": "id",
                    "length": 100,
                    "sample_id": 2,
                    "seed": 2,
                    "method": "frequency",
                    "accuracy": 40.0,
                    "seconds": 0.03,
                },
                {
                    "lang": "id",
                    "length": 100,
                    "sample_id": 1,
                    "seed": 1,
                    "method": "hill_climb",
                    "accuracy": 90.0,
                    "seconds": 0.50,
                },
            ]
        )
        summary = ev.build_summary(df)
        assert list(summary.columns) == ev.SUMMARY_COLUMNS
        assert len(summary) == 2

        freq_row = summary[summary["method"] == "frequency"].iloc[0]
        hc_row = summary[summary["method"] == "hill_climb"].iloc[0]

        assert freq_row["mean_accuracy"] == pytest.approx(30.0)
        assert freq_row["std_accuracy"] == pytest.approx(14.14, abs=0.01)
        assert freq_row["mean_seconds"] == pytest.approx(0.02)
        assert hc_row["mean_accuracy"] == pytest.approx(90.0)
        assert hc_row["std_accuracy"] == pytest.approx(0.0)

    def test_plot_creates_valid_png(self, tmp_path: Path) -> None:
        summary = pd.DataFrame(
            [
                {
                    "lang": lang,
                    "length": length,
                    "method": method,
                    "mean_accuracy": 30.0 if method == "frequency" else 92.5,
                    "std_accuracy": 5.0,
                    "mean_seconds": 0.1,
                }
                for lang in ("id", "en")
                for length in (50, 100, 200)
                for method in ("frequency", "hill_climb")
            ]
        )
        png_path = tmp_path / "accuracy_vs_length.png"
        out = ev.plot_accuracy_vs_length(summary, png_path, n_samples=3)
        assert out == png_path
        assert png_path.is_file()
        assert png_path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


class TestEndToEndQuickEvaluation:
    def test_cli_quick_mode_is_deterministic_and_matches_contract(
        self, tmp_path: Path
    ) -> None:
        out_a = tmp_path / "run_a"
        out_b = tmp_path / "run_b"

        base_args = [
            "--quick",
            "--lengths",
            "50",
            "100",
            "--seed",
            "42",
            "--restarts",
            "2",
            "--iterations",
            "300",
        ]
        assert ev.main([*base_args, "--out-dir", str(out_a)]) == 0
        assert ev.main([*base_args, "--out-dir", str(out_b)]) == 0

        eval_a = pd.read_csv(out_a / "evaluation.csv")
        eval_b = pd.read_csv(out_b / "evaluation.csv")
        summary_a = pd.read_csv(out_a / "summary.csv")
        png_a = out_a / "accuracy_vs_length.png"

        assert list(eval_a.columns) == ev.EVALUATION_COLUMNS
        assert list(summary_a.columns) == ev.SUMMARY_COLUMNS
        # 2 bahasa x 2 panjang x 3 sampel (--quick) x 2 metode = 24 baris
        assert len(eval_a) == 24
        assert len(summary_a) == 8
        assert png_a.is_file() and png_a.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

        # Determinisme penuh untuk seed tetap (akurasi dan metadata identik)
        cols = ["lang", "length", "sample_id", "seed", "method", "accuracy"]
        pd.testing.assert_frame_equal(eval_a[cols], eval_b[cols])

    @pytest.mark.parametrize("lang", ["id", "en"])
    def test_ac1_caesar_100_percent_on_real_holdout_all_shifts(self, lang: str) -> None:
        holdout_path = Path("data/samples") / f"holdout_{lang}.txt"
        sample = ev.extract_holdout_samples(holdout_path, lengths=[200], n_samples=1)[
            200
        ][0]
        assert len(clean_text(sample)) == 200
        for shift in range(26):
            ciphertext = caesar_encrypt(sample, shift)
            found_shift, plaintext = crack_caesar(ciphertext, lang)
            assert found_shift == shift
            assert plaintext == sample
