# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Turbo Pascal 6-byte REAL (Real48) encode/decode.

Layout (little-endian): byte 0 = exponent (bias 129, 0 means 0.0);
bytes 1..5 = 39-bit mantissa, sign in the top bit of byte 5.
"""
import math


def decode(b: bytes) -> float:
    e = b[0]
    if e == 0:
        return 0.0
    m = int.from_bytes(b[1:6], "little")
    sign = -1.0 if m & (1 << 39) else 1.0
    m &= (1 << 39) - 1
    return sign * (1.0 + m / float(1 << 39)) * 2.0 ** (e - 129)


def encode(x: float) -> bytes:
    if x == 0 or not math.isfinite(x):
        return bytes(6)
    sign = 0
    if x < 0:
        sign, x = 1, -x
    m, e = math.frexp(x)          # x = m * 2**e, 0.5 <= m < 1
    e2 = e - 1 + 129              # x = (2m) * 2**(e-1)
    frac = round((2 * m - 1.0) * (1 << 39))
    if frac >= 1 << 39:
        frac = 0
        e2 += 1
    if e2 <= 0:
        return bytes(6)
    if e2 > 255:
        raise OverflowError(x)
    return bytes([e2]) + (frac | (sign << 39)).to_bytes(5, "little")


def rnd(x: float) -> float:
    """Round to the nearest Real48 value, the way the original's arithmetic
    stores every intermediate result [OBS m1-m4: positions and system depth
    after moves match byte for byte with round-to-nearest]."""
    if x == 0:
        return 0.0
    s = -1.0 if x < 0 else 1.0
    m, e = math.frexp(abs(x))
    q = math.floor(m * (1 << 40) + 0.5)
    return s * q / (1 << 40) * 2.0 ** e
