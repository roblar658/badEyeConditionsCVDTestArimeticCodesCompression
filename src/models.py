"""Datamodeller for benchmark-resultater og pipeline-utdata."""

from dataclasses import dataclass


@dataclass
class CodecResult:
    """Resultat for én entropikoder på én spesifikk CVD-profil."""
    profile: str
    codec: str
    compressed_bytes: int
    raw_bytes: int
    bpp: float
    compression_ratio: float
    saving_vs_std_jpeg_pct: float
    rgb_psnr_db: float
    cvd_psnr_db: float
    encode_time_ms: float
