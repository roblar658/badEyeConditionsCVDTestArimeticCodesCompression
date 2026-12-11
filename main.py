#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Inngangspunkt for CVD-Tilpasset JPEG Pipeline.

Bruk:
    python main.py                        # Starter Tkinter GUI
    python main.py --benchmark            # Kjører full 5x11 CLI-benchmark og lagrer CSV + PNG
    python main.py --benchmark --image bilde.png --quality 75 --out resultater
"""

import argparse
import os
from typing import Optional
import numpy as np
from PIL import Image


def run_cli_benchmark(image_path: Optional[str], quality: int, out_dir: str) -> None:
    import matplotlib
    matplotlib.use("Agg")

    from src.cvd import CVD_PROFILES
    from src.codecs import CODEC_NAMES
    from src.pipeline import (
        generate_synthetic_test_image,
        run_full_cvd_benchmark,
        export_results_csv,
    )
    from src.visualization import save_all_benchmark_figures

    if image_path:
        im = Image.open(image_path).convert("RGB")
        im.thumbnail((512, 512), Image.LANCZOS)
        rgb = np.array(im, dtype=np.uint8)
        print(f"Leste bilde: {image_path} ({im.width}x{im.height})")
    else:
        rgb = generate_synthetic_test_image(256, 256)
        print("Bruker innebygd ColorChecker + Ishihara testbilde (256x256)")

    print(f"Kjører full CVD-benchmark (5 profiler × 11 kodere, Q={quality})...")
    all_fe, all_res = run_full_cvd_benchmark(rgb, quality=quality, use_adaptation=True)

    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, f"benchmark_resultater_Q{quality}.csv")
    export_results_csv(all_res, csv_path)
    figs = save_all_benchmark_figures(all_fe, all_res, out_dir=out_dir, quality=quality)

    lookup = {(r.codec, r.profile): r for r in all_res}
    header = f"{'Koder':30s} | " + " | ".join(f"{p.split()[0]:11s}" for p in CVD_PROFILES) + " | Snitt CVD"
    print("\n=== BPP (lavere er bedre) ===")
    print(header)
    print("-" * len(header))
    for c in CODEC_NAMES:
        cvd_avg = sum(lookup[(c, p)].bpp for p in CVD_PROFILES[1:]) / 4.0
        print(f"{c:30s} | " + " | ".join(f"{lookup[(c, p)].bpp:11.3f}" for p in CVD_PROFILES) + f" | {cvd_avg:9.3f}")

    print(f"\nLagret CSV: {csv_path}")
    for fp in figs:
        print(f"Lagret figur: {fp}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CVD-Tilpasset JPEG Pipeline & 10 Aritmetiske Kodere")
    parser.add_argument("--benchmark", action="store_true", help="Kjør headless CLI-benchmark i stedet for GUI")
    parser.add_argument("--image", type=str, default=None, help="Sti til eget bilde (valgfritt i CLI-modus)")
    parser.add_argument("--quality", type=int, default=75, help="JPEG-kvalitet 15..95 (standard: 75)")
    parser.add_argument("--out", type=str, default="resultater", help="Utmappe for CSV og PNG (standard: resultater)")
    args = parser.parse_args()

    if args.benchmark:
        run_cli_benchmark(args.image, args.quality, args.out)
    else:
        from src.gui import launch_gui
        launch_gui()


if __name__ == "__main__":
    main()
