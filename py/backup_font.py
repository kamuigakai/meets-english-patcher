"""Eggtomo backup English font (our own drawing, free to share), used by
build_text_patch.py when no English On dump is given. Same cell sizes and
spacing as the official English firmware font (big 10x14 at 10 px, small
8x9 at 9 px), so one translation fits both.

Glyphs are drawn below as text: X = ink. Big glyphs are 9 wide; rows map to
cell rows 2..13 (12 rows: 11 for capitals, the last for commas). Small glyphs
are 7 wide, rows map to cell rows 1..8.
    python -I tools/backup_font.py <preview.png>   (real size and 6x preview)
"""

BIG = {
"A": """
..XXXXX..
.XXXXXXX.
XXX...XXX
XX.....XX
XX.....XX
XXXXXXXXX
XXXXXXXXX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
""", "B": """
XXXXXXX..
XXXXXXXX.
XX....XXX
XX....XXX
XXXXXXXX.
XXXXXXXX.
XX.....XX
XX.....XX
XX....XXX
XXXXXXXX.
XXXXXXX..
""", "C": """
..XXXXXX.
.XXXXXXXX
XXX....XX
XX.......
XX.......
XX.......
XX.......
XX.......
XXX....XX
.XXXXXXXX
..XXXXXX.
""", "D": """
XXXXXX...
XXXXXXXX.
XX...XXX.
XX....XXX
XX.....XX
XX.....XX
XX.....XX
XX....XXX
XX...XXX.
XXXXXXXX.
XXXXXX...
""", "E": """
XXXXXXXXX
XXXXXXXXX
XX.......
XX.......
XXXXXXXX.
XXXXXXXX.
XX.......
XX.......
XX.......
XXXXXXXXX
XXXXXXXXX
""", "F": """
XXXXXXXXX
XXXXXXXXX
XX.......
XX.......
XXXXXXXX.
XXXXXXXX.
XX.......
XX.......
XX.......
XX.......
XX.......
""", "G": """
..XXXXXX.
.XXXXXXXX
XXX....XX
XX.......
XX.......
XX..XXXXX
XX..XXXXX
XX.....XX
XXX....XX
.XXXXXXXX
..XXXXXX.
""", "H": """
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XXXXXXXXX
XXXXXXXXX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
""", "I": """
.XXXXXX..
.XXXXXX..
...XX....
...XX....
...XX....
...XX....
...XX....
...XX....
...XX....
.XXXXXX..
.XXXXXX..
""", "J": """
....XXXXX
....XXXXX
.......XX
.......XX
.......XX
.......XX
.......XX
XX.....XX
XXX...XXX
.XXXXXXX.
..XXXXX..
""", "K": """
XX....XXX
XX...XXX.
XX..XXX..
XX.XXX...
XXXXX....
XXXX.....
XXXXX....
XX.XXX...
XX..XXX..
XX...XXX.
XX....XXX
""", "L": """
XX.......
XX.......
XX.......
XX.......
XX.......
XX.......
XX.......
XX.......
XX.......
XXXXXXXXX
XXXXXXXXX
""", "M": """
XX.....XX
XXX...XXX
XXXX.XXXX
XXXXXXXXX
XX.XXX.XX
XX..X..XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
""", "N": """
XX.....XX
XXX....XX
XXXX...XX
XXXXX..XX
XX.XXX.XX
XX..XXXXX
XX...XXXX
XX....XXX
XX.....XX
XX.....XX
XX.....XX
""", "O": """
..XXXXX..
.XXXXXXX.
XXX...XXX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XXX...XXX
.XXXXXXX.
..XXXXX..
""", "P": """
XXXXXXX..
XXXXXXXX.
XX....XXX
XX.....XX
XX....XXX
XXXXXXXX.
XXXXXXX..
XX.......
XX.......
XX.......
XX.......
""", "Q": """
..XXXXX..
.XXXXXXX.
XXX...XXX
XX.....XX
XX.....XX
XX.....XX
XX..XX.XX
XX...XXXX
XXX...XXX
.XXXXXXXX
..XXXX.XX
""", "R": """
XXXXXXX..
XXXXXXXX.
XX....XXX
XX.....XX
XX....XXX
XXXXXXXX.
XXXXXXX..
XX..XXX..
XX...XXX.
XX....XXX
XX.....XX
""", "S": """
.XXXXXXX.
XXXXXXXXX
XX.....XX
XX.......
XXXXXXX..
.XXXXXXX.
......XXX
.......XX
XX.....XX
XXXXXXXXX
.XXXXXXX.
""", "T": """
XXXXXXXXX
XXXXXXXXX
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
""", "U": """
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XXX...XXX
.XXXXXXX.
..XXXXX..
""", "V": """
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XXX...XXX
.XX...XX.
.XXX.XXX.
..XX.XX..
..XXXXX..
...XXX...
...XXX...
""", "W": """
XX.....XX
XX.....XX
XX.....XX
XX.....XX
XX..X..XX
XX.XXX.XX
XXXXXXXXX
XXXX.XXXX
XXX...XXX
XX.....XX
XX.....XX
""", "X": """
XX.....XX
XXX...XXX
.XXX.XXX.
..XXXXX..
...XXX...
...XXX...
..XXXXX..
.XXX.XXX.
XXX...XXX
XX.....XX
XX.....XX
""", "Y": """
XX.....XX
XX.....XX
XXX...XXX
.XXX.XXX.
..XXXXX..
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
...XXX...
""", "Z": """
XXXXXXXXX
XXXXXXXXX
......XXX
.....XXX.
....XXX..
...XXX...
..XXX....
.XXX.....
XXX......
XXXXXXXXX
XXXXXXXXX
""",
"0": """
..XXXX...
.XXXXXX..
XXX..XXX.
XX....XX.
XX...XXX.
XX..XXXX.
XX.XX.XX.
XXXX..XX.
XXX..XXX.
.XXXXXX..
..XXXX...
""", "1": """
...XX....
..XXX....
.XXXX....
XXXXX....
...XX....
...XX....
...XX....
...XX....
...XX....
XXXXXXXX.
XXXXXXXX.
""", "2": """
.XXXXXX..
XXXXXXXX.
XX....XX.
......XX.
.....XXX.
...XXXX..
..XXXX...
.XXX.....
XXX......
XXXXXXXX.
XXXXXXXX.
""", "3": """
.XXXXXX..
XXXXXXXX.
XX....XX.
......XX.
...XXXX..
...XXXX..
......XX.
......XX.
XX....XX.
XXXXXXXX.
.XXXXXX..
""", "4": """
....XXX..
...XXXX..
..XXXXX..
.XXX.XX..
XXX..XX..
XX...XX..
XXXXXXXX.
XXXXXXXX.
.....XX..
.....XX..
.....XX..
""", "5": """
XXXXXXXX.
XXXXXXXX.
XX.......
XX.......
XXXXXXX..
XXXXXXXX.
......XX.
......XX.
XX....XX.
XXXXXXXX.
.XXXXXX..
""", "6": """
..XXXXX..
.XXXXXX..
XXX......
XX.......
XXXXXXX..
XXXXXXXX.
XX....XX.
XX....XX.
XX....XX.
XXXXXXXX.
.XXXXXX..
""", "7": """
XXXXXXXX.
XXXXXXXX.
XX....XX.
.....XXX.
.....XX..
....XXX..
....XX...
...XXX...
...XX....
...XX....
...XX....
""", "8": """
.XXXXXX..
XXXXXXXX.
XX....XX.
XX....XX.
.XXXXXX..
.XXXXXX..
XX....XX.
XX....XX.
XX....XX.
XXXXXXXX.
.XXXXXX..
""", "9": """
.XXXXXX..
XXXXXXXX.
XX....XX.
XX....XX.
XX....XX.
XXXXXXXX.
.XXXXXXX.
......XX.
.....XXX.
.XXXXXX..
.XXXXX...
""",
# punctuation, in the cell order of the English punctuation sheet
"-": """
.........
.........
.........
.........
.........
XXXXXXXXX
XXXXXXXXX
""", "~": """
.........
.........
.........
.........
.XXX...XX
XXXXX.XXX
XXX.XXXXX
XX...XXX.
""", "…": """
.........
.........
.........
.........
.........
.........
.........
.........
.........
XX.XX.XX.
XX.XX.XX.
""", ",": """
.........
.........
.........
.........
.........
.........
.........
.........
.XX......
.XX......
..X......
.X.......
""", "。": """
.........
.........
.........
.........
.........
.........
.........
.XXX.....
X...X....
X...X....
.XXX.....
""", "(": """
....XX...
...XX....
..XXX....
..XX.....
.XXX.....
.XX......
.XXX.....
..XX.....
..XXX....
...XX....
....XX...
""", ")": """
.XX......
..XX.....
..XXX....
...XX....
...XXX...
....XX...
...XXX...
...XX....
..XXX....
..XX.....
.XX......
""", "“": """
..X..X...
.X..X....
.XX.XX...
.XX.XX...
""", "”": """
.XX.XX...
.XX.XX...
..X..X...
.X..X....
""", ".": """
.........
.........
.........
.........
.........
.........
.........
.........
.........
.XX......
.XX......
""", "'": """
..XX.....
..XX.....
...X.....
..X......
""", "!": """
..XX.....
..XX.....
..XX.....
..XX.....
..XX.....
..XX.....
..XX.....
.........
.........
..XX.....
..XX.....
""", "?": """
.XXXXXX..
XXXXXXXX.
XX....XX.
......XX.
....XXX..
...XXX...
...XX....
.........
.........
...XX....
...XX....
""", "&": """
..XXX....
.XXXXX...
.XX.XX...
.XXXXX...
..XXX....
.XXXX..XX
XXX.XXXXX
XX...XXX.
XXX..XXX.
.XXXXXXXX
..XXX..XX
""", "○": """
.........
.........
..XXXXX..
.XX...XX.
XX.....XX
XX.....XX
XX.....XX
.XX...XX.
..XXXXX..
""", "×": """
.........
.........
XX.....XX
XXX...XXX
.XXX.XXX.
..XXXXX..
...XXX...
..XXXXX..
.XXX.XXX.
XXX...XXX
XX.....XX
""", "♥": """
.........
.XXX.XXX.
XXXXXXXXX
XXXXXXXXX
XXXXXXXXX
XXXXXXXXX
.XXXXXXX.
..XXXXX..
...XXX...
....X....
""", "☼": """
....X....
.X..X..X.
..X...X..
...XXX...
XX.XXX.XX
...XXX...
..X...X..
.X..X..X.
....X....
""", "★": """
....X....
...XXX...
...XXX...
XXXXXXXXX
.XXXXXXX.
..XXXXX..
..XXXXX..
.XXX.XXX.
.XX...XX.
""", "@": """
..XXXXX..
.XX...XX.
XX.XXX.XX
XX.X.X.XX
XX.XXXXX.
XX.......
.XX...X..
..XXXXX..
""", "♪": """
....XX...
....XXXX.
....XX.XX
....XX...
....XX...
....XX...
.XXXXX...
XXXXXX...
XXXXX....
.XXX.....
""", "✣": """
....X....
...XXX...
.X.XXX.X.
XXXX.XXXX
.X.XXX.X.
...XXX...
....X....
""", "↑": """
....X....
...XXX...
..XXXXX..
.XX.X.XX.
....X....
....X....
....X....
....X....
""", "↘": """
.........
X........
.X.......
..X......
...X..X..
....X.X..
.....XX..
...XXXX..
""", "→": """
.........
.........
.....X...
.....XX..
XXXXXXXX.
XXXXXXXX.
.....XX..
.....X...
""", "←": """
.........
.........
...X.....
..XX.....
.XXXXXXXX
.XXXXXXXX
..XX.....
...X.....
""", "Ⓖ": """
..XXXXX..
.XXXXXXX.
XXX...XXX
XX.XXXXXX
XX.X...XX
XX.X.XXXX
XX.X..XXX
XXX.XX.XX
.XXXXXXX.
..XXXXX..
""", " ": "", "%": """
XXX....XX
X.X...XXX
XXX..XXX.
....XXX..
...XXX...
..XXX....
.XXX..XXX
XXX...X.X
XX....XXX
""",
}

SMALL = {
"A": """
..XXX..
.X...X.
X.....X
X.....X
XXXXXXX
X.....X
X.....X
X.....X
""", "B": """
XXXXXX.
X.....X
X.....X
XXXXXX.
X.....X
X.....X
X.....X
XXXXXX.
""", "C": """
.XXXXX.
X.....X
X......
X......
X......
X......
X.....X
.XXXXX.
""", "D": """
XXXXX..
X....X.
X.....X
X.....X
X.....X
X.....X
X....X.
XXXXX..
""", "E": """
XXXXXXX
X......
X......
XXXXXX.
X......
X......
X......
XXXXXXX
""", "F": """
XXXXXXX
X......
X......
XXXXXX.
X......
X......
X......
X......
""", "G": """
.XXXXX.
X.....X
X......
X......
X..XXXX
X.....X
X.....X
.XXXXX.
""", "H": """
X.....X
X.....X
X.....X
XXXXXXX
X.....X
X.....X
X.....X
X.....X
""", "I": """
.XXXXX.
...X...
...X...
...X...
...X...
...X...
...X...
.XXXXX.
""", "J": """
...XXXX
......X
......X
......X
......X
X.....X
X.....X
.XXXXX.
""", "K": """
X....X.
X...X..
X..X...
XXX....
X..X...
X...X..
X....X.
X.....X
""", "L": """
X......
X......
X......
X......
X......
X......
X......
XXXXXXX
""", "M": """
X.....X
XX...XX
X.X.X.X
X..X..X
X.....X
X.....X
X.....X
X.....X
""", "N": """
X.....X
XX....X
X.X...X
X..X..X
X...X.X
X....XX
X.....X
X.....X
""", "O": """
.XXXXX.
X.....X
X.....X
X.....X
X.....X
X.....X
X.....X
.XXXXX.
""", "P": """
XXXXXX.
X.....X
X.....X
XXXXXX.
X......
X......
X......
X......
""", "Q": """
.XXXXX.
X.....X
X.....X
X.....X
X.....X
X...X.X
X....X.
.XXXX.X
""", "R": """
XXXXXX.
X.....X
X.....X
XXXXXX.
X..X...
X...X..
X....X.
X.....X
""", "S": """
.XXXXX.
X.....X
X......
.XXXXX.
......X
......X
X.....X
.XXXXX.
""", "T": """
XXXXXXX
...X...
...X...
...X...
...X...
...X...
...X...
...X...
""", "U": """
X.....X
X.....X
X.....X
X.....X
X.....X
X.....X
X.....X
.XXXXX.
""", "V": """
X.....X
X.....X
X.....X
.X...X.
.X...X.
..X.X..
..X.X..
...X...
""", "W": """
X.....X
X.....X
X.....X
X..X..X
X..X..X
X.X.X.X
XX...XX
X.....X
""", "X": """
X.....X
.X...X.
..X.X..
...X...
...X...
..X.X..
.X...X.
X.....X
""", "Y": """
X.....X
.X...X.
..X.X..
...X...
...X...
...X...
...X...
...X...
""", "Z": """
XXXXXXX
.....X.
....X..
...X...
..X....
.X.....
X......
XXXXXXX
""",
"0": """
.XXXX..
X....X.
X...XX.
X..X.X.
X.X..X.
XX...X.
X....X.
.XXXX..
""", "1": """
..X....
.XX....
X.X....
..X....
..X....
..X....
..X....
XXXXX..
""", "2": """
.XXXX..
X....X.
.....X.
....X..
...X...
..X....
.X.....
XXXXXX.
""", "3": """
.XXXX..
X....X.
.....X.
..XXX..
.....X.
.....X.
X....X.
.XXXX..
""", "4": """
....X..
...XX..
..X.X..
.X..X..
X...X..
XXXXXX.
....X..
....X..
""", "5": """
XXXXXX.
X......
X......
XXXXX..
.....X.
.....X.
X....X.
.XXXX..
""", "6": """
..XXX..
.X.....
X......
XXXXX..
X....X.
X....X.
X....X.
.XXXX..
""", "7": """
XXXXXX.
.....X.
....X..
....X..
...X...
...X...
..X....
..X....
""", "8": """
.XXXX..
X....X.
X....X.
.XXXX..
X....X.
X....X.
X....X.
.XXXX..
""", "9": """
.XXXX..
X....X.
X....X.
X....X.
.XXXXX.
.....X.
....X..
.XXX...
""",
"-": """
.......
.......
.......
XXXXXXX
""", "~": """
.......
.......
.......
.XX...X
X..X..X
X...XX.
""", "…": """
.......
.......
.......
.......
.......
.......
.......
X.X.X..
""", ",": """
.......
.......
.......
.......
.......
.......
.X.....
.X.....
""", "。": """
.......
.......
.......
.......
.......
.XX....
X..X...
.XX....
""", "(": """
...X...
..X....
.X.....
.X.....
.X.....
.X.....
..X....
...X...
""", ")": """
.X.....
..X....
...X...
...X...
...X...
...X...
..X....
.X.....
""", "“": """
.X.X...
X.X....
""", "”": """
.X.X...
X.X....
""", ".": """
.......
.......
.......
.......
.......
.......
.......
.X.....
""", "'": """
..X....
..X....
.X.....
""", "!": """
..X....
..X....
..X....
..X....
..X....
..X....
.......
..X....
""", "?": """
.XXXX..
X....X.
.....X.
....X..
...X...
...X...
.......
...X...
""", "&": """
..XX...
.X..X..
.X..X..
..XX...
.X.X..X
X...XX.
X...XX.
.XXX..X
""", "○": """
.......
..XXX..
.X...X.
X.....X
X.....X
X.....X
.X...X.
..XXX..
""", "×": """
.......
X.....X
.X...X.
..X.X..
...X...
..X.X..
.X...X.
X.....X
""", "♥": """
.......
.XX.XX.
XXXXXXX
XXXXXXX
.XXXXX.
..XXX..
...X...
""", "☼": """
...X...
.X.X.X.
..XXX..
XXXXXXX
..XXX..
.X.X.X.
...X...
""", "★": """
...X...
...X...
XXXXXXX
.XXXXX.
..XXX..
.XX.XX.
.X...X.
""", "@": """
..XXX..
.X...X.
X.XX..X
X.X.X.X
X.XXXX.
X......
.XXXX..
""", "♪": """
...XX..
...X.X.
...X...
...X...
.XXX...
XXXX...
.XX....
""", "✣": """
...X...
..XXX..
.X.X.X.
XXX.XXX
.X.X.X.
..XXX..
...X...
""", "↑": """
...X...
..XXX..
.X.X.X.
...X...
...X...
...X...
""", "↘": """
X......
.X.....
..X..X.
...X.X.
....XX.
..XXXX.
""", "→": """
.......
....X..
.....X.
XXXXXXX
.....X.
....X..
""", "←": """
.......
..X....
.X.....
XXXXXXX
.X.....
..X....
""", "Ⓖ": """
..XXX..
.X...X.
X.XXX.X
X.X...X
X.X.XXX
X.X..XX
.X.XX..
..XXX..
""", " ": "", "%": """
XX....X
XX...X.
....X..
...X...
..X....
.X...XX
X....XX
""",
}

# the English punctuation sheet's cell order (codes 51-6C on JP; 29 cells)
PUNCT_ORDER = ["-", "~", "…", ",", "。", "(", ")", "“", "”", ".", "'", "!", "?", "&", "○", "×",
               "♥", "☼", "★", "@", "♪", "✣", "↑", "↘", "→", "←", "Ⓖ", " ", "%"]
# rows each glyph starts at in its cell (punctuation drawn shorter sits as if
# on the capitals' grid: top-aligned art)
BIG_TOP, SMALL_TOP = 2, 1


def rows(art):
    return [r for r in art.strip("\n").split("\n")] if art.strip() else []


def cell(art, w, h, top, gw):
    """4 bpp cell (low nibble first), ink = colour 1."""
    grid = [[0] * w for _ in range(h)]
    for y, r in enumerate(rows(art)):
        assert len(r) == gw, (art, r)
        for x, c in enumerate(r):
            if c == "X":
                grid[top + y][x] = 1
    out = bytearray()
    for y in range(h):
        for x in range(0, w, 2):
            out.append(grid[y][x] | (grid[y][x + 1] << 4))
    return bytes(out)


def big(ch):
    return cell(BIG[ch], 10, 14, BIG_TOP, 9)


def small(ch):
    return cell(SMALL[ch], 8, 9, SMALL_TOP, 7)


def sheets():
    """(latin, digits, punct) cell lists for big and small: the same layout
    build_text_patch.py takes from the English dump."""
    L = [chr(65 + i) for i in range(26)]
    D = [str(i) for i in range(10)]
    return ([big(c) for c in L], [big(c) for c in D], [big(c) for c in PUNCT_ORDER],
            [small(c) for c in L], [small(c) for c in D], [small(c) for c in PUNCT_ORDER])


# Letter combos for the name picker: ONE character cell drawn with two condensed letters (names
# hold 6 cells, so MA·ME·TCHI fits). Our own pixels, used with either font (official or backup).
# Big letters are drawn 6 rows high and doubled (12 rows = cell rows 2..13), small ones 8 rows
# (cell rows 1..8); a combo is its two letters 1 px apart, centred in the letters' ink width
# (big 9 px, small 7 px), so the normal letter gap stays.
COMBO_BIG = {
    "A": ".X.|X.X|X.X|XXX|X.X|X.X", "E": "XXX|X..|XX.|X..|X..|XXX", "I": "XXX|.X.|.X.|.X.|.X.|XXX",
    "O": "XXX|X.X|X.X|X.X|X.X|XXX", "U": "X.X|X.X|X.X|X.X|X.X|XXX", "T": "XXX|.X.|.X.|.X.|.X.|.X.",
    "Y": "X.X|X.X|.X.|.X.|.X.|.X.",
    "B": "XXX.|X..X|XXX.|X..X|X..X|XXX.", "C": ".XXX|X...|X...|X...|X...|.XXX",
    "F": "XXXX|X...|XXX.|X...|X...|X...", "H": "X..X|X..X|XXXX|X..X|X..X|X..X",
    "K": "X..X|X.X.|XX..|X.X.|X..X|X..X", "L": "X...|X...|X...|X...|X...|XXXX",
    "N": "X..X|XX.X|XX.X|X.XX|X.XX|X..X", "P": "XXX.|X..X|X..X|XXX.|X...|X...",
    "R": "XXX.|X..X|X..X|XXX.|X.X.|X..X", "S": ".XXX|X...|.XX.|...X|...X|XXX.",
    "M": "X...X|XX.XX|X.X.X|X...X|X...X|X...X", "W": "X...X|X...X|X...X|X.X.X|XX.XX|X...X",
    # for WORDS only (no combo uses them)
    "D": "XXX.|X..X|X..X|X..X|X..X|XXX.", "G": ".XXX|X...|X...|X.XX|X..X|.XXX", "V": "X.X|X.X|X.X|X.X|.X.|.X.", "!": "X|X|X|X|.|X", " ": "..",
}
COMBO_SMALL = {
    "A": ".X.|X.X|X.X|XXX|X.X|X.X|X.X|X.X", "B": "XX.|X.X|X.X|XX.|X.X|X.X|X.X|XX.",
    "C": ".XX|X..|X..|X..|X..|X..|X..|.XX", "E": "XXX|X..|X..|XX.|X..|X..|X..|XXX",
    "F": "XXX|X..|X..|XX.|X..|X..|X..|X..", "H": "X.X|X.X|X.X|XXX|X.X|X.X|X.X|X.X",
    "I": "XXX|.X.|.X.|.X.|.X.|.X.|.X.|XXX", "K": "X.X|X.X|XX.|X..|XX.|X.X|X.X|X.X",
    "L": "X..|X..|X..|X..|X..|X..|X..|XXX", "M": "X.X|XXX|XXX|X.X|X.X|X.X|X.X|X.X",
    "N": "XX.|X.X|X.X|X.X|X.X|X.X|X.X|X.X", "O": "XXX|X.X|X.X|X.X|X.X|X.X|X.X|XXX",
    "P": "XX.|X.X|X.X|XX.|X..|X..|X..|X..", "R": "XX.|X.X|X.X|XX.|X.X|X.X|X.X|X.X",
    "S": ".XX|X..|X..|.X.|..X|..X|..X|XX.", "T": "XXX|.X.|.X.|.X.|.X.|.X.|.X.|.X.",
    "U": "X.X|X.X|X.X|X.X|X.X|X.X|X.X|XXX", "W": "X.X|X.X|X.X|X.X|X.X|XXX|XXX|X.X",
    "Y": "X.X|X.X|X.X|.X.|.X.|.X.|.X.|.X.",
    "D": "XX.|X.X|X.X|X.X|X.X|X.X|X.X|XX.", "G": ".XX|X..|X..|X..|X.X|X.X|X.X|.XX", "V": "X.X|X.X|X.X|X.X|X.X|X.X|.X.|.X.", "!": "X|X|X|X|X|X|.|X",
    " ": "..",
}
# picker rows (in this order after the A-Z / digit / symbol rows); the combos' codes follow the list
COMBO_ROWS = [["KA", "KI", "KU", "KE", "KO", "SA", "SU", "SE", "SO"],
              ["TA", "TE", "TO", "NA", "NI", "NU", "NE", "NO"],
              ["HA", "HI", "FU", "HE", "HO", "MA", "MI", "MU", "ME", "MO"],
              ["YA", "YU", "YO", "RA", "RI", "RU", "RE", "RO", "WA"],
              ["PA", "PI", "PU", "PE", "PO", "BA", "BI", "BU", "BE", "BO"],
              ["TH", "CH", "SH", "ST", "LL", "EE", "OO"],
              ["AN", "EN", "IN", "ON", "AR", "ER", "OR", "IE", "EY"]]
COMBOS = [c for row in COMBO_ROWS for c in row]


def combo_grid(pair, big_font):
    """The combo as rows of 0/1 in its cell (big 10x14, small 8x9)."""
    art = COMBO_BIG if big_font else COMBO_SMALL
    w, h, top, ink = (10, 14, 2, 9) if big_font else (8, 9, 1, 7)
    letters = [art[c].split("|") for c in pair]
    width = sum(len(g[0]) for g in letters) + len(letters) - 1
    assert width <= ink, pair
    grid = [[0] * w for _ in range(h)]
    x = (ink - width) // 2
    for g in letters:
        for y, r in enumerate(g):
            for yy in ((top + 2 * y, top + 2 * y + 1) if big_font else (top + y,)):
                for dx, c in enumerate(r):
                    if c == "X":
                        grid[yy][x + dx] = 1
        x += len(g[0]) + 1
    return grid


def combo_cells(big_font, ink=1):
    """4 bpp cells (low nibble first) of every combo, in COMBOS order; ink = the colour index
    the font's own letters use."""
    out = []
    for pair in COMBOS:
        b = bytearray()
        for row in combo_grid(pair, big_font):
            for x in range(0, len(row), 2):
                b.append(row[x] * ink | (row[x + 1] * ink) << 4)
        out.append(bytes(b))
    return out


# Condensed WORDS: a place name or line too long for its box, written as one strip of the combo
# letters (2 px apart in the big font, 1 px in the small) cut into consecutive character cells, so
# 'PRINCESS PALACE' takes 9 cells instead of 15. '{PRINCESS PALACE}' in a translation; the cells go
# into the font's unused codes (tg18_patch.word_codes), only for the words listed here.
WORDS = ["PRINCESS PALACE", "WAGASHI VILLAGE", "CONGRATS!", "WE PLAYED", "TCHI"]


def word_strip(word, big_font):
    """The word as columns of 0/1 (cell height: big 14, small 9)."""
    art = COMBO_BIG if big_font else COMBO_SMALL
    h, top, gap = (14, 2, 2) if big_font else (9, 1, 1)
    cols = []
    for i, ch in enumerate(word):
        g = art[ch].split("|")
        for x in range(len(g[0])):
            col = [0] * h
            for y, r in enumerate(g):
                if r[x] == "X":
                    for yy in ((top + 2 * y, top + 2 * y + 1) if big_font else (top + y,)):
                        col[yy] = 1
            cols.append(col)
        if i < len(word) - 1:
            cols += [[0] * h for _ in range(gap)]
    return cols


def word_len(word):
    """Cells the word takes (its big strip, 10 px cells; the small strip always fits them)."""
    return -(-len(word_strip(word, True)) // 10)


def word_cells(word, big_font, ink=1):
    """4 bpp cells of the word (word_len of them), in order."""
    w, n = (10 if big_font else 8), word_len(word)
    cols = word_strip(word, big_font)
    assert len(cols) <= n * w, (word, big_font)
    cols += [[0] * len(cols[0]) for _ in range(n * w - len(cols))]
    out = []
    for k in range(n):
        part = cols[k * w:(k + 1) * w]
        b = bytearray()
        for y in range(len(part[0])):
            for x in range(0, w, 2):
                b.append(part[x][y] * ink | (part[x + 1][y] * ink) << 4)
        out.append(bytes(b))
    return out


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    for d in (BIG, SMALL):
        for k, v in d.items():
            for r in rows(v):
                assert len(r) == (9 if d is BIG else 7), (k, r)
    lb, db, pb, ls, ds, ps = sheets()

    def img(c, w, h):
        im = Image.new("L", (w, h), 255)
        for y in range(h):
            for x in range(w):
                b = c[y * (w // 2) + x // 2]
                if (b >> 4 if x & 1 else b & 15):
                    im.putpixel((x, y), 0)
        return im

    S = 6
    sets = [(lb + db + pb, 10, 14), (ls + ds + ps, 8, 9)]
    out = Image.new("L", (16 * 10 * S + 40, 1000), 255)
    d = ImageDraw.Draw(out)
    y = 10
    for cells, w, h in sets:
        for i, c in enumerate(cells):
            out.paste(img(c, w, h).resize((w * S, h * S), Image.NEAREST), (10 + (i % 16) * w * S, y + (i // 16) * (h * S + 6)))
        y += ((len(cells) + 15) // 16) * (h * S + 6) + 20
    out = out.crop((0, 0, out.width, y))
    out.save(sys.argv[1])
    print("ok", out.size)
