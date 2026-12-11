"""Symbol-baserte aritmetiske kodere (#1 Statisk AC, #2 Adaptiv AC, #3 Kontekst-AC, #7 Range Coder, #8 rANS)."""

from collections import Counter
from typing import List, Tuple

from .arithmetic_core import IntArithmeticEncoder


def encode_static_ac_o0(ch_tokens: List[Tuple[List[int], List[int], int]]) -> int:
    """1. Statisk Order-0 AC: Global fast frekvenstabell (generisk JPEG-prior)."""
    vocab = 176
    weights = [1] * vocab
    for k, w in [
        (0, 140), (1, 180), (2, 160), (3, 120), (4, 80), (5, 45),
        (12, 320), (13, 12), (14, 420), (15, 220), (16, 110),
        (17, 50), (24, 150), (25, 70), (34, 90), (44, 60),
    ]:
        weights[k] = w
    cum = [0] * (vocab + 1)
    for i, w in enumerate(weights):
        cum[i + 1] = cum[i] + w
    total = cum[vocab]

    enc = IntArithmeticEncoder()
    extra_bits = 0
    for tokens, _, eb in ch_tokens:
        extra_bits += eb
        for t in tokens:
            enc.encode_symbol(cum[t], cum[t + 1], total)
    return enc.finish_bytes() + (extra_bits + 7) // 8 + 180


def encode_adaptive_ac_o0(ch_tokens: List[Tuple[List[int], List[int], int]]) -> int:
    """2. Adaptiv Order-0 AC: Dynamisk oppdatert Fenwick-tre frekvensmodell."""
    vocab = 176
    tree = [0] * (vocab + 1)
    freqs = [1] * vocab
    total = vocab
    for i in range(1, vocab + 1):
        tree[i] += 1
        j = i + (i & -i)
        if j <= vocab:
            tree[j] += tree[i]

    def prefix_sum(idx: int) -> int:
        s = 0
        while idx > 0:
            s += tree[idx]
            idx -= idx & -idx
        return s

    def add_freq(idx: int, delta: int) -> None:
        while idx <= vocab:
            tree[idx] += delta
            idx += idx & -idx

    enc = IntArithmeticEncoder()
    extra_bits = 0
    for tokens, _, eb in ch_tokens:
        extra_bits += eb
        for t in tokens:
            cl = prefix_sum(t)
            enc.encode_symbol(cl, cl + freqs[t], total)
            freqs[t] += 4
            add_freq(t + 1, 4)
            total += 4
            if total > 16384:
                tree = [0] * (vocab + 1)
                total = 0
                for i in range(vocab):
                    freqs[i] = (freqs[i] + 1) >> 1
                    total += freqs[i]
                for i in range(1, vocab + 1):
                    tree[i] += freqs[i - 1]
                    j = i + (i & -i)
                    if j <= vocab:
                        tree[j] += tree[i]
    return enc.finish_bytes() + (extra_bits + 7) // 8 + 180


def encode_context_ac_o1(ch_tokens: List[Tuple[List[int], List[int], int]]) -> int:
    """3. Adaptiv Order-1 Kontekst-AC: Betinger sannsynlighet på forrige symbolgruppe."""
    vocab = 176
    num_ctx = 16
    ctx_freqs = [[1] * vocab for _ in range(num_ctx)]
    ctx_tot = [vocab] * num_ctx

    def to_ctx(tok: int) -> int:
        if tok < 4:
            return tok
        if tok < 12:
            return 4
        if tok == 12:
            return 5  # EOB
        if tok == 13:
            return 6  # ZRL
        rel = tok - 14
        run = rel // 10
        sz = rel % 10
        if run == 0:
            return 7 + min(sz, 3)
        return min(15, 11 + run // 3)

    enc = IntArithmeticEncoder()
    extra_bits = 0
    for tokens, _, eb in ch_tokens:
        extra_bits += eb
        prev_ctx = 5
        for t in tokens:
            f = ctx_freqs[prev_ctx]
            tot = ctx_tot[prev_ctx]
            cl = sum(f[:t])
            enc.encode_symbol(cl, cl + f[t], tot)
            f[t] += 6
            ctx_tot[prev_ctx] = tot + 6
            if ctx_tot[prev_ctx] > 8192:
                for i in range(vocab):
                    f[i] = (f[i] + 1) >> 1
                ctx_tot[prev_ctx] = sum(f)
            prev_ctx = to_ctx(t)
    return enc.finish_bytes() + (extra_bits + 7) // 8 + 180


def encode_range_coder(ch_tokens: List[Tuple[List[int], List[int], int]]) -> int:
    """7. Subbotin Carryless Range Coder (byte-renormalisering, høy hastighet)."""
    vocab = 176
    TOP = 1 << 24
    BOT = 1 << 16
    low = 0
    rng = 0xFFFFFFFF
    out_bytes = 0

    freqs = [1] * vocab
    total = vocab
    extra_bits = 0

    for tokens, _, eb in ch_tokens:
        extra_bits += eb
        for t in tokens:
            cl = sum(freqs[:t])
            rng //= total
            low += cl * rng
            rng *= freqs[t]
            while ((low ^ (low + rng)) < TOP) or (rng < BOT):
                if (low ^ (low + rng)) >= TOP:
                    rng = (-low) & (BOT - 1)
                out_bytes += 1
                rng = (rng << 8) & 0xFFFFFFFF
                low = (low << 8) & 0xFFFFFFFF
            freqs[t] += 4
            total += 4
            if total > 16384:
                freqs = [(f + 1) >> 1 for f in freqs]
                total = sum(freqs)
    return out_bytes + 4 + (extra_bits + 7) // 8 + 180


def encode_rans(ch_tokens: List[Tuple[List[int], List[int], int]]) -> int:
    """8. rANS (Duda): 12-bit skalering (M=4096), enkel tilstandsvariabel."""
    M_BITS = 12
    M = 1 << M_BITS
    RANS_L = 1 << 23
    extra_bits = 0
    out_bytes = 0
    header_overhead = 180

    for tokens, _, eb in ch_tokens:
        extra_bits += eb
        if not tokens:
            continue
        counts = Counter(tokens)
        syms = sorted(counts.keys())
        n_tok = len(tokens)
        scaled = {}
        tot_s = 0
        for s in syms:
            v = max(1, int(round(counts[s] * M / n_tok)))
            scaled[s] = v
            tot_s += v
        diff = M - tot_s
        top_sym = max(syms, key=lambda s: scaled[s])
        scaled[top_sym] = max(1, scaled[top_sym] + diff)
        while sum(scaled.values()) != M:
            cur = sum(scaled.values())
            for s in syms:
                if cur > M and scaled[s] > 1:
                    scaled[s] -= 1
                    cur -= 1
                elif cur < M:
                    scaled[s] += 1
                    cur += 1
                if cur == M:
                    break
        cum = {}
        c = 0
        for s in syms:
            cum[s] = c
            c += scaled[s]

        header_overhead += int(len(syms) * 1.5) + 2

        x = RANS_L
        for s in reversed(tokens):
            fs = scaled[s]
            cs = cum[s]
            x_max = ((RANS_L >> M_BITS) << 8) * fs
            while x >= x_max:
                out_bytes += 1
                x >>= 8
            x = ((x // fs) << M_BITS) + (x % fs) + cs
        out_bytes += 4

    return out_bytes + (extra_bits + 7) // 8 + header_overhead
