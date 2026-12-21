"""Antarmuka web Streamlit (4 Tab) untuk kriptanalisis analisis frekuensi."""

from __future__ import annotations

import random
import string
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.analysis import (
    chi_square,
    clean_text,
    index_of_coincidence,
    letter_frequencies,
    top_ngrams,
)
from src.cipher import (
    caesar_encrypt,
    generate_key,
    substitution_encrypt,
    validate_key,
)
from src.cracker import (
    crack_caesar,
    detect_language,
    frequency_guess,
    hill_climb,
    score_text,
)
from src.reference import load_reference

ALPHABET: str = string.ascii_uppercase
RESULTS_DIR: Path = _REPO_ROOT / "results"
SAMPLES_DIR: Path = _REPO_ROOT / "data" / "samples"

DEMO_SAMPLES: dict[str, str] = {
    "id": (
        "Pemerintah daerah bersama lembaga penelitian nasional mengembangkan sistem "
        "keamanan informasi yang lebih andal untuk melindungi data publik dari berbagai "
        "ancaman peretasan digital. Dalam perkembangan teknologi jaringan komputer modern, "
        "setiap pertukaran pesan melalui saluran terbuka memerlukan mekanisme enkripsi "
        "yang kuat agar kerahasiaan isi komunikasi tetap terjaga dengan baik."
    ),
    "en": (
        "Modern information security relies on mathematical foundations that evolved from "
        "centuries of classical cryptology and codebreaking practice. Whenever every "
        "occurrence of a plaintext letter is replaced by the same ciphertext symbol, the "
        "relative frequencies of single letters, adjacent pairs, and three-letter sequences "
        "remain intact and reveal the statistical fingerprint of natural language."
    ),
}


def empty_mapping() -> dict[str, str]:
    """Mengembalikan pemetaan cipher->plain kosong untuk seluruh 26 huruf A-Z."""
    return {ch: "" for ch in ALPHABET}


def caesar_shift_to_key(shift: int) -> str:
    """Mengonversi nilai pergeseran Caesar (0-25) menjadi kunci substitusi 26 huruf."""
    normalized = shift % 26
    return "".join(ALPHABET[(idx + normalized) % 26] for idx in range(26))


def key_to_cipher_mapping(key: str) -> dict[str, str]:
    """Mengonversi kunci substitusi (plain->cipher) menjadi kamus cipher->plain."""
    if not validate_key(key):
        raise ValueError("Kunci substitusi harus berupa permutasi unik 26 huruf A-Z.")
    return {cipher_ch: ALPHABET[plain_idx] for plain_idx, cipher_ch in enumerate(key)}


def cipher_mapping_to_key(mapping: dict[str, str]) -> str | None:
    """Mengonversi kamus cipher->plain ke kunci 26 huruf jika lengkap & tanpa bentrok."""
    if find_mapping_collisions(mapping):
        return None
    plain_to_cipher: dict[str, str] = {}
    for cipher_ch in ALPHABET:
        plain_ch = mapping.get(cipher_ch, "").strip().upper()
        if len(plain_ch) != 1 or plain_ch not in ALPHABET:
            return None
        plain_to_cipher[plain_ch] = cipher_ch
    if len(plain_to_cipher) != 26:
        return None
    key = "".join(plain_to_cipher[ch] for ch in ALPHABET)
    return key if validate_key(key) else None


def find_mapping_collisions(mapping: dict[str, str]) -> dict[str, list[str]]:
    """Mendeteksi huruf plaintext yang dipetakan oleh lebih dari satu huruf ciphertext."""
    reverse_groups: dict[str, list[str]] = {}
    for cipher_ch in ALPHABET:
        plain_ch = mapping.get(cipher_ch, "").strip().upper()
        if len(plain_ch) == 1 and plain_ch in ALPHABET:
            reverse_groups.setdefault(plain_ch, []).append(cipher_ch)
    return {
        plain_ch: sorted(cipher_list)
        for plain_ch, cipher_list in sorted(reverse_groups.items())
        if len(cipher_list) > 1
    }


def swap_cipher_mappings(
    mapping: dict[str, str], cipher_a: str, cipher_b: str
) -> dict[str, str]:
    """Menukar hasil pemetaan plaintext untuk dua huruf ciphertext."""
    a = cipher_a.strip().upper()
    b = cipher_b.strip().upper()
    if a not in ALPHABET or b not in ALPHABET:
        raise ValueError("Kedua huruf yang ditukar harus berupa huruf kapital A-Z.")
    updated = {ch: mapping.get(ch, "") for ch in ALPHABET}
    updated[a], updated[b] = updated[b], updated[a]
    return updated


def apply_cipher_mapping(
    text: str,
    mapping: dict[str, str],
    unmapped_placeholder: str | None = None,
) -> str:
    """Mendekripsi teks menggunakan kamus cipher->plain dengan menjaga kapitalisasi & tanda baca."""
    output: list[str] = []
    for char in text:
        upper = char.upper()
        if upper in ALPHABET and char.isascii():
            mapped = mapping.get(upper, "").strip().upper()
            if len(mapped) == 1 and mapped in ALPHABET:
                output.append(mapped if char.isupper() else mapped.lower())
            elif unmapped_placeholder is not None:
                output.append(unmapped_placeholder)
            else:
                output.append(char)
        else:
            output.append(char)
    return "".join(output)


def mapping_coverage(ciphertext: str, mapping: dict[str, str]) -> tuple[int, int, int]:
    """Mengembalikan (huruf_aktif_terpetakan, total_huruf_aktif, total_terpetakan_26)."""
    present = set(clean_text(ciphertext))
    mapped_all = sum(
        1
        for ch in ALPHABET
        if len(mapping.get(ch, "").strip()) == 1
        and mapping.get(ch, "").strip().upper() in ALPHABET
    )
    mapped_present = sum(
        1
        for ch in present
        if len(mapping.get(ch, "").strip()) == 1
        and mapping.get(ch, "").strip().upper() in ALPHABET
    )
    return mapped_present, len(present), mapped_all


def load_holdout_sample(
    lang: str,
    num_sentences: int = 4,
    seed: int | None = None,
    samples_dir: Path | None = None,
) -> str:
    """Memuat cuplikan acak beberapa kalimat dari file holdout_<lang>.txt."""
    base_dir = samples_dir or SAMPLES_DIR
    holdout_file = base_dir / f"holdout_{lang}.txt"
    if not holdout_file.is_file():
        return DEMO_SAMPLES[lang]
    lines = [
        line.strip()
        for line in holdout_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not lines:
        return DEMO_SAMPLES[lang]
    rng = random.Random(seed)
    count = min(max(1, num_sentences), len(lines))
    start_idx = rng.randint(0, len(lines) - count)
    return " ".join(lines[start_idx : start_idx + count])


def build_frequency_chart(
    cipher_freqs: dict[str, float],
    ref_unigram: dict[str, float],
    lang: str,
    sort_by_freq: bool = False,
) -> plt.Figure:
    """Membuat grafik batang perbandingan frekuensi huruf ciphertext vs referensi."""
    if sort_by_freq:
        cipher_letters = sorted(
            ALPHABET, key=lambda ch: (-cipher_freqs.get(ch, 0.0), ch)
        )
        ref_letters = sorted(ALPHABET, key=lambda ch: (-ref_unigram.get(ch, 0.0), ch))
        cipher_vals = [cipher_freqs.get(ch, 0.0) for ch in cipher_letters]
        ref_vals = [ref_unigram.get(ch, 0.0) for ch in ref_letters]

        positions = list(range(len(ALPHABET)))
        max_val = max(max(cipher_vals, default=0.0), max(ref_vals, default=0.0), 1.0)
        y_limit = max_val * 1.15

        fig, (ax_top, ax_bottom) = plt.subplots(2, 1, figsize=(11, 5.6), sharex=False)
        ax_top.bar(
            positions,
            cipher_vals,
            width=0.65,
            label="Ciphertext (urut % tertinggi)",
            color="#f59e0b",
        )
        ax_top.set_xticks(positions)
        ax_top.set_xticklabels(cipher_letters, fontweight="bold")
        ax_top.set_ylim(0.0, y_limit)
        ax_top.set_ylabel("Ciphertext (%)")
        ax_top.set_title(
            f"Perbandingan Frekuensi Terurut (Mode Cermin): Ciphertext vs Referensi {lang.upper()}"
        )
        ax_top.grid(axis="y", linestyle="--", alpha=0.35)
        ax_top.legend(loc="upper right")
        ax_top.spines["top"].set_visible(False)
        ax_top.spines["right"].set_visible(False)

        ax_bottom.bar(
            positions,
            ref_vals,
            width=0.65,
            label=f"Referensi {lang.upper()} (urut % tertinggi)",
            color="#2563eb",
        )
        ax_bottom.set_xticks(positions)
        ax_bottom.set_xticklabels(ref_letters, fontweight="bold")
        ax_bottom.xaxis.tick_top()
        ax_bottom.set_ylim(0.0, y_limit)
        ax_bottom.invert_yaxis()
        ax_bottom.set_ylabel(f"Referensi {lang.upper()} (%)")
        ax_bottom.grid(axis="y", linestyle="--", alpha=0.35)
        ax_bottom.legend(loc="lower right")
        ax_bottom.spines["bottom"].set_visible(False)
        ax_bottom.spines["right"].set_visible(False)

        fig.tight_layout(h_pad=1.4)
        return fig

    letters = list(ALPHABET)
    cipher_vals = [cipher_freqs.get(ch, 0.0) for ch in letters]
    ref_vals = [ref_unigram.get(ch, 0.0) for ch in letters]

    positions = list(range(len(letters)))
    width = 0.4

    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.bar(
        [p - width / 2 for p in positions],
        cipher_vals,
        width=width,
        label="Ciphertext",
        color="#2563eb",
    )
    ax.bar(
        [p + width / 2 for p in positions],
        ref_vals,
        width=width,
        label=f"Referensi ({lang.upper()})",
        color="#f59e0b",
    )
    ax.set_xticks(positions)
    ax.set_xticklabels(letters)
    ax.set_ylabel("Frekuensi (%)")
    ax.set_xlabel("Huruf A–Z")
    ax.set_title(
        f"Perbandingan Distribusi Huruf: Ciphertext vs Referensi {lang.upper()}"
    )
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    return fig


def load_evaluation_summary(results_dir: Path | None = None) -> pd.DataFrame | None:
    """Memuat summary.csv dari folder results/ jika tersedia dan valid."""
    target_dir = results_dir or RESULTS_DIR
    summary_file = target_dir / "summary.csv"
    if not summary_file.is_file():
        return None
    df = pd.read_csv(summary_file)
    expected_cols = {
        "lang",
        "length",
        "method",
        "mean_accuracy",
        "std_accuracy",
        "mean_seconds",
    }
    if not expected_cols.issubset(set(df.columns)):
        return None
    return df


def evaluation_plot_path(results_dir: Path | None = None) -> Path | None:
    """Mengembalikan path grafik accuracy_vs_length.png jika tersedia."""
    target_dir = results_dir or RESULTS_DIR
    plot_file = target_dir / "accuracy_vs_length.png"
    return plot_file if plot_file.is_file() else None


@st.cache_data
def _cached_reference(lang: str) -> dict[str, Any]:
    """Memuat dan men-cache referensi bahasa agar responsif di Streamlit."""
    return load_reference(lang)


def _init_session_state() -> None:
    """Menginisialisasi nilai awal session_state Streamlit."""
    if "encrypt_plaintext" not in st.session_state:
        st.session_state["encrypt_plaintext"] = DEMO_SAMPLES["id"]
    if "sub_key_input" not in st.session_state:
        st.session_state["sub_key_input"] = generate_key(seed=42)
    if "analysis_ciphertext" not in st.session_state:
        st.session_state["analysis_ciphertext"] = substitution_encrypt(
            DEMO_SAMPLES["id"], generate_key(seed=42)
        )
    if "crack_ciphertext" not in st.session_state:
        st.session_state["crack_ciphertext"] = st.session_state["analysis_ciphertext"]
    if "manual_mapping" not in st.session_state:
        st.session_state["manual_mapping"] = empty_mapping()
    for ch in ALPHABET:
        cell_key = f"map_cell_{ch}"
        if cell_key not in st.session_state:
            st.session_state[cell_key] = st.session_state["manual_mapping"][ch]
    if "last_auto_key" not in st.session_state:
        st.session_state["last_auto_key"] = ""
    if "last_auto_result" not in st.session_state:
        st.session_state["last_auto_result"] = None


def _set_manual_mapping(new_mapping: dict[str, str]) -> None:
    """Menyinkronkan dict manual_mapping dan seluruh widget sel huruf A-Z."""
    normalized = {ch: new_mapping.get(ch, "") for ch in ALPHABET}
    st.session_state["manual_mapping"] = normalized
    for ch in ALPHABET:
        st.session_state[f"map_cell_{ch}"] = normalized[ch]


def _on_cell_change(cipher_ch: str) -> None:
    """Callback saat satu sel pemetaan manual diubah pengguna."""
    st.session_state["manual_mapping"][cipher_ch] = st.session_state[
        f"map_cell_{cipher_ch}"
    ]


def _on_apply_auto_guess() -> None:
    """Callback tombol Terapkan Tebakan Otomatis ke editor manual."""
    auto_key = st.session_state.get("last_auto_key", "")
    if validate_key(auto_key):
        _set_manual_mapping(key_to_cipher_mapping(auto_key))


def _on_swap_letters() -> None:
    """Callback tombol Tukar Dua Huruf pada editor manual."""
    ch_a = st.session_state.get("swap_letter_a", "A")
    ch_b = st.session_state.get("swap_letter_b", "B")
    swapped = swap_cipher_mappings(st.session_state["manual_mapping"], ch_a, ch_b)
    _set_manual_mapping(swapped)


def _on_reset_mapping() -> None:
    """Callback tombol Reset pada editor manual."""
    _set_manual_mapping(empty_mapping())


def _clear_auto_crack_state() -> None:
    """Menghapus hasil pemecahan otomatis lama saat ciphertext baru dikirim ke Tab 3."""
    st.session_state["last_auto_key"] = ""
    st.session_state["last_auto_result"] = None


def _render_encrypt_tab() -> None:
    """Merender Tab 1: Enkripsi Caesar dan Substitusi Monoalfabetik."""
    st.subheader("Enkripsi Pesan")
    st.caption(
        "Uji enkripsi teks Bahasa Indonesia atau Inggris sambil menjaga kapitalisasi, spasi, angka, dan tanda baca."
    )

    sample_cols = st.columns(4)
    if sample_cols[0].button("Contoh Berita ID", width="stretch"):
        st.session_state["encrypt_plaintext"] = DEMO_SAMPLES["id"]
        st.rerun()
    if sample_cols[1].button("Contoh Berita EN", width="stretch"):
        st.session_state["encrypt_plaintext"] = DEMO_SAMPLES["en"]
        st.rerun()
    if sample_cols[2].button("Acak Holdout ID", width="stretch"):
        st.session_state["encrypt_plaintext"] = load_holdout_sample("id")
        st.rerun()
    if sample_cols[3].button("Acak Holdout EN", width="stretch"):
        st.session_state["encrypt_plaintext"] = load_holdout_sample("en")
        st.rerun()

    plaintext = st.text_area(
        "Teks Asli (Plaintext)",
        key="encrypt_plaintext",
        height=160,
        placeholder="Masukkan teks yang akan dienkripsi...",
    )

    method = st.radio(
        "Algoritma Cipher",
        options=["Caesar Cipher", "Substitusi Monoalfabetik"],
        horizontal=True,
    )

    ciphertext = ""
    if method == "Caesar Cipher":
        shift = st.slider("Pergeseran (Shift)", min_value=0, max_value=25, value=7)
        ciphertext = caesar_encrypt(plaintext, shift)
        st.info(f"Pergeseran aktif: **+{shift}** (A → {ALPHABET[shift]})")
    else:
        key_cols = st.columns([1, 1, 2])
        seed_val = key_cols[0].number_input(
            "Seed Acak", min_value=0, max_value=999999, value=42, step=1
        )
        if key_cols[1].button("Buat Kunci dari Seed", width="stretch"):
            st.session_state["sub_key_input"] = generate_key(seed=int(seed_val))
            st.rerun()
        if key_cols[2].button("Buat Kunci Acak Baru", width="stretch"):
            st.session_state["sub_key_input"] = generate_key(seed=None)
            st.rerun()

        key_input = (
            st.text_input(
                "Kunci Substitusi (26 huruf unik A-Z, indeks 0=A .. 25=Z)",
                key="sub_key_input",
                max_chars=26,
            )
            .strip()
            .upper()
        )

        if validate_key(key_input):
            ciphertext = substitution_encrypt(plaintext, key_input)
            key_df = pd.DataFrame(
                [list(key_input)], columns=list(ALPHABET), index=["Cipher"]
            )
            st.dataframe(key_df, width="stretch")
        else:
            st.error(
                "Kunci substitusi tidak valid. Harus tepat 26 huruf unik kapital A–Z tanpa duplikasi."
            )

    st.text_area(
        "Hasil Ciphertext",
        value=ciphertext,
        height=160,
        disabled=True,
    )
    st.caption(
        f"Jumlah total karakter: {len(plaintext)} | Jumlah huruf alfabet (A–Z): {len(clean_text(plaintext))}"
    )

    if ciphertext and st.button(
        "Kirim Ciphertext ke Tab Analisis & Pecahkan →",
        type="primary",
    ):
        st.session_state["analysis_ciphertext"] = ciphertext
        st.session_state["crack_ciphertext"] = ciphertext
        _clear_auto_crack_state()
        st.success("Ciphertext sudah disalin ke Tab **Analisis** dan Tab **Pecahkan**.")


def _render_analysis_tab() -> None:
    """Merender Tab 2: Analisis Frekuensi, Chi-square, IC, dan Top N-gram."""
    st.subheader("Analisis Statistik & Frekuensi")
    st.caption(
        "Bandingkan distribusi huruf ciphertext terhadap korpus referensi Leipzig untuk melihat jejak statistik bahasa."
    )

    ctrl_cols = st.columns([3, 1])
    ciphertext = ctrl_cols[0].text_area(
        "Ciphertext untuk Dianalisis",
        key="analysis_ciphertext",
        height=150,
        placeholder="Tempelkan ciphertext di sini...",
    )
    lang_choice = ctrl_cols[1].selectbox(
        "Bahasa Referensi",
        options=["id", "en"],
        format_func=lambda code: "Indonesia (id)" if code == "id" else "Inggris (en)",
    )

    if st.button("Kirim ke Tab Pecahkan →"):
        st.session_state["crack_ciphertext"] = ciphertext
        _clear_auto_crack_state()
        st.success("Ciphertext disalin ke Tab **Pecahkan**.")

    cleaned = clean_text(ciphertext)
    if not cleaned:
        st.warning("Masukkan teks yang mengandung minimal satu huruf alfabet A–Z.")
        return

    ref = _cached_reference(lang_choice)
    cipher_freqs = letter_frequencies(ciphertext)
    chi_val = chi_square(ciphertext, ref["unigram"])
    ic_val = index_of_coincidence(ciphertext)

    m1, m2, m3 = st.columns(3)
    m1.metric("Jumlah Huruf (A–Z)", f"{len(cleaned):,}")
    m2.metric(f"Chi-square vs {lang_choice.upper()}", f"{chi_val:,.2f}")
    m3.metric("Index of Coincidence (IC)", f"{ic_val:.4f}")

    if ic_val >= 0.055:
        st.caption(
            "IC mendekati karakteristik teks monoalfabetik/bahasa alami (~0.060–0.075)."
        )
    elif len(cleaned) >= 2:
        st.caption(
            "IC rendah (~0.038 mengindikasikan distribusi mendekati acak atau teks terlalu pendek)."
        )

    chart_order = st.radio(
        "Urutan Grafik Frekuensi",
        options=["Urut A–Z", "Urut % Tertinggi (Mode Cermin)"],
        horizontal=True,
    )
    fig = build_frequency_chart(
        cipher_freqs,
        ref["unigram"],
        lang_choice,
        sort_by_freq=(chart_order == "Urut % Tertinggi (Mode Cermin)"),
    )
    st.pyplot(fig, width="stretch")
    plt.close(fig)

    ng_cols = st.columns(2)
    with ng_cols[0]:
        st.markdown("**Top 10 Bigram Ciphertext**")
        bi_df = pd.DataFrame(
            top_ngrams(ciphertext, 2, k=10),
            columns=["Bigram", "Jumlah"],
        )
        st.dataframe(bi_df, width="stretch", hide_index=True)

    with ng_cols[1]:
        st.markdown("**Top 10 Trigram Ciphertext**")
        tri_df = pd.DataFrame(
            top_ngrams(ciphertext, 3, k=10),
            columns=["Trigram", "Jumlah"],
        )
        st.dataframe(tri_df, width="stretch", hide_index=True)


def _render_crack_tab() -> None:
    """Merender Tab 3: Pemecahan Otomatis & Editor Pemetaan Manual Real-Time."""
    st.subheader("Pemecahan Cipher & Editor Pemetaan Manual")

    ciphertext = st.text_area(
        "Ciphertext yang Akan Dipecahkan",
        key="crack_ciphertext",
        height=140,
        placeholder="Tempelkan ciphertext di sini...",
    )

    opt_cols = st.columns(2)
    lang_mode = opt_cols[0].radio(
        "Mode Bahasa",
        options=["Manual", "Deteksi Otomatis"],
        horizontal=True,
    )
    manual_lang = opt_cols[0].selectbox(
        "Pilih Bahasa Referensi",
        options=["id", "en"],
        disabled=(lang_mode == "Deteksi Otomatis"),
        format_func=lambda code: "Indonesia (id)" if code == "id" else "Inggris (en)",
    )
    crack_method = opt_cols[1].selectbox(
        "Metode Pemecahan Otomatis",
        options=[
            "Substitusi - Hill Climbing",
            "Substitusi - Tebakan Frekuensi Saja",
            "Caesar Cipher",
        ],
    )

    with st.expander("Pengaturan Lanjutan Hill Climbing"):
        adv_cols = st.columns(3)
        hc_restarts = int(
            adv_cols[0].number_input("Restarts", min_value=1, max_value=100, value=20)
        )
        hc_iterations = int(
            adv_cols[1].number_input(
                "Iterasi per Restart",
                min_value=100,
                max_value=10000,
                value=3000,
                step=500,
            )
        )
        hc_seed = int(
            adv_cols[2].number_input("Seed", min_value=0, max_value=999999, value=42)
        )

    if st.button("Pecahkan Otomatis", type="primary"):
        if not clean_text(ciphertext):
            st.warning("Ciphertext tidak mengandung huruf alfabet A–Z.")
        else:
            with st.spinner("Menganalisis ciphertext dan mencari pemetaan terbaik..."):
                used_lang = (
                    detect_language(ciphertext)
                    if lang_mode == "Deteksi Otomatis"
                    else manual_lang
                )

                if crack_method == "Caesar Cipher":
                    best_shift, decoded = crack_caesar(ciphertext, used_lang)
                    found_key = caesar_shift_to_key(best_shift)
                    info_msg = f"Bahasa: **{used_lang.upper()}** | Metode: **Caesar** | Shift terbaik: **+{best_shift}**"
                elif crack_method == "Substitusi - Tebakan Frekuensi Saja":
                    found_key = frequency_guess(ciphertext, used_lang)
                    decoded = apply_cipher_mapping(
                        ciphertext, key_to_cipher_mapping(found_key)
                    )
                    info_msg = f"Bahasa: **{used_lang.upper()}** | Metode: **Tebakan Frekuensi**"
                else:
                    found_key, decoded, best_score = hill_climb(
                        ciphertext,
                        used_lang,
                        restarts=hc_restarts,
                        iterations=hc_iterations,
                        seed=hc_seed,
                    )
                    info_msg = (
                        f"Bahasa: **{used_lang.upper()}** | Metode: **Hill Climbing** | "
                        f"Skor N-gram: **{best_score:,.2f}**"
                    )

                st.session_state["last_auto_key"] = found_key
                st.session_state["last_auto_result"] = {
                    "lang": used_lang,
                    "key": found_key,
                    "plaintext": decoded,
                    "info": info_msg,
                }

    auto_res = st.session_state.get("last_auto_result")
    if auto_res:
        st.success(auto_res["info"])
        st.code(f"Kunci (A–Z → cipher): {auto_res['key']}")
        st.text_area(
            "Hasil Dekripsi Otomatis",
            value=auto_res["plaintext"],
            height=130,
            disabled=True,
        )

    st.divider()
    st.markdown("### Editor Pemetaan Manual (Cipher → Plain)")
    st.caption(
        "Ubah pasangan huruf di bawah untuk memperbaiki dekripsi secara langsung (real-time). "
        "Simbol `●` menandakan huruf muncul pada ciphertext."
    )

    helper_cols = st.columns([1.4, 0.7, 0.7, 1.0, 0.9])
    helper_cols[0].button(
        "Terapkan Tebakan Otomatis",
        on_click=_on_apply_auto_guess,
        disabled=not validate_key(st.session_state.get("last_auto_key", "")),
        width="stretch",
    )
    helper_cols[1].selectbox(
        "Huruf A",
        options=list(ALPHABET),
        key="swap_letter_a",
        label_visibility="collapsed",
    )
    helper_cols[2].selectbox(
        "Huruf B",
        options=list(ALPHABET),
        index=1,
        key="swap_letter_b",
        label_visibility="collapsed",
    )
    helper_cols[3].button(
        "Tukar Dua Huruf",
        on_click=_on_swap_letters,
        width="stretch",
    )
    helper_cols[4].button(
        "Reset",
        on_click=_on_reset_mapping,
        width="stretch",
    )

    present_letters = set(clean_text(ciphertext))
    current_mapping = st.session_state["manual_mapping"]
    collisions = find_mapping_collisions(current_mapping)
    collided_ciphers = {
        cipher_ch for cipher_group in collisions.values() for cipher_ch in cipher_group
    }

    mapped_present, total_present, mapped_all = mapping_coverage(
        ciphertext, current_mapping
    )
    stat_cols = st.columns(3)
    stat_cols[0].metric(
        "Huruf Ciphertext Terpetakan",
        f"{mapped_present} / {total_present}",
    )
    stat_cols[1].metric("Total Alfabet Terpetakan", f"{mapped_all} / 26")
    stat_cols[2].metric("Bentrok Huruf Plaintext", f"{len(collisions)}")

    if collisions:
        detail = "; ".join(
            f"Plain **{plain_ch}** ← Cipher {', '.join(ciphers)}"
            for plain_ch, ciphers in collisions.items()
        )
        st.warning(f"Terjadi bentrok/duplikasi huruf plaintext: {detail}")

    options = ["", *ALPHABET]
    cols_per_row = 7
    for row_start in range(0, len(ALPHABET), cols_per_row):
        row_letters = ALPHABET[row_start : row_start + cols_per_row]
        cols = st.columns(cols_per_row)
        for offset, cipher_ch in enumerate(row_letters):
            is_present = cipher_ch in present_letters
            is_mapped = bool(current_mapping.get(cipher_ch))
            badge = (
                "⚠️" if cipher_ch in collided_ciphers else ("✅" if is_mapped else "⬜")
            )
            presence_dot = "●" if is_present else "○"
            with cols[offset]:
                st.markdown(f"**{cipher_ch}** {presence_dot} {badge}")
                st.selectbox(
                    f"Pemetaan {cipher_ch}",
                    options=options,
                    key=f"map_cell_{cipher_ch}",
                    on_change=_on_cell_change,
                    args=(cipher_ch,),
                    label_visibility="collapsed",
                )

    mask_unmapped = st.checkbox(
        "Tampilkan huruf yang belum dipetakan sebagai `_` (garis bawah)",
        value=False,
    )
    manual_plain = apply_cipher_mapping(
        ciphertext,
        st.session_state["manual_mapping"],
        unmapped_placeholder="_" if mask_unmapped else None,
    )
    eval_lang = (
        auto_res["lang"]
        if auto_res
        else (manual_lang if lang_mode == "Manual" else "id")
    )
    if clean_text(manual_plain):
        manual_score = score_text(manual_plain, eval_lang)
        st.caption(
            f"Skor N-gram hasil manual ({eval_lang.upper()}): **{manual_score:,.2f}**"
        )
    st.text_area(
        "Plaintext Hasil Pemetaan Manual (Real-Time)",
        value=manual_plain,
        height=150,
        disabled=True,
    )


def _render_evaluation_tab() -> None:
    """Merender Tab 4: Ringkasan dan Grafik Hasil Evaluasi dari folder results/."""
    st.subheader("Hasil Evaluasi Empiris (Akurasi vs Panjang Teks)")

    summary_df = load_evaluation_summary()
    plot_path = evaluation_plot_path()

    if summary_df is None and plot_path is None:
        st.info(
            "Data evaluasi belum tersedia di folder `results/` (`summary.csv` / `accuracy_vs_length.png`). "
            "Jalankan `python scripts/evaluate.py` (Milestone M5) untuk menghasilkan data benchmark nyata."
        )
        return

    if plot_path is not None:
        st.image(
            str(plot_path),
            caption="Grafik Perbandingan Akurasi Karakter vs Panjang Ciphertext",
            width="stretch",
        )

    if summary_df is not None:
        filter_cols = st.columns(2)
        lang_filter = filter_cols[0].selectbox(
            "Filter Bahasa",
            options=["Semua", "id", "en"],
        )
        method_options = ["Semua", *sorted(summary_df["method"].astype(str).unique())]
        method_filter = filter_cols[1].selectbox(
            "Filter Metode",
            options=method_options,
        )

        filtered = summary_df.copy()
        if lang_filter != "Semua":
            filtered = filtered[filtered["lang"] == lang_filter]
        if method_filter != "Semua":
            filtered = filtered[filtered["method"] == method_filter]

        st.dataframe(
            filtered.sort_values(["lang", "length", "method"]),
            width="stretch",
            hide_index=True,
        )


def main() -> None:
    """Titik masuk utama aplikasi Streamlit."""
    st.set_page_config(
        page_title="Analisis Frekuensi Cipher Substitusi",
        page_icon="🔐",
        layout="wide",
    )
    _init_session_state()

    st.title("🔐 Analisis Frekuensi Cipher Substitusi")
    st.caption(
        "Demonstrasi kriptanalisis klasik (Caesar & Monoalphabetic Substitution) pada korpus Berita Indonesia & Inggris."
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        ["1. Enkripsi", "2. Analisis", "3. Pecahkan", "4. Evaluasi"]
    )
    with tab1:
        _render_encrypt_tab()
    with tab2:
        _render_analysis_tab()
    with tab3:
        _render_crack_tab()
    with tab4:
        _render_evaluation_tab()


if __name__ == "__main__":
    main()
