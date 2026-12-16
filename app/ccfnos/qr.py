"""Minimal dependency-free QR Code generator (byte mode, ECC level M, versions 1-10)
plus an 8-bit greyscale PNG writer.

Enough for the Android connect QR (URL + token, < 120 bytes). Based on the public
ISO/IEC 18004 algorithm (Reed-Solomon over GF(256), mask 0).
"""

import struct
import zlib

# version -> (ec codewords per block, [(block count, data codewords per block), ...])
_EC_M = {
    1: (10, [(1, 16)]),
    2: (16, [(1, 28)]),
    3: (26, [(1, 44)]),
    4: (18, [(2, 32)]),
    5: (24, [(2, 43)]),
    6: (16, [(4, 27)]),
    7: (18, [(4, 31)]),
    8: (22, [(2, 38), (2, 39)]),
    9: (22, [(3, 36), (2, 37)]),
    10: (26, [(4, 43), (1, 44)]),
}
_ALIGN = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30],
    6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50],
}
_MASK = 0  # fixed mask pattern 0: (row + col) % 2 == 0


def _gf_mul(a, b):
    result = 0
    while b:
        if b & 1:
            result ^= a
        high = a & 0x80
        a = (a << 1) & 0xFF
        if high:
            a ^= 0x1D
        b >>= 1
    return result


def _rs_generator(degree):
    poly = [1]
    for i in range(degree):
        # multiply poly by (x - alpha^i)
        nxt = poly + [0]
        for j in range(len(poly)):
            nxt[j + 1] ^= _gf_mul(poly[j], _exp(i))
        poly = nxt
    return poly


_EXP = [1] * 512
for _i in range(1, 512):
    _EXP[_i] = _gf_mul(_EXP[_i - 1], 2)


def _exp(power):
    return _EXP[power % 255]


def _rs_remainder(data, degree):
    gen = _rs_generator(degree)
    rem = list(data) + [0] * degree
    for i in range(len(data)):
        factor = rem[i]
        if factor:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], factor)
    return rem[len(data):]


def _capacity_bytes(version):
    ec, groups = _EC_M[version]
    total_data = sum(n * d for n, d in groups)
    count_bits = 8 if version < 10 else 16
    return total_data - (4 + count_bits) // 8 - 1  # conservative: terminator + pad


def _encode_data(payload, version):
    ec, groups = _EC_M[version]
    total_data = sum(n * d for n, d in groups)
    bits = []

    def put(value, length):
        for i in range(length - 1, -1, -1):
            bits.append((value >> i) & 1)

    put(0b0100, 4)  # byte mode
    put(len(payload), 8 if version < 10 else 16)
    for b in payload:
        put(b, 8)
    cap_bits = total_data * 8
    bits += [0] * min(4, cap_bits - len(bits))  # terminator
    while len(bits) % 8:
        bits.append(0)
    codewords = [int("".join(str(b) for b in bits[i:i + 8]), 2) for i in range(0, len(bits), 8)]
    pads = (0xEC, 0x11)
    idx = 0
    while len(codewords) < total_data:
        codewords.append(pads[idx % 2])
        idx += 1

    # split into blocks (data groups are consecutive)
    data_blocks = []
    pos = 0
    for count, size in groups:
        for _ in range(count):
            data_blocks.append(codewords[pos:pos + size])
            pos += size
    ec_blocks = [_rs_remainder(block, ec) for block in data_blocks]

    # interleave
    out = []
    for i in range(max(len(b) for b in data_blocks)):
        for b in data_blocks:
            if i < len(b):
                out.append(b[i])
    for i in range(ec):
        for b in ec_blocks:
            out.append(b[i])
    return out


def _format_bits(ec_level_bits, mask):
    data = (ec_level_bits << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | (rem & 0x3FF)) ^ 0x5412


def _version_bits(version):
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
    return (version << 12) | (rem & 0xFFF)


class _Grid:
    def __init__(self, size):
        self.size = size
        self.mod = [[0] * size for _ in range(size)]
        self.fn = [[False] * size for _ in range(size)]

    def set_fn(self, r, c, value):
        self.mod[r][c] = 1 if value else 0
        self.fn[r][c] = True


def _build_matrix(payload, version):
    size = 17 + 4 * version
    g = _Grid(size)

    # finders + separators
    for fr, fc in ((0, 0), (0, size - 7), (size - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                rr, cc = fr + dr, fc + dc
                if 0 <= rr < size and 0 <= cc < size:
                    if 0 <= dr <= 6 and 0 <= dc <= 6:
                        v = dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    else:
                        v = False
                    g.set_fn(rr, cc, v)

    # timing patterns
    for i in range(8, size - 8):
        g.set_fn(6, i, i % 2 == 0)
        g.set_fn(i, 6, i % 2 == 0)

    # alignment patterns
    pos = _ALIGN[version]
    for r in pos:
        for c in pos:
            if (r <= 8 and c <= 8) or (r <= 8 and c >= size - 9) or (r >= size - 9 and c <= 8):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    v = max(abs(dr), abs(dc)) != 1
                    g.set_fn(r + dr, c + dc, v)

    # reserve format areas + dark module
    for i in range(9):
        if i != 6:
            g.set_fn(8, i, False)
            g.set_fn(i, 8, False)
    for i in range(8):
        g.set_fn(8, size - 1 - i, False)
        g.set_fn(size - 1 - i, 8, False)
    g.set_fn(size - 8, 8, True)  # dark module (4*version+9, 8)

    # version info (v >= 7)
    if version >= 7:
        vb = _version_bits(version)
        for i in range(18):
            bit = (vb >> i) & 1
            a = i // 3
            b = i % 3
            g.set_fn(size - 11 + b, a, bit)
            g.set_fn(a, size - 11 + b, bit)

    # format info placeholder (level M = 0b00)
    fb = _format_bits(0b00, _MASK)
    coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
               (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    # standard placement: bits 0..14 (LSB first) at those positions, second copy
    coords2 = [(size - 1 - i, 8) for i in range(7)] + [(8, size - 8 + i) for i in range(8)]
    for i in range(15):
        bit = (fb >> (14 - i)) & 1
        r, c = coords1[i]
        g.set_fn(r, c, bit)
        r, c = coords2[i]
        g.set_fn(r, c, bit)

    # place data bits
    codewords = _encode_data(payload, version)
    bits = []
    for cw in codewords:
        for i in range(7, -1, -1):
            bits.append((cw >> i) & 1)

    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for c in (col, col - 1):
                if not g.fn[row][c]:
                    bit = bits[bit_idx] if bit_idx < len(bits) else 0
                    bit_idx += 1
                    if (row + c) % 2 == 0:
                        bit ^= 1
                    g.mod[row][c] = bit
        col -= 2
        upward = not upward
    return g.mod


def encode(text):
    """Return the QR module matrix (list of rows of 0/1) for `text` (str/bytes)."""
    payload = text.encode("utf-8") if isinstance(text, str) else bytes(text)
    for version in range(1, 11):
        if len(payload) <= _capacity_bytes(version):
            return _build_matrix(payload, version)
    raise ValueError("QR payload too long")


def to_png(matrix, scale=8, border=4):
    """Render the matrix to an 8-bit greyscale PNG (bytes)."""
    n = len(matrix)
    width = (n + 2 * border) * scale
    rows = []
    blank_row = bytes([255]) * width
    for _ in range(border * scale):
        rows.append(b"\x00" + blank_row)
    for row in matrix:
        line = bytearray()
        for _ in range(border * scale):
            line.append(255)
        for v in row:
            line += bytes([0 if v else 255]) * scale
        for _ in range(border * scale):
            line.append(255)
        for _ in range(scale):
            rows.append(b"\x00" + bytes(line))
    for _ in range(border * scale):
        rows.append(b"\x00" + blank_row)
    raw = b"".join(rows)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, width, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
