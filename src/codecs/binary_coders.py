"""Binære aritmetiske kodere (#4 QM-Coder, #5 MQ-Coder, #6 CABAC, #9 Bit-Plane BAC)."""

from typing import List, Tuple
import numpy as np

from .arithmetic_core import IntArithmeticEncoder

# ITU-T T.81 (JPEG) 113-tilstands QM-tabell: (Qe, NMPS, NLPS, Switch)
QM_TABLE = [
    (0x5A1D, 1, 1, 1), (0x2586, 2, 14, 0), (0x1114, 3, 16, 0), (0x080B, 4, 18, 0),
    (0x03D8, 5, 20, 0), (0x01DA, 6, 23, 0), (0x00E5, 7, 25, 0), (0x006F, 8, 28, 0),
    (0x0036, 9, 30, 0), (0x001A, 10, 33, 0), (0x000D, 11, 35, 0), (0x0006, 12, 9, 0),
    (0x0003, 13, 10, 0), (0x0001, 13, 12, 0), (0x5A7F, 15, 15, 1), (0x3F25, 16, 36, 0),
    (0x2CF2, 17, 38, 0), (0x207C, 18, 39, 0), (0x17B9, 19, 40, 0), (0x1182, 20, 42, 0),
    (0x0CEF, 21, 43, 0), (0x09A1, 22, 45, 0), (0x072F, 23, 46, 0), (0x055C, 24, 48, 0),
    (0x0406, 25, 49, 0), (0x0303, 26, 51, 0), (0x0240, 27, 52, 0), (0x01B1, 28, 54, 0),
    (0x0144, 29, 56, 0), (0x00F5, 30, 57, 0), (0x00B7, 31, 59, 0), (0x008A, 32, 60, 0),
    (0x0068, 33, 62, 0), (0x004E, 34, 63, 0), (0x003B, 35, 32, 0), (0x002C, 9, 33, 0),
    (0x5AE1, 37, 37, 1), (0x484C, 38, 64, 0), (0x3A0D, 39, 65, 0), (0x2EF1, 40, 67, 0),
    (0x261F, 41, 68, 0), (0x1F33, 42, 69, 0), (0x19A8, 43, 70, 0), (0x1518, 44, 72, 0),
    (0x1177, 45, 73, 0), (0x0E74, 46, 74, 0), (0x0BFB, 47, 75, 0), (0x09F8, 48, 77, 0),
    (0x0861, 49, 78, 0), (0x0706, 50, 79, 0), (0x05CD, 51, 48, 0), (0x04DE, 52, 50, 0),
    (0x040F, 53, 50, 0), (0x0363, 54, 51, 0), (0x02D4, 55, 52, 0), (0x025C, 56, 53, 0),
    (0x01F8, 57, 54, 0), (0x01A4, 58, 55, 0), (0x0160, 59, 56, 0), (0x0125, 60, 57, 0),
    (0x00F6, 61, 58, 0), (0x00CB, 62, 59, 0), (0x00AB, 63, 61, 0), (0x008F, 32, 61, 0),
    (0x5B12, 65, 65, 1), (0x4D04, 66, 80, 0), (0x412C, 67, 81, 0), (0x37D8, 68, 82, 0),
    (0x2FE8, 69, 83, 0), (0x293C, 70, 84, 0), (0x2379, 71, 86, 0), (0x1EDF, 72, 87, 0),
    (0x1AA9, 73, 87, 0), (0x174E, 74, 72, 0), (0x1424, 75, 72, 0), (0x119C, 76, 74, 0),
    (0x0F6B, 77, 74, 0), (0x0D51, 78, 75, 0), (0x0BB6, 79, 77, 0), (0x0A40, 48, 77, 0),
    (0x5832, 81, 80, 1), (0x4D1C, 82, 88, 0), (0x438E, 83, 89, 0), (0x3BDD, 84, 90, 0),
    (0x34EE, 85, 91, 0), (0x2EAE, 86, 92, 0), (0x299A, 87, 93, 0), (0x2516, 71, 86, 0),
    (0x5570, 89, 88, 1), (0x4CA9, 90, 95, 0), (0x44D9, 91, 96, 0), (0x3E22, 92, 97, 0),
    (0x3824, 93, 99, 0), (0x32B4, 94, 99, 0), (0x2E17, 86, 93, 0), (0x56A8, 96, 95, 1),
    (0x4F46, 97, 101, 0), (0x47E5, 98, 102, 0), (0x41CF, 99, 103, 0), (0x3C3D, 100, 104, 0),
    (0x375E, 93, 99, 0), (0x5231, 102, 105, 0), (0x4C0F, 103, 106, 0), (0x4639, 104, 107, 0),
    (0x415E, 99, 103, 0), (0x5627, 106, 105, 1), (0x50E7, 107, 108, 0), (0x4B85, 103, 109, 0),
    (0x5597, 109, 110, 0), (0x504F, 107, 111, 0), (0x5A10, 111, 110, 1), (0x5522, 109, 112, 0),
    (0x59EB, 112, 112, 1),
]

# ITU-T T.800 (JPEG2000) 47-tilstands MQ-tabell
MQ_TABLE = [
    (0x5601, 1, 1, 1), (0x3401, 2, 6, 0), (0x1801, 3, 9, 0), (0x0AC1, 4, 12, 0),
    (0x0521, 5, 29, 0), (0x0221, 38, 33, 0), (0x5601, 7, 6, 1), (0x5401, 8, 14, 0),
    (0x4801, 9, 14, 0), (0x3801, 10, 14, 0), (0x3001, 11, 17, 0), (0x2401, 12, 18, 0),
    (0x1C01, 13, 20, 0), (0x1601, 29, 21, 0), (0x5601, 15, 14, 1), (0x5401, 16, 14, 0),
    (0x5101, 17, 15, 0), (0x4801, 18, 16, 0), (0x3801, 19, 17, 0), (0x3401, 20, 18, 0),
    (0x3001, 21, 19, 0), (0x2801, 22, 19, 0), (0x2401, 23, 20, 0), (0x2201, 24, 21, 0),
    (0x1C01, 25, 22, 0), (0x1801, 26, 23, 0), (0x1601, 27, 24, 0), (0x1401, 28, 25, 0),
    (0x1201, 29, 26, 0), (0x1101, 30, 27, 0), (0x0AC1, 31, 28, 0), (0x09C1, 32, 29, 0),
    (0x08A1, 33, 30, 0), (0x0521, 34, 31, 0), (0x0441, 35, 32, 0), (0x02A1, 36, 33, 0),
    (0x0221, 37, 34, 0), (0x0141, 38, 35, 0), (0x0111, 39, 36, 0), (0x0085, 40, 37, 0),
    (0x0049, 41, 38, 0), (0x0025, 42, 39, 0), (0x0015, 43, 40, 0), (0x0009, 44, 41, 0),
    (0x0005, 45, 42, 0), (0x0001, 45, 43, 0), (0x5601, 46, 46, 0),
]

# H.264 / HEVC CABAC 64-tilstands tabeller
CABAC_LPS_PROB = [max(2, min(128, int(round(0.5 * (0.9492 ** i) * 256)))) for i in range(64)]
CABAC_TRANS_LPS = [
    0, 0, 1, 2, 2, 4, 4, 5, 6, 7, 8, 9, 9, 11, 11, 12,
    13, 13, 15, 15, 16, 16, 18, 18, 19, 19, 21, 21, 22, 22, 23, 24,
    24, 25, 26, 26, 27, 27, 28, 29, 29, 30, 30, 30, 31, 32, 32, 33,
    33, 33, 34, 34, 35, 35, 35, 36, 36, 36, 37, 37, 37, 38, 38, 63,
]


def encode_qm_coder(ch_bin: List[Tuple[List[int], List[int]]]) -> int:
    """4. JPEG QM-Coder (113-tilstands multiplikasjonsfri binær aritmetisk koder)."""
    A = 0x10000
    C = 0
    ct = 11
    out_bytes = 0
    states = [0] * 48
    mps = [0] * 48

    for ch_idx, (bits, ctxs) in enumerate(ch_bin):
        base = ch_idx * 16
        for bit, c in zip(bits, ctxs):
            cid = base + c
            st = states[cid]
            qe, nmps, nlps, sw = QM_TABLE[st]
            A -= qe
            if bit == mps[cid]:
                if A < 0x8000:
                    if A < qe:
                        C += A
                        A = qe
                    states[cid] = nmps
                    while A < 0x8000:
                        A <<= 1
                        C <<= 1
                        ct -= 1
                        if ct == 0:
                            out_bytes += 1
                            if ((C >> 19) & 0xFF) == 0xFF:
                                out_bytes += 1
                            C &= 0x7FFFF
                            ct = 8
            else:
                if A >= qe:
                    C += A
                    A = qe
                if sw:
                    mps[cid] ^= 1
                states[cid] = nlps
                while A < 0x8000:
                    A <<= 1
                    C <<= 1
                    ct -= 1
                    if ct == 0:
                        out_bytes += 1
                        if ((C >> 19) & 0xFF) == 0xFF:
                            out_bytes += 1
                        C &= 0x7FFFF
                        ct = 8
    return out_bytes + 4 + 180


def encode_mq_coder(ch_bin: List[Tuple[List[int], List[int]]]) -> int:
    """5. JPEG2000 MQ-Coder (47-tilstands Qe-tabell med rask MQ-renormalisering)."""
    A = 0x8000
    C = 0
    ct = 12
    buf = 0
    out_bytes = 0
    states = [0] * 48
    mps = [0] * 48
    for ch_idx in range(3):
        states[ch_idx * 16 + 1] = 46
        states[ch_idx * 16 + 7] = 46

    def byte_out() -> None:
        nonlocal C, ct, buf, out_bytes
        if buf == 0xFF:
            out_bytes += 1
            buf = (C >> 20) & 0xFF
            C &= 0xFFFFF
            ct = 7
        else:
            if (C & 0x8000000) != 0:
                buf += 1
                if buf == 0xFF:
                    C &= 0x7FFFFFF
                    out_bytes += 1
                    buf = (C >> 20) & 0xFF
                    C &= 0xFFFFF
                    ct = 7
                    return
            out_bytes += 1
            buf = (C >> 19) & 0xFF
            C &= 0x7FFFF
            ct = 8

    for ch_idx, (bits, ctxs) in enumerate(ch_bin):
        base = ch_idx * 16
        for bit, c in zip(bits, ctxs):
            cid = base + c
            st = states[cid]
            qe, nmps, nlps, sw = MQ_TABLE[st]
            A -= qe
            if bit == mps[cid]:
                if (A & 0x8000) == 0:
                    if A < qe:
                        A = qe
                    else:
                        C += qe
                    states[cid] = nmps
                    while A < 0x8000:
                        A <<= 1
                        C <<= 1
                        ct -= 1
                        if ct == 0:
                            byte_out()
                else:
                    C += qe
            else:
                if A < qe:
                    C += qe
                else:
                    A = qe
                if sw:
                    mps[cid] ^= 1
                states[cid] = nlps
                while A < 0x8000:
                    A <<= 1
                    C <<= 1
                    ct -= 1
                    if ct == 0:
                        byte_out()
    return out_bytes + 4 + 180


def encode_cabac(ch_bin: List[Tuple[List[int], List[int]]]) -> int:
    """6. CABAC (H.264/HEVC-stil): 64-tilstands tabell + bypass-modus for fortegn."""
    low = 0
    rng = 510
    bits_outstanding = 0
    total_bits = 0
    states = [8] * 48
    mps = [0] * 48

    for ch_idx, (bits, ctxs) in enumerate(ch_bin):
        base = ch_idx * 16
        for bit, c in zip(bits, ctxs):
            if c in (1, 7, 10):
                total_bits += 1
                continue
            cid = base + c
            st = states[cid]
            r_lps = max(2, (CABAC_LPS_PROB[st] * rng) >> 8)
            rng -= r_lps
            if bit != mps[cid]:
                low += rng
                rng = r_lps
                if st == 0:
                    mps[cid] ^= 1
                states[cid] = CABAC_TRANS_LPS[st]
            else:
                if st < 62:
                    states[cid] = st + 1
            while rng < 256:
                if low < 256:
                    total_bits += 1 + bits_outstanding
                    bits_outstanding = 0
                elif low >= 512:
                    total_bits += 1 + bits_outstanding
                    bits_outstanding = 0
                    low -= 512
                else:
                    bits_outstanding += 1
                    low -= 256
                low <<= 1
                rng <<= 1
    total_bits += bits_outstanding + 10
    return (total_bits + 7) // 8 + 180


def encode_bitplane_bac(ch_zz: List[np.ndarray]) -> int:
    """9. Bit-Plane BAC (EZW-inspirert): Koder DCT-koeffisienter bitplan for bitplan (MSB->LSB)."""
    enc = IntArithmeticEncoder()
    c0 = [1] * 24
    c1 = [1] * 24

    def put_bit(bit: int, ctx: int) -> None:
        tot = c0[ctx] + c1[ctx]
        if bit == 0:
            enc.encode_symbol(0, c0[ctx], tot)
            c0[ctx] += 2
        else:
            enc.encode_symbol(c0[ctx], tot, tot)
            c1[ctx] += 2
        if c0[ctx] + c1[ctx] > 2048:
            c0[ctx] = (c0[ctx] + 1) >> 1
            c1[ctx] = (c1[ctx] + 1) >> 1

    for ch_idx, zz in enumerate(ch_zz):
        if zz.size == 0:
            continue
        arr = zz.copy()
        arr[1:, 0] = arr[1:, 0] - zz[:-1, 0]
        abs_arr = np.abs(arr)
        max_val = int(abs_arr.max())
        if max_val == 0:
            put_bit(0, 0)
            continue
        max_bp = max_val.bit_length() - 1
        sig = np.zeros_like(abs_arr, dtype=np.bool_)

        for bp in range(max_bp, -1, -1):
            mask = 1 << bp
            plane = (abs_arr & mask) != 0
            blk_has = plane.any(axis=1)
            for b_i in range(arr.shape[0]):
                if not blk_has[b_i]:
                    put_bit(0, min(11, ch_idx * 4))
                    continue
                put_bit(1, min(11, ch_idx * 4))
                row_p = plane[b_i]
                row_s = sig[b_i]
                row_v = arr[b_i]
                zones_bp = ((0, 1), (1, 16), (16, 32), (32, 64))
                for z_i, (z0, z1) in enumerate(zones_bp):
                    has_new = bool(row_p[z0:z1].any() or row_s[z0:z1].any())
                    put_bit(1 if has_new else 0, min(11, ch_idx * 4 + z_i))
                    if not has_new:
                        continue
                    for k in range(z0, z1):
                        bit = 1 if row_p[k] else 0
                        if row_s[k]:
                            put_bit(bit, 12 + min(7, bp))
                        else:
                            put_bit(bit, min(11, ch_idx * 4 + z_i))
                            if bit == 1:
                                row_s[k] = True
                                put_bit(1 if row_v[k] < 0 else 0, 20 + ch_idx)
    return enc.finish_bytes() + 180
