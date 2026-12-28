#!/usr/bin/env python3
"""
Pure-Python zero-dependency ISO/IEC 18004 QR Code encoder (Byte mode, EC Level L, Versions 1-4).
Renders both compact Unicode half-block terminal art (for Rich / TarkhOS Console)
and crisp inline SVG (for TarkhOS Web Setup Wizard) with zero external packages.
"""

from __future__ import annotations

from typing import List, Tuple

# (version, size, data_codewords, ec_codewords, align_centers) for EC Level L (all 1 block)
_VERSION_SPECS: List[Tuple[int, int, int, int, Tuple[int, ...]]] = [
    (1, 21, 19, 7, ()),
    (2, 25, 34, 10, (6, 18)),
    (3, 29, 55, 15, (6, 22)),
    (4, 33, 80, 20, (6, 26)),
]


def _gf_mul(a: int, b: int) -> int:
    res = 0
    while b:
        if b & 1:
            res ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11D
        b >>= 1
    return res


def _rs_generator_poly(degree: int) -> List[int]:
    poly = [1]
    alpha = 1
    for _ in range(degree):
        nxt = [0] * (len(poly) + 1)
        for i, coef in enumerate(poly):
            nxt[i] ^= coef
            nxt[i + 1] ^= _gf_mul(coef, alpha)
        poly = nxt
        alpha = _gf_mul(alpha, 2)
    return poly


def _rs_remainder(data: List[int], ec_len: int) -> List[int]:
    gen = _rs_generator_poly(ec_len)
    rem = list(data) + [0] * ec_len
    for i in range(len(data)):
        factor = rem[i]
        if factor != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], factor)
    return rem[len(data) :]


def _format_bits_ec_l(mask: int) -> int:
    # EC Level L indicator = 01 (binary)
    data = (0b01 << 3) | (mask & 0x7)
    rem = data << 10
    for bit in range(14, 9, -1):
        if rem & (1 << bit):
            rem ^= 0x537 << (bit - 10)
    return ((data << 10) | rem) ^ 0x5412


def _mask_cond(mask: int, r: int, c: int) -> bool:
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _penalty(mat: List[List[bool]]) -> int:
    n = len(mat)
    score = 0
    # Rule 1: runs of 5+ same-colored modules in rows and columns
    for r in range(n):
        run = 1
        for c in range(1, n):
            if mat[r][c] == mat[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(n):
        run = 1
        for r in range(1, n):
            if mat[r][c] == mat[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    # Rule 2: 2x2 uniform blocks
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if mat[r][c + 1] == v and mat[r + 1][c] == v and mat[r + 1][c + 1] == v:
                score += 3
    # Rule 3: finder-like 1:1:3:1:1 patterns
    p1 = [True, False, True, True, True, False, True, False, False, False, False]
    p2 = [False, False, False, False, True, False, True, True, True, False, True]
    for r in range(n):
        row = mat[r]
        for c in range(n - 10):
            seg = row[c : c + 11]
            if seg == p1 or seg == p2:
                score += 40
    for c in range(n):
        col = [mat[r][c] for r in range(n)]
        for r in range(n - 10):
            seg = col[r : r + 11]
            if seg == p1 or seg == p2:
                score += 40
    # Rule 4: dark ratio balance
    dark = sum(1 for row in mat for cell in row if cell)
    pct = (dark * 100) // (n * n)
    prev5 = (pct // 5) * 5
    next5 = prev5 + 5
    score += min(abs(prev5 - 50) // 5, abs(next5 - 50) // 5) * 10
    return score


def encode_qr_matrix(text: str) -> List[List[bool]]:
    raw = text.encode("utf-8")
    spec = None
    for s in _VERSION_SPECS:
        # Byte mode header = 4 bits mode + 8 bits length = 12 bits; +4 bits terminator -> max data_cw - 2 bytes
        if len(raw) <= s[2] - 2:
            spec = s
            break
    if spec is None:
        raw = raw[: _VERSION_SPECS[-1][2] - 2]
        spec = _VERSION_SPECS[-1]

    ver, n, data_cw, ec_cw, align_centers = spec

    # Build bit stream: Byte mode (0100), 8-bit length, payload, terminator, pad bytes
    bits: List[int] = []

    def push_bits(val: int, count: int) -> None:
        for i in range(count - 1, -1, -1):
            bits.append((val >> i) & 1)

    push_bits(0b0100, 4)
    push_bits(len(raw), 8)
    for b in raw:
        push_bits(b, 8)
    # Up to 4 zero terminator bits
    term = min(4, data_cw * 8 - len(bits))
    push_bits(0, term)
    # Byte align
    while len(bits) % 8 != 0:
        bits.append(0)
    codewords = [
        sum(bits[i + k] << (7 - k) for k in range(8))
        for i in range(0, len(bits), 8)
    ]
    pad_cycle = (0xEC, 0x11)
    pi = 0
    while len(codewords) < data_cw:
        codewords.append(pad_cycle[pi & 1])
        pi += 1

    ec = _rs_remainder(codewords, ec_cw)
    all_cw = codewords + ec
    data_bits = [(cw >> b) & 1 for cw in all_cw for b in range(7, -1, -1)]

    # Base matrix and function mask
    base = [[False] * n for _ in range(n)]
    is_func = [[False] * n for _ in range(n)]

    def set_func(r: int, c: int, dark: bool) -> None:
        if 0 <= r < n and 0 <= c < n:
            base[r][c] = dark
            is_func[r][c] = True

    # Finder patterns + 1-module white separator
    for top, left in ((0, 0), (0, n - 7), (n - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if not (0 <= r < n and 0 <= c < n):
                    continue
                if dr in (-1, 7) or dc in (-1, 7):
                    set_func(r, c, False)
                else:
                    dist = max(abs(dr - 3), abs(dc - 3))
                    set_func(r, c, dist != 2)

    # Alignment patterns (for versions 2-4, skip corners overlapping finders)
    for r0 in align_centers:
        for c0 in align_centers:
            if is_func[r0][c0]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dist = max(abs(dr), abs(dc))
                    set_func(r0 + dr, c0 + dc, dist != 1)

    # Timing patterns
    for i in range(8, n - 8):
        set_func(6, i, i % 2 == 0)
        set_func(i, 6, i % 2 == 0)

    # Dark module (always dark at row 4*ver + 9, col 8)
    set_func(4 * ver + 9, 8, True)

    # Reserve format info cells
    for i in range(9):
        if i != 6:
            is_func[8][i] = True
            is_func[i][8] = True
    for i in range(8):
        is_func[8][n - 1 - i] = True
    for i in range(7):
        is_func[n - 1 - i][8] = True

    # Place data + EC bits in standard upward/downward zigzag
    bit_idx = 0
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(n - 1, -1, -1) if upward else range(n)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    bit = data_bits[bit_idx] if bit_idx < len(data_bits) else 0
                    base[r][c] = bool(bit)
                    bit_idx += 1
        col -= 2
        upward = not upward

    def apply_format(mat: List[List[bool]], mask: int) -> None:
        fmt = _format_bits_ec_l(mask)
        # Copy 1 around top-left finder (bit 14 MSB -> bit 0 LSB)
        coords1 = [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]
        # Copy 2 bottom-left vertical + top-right horizontal (bit 14 MSB -> bit 0 LSB)
        coords2 = [
            (n - 1, 8), (n - 2, 8), (n - 3, 8), (n - 4, 8), (n - 5, 8), (n - 6, 8), (n - 7, 8),
            (8, n - 8), (8, n - 7), (8, n - 6), (8, n - 5), (8, n - 4), (8, n - 3), (8, n - 2), (8, n - 1),
        ]
        for idx in range(15):
            bit = bool((fmt >> (14 - idx)) & 1)
            r1, c1 = coords1[idx]
            r2, c2 = coords2[idx]
            mat[r1][c1] = bit
            mat[r2][c2] = bit

    best_mat = None
    best_score = 10**9
    for mask in range(8):
        cand = [
            [
                (not base[r][c]) if (not is_func[r][c] and _mask_cond(mask, r, c)) else base[r][c]
                for c in range(n)
            ]
            for r in range(n)
        ]
        apply_format(cand, mask)
        sc = _penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand

    return best_mat if best_mat is not None else base


def render_qr_rich_lines(text: str, quiet: int = 2) -> List[str]:
    """
    Render QR code as compact Unicode half-block lines styled dark-on-light for Rich.
    Each terminal row encodes 2 vertical QR modules using upper/lower half blocks.
    """
    mat = encode_qr_matrix(text)
    n = len(mat)
    size = n + 2 * quiet
    padded = [[False] * size for _ in range(size)]
    for r in range(n):
        for c in range(n):
            padded[r + quiet][c + quiet] = mat[r][c]

    lines: List[str] = []
    # Foreground = dark module (#0A0B0D), Background = crisp white (#F4F5F7)
    for r in range(0, size, 2):
        top_row = padded[r]
        bot_row = padded[r + 1] if r + 1 < size else [False] * size
        chars: List[str] = []
        for t, b in zip(top_row, bot_row):
            if t and b:
                chars.append("█")
            elif t and not b:
                chars.append("▀")
            elif not t and b:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append(f"[#0A0B0D on #F4F5F7]{''.join(chars)}[/]")
    return lines


def render_qr_svg(text: str, module_px: int = 6, quiet: int = 2) -> str:
    """Render QR code as a crisp self-contained inline SVG (black on white)."""
    mat = encode_qr_matrix(text)
    n = len(mat)
    dim = (n + 2 * quiet) * module_px
    rects = []
    for r in range(n):
        for c in range(n):
            if mat[r][c]:
                x = (c + quiet) * module_px
                y = (r + quiet) * module_px
                rects.append(f'<rect x="{x}" y="{y}" width="{module_px}" height="{module_px}"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {dim} {dim}" '
        f'width="{dim}" height="{dim}" shape-rendering="crispEdges" role="img" '
        f'aria-label="QR code for {text}">'
        f'<rect width="{dim}" height="{dim}" fill="#FFFFFF" rx="6"/>'
        f'<g fill="#0A0B0D">{"".join(rects)}</g></svg>'
    )


if __name__ == "__main__":
    import sys

    sample = sys.argv[1] if len(sys.argv) > 1 else "http://192.168.1.50:8080/v1"
    m = encode_qr_matrix(sample)
    print(f"QR Version {(len(m) - 17) // 4} ({len(m)}x{len(m)}) for {sample}")
    for line in render_qr_rich_lines(sample):
        print(line)
