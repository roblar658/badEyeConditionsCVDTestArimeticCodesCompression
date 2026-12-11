"""Anbefalingsmotor som kårer beste JPEG-konvertering og aritmetiske koder for hver CVD-sykdom separat."""

import csv
from collections import defaultdict
from typing import Dict, List

from src.models import CodecResult, ConditionRecommendation
from src.cvd import CVD_PROFILES, CVD_PIPELINE_CONFIG
from src.codecs import CODEC_NAMES

BINARY_STANDARD_CODECS = {
    "4. JPEG QM-Coder",
    "5. JPEG2000 MQ-Coder",
    "6. CABAC (H.264/HEVC)",
}


def aggregate_multi_image_results(all_runs: List[List[CodecResult]]) -> List[CodecResult]:
    """Beregner gjennomsnittlige CodecResult-verdier på tvers av flere testbilder."""
    grouped: Dict[tuple, List[CodecResult]] = defaultdict(list)
    for run in all_runs:
        for r in run:
            grouped[(r.profile, r.codec)].append(r)

    averaged: List[CodecResult] = []
    for prof in CVD_PROFILES:
        for codec in CODEC_NAMES:
            items = grouped.get((prof, codec), [])
            if not items:
                continue
            n = len(items)
            averaged.append(CodecResult(
                profile=prof,
                codec=codec,
                compressed_bytes=int(round(sum(x.compressed_bytes for x in items) / n)),
                raw_bytes=int(round(sum(x.raw_bytes for x in items) / n)),
                bpp=sum(x.bpp for x in items) / n,
                compression_ratio=sum(x.compression_ratio for x in items) / n,
                saving_vs_std_jpeg_pct=sum(x.saving_vs_std_jpeg_pct for x in items) / n,
                rgb_psnr_db=sum(x.rgb_psnr_db for x in items) / n,
                cvd_psnr_db=sum(x.cvd_psnr_db for x in items) / n,
                encode_time_ms=sum(x.encode_time_ms for x in items) / n,
            ))
    return averaged


def _format_conversion_summary(profile: str) -> str:
    cfg = CVD_PIPELINE_CONFIG[profile]
    kr, kg, kb = cfg["y_weights"]
    sc_y, sc_cb, sc_cr = cfg["q_scales"]
    f_cb, f_cr = cfg["subsampling"]
    sub_map = {0: "droppet (0)", 1: "4:4:4", 2: "4:2:0", 4: "4:1:0"}
    return (
        f"Y=({kr:.2f}R+{kg:.2f}G+{kb:.2f}B) | "
        f"Subsampling Cb:{sub_map.get(f_cb, str(f_cb))}, Cr:{sub_map.get(f_cr, str(f_cr))} | "
        f"Q-skala Y:{sc_y:.1f}x, Cb:{sc_cb:.1f}x, Cr:{sc_cr:.1f}x"
    )


def _build_rationale(
    profile: str,
    best_comp: CodecResult,
    best_speed: CodecResult,
    best_bin: CodecResult,
    std_cvd: CodecResult,
) -> str:
    extra_over_huff = (1.0 - best_comp.bpp / max(std_cvd.bpp, 1e-6)) * 100.0
    if profile == "Normal":
        return (
            f"For normalt syn bevares BT.601 YCbCr (4:2:0). {best_comp.codec} gir best kompresjon "
            f"({best_comp.saving_vs_std_jpeg_pct:+.1f}% mot vanlig JPEG) ved å separere DC/AC-kontekster. "
            f"Trenger du sanntidsytelse, velg {best_speed.codec} ({best_speed.encode_time_ms:.1f} ms)."
        )
    if profile == "Akromatopsi (Total)":
        return (
            f"Ved total fargeblindhet fjernes både Cb og Cr (4:0:0), som alene gir høy CVD-PSNR ({best_comp.cvd_psnr_db:.1f} dB). "
            f"{best_comp.codec} er best valg ({best_comp.saving_vs_std_jpeg_pct:+.1f}% sparing mot vanlig JPEG, "
            f"{extra_over_huff:+.1f}% ekstra over Huffman) ved å kode tomme kromakanaler med 1 bit og optimalisere Y-kanalen. "
            f"For ekstrem hastighet anbefales {best_speed.codec} ({best_speed.encode_time_ms:.1f} ms)."
        )
    if "Protanopi" in profile or "Deuteranopi" in profile:
        return (
            f"Manglende rød–grønn-skille gjør Cr-kanalen nesten ekstremt sparsom (4:1:0 + 3.5–3.8x kvantisering), "
            f"mens blå–gul (Cb) beholdes skarp (CVD-PSNR {best_comp.cvd_psnr_db:.1f} dB). "
            f"{best_comp.codec} utnytter den høye EOB/null-tettheten i Cr best ({best_comp.saving_vs_std_jpeg_pct:+.1f}% total sparing). "
            f"For maskinvare/standarder velg {best_bin.codec}; for sanntid velg {best_speed.codec}."
        )
    if "Tritanopi" in profile:
        return (
            f"Manglende S-kjegler (blå–gul) lar oss komprimere Cb hardt (4:1:0 + 3.8x) mens rød–grønn (Cr) holdes skarp "
            f"(CVD-PSNR {best_comp.cvd_psnr_db:.1f} dB). {best_comp.codec} tilpasser sparsomhetsprior direkte til Cb "
            f"og gir {best_comp.saving_vs_std_jpeg_pct:+.1f}% total datareduksjon. "
            f"For sanntid er {best_speed.codec} ({best_speed.encode_time_ms:.1f} ms) raskest."
        )
    # Anomal trikromasi (Protanomali, Deuteranomali, Tritanomali)
    axis = "Cb (blå–gul)" if "Tritanomali" in profile else "Cr (rød–grønn)"
    return (
        f"Ved anomal trikromasi har brukeren fortsatt noe rest-fargesyn; derfor brukes moderat 4:2:0 + ~2x kvantisering "
        f"på {axis} slik at opplevd kvalitet forblir svært høy (CVD-PSNR {best_comp.cvd_psnr_db:.1f} dB). "
        f"{best_comp.codec} vinner klart på filstørrelse ({best_comp.saving_vs_std_jpeg_pct:+.1f}% sparing mot vanlig JPEG), "
        f"mens {best_speed.codec} er beste lettvektsvalg ({best_speed.encode_time_ms:.1f} ms)."
    )


def recommend_per_condition(results: List[CodecResult]) -> List[ConditionRecommendation]:
    """Analyserer alle 11 kodere og returnerer konkret anbefaling for hver CVD-sykdom separat."""
    by_prof: Dict[str, List[CodecResult]] = defaultdict(list)
    for r in results:
        by_prof[r.profile].append(r)

    # Normal standard JPEG baseline BPP
    std_norm_bpp = 0.0
    if "Normal" in by_prof:
        m = next((r for r in by_prof["Normal"] if r.codec == CODEC_NAMES[0]), None)
        if m:
            std_norm_bpp = m.bpp

    recs: List[ConditionRecommendation] = []
    for prof in CVD_PROFILES:
        items = by_prof.get(prof, [])
        if not items:
            continue
        cfg = CVD_PIPELINE_CONFIG[prof]
        std_cvd = next((r for r in items if r.codec == CODEC_NAMES[0]), items[0])
        if std_norm_bpp <= 0:
            std_norm_bpp = std_cvd.bpp

        arith_only = [r for r in items if r.codec != CODEC_NAMES[0]]
        # 1. Beste kompresjon (lavest BPP)
        best_comp = min(arith_only, key=lambda r: r.bpp)

        # 2. Beste hastighet / sanntid blant aritmetiske kodere som slår standard JPEG (CVD-Huffman)
        better_than_huff = [r for r in arith_only if r.bpp < std_cvd.bpp]
        speed_pool = better_than_huff if better_than_huff else arith_only
        best_speed = min(speed_pool, key=lambda r: r.encode_time_ms)

        # 3. Beste standardkompatible / binære aritmetiske koder (QM, MQ, CABAC)
        bin_pool = [r for r in arith_only if r.codec in BINARY_STANDARD_CODECS]
        best_bin = min(bin_pool, key=lambda r: r.bpp) if bin_pool else best_comp

        # 4. Samlet hovedanbefaling (vektet normalisert score: 75 % kompresjon + 25 % hastighet)
        min_bpp = min(r.bpp for r in arith_only)
        max_bpp = max(r.bpp for r in arith_only)
        min_t = min(r.encode_time_ms for r in arith_only)
        max_t = max(r.encode_time_ms for r in arith_only)

        def score(r: CodecResult) -> float:
            nb = (r.bpp - min_bpp) / max(max_bpp - min_bpp, 1e-6)
            nt = (r.encode_time_ms - min_t) / max(max_t - min_t, 1e-6)
            return 0.75 * nb + 0.25 * nt

        overall = min(arith_only, key=score)

        recs.append(ConditionRecommendation(
            profile=prof,
            category=cfg["category"],
            affected_cones=cfg["affected_cones"],
            prevalence=cfg["prevalence"],
            recommended_conversion=_format_conversion_summary(prof),
            std_jpeg_normal_bpp=std_norm_bpp,
            std_jpeg_cvd_bpp=std_cvd.bpp,
            rgb_psnr_db=best_comp.rgb_psnr_db,
            cvd_psnr_db=best_comp.cvd_psnr_db,
            best_compression_codec=best_comp.codec,
            best_compression_bpp=best_comp.bpp,
            best_compression_saving_pct=best_comp.saving_vs_std_jpeg_pct,
            best_compression_time_ms=best_comp.encode_time_ms,
            best_speed_codec=best_speed.codec,
            best_speed_bpp=best_speed.bpp,
            best_speed_saving_pct=best_speed.saving_vs_std_jpeg_pct,
            best_speed_time_ms=best_speed.encode_time_ms,
            best_binary_codec=best_bin.codec,
            best_binary_bpp=best_bin.bpp,
            best_binary_saving_pct=best_bin.saving_vs_std_jpeg_pct,
            best_binary_time_ms=best_bin.encode_time_ms,
            overall_best_codec=overall.codec,
            overall_bpp=overall.bpp,
            overall_saving_pct=overall.saving_vs_std_jpeg_pct,
            overall_time_ms=overall.encode_time_ms,
            rationale=_build_rationale(prof, best_comp, best_speed, best_bin, std_cvd),
        ))
    return recs


def export_recommendations_csv(recs: List[ConditionRecommendation], path: str) -> None:
    """Lagrer per-sykdom anbefalinger til CSV."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "Sykdom_Profil", "Kategori", "Pavirka_Kjegler", "Utbredelse",
            "Anbefalt_Farge_Kvantisering",
            "Std_JPEG_Normal_BPP", "Std_JPEG_CVD_BPP", "RGB_PSNR_dB", "CVD_PSNR_dB",
            "Best_Kompresjon_Koder", "Best_Kompresjon_BPP", "Best_Kompresjon_Sparing_Pct",
            "Best_Sanntid_Koder", "Best_Sanntid_BPP", "Best_Sanntid_Sparing_Pct", "Best_Sanntid_Tid_ms",
            "Best_Binaer_Standard_Koder", "Best_Binaer_BPP", "Best_Binaer_Sparing_Pct",
            "Hovedanbefaling_Koder", "Hovedanbefaling_BPP", "Hovedanbefaling_Sparing_Pct",
            "Begrunnelse",
        ])
        for r in recs:
            w.writerow([
                r.profile, r.category, r.affected_cones, r.prevalence,
                r.recommended_conversion,
                round(r.std_jpeg_normal_bpp, 4), round(r.std_jpeg_cvd_bpp, 4),
                round(r.rgb_psnr_db, 2), round(r.cvd_psnr_db, 2),
                r.best_compression_codec, round(r.best_compression_bpp, 4), round(r.best_compression_saving_pct, 2),
                r.best_speed_codec, round(r.best_speed_bpp, 4), round(r.best_speed_saving_pct, 2), round(r.best_speed_time_ms, 2),
                r.best_binary_codec, round(r.best_binary_bpp, 4), round(r.best_binary_saving_pct, 2),
                r.overall_best_codec, round(r.overall_bpp, 4), round(r.overall_saving_pct, 2),
                r.rationale,
            ])


def export_recommendations_markdown(
    recs: List[ConditionRecommendation],
    path: str,
    image_names: List[str],
    quality: int = 75,
) -> None:
    """Genererer lesbar Markdown-rapport med anbefalt beste valg for hver CVD-sykdom."""
    lines = [
        "# Anbefalt JPEG-konvertering og aritmetisk koder per fargeblindhetstype",
        "",
        f"**Testgrunnlag:** {len(image_names)} bilder ({', '.join(image_names)}) ved JPEG-kvalitet `Q={quality}`.",
        "",
        "## Oppsummeringstabell — Beste valg per sykdom",
        "",
        "| Sykdom / Tilstand | Hovedanbefaling (BPP / Sparing) | Beste sanntidsvalg (Tid / Sparing) | Beste binære standard | CVD-PSNR |",
        "| :--- | :--- | :--- | :--- | :---: |",
    ]
    for r in recs:
        lines.append(
            f"| **{r.profile}** | {r.overall_best_codec} ({r.overall_bpp:.3f} BPP / {r.overall_saving_pct:+.1f}%) "
            f"| {r.best_speed_codec} ({r.best_speed_time_ms:.1f} ms / {r.best_speed_saving_pct:+.1f}%) "
            f"| {r.best_binary_codec} ({r.best_binary_saving_pct:+.1f}%) "
            f"| {r.cvd_psnr_db:.2f} dB |"
        )
    lines.append("")
    lines.append("## Detaljert anbefaling for hver enkelt tilstand")
    lines.append("")
    for r in recs:
        lines.extend([
            f"### {r.profile} — *{r.category}*",
            f"- **Påvirkede fotoreseptorer:** {r.affected_cones} ({r.prevalence})",
            f"- **Anbefalt farge- og kvantiseringsoppsett:** `{r.recommended_conversion}`",
            f"- **Beste valg for maksimal kompresjon:** **{r.best_compression_codec}** — `{r.best_compression_bpp:.3f} BPP` (**{r.best_compression_saving_pct:+.1f}%** mot vanlig JPEG, kodetid {r.best_compression_time_ms:.1f} ms)",
            f"- **Beste valg for sanntid / lav forsinkelse:** **{r.best_speed_codec}** — `{r.best_speed_bpp:.3f} BPP` (**{r.best_speed_saving_pct:+.1f}%**, kodetid **{r.best_speed_time_ms:.1f} ms**)",
            f"- **Beste standardiserte binære koder:** **{r.best_binary_codec}** — `{r.best_binary_bpp:.3f} BPP` (**{r.best_binary_saving_pct:+.1f}%**)",
            f"- **Bildekvalitet:** Standard RGB PSNR `{r.rgb_psnr_db:.2f} dB` → **CVD-Perseptuell PSNR `{r.cvd_psnr_db:.2f} dB`**",
            f"- **Faglig begrunnelse:** {r.rationale}",
            "",
        ])
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
