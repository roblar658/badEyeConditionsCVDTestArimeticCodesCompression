"""Hovedmotor for CVD-tilpasset JPEG-pipeline og benchmark på tvers av 11 entropikodere."""

import csv
import math
import time
from typing import Callable, Dict, List, Optional, Tuple
import numpy as np

from src.models import CodecResult
from src.cvd import (
    CVD_PROFILES,
    CVD_PIPELINE_CONFIG,
    simulate_cvd,
    rgb_to_cvd_ycbcr,
    cvd_ycbcr_to_rgb,
)
from src.jpeg import (
    STD_QY,
    STD_QC,
    scale_quant_table,
    downsample_channel,
    upsample_channel,
    forward_dct_quantize,
    inverse_dequantize_idct,
    tokenize_channel,
    binarize_blocks,
)
from src.codecs import (
    encode_standard_jpeg_huffman,
    encode_static_ac_o0,
    encode_adaptive_ac_o0,
    encode_context_ac_o1,
    encode_qm_coder,
    encode_mq_coder,
    encode_cabac,
    encode_range_coder,
    encode_rans,
    encode_bitplane_bac,
    encode_cvd_mac,
)


def compute_psnr(img_a: np.ndarray, img_b: np.ndarray) -> float:
    mse = float(np.mean((img_a.astype(np.float64) - img_b.astype(np.float64)) ** 2))
    if mse < 1e-10:
        return 99.9
    return 10.0 * math.log10((255.0 ** 2) / mse)


def run_jpeg_frontend(
    rgb_img: np.ndarray,
    profile: str,
    quality: int = 75,
    use_adaptation: bool = True,
) -> Dict:
    """Kjører CVD-tilpasset fargekonvertering, subsampling, DCT, kvantisering og rekonstruksjon."""
    cfg = CVD_PIPELINE_CONFIG[profile if use_adaptation else "Normal"]
    h, w, _ = rgb_img.shape
    Y, Cb, Cr = rgb_to_cvd_ycbcr(rgb_img, profile, use_adaptation=use_adaptation)

    f_cb, f_cr = cfg["subsampling"]
    s_y, s_cb, s_cr = cfg["q_scales"]

    qY = scale_quant_table(STD_QY, quality, s_y)
    qCb = scale_quant_table(STD_QC, quality, s_cb)
    qCr = scale_quant_table(STD_QC, quality, s_cr)

    Cb_ds = downsample_channel(Cb, f_cb)
    Cr_ds = downsample_channel(Cr, f_cr)

    zzY, shY = forward_dct_quantize(Y, qY)
    if f_cb == 0:
        zzCb = np.zeros((1, 64), dtype=np.int16)
        shCb = (8, 8)
    else:
        zzCb, shCb = forward_dct_quantize(Cb_ds, qCb)

    if f_cr == 0:
        zzCr = np.zeros((1, 64), dtype=np.int16)
        shCr = (8, 8)
    else:
        zzCr, shCr = forward_dct_quantize(Cr_ds, qCr)

    Y_rec = inverse_dequantize_idct(zzY, shY, qY)
    Cb_rec_ds = np.full((8, 8), 128.0) if f_cb == 0 else inverse_dequantize_idct(zzCb, shCb, qCb)
    Cr_rec_ds = np.full((8, 8), 128.0) if f_cr == 0 else inverse_dequantize_idct(zzCr, shCr, qCr)

    Cb_rec = upsample_channel(Cb_rec_ds, (h, w), f_cb)
    Cr_rec = upsample_channel(Cr_rec_ds, (h, w), f_cr)
    rgb_rec = cvd_ycbcr_to_rgb(Y_rec, Cb_rec, Cr_rec, profile, use_adaptation=use_adaptation)

    rgb_psnr = compute_psnr(rgb_img, rgb_rec)
    orig_sim = simulate_cvd(rgb_img, profile)
    rec_sim = simulate_cvd(rgb_rec, profile)
    cvd_psnr = compute_psnr(orig_sim, rec_sim)

    ch_zz = [zzY, zzCb, zzCr]
    ch_tokens = [
        tokenize_channel(zzY, 0),
        ([], [], 0) if f_cb == 0 else tokenize_channel(zzCb, 1),
        ([], [], 0) if f_cr == 0 else tokenize_channel(zzCr, 2),
    ]
    ch_bin = [
        binarize_blocks(zzY),
        ([], []) if f_cb == 0 else binarize_blocks(zzCb),
        ([], []) if f_cr == 0 else binarize_blocks(zzCr),
    ]

    return {
        "rgb_rec": rgb_rec,
        "orig_sim": orig_sim,
        "rec_sim": rec_sim,
        "rgb_psnr": rgb_psnr,
        "cvd_psnr": cvd_psnr,
        "ch_zz": ch_zz,
        "ch_tokens": ch_tokens,
        "ch_bin": ch_bin,
    }


def evaluate_all_codecs(
    rgb_img: np.ndarray,
    profile: str,
    quality: int = 75,
    use_adaptation: bool = True,
    std_normal_bytes: Optional[int] = None,
) -> Tuple[Dict, List[CodecResult]]:
    """Kjører frontend + alle 11 kodere (Standard JPEG + 10 aritmetiske kodere) for en CVD-profil."""
    fe = run_jpeg_frontend(rgb_img, profile, quality=quality, use_adaptation=use_adaptation)
    h, w, _ = rgb_img.shape
    n_pixels = h * w
    raw_bytes = n_pixels * 3

    if std_normal_bytes is None:
        fe_norm = run_jpeg_frontend(rgb_img, "Normal", quality=quality, use_adaptation=False)
        std_normal_bytes = encode_standard_jpeg_huffman(fe_norm["ch_tokens"])

    encoders = [
        ("Standard JPEG (Huffman)", lambda: encode_standard_jpeg_huffman(fe["ch_tokens"])),
        ("1. Statisk AC (Order-0)", lambda: encode_static_ac_o0(fe["ch_tokens"])),
        ("2. Adaptiv AC (Order-0)", lambda: encode_adaptive_ac_o0(fe["ch_tokens"])),
        ("3. Kontekst-AC (Order-1)", lambda: encode_context_ac_o1(fe["ch_tokens"])),
        ("4. JPEG QM-Coder", lambda: encode_qm_coder(fe["ch_bin"])),
        ("5. JPEG2000 MQ-Coder", lambda: encode_mq_coder(fe["ch_bin"])),
        ("6. CABAC (H.264/HEVC)", lambda: encode_cabac(fe["ch_bin"])),
        ("7. Range Coder (Subbotin)", lambda: encode_range_coder(fe["ch_tokens"])),
        ("8. rANS (12-bit ANS)", lambda: encode_rans(fe["ch_tokens"])),
        ("9. Bit-Plane BAC (EZW)", lambda: encode_bitplane_bac(fe["ch_zz"])),
        ("10. CVD-MAC (CVD-Tilpasset)", lambda: encode_cvd_mac(fe["ch_tokens"], fe["ch_bin"], profile, use_adaptation)),
    ]

    results: List[CodecResult] = []
    for name, fn in encoders:
        t0 = time.perf_counter()
        n_bytes = fn()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        bpp = (n_bytes * 8.0) / n_pixels
        cr = raw_bytes / max(n_bytes, 1)
        saving_pct = (1.0 - (n_bytes / max(std_normal_bytes, 1))) * 100.0
        results.append(CodecResult(
            profile=profile,
            codec=name,
            compressed_bytes=n_bytes,
            raw_bytes=raw_bytes,
            bpp=bpp,
            compression_ratio=cr,
            saving_vs_std_jpeg_pct=saving_pct,
            rgb_psnr_db=fe["rgb_psnr"],
            cvd_psnr_db=fe["cvd_psnr"],
            encode_time_ms=dt_ms,
        ))
    return fe, results


def run_full_cvd_benchmark(
    rgb_img: np.ndarray,
    quality: int = 75,
    use_adaptation: bool = True,
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> Tuple[Dict[str, Dict], List[CodecResult]]:
    """Kjører komplett benchmark: 5 CVD-profiler x 11 kodere (55 kombinasjoner)."""
    fe_norm = run_jpeg_frontend(rgb_img, "Normal", quality=quality, use_adaptation=False)
    std_normal_bytes = encode_standard_jpeg_huffman(fe_norm["ch_tokens"])

    all_fe: Dict[str, Dict] = {}
    all_results: List[CodecResult] = []
    for idx, prof in enumerate(CVD_PROFILES):
        fe, res = evaluate_all_codecs(
            rgb_img,
            prof,
            quality=quality,
            use_adaptation=use_adaptation,
            std_normal_bytes=std_normal_bytes,
        )
        all_fe[prof] = fe
        all_results.extend(res)
        if progress_cb:
            progress_cb((idx + 1) / len(CVD_PROFILES), prof)
    return all_fe, all_results


def export_results_csv(results: List[CodecResult], path: str) -> None:
    """Lagrer benchmark-resultater til CSV."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "CVD_Profile", "Codec", "Compressed_Bytes", "Raw_Bytes", "BPP",
            "Compression_Ratio", "Saving_vs_Std_JPEG_Pct", "RGB_PSNR_dB",
            "CVD_PSNR_dB", "Encode_Time_ms",
        ])
        for r in results:
            w.writerow([
                r.profile, r.codec, r.compressed_bytes, r.raw_bytes,
                round(r.bpp, 4), round(r.compression_ratio, 3),
                round(r.saving_vs_std_jpeg_pct, 2), round(r.rgb_psnr_db, 2),
                round(r.cvd_psnr_db, 2), round(r.encode_time_ms, 2),
            ])
