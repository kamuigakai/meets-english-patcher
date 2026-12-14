"""Language file (.omlang) for the Open Meets app, made from the user's own Japanese dump.

Open Meets runs the ORIGINAL ROM and draws other letters and pictures over it. Its file is
"T18LANG1" + zlib(JSON): letter pictures (each a 12x14 one for the big font and a 10x12 one for
the small font), and per ROM version the strings (where, the Japanese codes, one letter picture per
Japanese character) and the pictures (where, old bytes, new bytes of the same size and colours).
So an English line has exactly the room of the Japanese line it replaces (12 px per character):
it is drawn as one strip in the widest lettering that fits and cut into those cells.

    python omlang.py <jp.bin> <patched.bin> <out.omlang> [official EN dump]
"""
import hashlib
import json
import os
import re
import struct
import sys
import zlib

MAX_GLYPHS = 8192  # the app refuses more letter pictures

import backup_font as F
import build_text_patch as B
import image_recipes as IR
import tg18_patch as T

# Where even the narrowest English of the translation has no room here (2-4 Japanese letters)
SHORT = {"43e2d59f566e939b": " MOCHI", "8e02c2e1057a0fa2": "PLS ENTER", "5a1cd14290255002": "WAIT", "30301e1122402dbc": " NEJI",
         "9e397b7657931c95": " ZEYO", "0835e857399ad2ac": " PICHI", "80a17be7b06955a3": " SHIMA@",
         "d61f9743665ce63d": "7", "df56af4a89f62c3b": "CROC", "edc7ef4907dc2919": "4",
         "980696c4510f3ceb": "5", "cb8181c3a3f012ef": "3", "929d05ef674cab1d": "7",
         "597e19a6ad28707f": "MAG", "62e5e23e719315b1": "PETALS"}
VERSIONS = {"7056a91cc05e227f": "Fairy_JP",
            "40899249c2e46d53": "Magic_JP",
            "ea187bf0cbfa04f3": "Fantasy_JP",
            "a6ff6d0328e70278": "Pastel_JP",
            "3a68a53e2db164b2": "Sanrio_JP",
            "28ad63c34fa9e369": "Sweets_JP"}  # by the code hash the app uses
CELL = {True: (12, 14), False: (10, 12)}  # the app's letter pictures: big, small
HEAD = {True: bytes.fromhex("0c0e020001ff07e06000"), False: bytes.fromhex("0a0c020001ff07e06000")}
ICON = re.compile(r"\[([0-9A-F]{2})\]")


def unpack(cell, w, h):
    """4 bpp cell -> columns of 0/1"""
    return [[1 if cell[(y * ((w + 1) // 2)) + x // 2] >> (4 * (x & 1)) & 15 else 0 for y in range(h)] for x in range(w)]


def trim(cols):
    a = [i for i, c in enumerate(cols) if any(c)]
    return cols[a[0]:a[-1] + 1] if a else []


# the narrow letters backup_font has no drawing for (big: 6 rows, drawn doubled; small: 8 rows)
NARROW = {
    True: dict(F.COMBO_BIG, **{
        "J": "..X|..X|..X|..X|X.X|.X.", "Q": "XXX.|X.X.|X.X.|X.X.|XXX.|...X", "X": "X.X|X.X|.X.|.X.|X.X|X.X", "Z": "XXX|..X|.X.|.X.|X..|XXX",
        "0": "XXX|X.X|X.X|X.X|X.X|XXX", "1": ".X.|XX.|.X.|.X.|.X.|XXX", "2": "XXX|..X|XXX|X..|X..|XXX", "3": "XXX|..X|XXX|..X|..X|XXX",
        "4": "X.X|X.X|X.X|XXX|..X|..X", "5": "XXX|X..|XXX|..X|..X|XXX", "6": "XXX|X..|XXX|X.X|X.X|XXX", "7": "XXX|..X|..X|.X.|.X.|.X.",
        "8": "XXX|X.X|XXX|X.X|X.X|XXX", "9": "XXX|X.X|XXX|..X|..X|XXX", "?": "XXX|..X|.XX|.X.|...|.X."}),
    False: dict(F.COMBO_SMALL, **{
        "J": "..X|..X|..X|..X|..X|..X|X.X|.X.", "Q": "XXX|X.X|X.X|X.X|X.X|X.X|XXX|..X", "X": "X.X|X.X|X.X|.X.|.X.|X.X|X.X|X.X",
        "Z": "XXX|..X|..X|.X.|.X.|X..|X..|XXX", "0": "XXX|X.X|X.X|X.X|X.X|X.X|X.X|XXX", "1": ".X.|XX.|.X.|.X.|.X.|.X.|.X.|XXX",
        "2": "XXX|..X|..X|XXX|X..|X..|X..|XXX", "3": "XXX|..X|..X|XXX|..X|..X|..X|XXX", "4": "X.X|X.X|X.X|XXX|..X|..X|..X|..X",
        "5": "XXX|X..|X..|XXX|..X|..X|..X|XXX", "6": "XXX|X..|X..|XXX|X.X|X.X|X.X|XXX", "7": "XXX|..X|..X|..X|.X.|.X.|.X.|.X.",
        "8": "XXX|X.X|X.X|XXX|X.X|X.X|X.X|XXX", "9": "XXX|X.X|X.X|XXX|..X|..X|..X|XXX", "?": "XXX|..X|..X|.XX|.X.|.X.|...|.X."}),
}
# medium letters that merging columns makes look like another letter
MEDIUM_SMALL = {"V": "X...X|X...X|X...X|X...X|X...X|.X.X.|.X.X.|..X..", "Y": "X...X|X...X|.X.X.|..X..|..X..|..X..|..X..|..X.."}


class Letters:
    """Columns of every character in each lettering, widest first."""
    STYLES = ("normal", "medium", "pairs", "narrow", "tight", "tiny")

    def __init__(self, orig, sheets):
        self.orig = orig
        self.sheet = {True: sheets[:3], False: sheets[3:]}
        self.icons = {}
        for big, (w, h) in ((True, (12, 14)), (False, (8, 9))):
            at = B.find_sheets(orig, w, h, 16)[1]  # codes D0-DF; FA-FE are five one-letter sheets before it
            ones = [o for o in B.find_sheets(orig, w, h, 1) if o < at][-5:]
            self.icons[big] = {0xD0 + i: c for i, c in enumerate(B.cells(orig, at))}
            self.icons[big].update({0xFA + i: B.cells(orig, o)[0] for i, o in enumerate(ones)})
        self.memo = {}

    def char(self, c, big, style):
        k = (c, big, style)
        if k not in self.memo:
            self.memo[k] = self.draw(c, big, style)
        return self.memo[k]

    def draw(self, c, big, style):
        H = 14 if big else 12
        pad = lambda cols: [list(col) + [0] * (H - len(col)) for col in cols]
        if len(c) > 1:  # an icon of the game's own font, by its code
            return pad(trim(unpack(self.icons[big][int(c[1:3], 16)], 12 if big else 8, 14 if big else 9)))
        if c == " ":
            return [[0] * H for _ in range({"normal": 6 if big else 5, "medium": 4 if big else 3, "narrow": 3 if big else 2, "tight": 2, "tiny": 1}[style])]
        u = c.upper()
        art = NARROW[big and style != "tiny"]
        if style == "medium" and not big and u in MEDIUM_SMALL:
            return pad([[0] + [r[x] == "X" and 1 or 0 for r in MEDIUM_SMALL[u].split("|")] for x in range(5)])
        if style not in ("normal", "medium") and u in art:
            rows = art[u].split("|")
            if not big:
                ys = [[1 + y] for y in range(8)]
            elif style == "tiny":
                ys = [[2 + (y * 3 + 1) // 2] + ([3 + (y * 3 + 1) // 2] if y % 2 == 0 else []) for y in range(8)]
            else:
                ys = [[2 + 2 * y, 3 + 2 * y] for y in range(6)]
            cols = [[0] * H for _ in rows[0]]
            for y, r in enumerate(rows):
                for x, p in enumerate(r):
                    if p == "X":
                        for yy in ys[y]:
                            cols[x][yy] = 1
            return cols
        code = B.CHAR_OF.get(u)
        if code is None:
            raise ValueError("no letter for %r" % c)
        kind, i = B.CHARS[code - 1]
        cell = self.sheet[big][("latin", "digits", "punct").index(kind)][i]
        cols = trim(unpack(cell, 10 if big else 8, 14 if big else 9))
        if style == "medium":  # the normal letter with its most alike neighbouring columns merged
            while len(cols) > (7 if big else 5):
                alike = lambda i: (sum(a != b for a, b in zip(cols[i], cols[i + 1])), abs(i + 0.5 - (len(cols) - 1) / 2))
                i = min(range(1, len(cols) - 2), key=alike)
                cols[i] = [a | b for a, b in zip(cols[i], cols[i + 1])]
                del cols[i + 1]
        elif style != "normal":  # digits and signs have no narrow drawing: drop columns that repeat
            want = 5 if big else 4
            while len(cols) > want:
                same = [i for i in range(1, len(cols)) if cols[i] == cols[i - 1]]
                if not same:
                    break
                del cols[same[len(same) // 2]]
        return pad(cols)

    def width(self, text, big, style):
        """len(strip(...)), without drawing"""
        cs = chars(text)
        if style == "pairs":
            w = 6 if big else 5
            n = sum(w if c == " " or len(self.char(c, big, "narrow")) <= w else 2 * w for c in cs)
            last = len(self.char(cs[-1], big, "narrow")) if cs else 0
            return n - (w - last - max((w - 1 - last) // 2, 0) if 0 < last <= w else 0)  # nothing after the last letter
        gap, n = (2 if style == "narrow" and big else 1), 0
        for c in cs:
            g = len(self.char(c, big, style))
            n += g + (2 if style in ("normal", "medium") and c != " " and len(c) == 1 and g < 4 else 0)
        return n + gap * max(len(cs) - 1, 0)

    def strip(self, text, big, style):
        H = 14 if big else 12
        if style == "pairs":  # two narrow letters per cell: the same cells come back all the time (the app takes 8192)
            w, out = (6 if big else 5), []
            for c in chars(text):
                g = [] if c == " " else self.char(c, big, "narrow")
                lead = max((w - 1 - len(g)) // 2, 0)
                g = [[0] * H] * lead + g
                size = w if len(g) <= w else 2 * w
                out += g + [[0] * H] * (size - len(g))
            return out
        gap = {"normal": 1, "medium": 1, "narrow": 2 if big else 1, "tight": 1, "tiny": 1}[style]
        out = []
        for i, c in enumerate(chars(text)):
            if i:
                out += [[0] * H for _ in range(gap)]
            g = self.char(c, big, style)
            if style in ("normal", "medium") and c != " " and len(c) == 1 and len(g) < 4:
                g = [[0] * H] + g + [[0] * H]
            out += g
        return out


def chars(text):
    out, i = [], 0
    while i < len(text):
        m = ICON.match(text, i)
        out.append(m.group(0) if m else text[i])
        i += len(out[-1])
    return out


# The inside of a speech bubble. The toy puts small letters 9 apart, so 12 fit; the app puts them 10 apart.
BUBBLE = 109


def lay_out(text, room, font, longest=999):
    """(style, lines) of the English in lines of room[i] cells, or None. Our own line breaks when they
    fit, else the words poured over the same number of lines."""
    text = re.sub(r"\{([^}]*)\}", r"\1", text)

    def fits(line, n, style, most=BUBBLE):
        small = min(n * CELL[False][0], most)
        return font.width(line, True, style) <= n * CELL[True][0] and font.width(line, False, style) <= small

    def pour(style, most=BUBBLE):
        """(lines, words left over)"""
        words, lines = [w for w in text.replace("/", " ").split(" ") if w], []
        for n in room:
            cur = ""
            while words and fits((cur + " " + words[0]).strip(), n, style, most):
                cur = (cur + " " + words.pop(0)).strip()
            lines.append(cur)
        return lines, words

    def spread(style, lines):
        """A bubble shows two lines at a time, as often as the Japanese needs: shorter English goes over
        more lines, or the last bubbles stay empty."""
        used = lambda ls: max([i + 1 for i, x in enumerate(ls) if x], default=0)
        need = (len(room) - 1) // 2 * 2 + 1
        if 0 < used(lines) < need:
            for most in range(BUBBLE, 9, -3):
                got, over = pour(style, most)
                if over:
                    break
                if used(got) > used(lines):
                    lines = got
                if used(lines) >= need:
                    break
            u = used(lines)
            if u == need - 1:  # one short: break one line in two, the last one that can be
                for i in range(u - 1, -1, -1):
                    w = lines[i].split(" ")
                    half = (len(w) + 1) // 2
                    got = lines[:i] + [" ".join(w[:half]), " ".join(w[half:])] + lines[i + 1:u] + lines[u + 1:]
                    if len(w) > 1 and "" not in lines[:u] and all(fits(x, n, style) for x, n in zip(got, room)):
                        lines = got
                        break
        return style, lines

    for style in Letters.STYLES:
        if style == "medium" and sum(room) > longest:
            continue
        lines = text.split("/")
        if len(lines) <= len(room):
            lines = lines + [""] * (len(room) - len(lines))
            if all(fits(a, n, style) for a, n in zip(lines, room)):
                return spread(style, lines)
        lines, over = pour(style)
        if not over:
            return spread(style, lines)
    return None


def glyph(big_cols, small_cols, memo={}):
    key = (tuple(map(tuple, big_cols)), tuple(map(tuple, small_cols)))
    if key not in memo:
        memo[key] = draw_glyph(big_cols, small_cols)
    return memo[key]


def draw_glyph(big_cols, small_cols):
    out = b""
    for big, cols in ((True, big_cols), (False, small_cols)):
        w, h = CELL[big]
        b = bytearray()
        for y in range(h):
            for x in range(0, w, 2):
                b.append(cols[x][y] | cols[x + 1][y] << 4)
        out += HEAD[big] + bytes(b)
        out += bytes(-len(out) % 4)
    return out.hex()


# Labels whose English picture is wider than the Japanese one: written in narrow letters in the old
# picture instead. md5 of the Japanese picture -> [(box to clear, text, its left and top, big font)], colour
LABELS = {
    "27897c555df2a734dc6f322fcfd4428b": (1, [((0, 0, 48, 14), "UNSENT", 9, 0, True)]),
    "56a4f12d152e38018357b2dd02a031bd": (1, [((0, 0, 68, 30), "CONNECTING", 7, 8, True)]),
    "54c5a47841e6eabbdf6433e889592693": (1, [((0, 0, 8, 8), "YO", 0, -1, False)]),
    "65d3ced696251090c5a40e18945450c7": (1, [((0, 0, 12, 14), "YO", 2, 0, True)]),
    "b03c15ab36bb599a6d0912c550dc6210": (2, [((0, 0, 26, 14), "TCHI", 1, 0, True)]),
    "0dfb7e7e22d7103cd7fcec698b400934": (1, [((0, 0, 14, 8), "GEN", 1, -1, False)]),
}


def label(old, ink, jobs, font):
    w, n = old[0], old[2]
    out, at = bytearray(old), 6 + 2 * n

    def put(x, y, v):
        i = at + y * ((w + 1) // 2) + x // 2
        out[i] = out[i] & 0x0F | v << 4 if x & 1 else out[i] & 0xF0 | v

    paper = old[at] & 15
    for (x0, y0, bw, bh), text, left, top, big in jobs:
        for y in range(y0, y0 + bh):
            for x in range(x0, x0 + bw):
                put(x, y, paper)
        for x, col in enumerate(font.strip(text, big, "narrow")):
            for y, v in enumerate(col):
                if v:
                    put(left + x, top + y, ink)
    return bytes(out)


# the status page: the age stays where the Japanese game prints it, so "Y/O" has to start further right
STATUS_PAGE = "14f18cea66d37939b6f79c1c2a2bdeec"
YEARS = ("##..##...#..####.", "##..##...#.##..##", "##..##..##.##..##", "##..##..##.##..##", ".####...#..##..##", ".####...#..##..##",
         "..##...##..##..##", "..##...##..##..##", "..##...#...##..##", "..##...#...##..##", "..##..##...##..##", "..##..##....####.")


def narrow_years(b):
    out, at, s = bytearray(b), 6 + 2 * b[2], (b[0] + 1) // 2
    get = lambda x, y: out[at + y * s + x // 2] >> (4 * (x & 1)) & 15
    paper = get(90, 82)
    seen = [v for v in (get(x, y) for y in range(80, 94) for x in range(96, 122)) if v != paper]
    if not seen:
        return b
    ink = max(set(seen), key=seen.count)
    for y in range(80, 94):
        for x in range(96, 122):
            v = ink if 82 <= y and x >= 105 and YEARS[y - 82][x - 105] == "#" else paper
            i = at + y * s + x // 2
            out[i] = out[i] & 0x0F | v << 4 if x & 1 else out[i] & 0xF0 | v
    return bytes(out)


def turned(b):
    """The picture turned a quarter clockwise (the English side tabs lie flat, the Japanese ones stand)."""
    w, h, n = b[0], b[1], b[2]
    at, s = 6 + 2 * n, (w + 1) // 2
    get = lambda x, y: b[at + y * s + x // 2] >> (4 * (x & 1)) & 15
    px = bytearray()
    for y in range(w):
        row = [get(y, h - 1 - x) for x in range(h)] + [0]
        px += bytes(row[x] | row[x + 1] << 4 for x in range(0, h, 2))
    return bytes([h, w]) + b[2:at] + bytes(px)


def centred(old, new):
    """A smaller picture in the middle of the old one's size, see-through around it."""
    w, h, w1, h1, n = old[0], old[1], new[0], new[1], new[2]
    s, s1, at = (w + 1) // 2, (w1 + 1) // 2, 6 + 2 * n
    px, dx, dy = bytearray(s * h), (w - w1) // 2, (h - h1) // 2
    for y in range(h1):
        for x in range(w1):
            v = new[at + y * s1 + x // 2] >> (4 * (x & 1)) & 15
            px[(y + dy) * s + (x + dx) // 2] |= v << (4 * ((x + dx) & 1))
    return bytes([w, h]) + new[2:at] + bytes(px)


def native_colours(old, new):
    """The new picture (same width and height) with the old one's palette, or None."""
    if old[:2] != new[:2]:
        return None
    w, h, n0, n1 = old[0], old[1], old[2], new[2]
    if old[6:6 + 2 * n0] == new[6:6 + 2 * n0] and n0 == n1 and len(old) == len(new):
        return new
    if (n0 > 16) != (n1 > 16):
        return None
    rgb = lambda b, i: (b[6 + 2 * i] >> 3, (b[6 + 2 * i] & 7) << 3 | b[7 + 2 * i] >> 5, b[7 + 2 * i] & 31)
    dist = lambda a, b: 4 * (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + 4 * (a[2] - b[2]) ** 2
    to = [0]
    for i in range(1, n1):
        to.append(min(range(1, n0), key=lambda j: dist(rgb(new, i), rgb(old, j))))
    if n0 > 16:  # one byte per pixel
        return old[:6 + 2 * n0] + bytes(to[v] if v < n1 else 0 for v in new[6 + 2 * n1:6 + 2 * n1 + w * h])
    lut = bytes(to[v & 15] % 16 | (to[v >> 4] if v >> 4 < n1 else 0) << 4 if v & 15 < n1 else 0 for v in range(256))
    px = new[6 + 2 * n1:6 + 2 * n1 + ((w + 1) // 2) * h]
    out = old[:6 + 2 * n0] + px.translate(lut)
    return out + old[len(out):] if len(out) <= len(old) else None


def pictures(orig, rom, p, font, own):
    """Every changed picture. own: the ROM with our own redraws only, for the ones whose official
    English picture has another shape."""
    out, skipped = [], []
    ends, n = p["free"][0], p["ref_area"] // 4
    moved = {a - 0x20000000: b - 0x20000000 for a, b in zip(struct.unpack_from("<%dI" % n, orig), struct.unpack_from("<%dI" % n, rom)) if a != b}
    size = lambda d, o: 6 + 2 * d[o + 2] + (d[o] * (4 if d[o + 2] <= 16 else 8) + 7) // 8 * d[o + 1]
    early = [(o, b, 0) for o, b in B.scan_images(orig, 0x1C0000, 0x1E0000)]  # the trampoline game keeps its own
    for o, b, room in early + IR.scan_all(orig):
        b = b[:size(orig, o)]
        new = bytes(rom[o:o + size(rom, o)])
        if new == b:  # drawn elsewhere? then its pointers were moved
            at = moved.get(o, 0)
            if not ends <= at < p["free"][1]:
                continue
            new = bytes(rom[at:at + size(rom, at)])
        job = LABELS.get(hashlib.md5(b).hexdigest())
        mine = bytes(own[o:o + len(b)])
        if job:
            new = label(b, job[0], job[1], font)
        elif new[:2] != b[:2] and mine != b:
            new = mine
        elif b[0] != b[1] and new[:2] == bytes([b[1], b[0]]):
            new = turned(new)
        elif new[0] <= b[0] and new[1] <= b[1] and new[:2] != b[:2]:
            new = centred(b, new)
        if hashlib.md5(b).hexdigest() == STATUS_PAGE:
            new = narrow_years(new)
        fixed = native_colours(b, new)
        if fixed is None:
            skipped.append(o)
        elif fixed != b:
            out.append({"offset": o, "source": b.hex(), "data": fixed.hex()})
    assert all(len(x["source"]) == len(x["data"]) for x in out)
    return out, skipped


def build(orig, rom, sheets):
    """The app takes 8192 letter pictures at most and the medium letters make many different ones: long
    texts give them up first."""
    for longest in (999, 60, 40, 25, 15, 10, 0):
        data, rep = build_with(orig, rom, sheets, longest)
        if rep["glyphs"] <= MAX_GLYPHS:
            break
    return data, dict(rep, longest=longest)


def build_with(orig, rom, sheets, longest, title="English", ident="en-meets"):
    """(file bytes, report) from the Japanese dump, the patched ROM and the six font sheets."""
    p = T.profile(orig)
    B.REF_AREA = p["ref_area"]
    refs, _ = B.string_refs(orig)
    tm, font = T.load_tm(), Letters(orig, sheets)
    blank = glyph([[0] * 14] * 12, [[0] * 12] * 10)
    big, small = font.strip("'S", True, "medium"), font.strip("'S", False, "medium")
    owner = glyph(big[:12] + [[0] * 14] * (12 - len(big)), small[:10] + [[0] * 12] * (10 - len(small)))
    owner = owner[:192] + "0a09" + owner[196:]  # 9 high like the letters of the name, or a line appears under it
    glyphs, index = [blank, owner], {blank: 0, owner: 1}  # 1 = what follows the owner's name
    entries, left, used = [], [], dict.fromkeys(Letters.STYLES, 0)
    for at, jp in sorted(set(T.string_list(orig, refs))):
        variants = tm.get(T.jp_key(jp))
        if T.jp_key(jp) in SHORT:
            variants = [SHORT[T.jp_key(jp)]]
        if not variants or at < 0x180000:
            continue
        n = 0
        while orig[at + 2 * n] == 4:
            n += 1
        while n and orig[at + 2 * n - 1] == 0:  # the menu titles end with code 0400: an end mark for the app
            n -= 1
        if not n:
            continue
        src = orig[at:at + 2 * n + 2]
        codes = [src[2 * i + 1] for i in range(n)]
        room = [len(x) for x in bytes(codes).split(b"\xff")]
        got = [g for g in (lay_out("" if v == "{}" else v.replace("[00]", ""), room, font, longest) for v in variants) if g]
        if not got:
            left.append((at, jp, variants[0]))
            continue
        style, lines = min(got, key=lambda g: Letters.STYLES.index(g[0]))
        used[style] += 1
        cells, widths = [], []
        for k, (line, size) in enumerate(zip(lines, room)):
            if k:
                cells.append(-1)
            big, small = font.strip(line, True, style), font.strip(line, False, style)
            widths.append(max(-(-len(big) // 12), -(-len(small) // 10)))
            big += [[0] * 14] * (size * 12 - len(big))
            small += [[0] * 12] * (size * 10 - len(small))
            for c in range(size):
                g = glyph(big[c * 12:c * 12 + 12], small[c * 10:c * 10 + 10])
                if g not in index:
                    index[g] = len(glyphs)
                    glyphs.append(g)
                cells.append(index[g])
        entries.append({"offset": at, "source": src.hex(), "cells": cells, "insets": [0] * len(room),
                        "widths": widths, "center": False})
    own = bytearray(orig)
    lb, db, pb, ls, ds, ps = sheets
    fonts = {"big": IR.Font(lb, db, pb, 10, 14, 10, B.PUNCT_CELLS), "small": IR.Font(ls, ds, ps, 8, 9, 9, B.PUNCT_CELLS)}
    IR.apply_by_md5(own, orig, os.path.join(T.TR, "sanrio_image_recipes.json"), fonts, False)
    pics, skipped = pictures(orig, rom, p, font, own)
    code = "%016x" % B.fnv(orig[:0x1E0000])
    pack = {"id": ident, "title": title, "font_license": "Made from your own ROM, for your own use.",
            "glyphs": glyphs, "profiles": [{"code_hash": code, "name": VERSIONS.get(code, "Meets_JP"),
                                            "entries": entries, "bitmaps": pics}],
            "resource_labels": [], "owner_suffix": 1, "dynamic_font": None}
    raw = json.dumps(pack, separators=(",", ":")).encode()
    return b"T18LANG1" + zlib.compress(raw, 9), {"entries": len(entries), "styles": used, "left": left, "glyphs": len(glyphs),
                                                 "pictures": len(pics), "pictures_skipped": skipped, "json": len(raw)}


def font_sheets(en):
    if en is None:
        lb, db, pb, ls, ds, ps = F.sheets()
        return lb, db, pb, ls, ds, ps
    f = B.en_fonts(en)
    return tuple(B.cells(en, f[k]) for k in ("latin_big", "digits_big", "punct_big", "latin_small", "digits_small", "punct_small"))


if __name__ == "__main__":
    orig, rom = (open(a, "rb").read() for a in sys.argv[1:3])
    en = open(sys.argv[4], "rb").read() if len(sys.argv) > 4 else None
    data, rep = build(orig, rom, font_sheets(en))
    open(sys.argv[3], "wb").write(data)
    print({k: v for k, v in rep.items() if k != "left"}, "file", len(data))
    print(len(rep["left"]), "texts stay Japanese (no room):")
    for at, jp, v in rep["left"]:
        print("%06X %s | %s" % (at, jp, v))
