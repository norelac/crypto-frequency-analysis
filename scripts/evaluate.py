"""Pipeline evaluasi empiris pemecahan cipher substitusi pada data holdout."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.analysis import clean_text
from src.cipher import generate_key, substitution_decrypt, substitution_encrypt
from src.cracker import frequency_guess, hill_climb

DEFAULT_LANGS: tuple[str, ...] = ("id", "en")
DEFAULT_LENGTHS: tuple[int, ...] = (50, 100, 200, 500, 1000)
DEFAULT_SAMPLES: int = 20
QUICK_SAMPLES: int = 3
DEFAULT_SEED: int = 42
DEFAULT_RESTARTS: int = 20
DEFAULT_ITERATIONS: int = 3000

METHOD_FREQUENCY: str = "frequency"
METHOD_HILL_CLIMB: str = "hill_climb"
METHOD_ORDER: tuple[str, ...] = (METHOD_FREQUENCY, METHOD_HILL_CLIMB)

EVALUATION_COLUMNS: list[str] = [
    "lang",
    "length",
    "sample_id",
    "seed",
    "method",
    "accuracy",
    "seconds",
]
SUMMARY_COLUMNS: list[str] = [
    "lang",
    "length",
    "method",
    "mean_accuracy",
    "std_accuracy",
    "mean_seconds",
]

_LANG_LABELS: dict[str, str] = {
    "id": "Bahasa Indonesia",
    "en": "Bahasa Inggris",
}
_METHOD_STYLES: dict[str, dict[str, Any]] = {
    METHOD_FREQUENCY: {
        "label": "Tebakan Frekuensi",
        "color": "#D95F02",
        "marker": "s",
        "linestyle": "--",
    },
    METHOD_HILL_CLIMB: {
        "label": "Hill Climbing",
        "color": "#1B6CA8",
        "marker": "o",
        "linestyle": "-",
    },
}


def character_accuracy(predicted: str, expected: str) -> float:
    """Menghitung persentase akurasi karakter (0.0-100.0) pada huruf alfabet A-Z."""
    pred_clean = clean_text(predicted)
    exp_clean = clean_text(expected)
    if len(pred_clean) != len(exp_clean):
        raise ValueError(
            f"Panjang teks bersih tidak cocok: {len(pred_clean)} vs {len(exp_clean)}."
        )
    if not exp_clean:
        return 100.0
    matches = sum(a == b for a, b in zip(pred_clean, exp_clean, strict=True))
    return (matches / len(exp_clean)) * 100.0


def derive_sample_seed(base_seed: int, lang: str, length: int, sample_id: int) -> int:
    """Menghasilkan seed deterministik unik untuk tiap kombinasi (lang, length, sample_id)."""
    lang_offset = 0 if lang == "id" else 1_000_000
    return base_seed + lang_offset + (length * 1_000) + sample_id


def _slice_exact_letters(text: str, target_letters: int) -> str:
    """Memotong teks hingga tepat memuat target_letters huruf ASCII A-Z."""
    letter_count = 0
    for idx, ch in enumerate(text):
        if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            letter_count += 1
            if letter_count == target_letters:
                return text[: idx + 1].strip()
    raise ValueError(
        f"Teks hanya memiliki {letter_count} huruf, kurang dari target {target_letters}."
    )


def extract_holdout_samples(
    holdout_path: Path,
    lengths: tuple[int, ...] | list[int],
    n_samples: int,
) -> dict[int, list[str]]:
    """Mengambil sampel teks non-overlapping dari file holdout untuk setiap panjang huruf."""
    if not holdout_path.is_file():
        raise FileNotFoundError(f"File holdout tidak ditemukan: {holdout_path}")
    if n_samples < 1:
        raise ValueError("n_samples harus >= 1.")
    if not lengths or any(length < 1 for length in lengths):
        raise ValueError("Seluruh panjang sampel harus >= 1.")

    lines = [
        line.strip()
        for line in holdout_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        raise ValueError(f"File holdout kosong: {holdout_path}")

    samples_by_length: dict[int, list[str]] = {length: [] for length in lengths}
    line_idx = 0
    total_lines = len(lines)

    for length in lengths:
        for _ in range(n_samples):
            chunk_parts: list[str] = []
            accumulated_letters = 0
            while line_idx < total_lines and accumulated_letters < length:
                sentence = lines[line_idx]
                line_idx += 1
                chunk_parts.append(sentence)
                accumulated_letters += len(clean_text(sentence))

            if accumulated_letters < length:
                raise ValueError(
                    f"Data holdout '{holdout_path}' tidak mencukupi untuk "
                    f"sampel non-overlapping panjang {length} (n={n_samples})."
                )

            joined = " ".join(chunk_parts)
            sample = _slice_exact_letters(joined, length)
            samples_by_length[length].append(sample)

    return samples_by_length


def evaluate_sample(
    plaintext: str,
    lang: str,
    length: int,
    sample_id: int,
    sample_seed: int,
    restarts: int = DEFAULT_RESTARTS,
    iterations: int = DEFAULT_ITERATIONS,
) -> list[dict[str, Any]]:
    """Mengevaluasi metode frekuensi dan Hill Climbing pada satu sampel holdout."""
    true_key = generate_key(seed=sample_seed)
    ciphertext = substitution_encrypt(plaintext, true_key)

    t0 = time.perf_counter()
    freq_key = frequency_guess(ciphertext, lang)
    freq_plain = substitution_decrypt(ciphertext, freq_key)
    freq_seconds = time.perf_counter() - t0
    freq_acc = character_accuracy(freq_plain, plaintext)

    t1 = time.perf_counter()
    _, hc_plain, _ = hill_climb(
        ciphertext,
        lang,
        restarts=restarts,
        iterations=iterations,
        seed=sample_seed,
    )
    hc_seconds = time.perf_counter() - t1
    hc_acc = character_accuracy(hc_plain, plaintext)

    return [
        {
            "lang": lang,
            "length": length,
            "sample_id": sample_id,
            "seed": sample_seed,
            "method": METHOD_FREQUENCY,
            "accuracy": round(freq_acc, 4),
            "seconds": round(freq_seconds, 6),
        },
        {
            "lang": lang,
            "length": length,
            "sample_id": sample_id,
            "seed": sample_seed,
            "method": METHOD_HILL_CLIMB,
            "accuracy": round(hc_acc, 4),
            "seconds": round(hc_seconds, 6),
        },
    ]


def build_summary(eval_df: pd.DataFrame) -> pd.DataFrame:
    """Menyusun tabel ringkasan (rata-rata & simpangan baku akurasi serta waktu)."""
    if eval_df.empty:
        return pd.DataFrame(columns=SUMMARY_COLUMNS)

    grouped = (
        eval_df.groupby(["lang", "length", "method"], sort=False)
        .agg(
            mean_accuracy=("accuracy", "mean"),
            std_accuracy=(
                "accuracy",
                lambda s: float(s.std(ddof=1)) if len(s) > 1 else 0.0,
            ),
            mean_seconds=("seconds", "mean"),
        )
        .reset_index()
    )

    method_rank = {method: idx for idx, method in enumerate(METHOD_ORDER)}
    lang_rank = {lang: idx for idx, lang in enumerate(DEFAULT_LANGS)}
    grouped["_lang_order"] = grouped["lang"].map(lambda x: lang_rank.get(x, 99))
    grouped["_method_order"] = grouped["method"].map(lambda x: method_rank.get(x, 99))
    grouped = (
        grouped.sort_values(["_lang_order", "length", "_method_order"])
        .drop(columns=["_lang_order", "_method_order"])
        .reset_index(drop=True)
    )

    grouped["mean_accuracy"] = grouped["mean_accuracy"].round(2)
    grouped["std_accuracy"] = grouped["std_accuracy"].fillna(0.0).round(2)
    grouped["mean_seconds"] = grouped["mean_seconds"].round(4)
    return grouped[SUMMARY_COLUMNS]


def plot_accuracy_vs_length(
    summary_df: pd.DataFrame, out_path: Path, n_samples: int | None = None
) -> Path:
    """Membuat grafik perbandingan akurasi vs panjang ciphertext untuk ID dan EN."""
    langs = [lang for lang in DEFAULT_LANGS if lang in set(summary_df["lang"])]
    if not langs:
        langs = sorted(summary_df["lang"].unique().tolist())

    fig, axes = plt.subplots(
        1,
        len(langs),
        figsize=(6.4 * len(langs), 5.2),
        sharey=True,
        squeeze=False,
    )
    ax_list = axes[0]

    for ax, lang in zip(ax_list, langs, strict=True):
        lang_df = summary_df[summary_df["lang"] == lang]
        lengths = sorted(lang_df["length"].unique().tolist())
        x_positions = list(range(len(lengths)))

        for method in METHOD_ORDER:
            method_df = (
                lang_df[lang_df["method"] == method]
                .set_index("length")
                .reindex(lengths)
            )
            if method_df["mean_accuracy"].isna().all():
                continue

            means = method_df["mean_accuracy"].to_numpy(dtype=float)
            stds = method_df["std_accuracy"].fillna(0.0).to_numpy(dtype=float)
            lower = [max(0.0, m - s) for m, s in zip(means, stds, strict=True)]
            upper = [min(100.0, m + s) for m, s in zip(means, stds, strict=True)]

            style = _METHOD_STYLES[method]
            ax.plot(
                x_positions,
                means,
                label=style["label"],
                color=style["color"],
                marker=style["marker"],
                linestyle=style["linestyle"],
                linewidth=2.3,
                markersize=7,
            )
            ax.fill_between(
                x_positions,
                lower,
                upper,
                color=style["color"],
                alpha=0.14,
            )

            label_offset = 5.5 if method == METHOD_HILL_CLIMB else -7.2
            for x_pos, mean_val in zip(x_positions, means, strict=True):
                y_text = min(107.0, max(2.0, mean_val + label_offset))
                ax.text(
                    x_pos,
                    y_text,
                    f"{mean_val:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=8.8,
                    fontweight="bold",
                    color=style["color"],
                )

        ax.axhline(
            90.0,
            color="#2E8B57",
            linestyle=":",
            linewidth=1.5,
            label="Target AC2 (90%)",
        )
        ax.set_title(
            _LANG_LABELS.get(lang, lang.upper()),
            fontsize=12.5,
            fontweight="bold",
            pad=10,
        )
        ax.set_xticks(x_positions)
        ax.set_xticklabels([str(length) for length in lengths], fontsize=10)
        ax.set_xlabel("Panjang Ciphertext (jumlah huruf A-Z)", fontsize=10.5)
        ax.set_ylim(-4.0, 113.0)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    ax_list[0].set_ylabel("Akurasi Karakter (%)", fontsize=10.5)

    handles, labels = ax_list[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.875),
        ncol=len(labels),
        frameon=True,
        fontsize=10,
    )

    subtitle = (
        f"Rata-rata ± simpangan baku pada N={n_samples} sampel holdout per panjang"
        if n_samples is not None
        else "Rata-rata ± simpangan baku pada sampel holdout"
    )
    fig.suptitle(
        f"Akurasi Pemecahan Cipher Substitusi vs Panjang Teks\n({subtitle})",
        fontsize=13.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.82))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return out_path


def run_evaluation(
    langs: tuple[str, ...] | list[str] = DEFAULT_LANGS,
    lengths: tuple[int, ...] | list[int] = DEFAULT_LENGTHS,
    n_samples: int = DEFAULT_SAMPLES,
    seed: int = DEFAULT_SEED,
    restarts: int = DEFAULT_RESTARTS,
    iterations: int = DEFAULT_ITERATIONS,
    holdout_dir: Path | None = None,
    out_dir: Path | None = None,
    verbose: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Menjalankan evaluasi menyeluruh dan menyimpan CSV serta grafik ke out_dir."""
    resolved_holdout_dir = holdout_dir or (_REPO_ROOT / "data" / "samples")
    resolved_out_dir = out_dir or (_REPO_ROOT / "results")
    resolved_out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for lang in langs:
        holdout_path = resolved_holdout_dir / f"holdout_{lang}.txt"
        samples_by_length = extract_holdout_samples(holdout_path, lengths, n_samples)

        for length in lengths:
            samples = samples_by_length[length]
            for sample_id, plaintext in enumerate(samples, start=1):
                sample_seed = derive_sample_seed(seed, lang, length, sample_id)
                rows.extend(
                    evaluate_sample(
                        plaintext=plaintext,
                        lang=lang,
                        length=length,
                        sample_id=sample_id,
                        sample_seed=sample_seed,
                        restarts=restarts,
                        iterations=iterations,
                    )
                )

            if verbose:
                subset = [
                    r
                    for r in rows
                    if r["lang"] == lang
                    and r["length"] == length
                    and r["method"] == METHOD_HILL_CLIMB
                ]
                mean_hc = sum(r["accuracy"] for r in subset) / len(subset)
                mean_sec = sum(r["seconds"] for r in subset) / len(subset)
                print(
                    f"[{lang.upper()}] length={length:4d} | N={n_samples:2d} | "
                    f"Hill Climbing mean_acc={mean_hc:6.2f}% | mean_sec={mean_sec:.3f}s",
                    flush=True,
                )

    eval_df = pd.DataFrame(rows, columns=EVALUATION_COLUMNS)
    summary_df = build_summary(eval_df)

    eval_csv = resolved_out_dir / "evaluation.csv"
    summary_csv = resolved_out_dir / "summary.csv"
    chart_png = resolved_out_dir / "accuracy_vs_length.png"

    eval_df.to_csv(eval_csv, index=False)
    summary_df.to_csv(summary_csv, index=False)
    plot_accuracy_vs_length(summary_df, chart_png, n_samples=n_samples)

    if verbose:
        print(
            f"[OK] Evaluasi selesai -> {eval_csv}, {summary_csv}, {chart_png}",
            flush=True,
        )

    return eval_df, summary_df


def _build_parser() -> argparse.ArgumentParser:
    """Membangun parser argumen CLI untuk scripts/evaluate.py."""
    parser = argparse.ArgumentParser(
        description="Evaluasi empiris akurasi pemecahan substitusi vs panjang ciphertext."
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help=f"Mode uji cepat dengan N={QUICK_SAMPLES} sampel per konfigurasi.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=None,
        help=f"Jumlah sampel per konfigurasi (default: {DEFAULT_SAMPLES}, atau {QUICK_SAMPLES} dengan --quick).",
    )
    parser.add_argument(
        "--lengths",
        type=int,
        nargs="+",
        default=list(DEFAULT_LENGTHS),
        help="Daftar panjang teks uji dalam jumlah huruf A-Z.",
    )
    parser.add_argument(
        "--langs",
        choices=["id", "en"],
        nargs="+",
        default=list(DEFAULT_LANGS),
        help="Daftar bahasa uji ('id' dan/atau 'en').",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Seed dasar deterministik (default: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--restarts",
        type=int,
        default=DEFAULT_RESTARTS,
        help=f"Jumlah restart Hill Climbing (default: {DEFAULT_RESTARTS}).",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=DEFAULT_ITERATIONS,
        help=f"Jumlah iterasi per restart Hill Climbing (default: {DEFAULT_ITERATIONS}).",
    )
    parser.add_argument(
        "--holdout-dir",
        type=Path,
        default=_REPO_ROOT / "data" / "samples",
        help="Direktori file holdout_<lang>.txt.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=_REPO_ROOT / "results",
        help="Direktori output evaluation.csv, summary.csv, dan accuracy_vs_length.png.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Titik masuk CLI pipeline evaluasi empiris."""
    args = _build_parser().parse_args(argv)
    if args.samples is not None:
        n_samples = args.samples
    elif args.quick:
        n_samples = QUICK_SAMPLES
    else:
        n_samples = DEFAULT_SAMPLES

    run_evaluation(
        langs=args.langs,
        lengths=args.lengths,
        n_samples=n_samples,
        seed=args.seed,
        restarts=args.restarts,
        iterations=args.iterations,
        holdout_dir=args.holdout_dir,
        out_dir=args.out_dir,
        verbose=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
