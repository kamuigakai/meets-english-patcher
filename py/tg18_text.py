"""Game text of a tg18 (Tamagotchi Meets/On) JP dump: decode and dump.

Text = big-endian u16 codes 0x04xx (one per character), ended by 0x0000;
0x04FF = new line. Font sheets (12x14 cells, 2 colours, cell count in header
byte 4, pixels 4 bpp low nibble first from header+10) hold the glyphs.
Code ranges (found on JP Sanrio v056; see RESUME):
  01-50 hiragana  51-6C punctuation/symbols  6D-76 digits  77-C7 katakana
  D0-DF icons  E0-F9 Latin A-Z  FA-FE single symbols; other pages (0x08..0x24)
  = accented Latin / Cyrillic. Unmapped codes print as [XX] (raw 0x04XX).
    python -I tools/tg18_text.py <rom.bin> <out.tsv> [lo hi]
Writes address<TAB>text for every string in the code area.
"""
import sys

H = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんぁぃぅぇぉっゃゅょがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"
K = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンァィゥェォッャュョガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポヴ"
P = "ー〜…、。()「」.・!?&○×♥☼★@♪✣↑↘→←⑥ "
L = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def ch(x):
    if 1 <= x <= 0x50:
        return H[x - 1]
    if 0x51 <= x <= 0x6C:
        return P[x - 0x51]
    if 0x6D <= x <= 0x76:
        return str(x - 0x6D)
    if 0x77 <= x <= 0xC7:
        return K[x - 0x77]
    if 0xE0 <= x <= 0xF9:
        return L[x - 0xE0]
    if x == 0xFF:
        return "/"  # new line
    return "[%02X]" % x


def strings(rom, lo, hi):
    """(address, text, n codes) for each run of 0x04xx codes ended by 0x0000."""
    i = lo
    while i < hi:
        if rom[i] == 4 and (i == lo or rom[i - 2:i] == b"\0\0" or rom[i - 2] != 4):
            k = i
            while k < hi and rom[k] == 4:
                k += 2
            if rom[k:k + 2] == b"\0\0" and k > i:
                yield i, "".join(ch(rom[j + 1]) for j in range(i, k, 2)), (k - i) // 2
                i = k
        i += 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rom = open(sys.argv[1], "rb").read()
    lo, hi = (int(sys.argv[3], 16), int(sys.argv[4], 16)) if len(sys.argv) > 4 else (0x100000, 0x1E0000)
    n = 0
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
        for a, s, c in strings(rom, lo, hi):
            f.write("%06X\t%d\t%s\n" % (a, c, s))
            n += 1
    print(n, "strings")
