"""Samlet register for Standard JPEG (Huffman) og de 10 aritmetiske koderne."""

from .huffman_baseline import encode_standard_jpeg_huffman
from .symbol_coders import (
    encode_static_ac_o0,
    encode_adaptive_ac_o0,
    encode_context_ac_o1,
    encode_range_coder,
    encode_rans,
)
from .binary_coders import (
    encode_qm_coder,
    encode_mq_coder,
    encode_cabac,
    encode_bitplane_bac,
)
from .cvd_mac import encode_cvd_mac

CODEC_NAMES = [
    "Standard JPEG (Huffman)",
    "1. Statisk AC (Order-0)",
    "2. Adaptiv AC (Order-0)",
    "3. Kontekst-AC (Order-1)",
    "4. JPEG QM-Coder",
    "5. JPEG2000 MQ-Coder",
    "6. CABAC (H.264/HEVC)",
    "7. Range Coder (Subbotin)",
    "8. rANS (12-bit ANS)",
    "9. Bit-Plane BAC (EZW)",
    "10. CVD-MAC (CVD-Tilpasset)",
]

__all__ = [
    "CODEC_NAMES",
    "encode_standard_jpeg_huffman",
    "encode_static_ac_o0",
    "encode_adaptive_ac_o0",
    "encode_context_ac_o1",
    "encode_qm_coder",
    "encode_mq_coder",
    "encode_cabac",
    "encode_range_coder",
    "encode_rans",
    "encode_bitplane_bac",
    "encode_cvd_mac",
]
