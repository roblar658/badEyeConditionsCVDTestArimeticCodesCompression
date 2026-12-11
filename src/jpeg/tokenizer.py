"""RLE-tokenisering (DC DPCM + AC run/size) og binarisering for entropikodere."""

from typing import List, Tuple
import numpy as np


def amplitude_category(val: int) -> int:
    v = abs(int(val))
    return 0 if v == 0 else v.bit_length()


def tokenize_channel(zz: np.ndarray, channel_id: int) -> Tuple[List[int], List[int], int]:
    """
    Konverterer zig-zag-blokker til (symbol_tokens, zone_ids, raw_amplitude_bits):
      - DC DPCM kategori: token 0..11
      - AC EOB: token 12
      - AC ZRL (16 nuller): token 13
      - AC (run, size): token 14 + run*10 + (size-1)  [opptil 173]
      - zone_id: 0=DC, 1=Low-AC(1..10), 2=Mid-AC(11..30), 3=High-AC(31..63), 4=EOB
    """
    tokens: List[int] = []
    zones: List[int] = []
    extra_bits = 0
    prev_dc = 0
    for row in zz:
        dc_diff = int(row[0]) - prev_dc
        prev_dc = int(row[0])
        dc_cat = min(amplitude_category(dc_diff), 11)
        tokens.append(dc_cat)
        zones.append(0)
        extra_bits += dc_cat

        nz = np.nonzero(row[1:])[0]
        if len(nz) == 0:
            tokens.append(12)  # EOB
            zones.append(4)
            continue
        last_nz = int(nz[-1]) + 1
        zero_run = 0
        for idx in range(1, last_nz + 1):
            val = int(row[idx])
            if val == 0:
                zero_run += 1
                if zero_run == 16:
                    tokens.append(13)  # ZRL
                    zones.append(1 if idx <= 10 else (2 if idx <= 30 else 3))
                    zero_run = 0
            else:
                sz = min(amplitude_category(val), 10)
                tok = 14 + zero_run * 10 + (sz - 1)
                tokens.append(tok)
                zones.append(1 if idx <= 10 else (2 if idx <= 30 else 3))
                extra_bits += sz
                zero_run = 0
        if last_nz < 63:
            tokens.append(12)  # EOB
            zones.append(4)
    return tokens, zones, extra_bits


def binarize_blocks(zz: np.ndarray) -> Tuple[List[int], List[int]]:
    """
    Binariserer kvantiserte DCT-blokker til (bits, context_ids) for binære
    aritmetiske kodere (QM, MQ, CABAC).
    """
    bits: List[int] = []
    ctxs: List[int] = []
    prev_dc = 0
    for row in zz:
        dc_diff = int(row[0]) - prev_dc
        prev_dc = int(row[0])
        if dc_diff == 0:
            bits.append(0); ctxs.append(0)
        else:
            bits.append(1); ctxs.append(0)
            bits.append(1 if dc_diff < 0 else 0); ctxs.append(1)
            mag = abs(dc_diff) - 1
            u = min(mag, 8)
            for _ in range(u):
                bits.append(1); ctxs.append(2)
            bits.append(0); ctxs.append(2)
            if mag >= 8:
                rem = mag - 8
                bl = max(1, rem.bit_length())
                for _ in range(bl - 1):
                    bits.append(1); ctxs.append(11)
                bits.append(0); ctxs.append(11)
                for b in range(bl - 1, -1, -1):
                    bits.append((rem >> b) & 1); ctxs.append(10)

        nz = np.nonzero(row[1:])[0]
        if len(nz) == 0:
            bits.append(1); ctxs.append(12)
            continue
        bits.append(0); ctxs.append(12)
        last_nz = int(nz[-1]) + 1
        for idx in range(1, last_nz + 1):
            val = int(row[idx])
            band_ctx = 3 if idx <= 10 else (4 if idx <= 28 else 5)
            if val == 0:
                bits.append(0); ctxs.append(band_ctx)
            else:
                bits.append(1); ctxs.append(band_ctx)
                bits.append(1 if val < 0 else 0); ctxs.append(7)
                mag = abs(val) - 1
                u = min(mag, 6)
                for k in range(u):
                    bits.append(1); ctxs.append(8 if k == 0 else 9)
                bits.append(0); ctxs.append(8 if u == 0 else 9)
                if mag >= 6:
                    rem = mag - 6
                    bl = max(1, rem.bit_length())
                    for _ in range(bl - 1):
                        bits.append(1); ctxs.append(11)
                    bits.append(0); ctxs.append(11)
                    for b in range(bl - 1, -1, -1):
                        bits.append((rem >> b) & 1); ctxs.append(10)
                is_last = 1 if idx == last_nz else 0
                if idx < 63:
                    bits.append(is_last); ctxs.append(6 if idx <= 15 else 13)
    return bits, ctxs
