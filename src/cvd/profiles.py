"""Definisjon av CVD-profiler, simuleringsmatriser og pipeline-parametere."""

import numpy as np

CVD_PROFILES = [
    "Normal",
    "Protanopi (Rød-blind)",
    "Deuteranopi (Grønn-blind)",
    "Tritanopi (Blå-gul-blind)",
    "Akromatopsi (Total)",
]

# Viénot / Machado-baserte simuleringsmatriser i lineær sRGB (3x3)
CVD_SIM_MATRICES = {
    "Normal": np.array([
        [1.0000, 0.0000, 0.0000],
        [0.0000, 1.0000, 0.0000],
        [0.0000, 0.0000, 1.0000],
    ], dtype=np.float64),
    "Protanopi (Rød-blind)": np.array([
        [0.152286, 1.052583, -0.204868],
        [0.114503, 0.786281,  0.099216],
        [-0.003882, -0.048116, 1.051998],
    ], dtype=np.float64),
    "Deuteranopi (Grønn-blind)": np.array([
        [0.367322, 0.860646, -0.227968],
        [0.280085, 0.672501,  0.047413],
        [-0.011820, 0.042940, 0.968881],
    ], dtype=np.float64),
    "Tritanopi (Blå-gul-blind)": np.array([
        [1.255528, -0.076749, -0.178779],
        [-0.078411, 0.930809,  0.147602],
        [0.004733,  0.691367,  0.303900],
    ], dtype=np.float64),
    "Akromatopsi (Total)": np.array([
        [0.2126, 0.7152, 0.0722],
        [0.2126, 0.7152, 0.0722],
        [0.2126, 0.7152, 0.0722],
    ], dtype=np.float64),
}

# CVD-tilpassede parametere for fargekonvertering, subsampling og kvantisering:
# - y_weights: (kR, kG, kB) luminansvekter tilpasset gjenværende kjegler
# - q_scales: (scale_Y, scale_Cb, scale_Cr) kvantiseringsskalering
# - subsampling: (cb_factor, cr_factor) -> 1=4:4:4, 2=4:2:0, 4=4:1:0, 0=dropp kanal
# - sparsity_prior: forventet null-sannsynlighet per kanal for CVD-MAC
CVD_PIPELINE_CONFIG = {
    "Normal": {
        "y_weights": (0.2990, 0.5870, 0.1140),
        "q_scales": (1.00, 1.00, 1.00),
        "subsampling": (2, 2),
        "sparsity_prior": (0.65, 0.80, 0.80),
        "desc": "Standard BT.601 YCbCr (4:2:0) med balansert krominans.",
    },
    "Protanopi (Rød-blind)": {
        "y_weights": (0.1500, 0.7200, 0.1300),
        "q_scales": (1.00, 1.00, 3.80),
        "subsampling": (2, 4),
        "sparsity_prior": (0.65, 0.80, 0.97),
        "desc": "Protan-luminans (M+S-vektet), 4:1:0 + 3.8x kvantisering på Cr (rød-grønn), normal Cb.",
    },
    "Deuteranopi (Grønn-blind)": {
        "y_weights": (0.3600, 0.5200, 0.1200),
        "q_scales": (1.00, 1.00, 3.50),
        "subsampling": (2, 4),
        "sparsity_prior": (0.65, 0.80, 0.96),
        "desc": "Deuteran-luminans (L+S-vektet), 4:1:0 + 3.5x kvantisering på Cr (rød-grønn), normal Cb.",
    },
    "Tritanopi (Blå-gul-blind)": {
        "y_weights": (0.3100, 0.6500, 0.0400),
        "q_scales": (1.00, 3.80, 1.00),
        "subsampling": (4, 2),
        "sparsity_prior": (0.65, 0.97, 0.80),
        "desc": "Tritan-luminans, 4:1:0 + 3.8x kvantisering på Cb (blå-gul), normal Cr.",
    },
    "Akromatopsi (Total)": {
        "y_weights": (0.2126, 0.7152, 0.0722),
        "q_scales": (1.00, 99.0, 99.0),
        "subsampling": (0, 0),
        "sparsity_prior": (0.65, 0.999, 0.999),
        "desc": "Ren luminans (4:0:0), nullstiller Cb og Cr fullstendig (kun Y-kanal kodes).",
    },
}
