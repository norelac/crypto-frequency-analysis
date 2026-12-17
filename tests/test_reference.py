"""Unit test untuk modul src/reference.py dan scripts/build_reference.py."""

from __future__ import annotations

import ast
import json
import math
import string
from pathlib import Path
from typing import Any

import pytest

from scripts import build_reference as br
from src import reference


def _make_valid_reference(lang: str = "id") -> dict[str, Any]:
    """Membuat dictionary referensi minimal yang valid untuk pengujian."""
    unigram = {ch: 0.0 for ch in string.ascii_uppercase}
    unigram["A"] = 50.0
    unigram["B"] = 50.0
    return {
        "lang": lang,
        "source": "synthetic_test",
        "total_letters": 100,
        "unigram": unigram,
        "bigram": {"AB": -1.5, "BA": -2.0},
        "trigram": {"ABA": -3.0},
        "bigram_floor": -6.5,
        "trigram_floor": -9.8,
    }


class TestModuleConventions:
    def test_no_streamlit_import_in_reference(self) -> None:
        source = Path("src/reference.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_modules.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_modules.add(node.module.split(".")[0])
        assert "streamlit" not in imported_modules


class TestReferencePath:
    def test_returns_expected_paths(self) -> None:
        path_id = reference.reference_path("id")
        path_en = reference.reference_path("en")
        assert path_id.name == "ref_id.json"
        assert path_id.parent.name == "data"
        assert path_en.name == "ref_en.json"
        assert path_en.parent.name == "data"

    @pytest.mark.parametrize("bad_lang", ["", "ID", "en ", "fr", "jv"])
    def test_invalid_lang_raises_value_error(self, bad_lang: str) -> None:
        with pytest.raises(ValueError):
            reference.reference_path(bad_lang)


class TestValidateReference:
    def test_accepts_valid_reference(self) -> None:
        reference.validate_reference(_make_valid_reference("id"))
        reference.validate_reference(_make_valid_reference("en"))

    @pytest.mark.parametrize(
        "missing_key",
        ["lang", "unigram", "bigram", "trigram", "bigram_floor", "trigram_floor"],
    )
    def test_missing_required_field_raises(self, missing_key: str) -> None:
        data = _make_valid_reference()
        del data[missing_key]
        with pytest.raises(ValueError):
            reference.validate_reference(data)

    def test_invalid_unigram_keys_or_sum_raises(self) -> None:
        missing_letter = _make_valid_reference()
        del missing_letter["unigram"]["Z"]
        with pytest.raises(ValueError):
            reference.validate_reference(missing_letter)

        bad_sum = _make_valid_reference()
        bad_sum["unigram"]["A"] = 48.0
        with pytest.raises(ValueError):
            reference.validate_reference(bad_sum)

        negative_pct = _make_valid_reference()
        negative_pct["unigram"]["A"] = 101.0
        negative_pct["unigram"]["B"] = -1.0
        with pytest.raises(ValueError):
            reference.validate_reference(negative_pct)

    @pytest.mark.parametrize(
        "field",
        ["bigram_floor", "trigram_floor"],
    )
    def test_positive_floor_raises(self, field: str) -> None:
        data = _make_valid_reference()
        data[field] = 0.01
        with pytest.raises(ValueError):
            reference.validate_reference(data)

    def test_invalid_ngram_values_and_keys_raise(self) -> None:
        pos_bigram = _make_valid_reference()
        pos_bigram["bigram"]["AB"] = 0.5
        with pytest.raises(ValueError):
            reference.validate_reference(pos_bigram)

        pos_trigram = _make_valid_reference()
        pos_trigram["trigram"]["ABA"] = 0.1
        with pytest.raises(ValueError):
            reference.validate_reference(pos_trigram)

        bad_bigram_key = _make_valid_reference()
        bad_bigram_key["bigram"]["A"] = -1.0
        with pytest.raises(ValueError):
            reference.validate_reference(bad_bigram_key)

        lowercase_trigram_key = _make_valid_reference()
        lowercase_trigram_key["trigram"]["aba"] = -1.0
        with pytest.raises(ValueError):
            reference.validate_reference(lowercase_trigram_key)

        nan_floor = _make_valid_reference()
        nan_floor["bigram_floor"] = float("nan")
        with pytest.raises(ValueError):
            reference.validate_reference(nan_floor)


class TestLoadReference:
    def test_loads_valid_file_from_data_dir(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(reference, "_PROJECT_ROOT", tmp_path)
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True)
        expected = _make_valid_reference("en")
        (data_dir / "ref_en.json").write_text(json.dumps(expected), encoding="utf-8")

        loaded = reference.load_reference("en")
        assert loaded == expected

    def test_missing_file_raises_file_not_found(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(reference, "_PROJECT_ROOT", tmp_path)
        with pytest.raises(FileNotFoundError):
            reference.load_reference("id")

    def test_mismatched_lang_or_corrupt_json_raises(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(reference, "_PROJECT_ROOT", tmp_path)
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True)

        wrong_lang = _make_valid_reference("en")
        (data_dir / "ref_id.json").write_text(json.dumps(wrong_lang), encoding="utf-8")
        with pytest.raises(ValueError):
            reference.load_reference("id")

        (data_dir / "ref_en.json").write_text("{not-json", encoding="utf-8")
        with pytest.raises(ValueError):
            reference.load_reference("en")

    def test_real_reference_files_pass_sanity_check(self) -> None:
        ref_id = reference.load_reference("id")
        ref_en = reference.load_reference("en")

        top_id = max(ref_id["unigram"].items(), key=lambda item: item[1])[0]
        top_en = max(ref_en["unigram"].items(), key=lambda item: item[1])[0]
        assert top_id == "A"
        assert top_en == "E"


class TestBuildReference:
    def test_leipzig_split_and_exact_add_one_smoothing(self, tmp_path: Path) -> None:
        # 10 kalimat -> 9 kalimat pertama latih ("AAAA" x 9), 1 kalimat terakhir holdout ("ZZZZ").
        lines = [f"{idx}\tAAAA!" for idx in range(1, 10)]
        lines.append("10\tZZZZ kalimat uji terakhir.")
        corpus_file = tmp_path / "ind_news_test-sentences.txt"
        corpus_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        out_json = tmp_path / "ref_id.json"
        holdout_txt = tmp_path / "samples" / "holdout_id.txt"

        result = br.build_reference(
            corpus_path=corpus_file,
            fmt="leipzig",
            lang="id",
            out_path=out_json,
            holdout_path=holdout_txt,
        )

        reference.validate_reference(result)
        assert result["source"] == "ind_news_test"
        assert result["total_letters"] == 36
        assert result["unigram"]["A"] == pytest.approx(100.0)
        assert result["unigram"]["Z"] == pytest.approx(0.0)

        # 9 kalimat "AAAA" -> 9 * 3 = 27 bigram "AA", 9 * 2 = 18 trigram "AAA"
        assert result["bigram"]["AA"] == pytest.approx(math.log((27 + 1) / (27 + 676)))
        assert result["bigram_floor"] == pytest.approx(math.log(1 / (27 + 676)))
        assert result["trigram"]["AAA"] == pytest.approx(
            math.log((18 + 1) / (18 + 17576))
        )
        assert result["trigram_floor"] == pytest.approx(math.log(1 / (18 + 17576)))

        holdout_lines = holdout_txt.read_text(encoding="utf-8").splitlines()
        assert holdout_lines == ["ZZZZ kalimat uji terakhir."]

        saved_json = json.loads(out_json.read_text(encoding="utf-8"))
        assert saved_json == result

    def test_plain_format_and_cli_main(self, tmp_path: Path) -> None:
        lines = [f"Kalimat berita nomor {i} tentang ekonomi." for i in range(1, 11)]
        corpus_file = tmp_path / "plain_en.txt"
        corpus_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        out_json = tmp_path / "out" / "ref_en.json"
        holdout_txt = tmp_path / "out" / "holdout_en.txt"

        exit_code = br.main(
            [
                "--corpus",
                str(corpus_file),
                "--format",
                "plain",
                "--lang",
                "en",
                "--out",
                str(out_json),
                "--holdout-out",
                str(holdout_txt),
                "--source",
                "custom_plain",
            ]
        )

        assert exit_code == 0
        assert out_json.is_file()
        assert holdout_txt.is_file()
        data = json.loads(out_json.read_text(encoding="utf-8"))
        reference.validate_reference(data)
        assert data["source"] == "custom_plain"
        assert len(holdout_txt.read_text(encoding="utf-8").splitlines()) == 1

    def test_leipzig_without_tab_raises_value_error(self, tmp_path: Path) -> None:
        corpus_file = tmp_path / "broken-sentences.txt"
        corpus_file.write_text("1 kalimat tanpa tab\n2\tok\n", encoding="utf-8")
        with pytest.raises(ValueError):
            br.parse_corpus(corpus_file, "leipzig")
