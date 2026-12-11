"""Gjenbrukbare Matplotlib-plott for GUI-faner og automatisk PNG-rapportgenerering."""

import os
from typing import Dict, List
import numpy as np
from matplotlib.figure import Figure

from src.models import CodecResult
from src.cvd import CVD_PROFILES
from src.codecs import CODEC_NAMES

# Korte, ryddige navn til akseetiketter slik at tekst aldri kuttes eller overlapper
SHORT_CODEC_LABELS: Dict[str, str] = {
    "Standard JPEG (Huffman)": "Std. JPEG (Huff)",
    "1. Statisk AC (Order-0)": "1. Statisk AC",
    "2. Adaptiv AC (Order-0)": "2. Adaptiv AC",
    "3. Kontekst-AC (Order-1)": "3. Kontekst-AC",
    "4. JPEG QM-Coder": "4. QM-Coder",
    "5. JPEG2000 MQ-Coder": "5. MQ-Coder",
    "6. CABAC (H.264/HEVC)": "6. CABAC",
    "7. Range Coder (Subbotin)": "7. Range Coder",
    "8. rANS (12-bit ANS)": "8. rANS",
    "9. Bit-Plane BAC (EZW)": "9. Bit-Plane BAC",
    "10. CVD-MAC (CVD-Tilpasset)": "10. CVD-MAC",
}


def _short_label(name: str) -> str:
    return SHORT_CODEC_LABELS.get(name, name)


def _place_pareto_annotations(ax, times: List[float], bpps: List[float], names: List[str]) -> None:
    """Plasserer punktetiketter smart innenfor aksegrensene uten avklipping."""
    t_min, t_max = min(times), max(times)
    b_min, b_max = min(bpps), max(bpps)
    t_span = max(t_max - t_min, 1e-6)
    b_span = max(b_max - b_min, 1e-6)

    ax.set_xlim(t_min - t_span * 0.12, t_max + t_span * 0.16)
    ax.set_ylim(b_min - b_span * 0.14, b_max + b_span * 0.14)

    # Sorter og legg på små vertikale forskyvninger for nærliggende punkter
    placed = []
    for i, (t, b, nm) in enumerate(zip(times, bpps, names)):
        short = "Std" if i == 0 else nm.split(".")[0]
        near_right = (t - t_min) / t_span > 0.80
        near_top = (b - b_min) / b_span > 0.86

        dx = -7 if near_right else 6
        ha = "right" if near_right else "left"
        dy = -9 if near_top else 4

        # Unngå kollisjon med allerede plasserte etiketter
        for pt, pb, pdy in placed:
            if abs(t - pt) / t_span < 0.08 and abs(b - pb) / b_span < 0.06:
                dy = -10 if pdy >= 0 else 8
                break
        placed.append((t, b, dy))

        ax.annotate(
            short,
            (t, b),
            textcoords="offset points",
            xytext=(dx, dy),
            ha=ha,
            va="center",
            fontsize=8,
            fontweight="bold",
            color="#0F172A",
            clip_on=True,
        )


def plot_image_comparison(fig: Figure, original_rgb: np.ndarray, fe: Dict, profile: str) -> None:
    """Tegner 4-panels visuell sammenligning uten overlappende titler."""
    fig.clear()
    fig.set_facecolor("#FFFFFF")
    short_prof = profile.split(" (")[0]
    axes = fig.subplots(2, 2)
    panels = [
        (original_rgb, "Original (Normalt syn)"),
        (fe["orig_sim"], f"Simulert original ({short_prof})"),
        (fe["rgb_rec"], f"Rekonstruert RGB ({fe['rgb_psnr']:.1f} dB)"),
        (fe["rec_sim"], f"Simulert rekonstruert ({short_prof})\nCVD-PSNR: {fe['cvd_psnr']:.1f} dB"),
    ]
    for ax, (im, title) in zip(axes.flat, panels):
        ax.imshow(im)
        ax.set_title(title, fontsize=9.5, fontweight="bold", color="#0F172A", pad=6)
        ax.axis("off")
    fig.subplots_adjust(left=0.03, right=0.97, top=0.90, bottom=0.03, hspace=0.28, wspace=0.10)


def plot_coders_comparison(fig: Figure, results: List[CodecResult], profile: str) -> None:
    """Tegner BPP-søyler + Pareto-plott (kodetid vs BPP) for én CVD-profil."""
    fig.clear()
    fig.set_facecolor("#FFFFFF")
    short_prof = profile.split(" (")[0]
    ax1, ax2 = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.45, 1.0]})

    names = [r.codec for r in results]
    short_names = [_short_label(n) for n in names]
    bpps = [r.bpp for r in results]
    savings = [r.saving_vs_std_jpeg_pct for r in results]
    times = [r.encode_time_ms for r in results]
    colors = ["#64748B"] + ["#3B82F6"] * 9 + ["#10B981"]

    y_pos = np.arange(len(names))
    bars = ax1.barh(y_pos, bpps, color=colors, edgecolor="#1E293B", linewidth=0.5, height=0.72)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(short_names, fontsize=8.5, color="#1E293B")
    ax1.invert_yaxis()
    ax1.set_xlabel("Bits Per Pixel (BPP) — lavere er bedre", fontsize=8.5, color="#334155")
    ax1.set_title(f"Kompresjon ({short_prof})", fontsize=10, fontweight="bold", color="#0F172A", pad=8)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    max_bpp = max(bpps) if bpps else 1.0
    pad_x = max_bpp * 0.025
    for bar, bpp, sav in zip(bars, bpps, savings):
        ax1.text(
            bpp + pad_x,
            bar.get_y() + bar.get_height() / 2,
            f"{bpp:.3f} ({sav:+.1f}%)",
            va="center",
            ha="left",
            fontsize=8,
            color="#0F172A",
            clip_on=True,
        )
    ax1.set_xlim(0, max_bpp * 1.48)

    ax2.scatter(times, bpps, c=colors, s=72, edgecolors="#0F172A", linewidths=0.7, zorder=3)
    _place_pareto_annotations(ax2, times, bpps, names)
    ax2.set_xlabel("Kodetid (ms)", fontsize=8.5, color="#334155")
    ax2.set_ylabel("BPP", fontsize=8.5, color="#334155")
    ax2.set_title("Hastighet vs. Kompresjon", fontsize=10, fontweight="bold", color="#0F172A", pad=8)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=1.5, w_pad=2.0)


def plot_cvd_matrix(fig: Figure, all_res: List[CodecResult]) -> None:
    """Tegner BPP-heatmap (11 kodere x 5 CVD-typer) + RGB PSNR vs CVD-PSNR."""
    fig.clear()
    fig.set_facecolor("#FFFFFF")
    ax1, ax2 = fig.subplots(2, 1, gridspec_kw={"height_ratios": [1.65, 1.0]})

    mat = np.zeros((len(CODEC_NAMES), len(CVD_PROFILES)))
    lookup = {(r.codec, r.profile): r for r in all_res}
    for i, c in enumerate(CODEC_NAMES):
        for j, p in enumerate(CVD_PROFILES):
            mat[i, j] = lookup[(c, p)].bpp

    im = ax1.imshow(mat, cmap="YlGnBu_r", aspect="auto")
    short_profs = [p.split(" ")[0] for p in CVD_PROFILES]
    short_codecs = [_short_label(c) for c in CODEC_NAMES]
    ax1.set_xticks(np.arange(len(CVD_PROFILES)))
    ax1.set_xticklabels(short_profs, fontsize=9, fontweight="bold", color="#0F172A")
    ax1.set_yticks(np.arange(len(CODEC_NAMES)))
    ax1.set_yticklabels(short_codecs, fontsize=8.5, color="#1E293B")
    ax1.set_title("BPP-matrise: 10 Aritmetiske Kodere vs. Standard JPEG", fontsize=10, fontweight="bold", color="#0F172A", pad=8)

    v_mid = (float(mat.min()) + float(mat.max())) * 0.5
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            txt_col = "#FFFFFF" if val < v_mid else "#0F172A"
            ax1.text(j, i, f"{val:.3f}", ha="center", va="center", color=txt_col, fontsize=8, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax1, pad=0.02, fraction=0.04)
    cbar.set_label("BPP", fontsize=8.5, color="#334155")
    cbar.ax.tick_params(labelsize=8)

    rgb_psnrs = [lookup[(CODEC_NAMES[0], p)].rgb_psnr_db for p in CVD_PROFILES]
    cvd_psnrs = [lookup[(CODEC_NAMES[0], p)].cvd_psnr_db for p in CVD_PROFILES]
    x = np.arange(len(CVD_PROFILES))
    w = 0.34
    b1 = ax2.bar(x - w / 2, rgb_psnrs, width=w, label="RGB PSNR (dB)", color="#94A3B8", edgecolor="#334155", linewidth=0.5)
    b2 = ax2.bar(x + w / 2, cvd_psnrs, width=w, label="CVD-Perseptuell PSNR (dB)", color="#10B981", edgecolor="#065F46", linewidth=0.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_profs, fontsize=9, color="#0F172A")
    ax2.set_ylabel("PSNR (dB)", fontsize=8.5, color="#334155")
    max_p = max(max(rgb_psnrs), max(cvd_psnrs), 32.0)
    ax2.set_ylim(0, max_p * 1.44)
    ax2.set_title("Perseptuell bildekvalitet (RGB vs. CVD-PSNR)", fontsize=10, fontweight="bold", color="#0F172A", pad=8)
    ax2.legend(fontsize=8.2, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.01))
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    for bar in b1:
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.6, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8, color="#334155")
    for bar in b2:
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.6, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=8, fontweight="bold", color="#065F46")

    fig.tight_layout(pad=1.5, h_pad=2.2)


def save_all_benchmark_figures(
    all_fe: Dict[str, Dict],
    all_res: List[CodecResult],
    out_dir: str,
    quality: int = 75,
) -> List[str]:
    """Eksporterer 3 høyoppløselige PNG-figurer til valgt mappe (uten krav til aktiv GUI)."""
    os.makedirs(out_dir, exist_ok=True)
    saved: List[str] = []
    lookup = {(r.codec, r.profile): r for r in all_res}

    # Figur 1: CVD-matrise + PSNR
    fig1 = Figure(figsize=(10.8, 8.6), dpi=200, facecolor="white")
    plot_cvd_matrix(fig1, all_res)
    p1 = os.path.join(out_dir, "visualisering_cvd_matrise.png")
    fig1.savefig(p1, dpi=200, bbox_inches="tight")
    saved.append(p1)

    # Figur 2: Gjennomsnittlig CVD-sparing (%) + Pareto
    fig2 = Figure(figsize=(12.2, 5.8), dpi=200, facecolor="white")
    ax1, ax2 = fig2.subplots(1, 2, gridspec_kw={"width_ratios": [1.4, 1.0]})
    avg_bpp = [sum(lookup[(c, p)].bpp for p in CVD_PROFILES[1:]) / 4.0 for c in CODEC_NAMES]
    avg_sav = [sum(lookup[(c, p)].saving_vs_std_jpeg_pct for p in CVD_PROFILES[1:]) / 4.0 for c in CODEC_NAMES]
    avg_ms = [sum(lookup[(c, p)].encode_time_ms for p in CVD_PROFILES) / len(CVD_PROFILES) for c in CODEC_NAMES]
    colors = ["#64748B"] + ["#3B82F6"] * 9 + ["#10B981"]

    y_pos = np.arange(len(CODEC_NAMES))
    bar_colors = ["#EF4444" if s < 0 else c for s, c in zip(avg_sav, colors)]
    bars = ax1.barh(y_pos, avg_sav, color=bar_colors, edgecolor="#1E293B", linewidth=0.5, height=0.72)
    ax1.axvline(0, color="#334155", linewidth=0.9)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([_short_label(c) for c in CODEC_NAMES], fontsize=9, color="#1E293B")
    ax1.invert_yaxis()
    ax1.set_xlabel("Gjennomsnittlig datareduksjon mot standard normal JPEG (%)", fontsize=9)
    ax1.set_title(f"Snitt sparing på tvers av 4 CVD-typer (Q={quality})", fontsize=10.5, fontweight="bold", pad=8)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    min_s = min(0.0, min(avg_sav))
    max_s = max(5.0, max(avg_sav))
    span = max_s - min_s
    for bar, sav, bpp in zip(bars, avg_sav, avg_bpp):
        x_txt = max(sav, 0.0) + span * 0.025
        ax1.text(x_txt, bar.get_y() + bar.get_height() / 2, f"{sav:+.1f}% ({bpp:.3f} BPP)", va="center", fontsize=8.5, color="#0F172A")
    ax1.set_xlim(min_s - (span * 0.10 if min_s < 0 else 0.0), max_s + span * 0.48)

    ax2.scatter(avg_ms, avg_bpp, c=colors, s=85, edgecolors="#0F172A", linewidths=0.7, zorder=3)
    _place_pareto_annotations(ax2, avg_ms, avg_bpp, CODEC_NAMES)
    ax2.set_xlabel("Gjennomsnittlig kodetid (ms)", fontsize=9)
    ax2.set_ylabel("Snitt CVD BPP (lavere er bedre)", fontsize=9)
    ax2.set_title("Hastighet vs. Kompresjon (Pareto)", fontsize=10.5, fontweight="bold", pad=8)
    ax2.grid(True, linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    fig2.tight_layout(pad=1.6, w_pad=2.0)
    p2 = os.path.join(out_dir, "visualisering_kodere_sammenligning.png")
    fig2.savefig(p2, dpi=200, bbox_inches="tight")
    saved.append(p2)

    # Figur 3: Visuell sammenligning over alle 5 CVD-typer
    fig3 = Figure(figsize=(15, 6.8), dpi=200, facecolor="white")
    axes = fig3.subplots(2, 5)
    for j, p in enumerate(CVD_PROFILES):
        fe = all_fe[p]
        short_p = p.split(" ")[0]
        axes[0, j].imshow(fe["orig_sim"])
        axes[0, j].set_title(f"{short_p}\n(Simulert original)", fontsize=9.5, fontweight="bold", pad=6)
        axes[0, j].axis("off")
        axes[1, j].imshow(fe["rec_sim"])
        axes[1, j].set_title(f"CVD-JPEG rekonstruert\nCVD-PSNR: {fe['cvd_psnr']:.1f} dB", fontsize=9, pad=6)
        axes[1, j].axis("off")
    fig3.suptitle(f"Visuell sammenligning: Simulert original vs. CVD-tilpasset rekonstruksjon (Q={quality})", fontsize=12, fontweight="bold", y=0.98)
    fig3.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.03, hspace=0.32, wspace=0.08)
    p3 = os.path.join(out_dir, "visualisering_cvd_bilder.png")
    fig3.savefig(p3, dpi=200, bbox_inches="tight")
    saved.append(p3)

    return saved
