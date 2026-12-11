"""10. CVD-MAC: Egendefinert CVD-tilpasset multi-kanal og sone-adaptiv aritmetisk koder."""

from typing import List, Tuple

from src.cvd.profiles import CVD_PIPELINE_CONFIG
from .arithmetic_core import IntArithmeticEncoder


def encode_cvd_mac(
    ch_tokens: List[Tuple[List[int], List[int], int]],
    ch_bin: List[Tuple[List[int], List[int]]],
    profile: str,
    use_adaptation: bool = True,
) -> int:
    """
    10. CVD-MAC (Multi-Kanal & Sone-Adaptiv Kontekst-AC):
    Tilpasser separate frekvenssone- og Order-1-kontekstmodeller per kanal
    (Y, Cb, Cr) initialisert med CVD-spesifikk sparsomhetsprior.
    Svekkede krominanskanaler starter med skarp prior på EOB og DC=0,
    og hopper over tomme kanaler (Akromatopsi) med 1 bit.
    """
    _ = ch_bin  # Behold signaturkompatibilitet
    cfg = CVD_PIPELINE_CONFIG[profile if use_adaptation else "Normal"]
    priors = cfg["sparsity_prior"]
    vocab = 176

    enc = IntArithmeticEncoder()
    extra_bits = 0

    for ch_idx, (tokens, zones, eb) in enumerate(ch_tokens):
        extra_bits += eb
        if ch_idx > 0 and use_adaptation and cfg["subsampling"][ch_idx - 1] == 0:
            enc.encode_symbol(0, 63, 64)
            continue

        p_zero = priors[ch_idx]
        dc_freqs = [[1] * 12 for _ in range(4)]
        dc_tot = [12] * 4
        w_dc0 = max(1, int(round(p_zero * 24)))
        for k in range(4):
            dc_freqs[k][0] += w_dc0
            dc_tot[k] += w_dc0

        ac_vocab = vocab - 12
        ac_freqs = [[1] * ac_vocab for _ in range(8)]
        ac_tot = [ac_vocab] * 8
        w_eob = max(2, int(round(p_zero * 48)))
        for k in range(8):
            ac_freqs[k][0] += w_eob  # indeks 0 = token 12 (EOB)
            ac_tot[k] += w_eob

        prev_dc_cat = 0
        prev_ac_cls = 0
        for t, z in zip(tokens, zones):
            if z == 0:
                ctx = min(3, prev_dc_cat)
                f = dc_freqs[ctx]
                tot = dc_tot[ctx]
                cl = sum(f[:t])
                enc.encode_symbol(cl, cl + f[t], tot)
                f[t] += 6
                dc_tot[ctx] = tot + 6
                if dc_tot[ctx] > 4096:
                    for i in range(12):
                        f[i] = (f[i] + 1) >> 1
                    dc_tot[ctx] = sum(f)
                prev_dc_cat = t
                prev_ac_cls = 0
            else:
                sym = t - 12
                z_idx = 0 if z == 1 else (1 if z == 2 else (2 if z == 3 else 3))
                ctx = (z_idx << 1) | (1 if prev_ac_cls >= 2 else 0)
                f = ac_freqs[ctx]
                tot = ac_tot[ctx]
                cl = sum(f[:sym])
                enc.encode_symbol(cl, cl + f[sym], tot)
                f[sym] += 8
                ac_tot[ctx] = tot + 8
                if ac_tot[ctx] > 6144:
                    for i in range(ac_vocab):
                        f[i] = (f[i] + 1) >> 1
                    ac_tot[ctx] = sum(f)
                prev_ac_cls = 0 if t == 12 else (1 if (t - 14) % 10 == 0 else 2)

    return enc.finish_bytes() + (extra_bits + 7) // 8 + 160
