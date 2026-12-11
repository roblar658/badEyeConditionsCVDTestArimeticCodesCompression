"""Visualiseringsmodul for både Tkinter-innbygging og eksport til PNG."""

from .plots import (
    plot_image_comparison,
    plot_coders_comparison,
    plot_cvd_matrix,
    save_all_benchmark_figures,
)

__all__ = [
    "plot_image_comparison",
    "plot_coders_comparison",
    "plot_cvd_matrix",
    "save_all_benchmark_figures",
]
