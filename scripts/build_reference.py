"""Script pembangun file referensi statistik bahasa dan data holdout dari korpus."""

from __future__ import annotations

import argparse
import json
import math
import string
import sys
from collections import Counter
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.analysis import clean_text
from src.reference import SUPPORTED_LANGS, validate_reference

ALPHABET: str = string.ascii_uppercase
BIGRAM_VOCAB: int = 26 * 26
TRIGRAM_VOCAB: int = 26 * 26 * 26


def parse_corpus(corpus_path: Path, fmt: str) -> list[str]:
    """Membaca korpus format Leipzig ('nomor<TAB>kalimat') atau plain teks per baris."""
    if not corpus_path.is_file():
        raise FileNotFoundError(f"File korpus tidak ditemukan: {corpus_path}")
    if fmt not in {"leipzig", "plain"}:
        raise ValueError(f"Format korpus tidak didukung: {fmt!r}.")

    sentences: list[str] = []
    with corpus_path.open("r", encoding="utf-8") as handle:
        for line_num, raw_line in enumerate(handle, start=1):
            stripped = raw_line.rstrip("\r\n")
            if not stripped.strip():
                continue
            if fmt == "leipzig":
                if "\t" not in stripped:
                    raise ValueError(
                        f"Baris {line_num} pada '{corpus_path}' tidak memiliki pemisah TAB format Leipzig."
                    )
                _, sentence = stripped.split("\t", 1)
                text = sentence.strip()
            else:
                text = stripped.strip()

            if text:
                sentences.append(text)

    if not sentences:
        raise ValueError(f"Korpus '{corpus_path}' tidak memuat kalimat yang valid.")
    return sentences


def split_holdout(
    sentences: list[str], holdout_ratio: float = 0.1
) -> tuple[list[str], list[str]]:
    """Memisahkan kalimat awal untuk referensi dan porsi terakhir sebagai holdout."""
    if not 0.0 < holdout_ratio < 1.0:
        raise ValueError("holdout_ratio harus berada di antara 0.0 dan 1.0.")
    if len(sentences) < 2:
        raise ValueError(
            "Minimal diperlukan 2 kalimat untuk memisahkan data latih dan holdout."
        )

    holdout_count = max(1, int(len(sentences) * holdout_ratio))
    if holdout_count >= len(sentences):
        holdout_count = len(sentences) - 1
    return sentences[:-holdout_count], sentences[-holdout_count:]


def infer_source_name(corpus_path: Path) -> str:
    """Menurunkan nama sumber korpus ringkas dari nama file."""
    stem = corpus_path.stem
    if stem.endswith("-sentences"):
        return stem[: -len("-sentences")]
    return stem


def compute_reference_stats(
    sentences: list[str], lang: str, source: str
) -> dict[str, Any]:
    """Menghitung statistik unigram (%), bigram, dan trigram log-probabilitas (add-one)."""
    if lang not in SUPPORTED_LANGS:
        raise ValueError(f"Bahasa tidak didukung: {lang!r}.")

    unigram_counts: Counter[str] = Counter()
    bigram_counts: Counter[str] = Counter()
    trigram_counts: Counter[str] = Counter()

    for sentence in sentences:
        cleaned = clean_text(sentence)
        if not cleaned:
            continue
        unigram_counts.update(cleaned)
        if len(cleaned) >= 2:
            bigram_counts.update(cleaned[i : i + 2] for i in range(len(cleaned) - 1))
        if len(cleaned) >= 3:
            trigram_counts.update(cleaned[i : i + 3] for i in range(len(cleaned) - 2))

    total_letters = sum(unigram_counts.values())
    if total_letters == 0:
        raise ValueError("Data latih tidak memiliki huruf alfabet A-Z.")

    unigram = {ch: (unigram_counts[ch] / total_letters) * 100.0 for ch in ALPHABET}

    total_bigrams = sum(bigram_counts.values())
    total_trigrams = sum(trigram_counts.values())
    bigram_denom = total_bigrams + BIGRAM_VOCAB
    trigram_denom = total_trigrams + TRIGRAM_VOCAB

    bigram = {
        bg: math.log((cnt + 1) / bigram_denom)
        for bg, cnt in sorted(bigram_counts.items())
    }
    trigram = {
        tg: math.log((cnt + 1) / trigram_denom)
        for tg, cnt in sorted(trigram_counts.items())
    }

    reference_data: dict[str, Any] = {
        "lang": lang,
        "source": source,
        "total_letters": total_letters,
        "unigram": unigram,
        "bigram": bigram,
        "trigram": trigram,
        "bigram_floor": math.log(1 / bigram_denom),
        "trigram_floor": math.log(1 / trigram_denom),
    }
    validate_reference(reference_data)
    return reference_data


def build_reference(
    corpus_path: Path,
    fmt: str,
    lang: str,
    out_path: Path,
    holdout_path: Path,
    source: str | None = None,
    holdout_ratio: float = 0.1,
) -> dict[str, Any]:
    """Membangun file JSON referensi dan file teks holdout dari korpus mentah."""
    sentences = parse_corpus(corpus_path, fmt)
    train_sentences, holdout_sentences = split_holdout(
        sentences, holdout_ratio=holdout_ratio
    )
    resolved_source = source or infer_source_name(corpus_path)
    reference_data = compute_reference_stats(train_sentences, lang, resolved_source)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(reference_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    holdout_path.parent.mkdir(parents=True, exist_ok=True)
    holdout_path.write_text("\n".join(holdout_sentences) + "\n", encoding="utf-8")
    return reference_data


def _build_parser() -> argparse.ArgumentParser:
    """Membangun parser argumen CLI untuk build_reference."""
    parser = argparse.ArgumentParser(
        description="Bangun file referensi statistik bahasa (JSON) dan holdout uji dari korpus."
    )
    parser.add_argument(
        "--corpus",
        type=Path,
        required=True,
        help="Path ke file korpus mentah.",
    )
    parser.add_argument(
        "--format",
        dest="fmt",
        choices=["leipzig", "plain"],
        default="leipzig",
        help="Format korpus masukan ('leipzig' atau 'plain').",
    )
    parser.add_argument(
        "--lang",
        choices=["id", "en"],
        required=True,
        help="Kode bahasa referensi ('id' atau 'en').",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Path output JSON referensi (default: data/ref_<lang>.json).",
    )
    parser.add_argument(
        "--holdout-out",
        type=Path,
        default=None,
        help="Path output holdout 10%% terakhir (default: data/samples/holdout_<lang>.txt).",
    )
    parser.add_argument(
        "--source",
        type=str,
        default=None,
        help="Nama sumber korpus untuk metadata JSON.",
    )
    parser.add_argument(
        "--holdout-ratio",
        type=float,
        default=0.1,
        help="Proporsi kalimat terakhir sebagai holdout (default: 0.1).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Titik masuk CLI pembangunan referensi bahasa."""
    args = _build_parser().parse_args(argv)
    out_path = args.out or (_REPO_ROOT / "data" / f"ref_{args.lang}.json")
    holdout_path = args.holdout_out or (
        _REPO_ROOT / "data" / "samples" / f"holdout_{args.lang}.txt"
    )
    ref_data = build_reference(
        corpus_path=args.corpus,
        fmt=args.fmt,
        lang=args.lang,
        out_path=out_path,
        holdout_path=holdout_path,
        source=args.source,
        holdout_ratio=args.holdout_ratio,
    )
    top_letter, top_pct = max(ref_data["unigram"].items(), key=lambda item: item[1])
    print(
        f"[OK] Referensi '{args.lang}' tersimpan ke {out_path} | "
        f"total_letters={ref_data['total_letters']} | huruf tertinggi={top_letter} ({top_pct:.2f}%) | "
        f"holdout={holdout_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
