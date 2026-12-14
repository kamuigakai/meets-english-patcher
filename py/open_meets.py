"""The patched ROM for the Open Meets app: same game, with the original's fingerprint.

Open Meets (and iMeets) only take ROMs they recognise: FNV-1a 64 of the first 0x1E0000 bytes has to be a
known original's. 16 bytes of left-over Japanese text (the rest of a longer line behind the end of our
shorter English one; nothing points there, the game never reads it) are chosen so that it comes out the same.
A separate file on purpose: other emulators tell builds apart by the same fingerprint (quick saves)."""
import random
import struct
from fractions import Fraction

N, P, M, K = 0x1E0000, 0x100000001B3, (1 << 64) - 1, 16
# short vectors d with sum(d[i] * P^(16-i)) = 0 mod 2^64 (an LLL-reduced basis, worked out once)
BASIS = ((4, 3, 3, 3, -2, -9, 6, -8, 4, -3, 1, -1, -8, 10, 3, -4),
         (3, -8, -6, -1, -1, -2, -3, -1, 6, 13, 3, 8, 7, -5, 1, 6),
         (4, 6, -8, 8, -8, -4, -1, -4, -1, 8, 3, 0, -1, 10, -2, 2),
         (5, 17, 9, -1, -2, 1, -4, 4, -2, 4, -4, -5, -10, -11, 0, -1),
         (-6, 9, 8, -4, -3, -11, 3, 1, -1, -2, -5, 4, 3, -4, 5, -13),
         (-10, -2, -3, 5, 2, 1, 5, 8, -4, 6, 3, 3, -6, 7, -4, -9),
         (-1, -1, -9, 4, -7, 12, 7, 0, 5, -10, 8, -6, -11, 11, -3, -9),
         (-5, -9, 1, -2, 4, 9, -4, 5, 10, -11, 8, -9, 4, 4, 2, 1),
         (-3, 2, 6, -4, 2, 5, 7, 8, -10, 4, -4, -1, 2, 3, -7, -4),
         (1, -1, 1, -8, 1, 5, -5, 5, -8, -7, 3, 0, -11, -10, -1, 9),
         (0, 12, 2, -3, 6, 13, -9, -4, -3, 2, -6, -5, -1, -3, -10, 3),
         (1, 1, 0, 8, -3, 1, 1, 4, 2, -8, -1, 2, -7, 12, 6, 7),
         (-5, 0, 2, -8, 3, 0, 7, 7, 2, -2, -8, -4, -5, -1, 6, 2),
         (-2, -5, -7, 12, 2, 1, 3, 4, -2, 1, -1, 3, -3, -2, -12, 4),
         (4, -15, -2, -6, -3, 10, -2, 7, -5, -4, 1, -7, -1, 2, -2, -5),
         (6, 1, -1, -5, 8, -7, -7, 11, -2, -1, 3, 1, 1, -12, 1, 1))


def fnv(b, h=0xCBF29CE484222325):
    for x in b:
        h = (h ^ x) * P & M
    return h


def left_over(o, p):
    """Start of the longest run of left-over text (o = the Japanese ROM, p = the patched one)."""
    s1, d1, n1, s2, d2, n2 = struct.unpack_from("<6I", o, 0x36C)
    to = set()
    for b in (o, p):
        for at in (0, 2):
            for (v,) in struct.iter_unpack("<I", b[at:len(b) - 4 + at]):
                if 0x20000000 <= v <= 0x20000000 + N:
                    to.add(v - 0x20000000 & ~1)
                elif d1 <= v < d1 + n1:
                    to.add(v - d1 + s1 - 0x20000000 & ~1)
                elif d2 <= v < d2 + n2:
                    to.add(v - d2 + s2 - 0x20000000 & ~1)
    best = (0, 0)
    for i in range(0x1B0002, N - K - 8, 2):  # i = our text end inside what was one Japanese text
        if p[i:i + 2] != b"\0\0" or o[i:i + 2] == b"\0\0" or p[i - 2] not in (4, 8) or o[i - 2] not in (4, 8):
            continue
        a = e = i + 4
        while e < N and o[e] in (4, 8) and p[e:e + 2] == o[e:e + 2]:
            e += 2
        if e - a >= K + 2 and not any(k in to for k in range(i + 2, e + 2, 2)):
            best = max(best, (e - a - 2, -a))
    return -best[1]


def solve(h, target):
    """The 16 bytes that lead from hash state h to state target."""
    w = [pow(P, K - i, 1 << 64) for i in range(K)]
    inv = pow(w[-1], -1, 1 << 64)
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    Q, q = [], []
    for r in BASIS:
        v = [Fraction(x) for x in r]
        for u, n in zip(Q, q):
            m = dot(r, u) / n
            v = [x - m * y for x, y in zip(v, u)]
        Q.append(v)
        q.append(dot(v, v))
    Q = [[float(x / n) for x in v] for v, n in zip(Q, q)]
    rnd = random.Random(1)
    for _ in range(100000):
        g = [rnd.randrange(-12, 13) for _ in range(K)]
        d = [0] * (K - 1) + [(target - h * pow(P, K, 1 << 64) - dot(g, w)) * inv & M]
        for _ in range(3):  # right, but far too big: take off the nearest lattice point (floats: again for the rest)
            for i in range(K - 1, -1, -1):
                r = round(dot(d, Q[i]))
                if r:
                    d = [x - r * y for x, y in zip(d, BASIS[i])]
        s, out = h, bytearray()
        for x in (a + b for a, b in zip(d, g)):
            v = (s & 255) + x
            if not 0 <= v < 256:
                break
            out.append(s & 255 ^ v)
            s = (s & ~255 | v) * P & M
        else:
            if s == target:
                return bytes(out)
    raise ValueError("no matching bytes found")


def build(jp, patched):
    """The patched ROM with the fingerprint of jp."""
    a = left_over(jp, patched)
    if not a:
        raise ValueError("no left-over text to use")
    goal = fnv(jp[:N])
    t, back = goal, pow(P, -1, 1 << 64)
    for x in reversed(patched[a + K:N]):
        t = t * back & M ^ x
    out = patched[:a] + solve(fnv(patched[:a]), t) + patched[a + K:]
    if fnv(out[:N]) != goal or len(out) != len(patched):
        raise ValueError("the fingerprint doesn't match")
    return out
