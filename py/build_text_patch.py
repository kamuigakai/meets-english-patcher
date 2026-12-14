"""English text for JP Tamagotchi Sanrio Meets (tg18 JP v056), built from the
user's own dumps. Nothing from either ROM is stored in this tool or in the
translation file: the font is copied out of an English On dump at build time.

    python -I tools/build_text_patch.py <jp_sanrio.bin> <en_on.bin|-> <table.tsv> <out.bin> [out.tpatch]

Without an English dump ('-') it uses our own backup font (tools/backup_font.py,
same sizes and spacing, so the same translation fits).

table.tsv: one string per line: ADDRESS<TAB>JAPANESE<TAB>ENGLISH (address =
hex offset of the Japanese string, as listed by tools/tg18_text.py; the
Japanese column is only for the translator; '/' = new line; lines starting
with # are comments; an empty English column keeps the Japanese).
English uses capitals, digits and the punctuation in CHARS below; {} = an empty string.

What it does (findings in RESUME.md, SANRIO TEXT):
- the official English 10x14 and 8x9 fonts go into the hiragana font sheets
  (codes 0x01-0x50 become our English character set), and the English Latin
  and punctuation sheets replace the Japanese ones (codes E0-F9, 51-6C)
- large text is spaced 10 px like the English firmware (small stays 9),
  centring follows, and the per-line character cap is lifted
- each translated string is written in place if it fits, otherwise into free
  flash (0x554000-0x570000) with every pointer to it moved
out.tpatch (optional): the same changes for the Eggtomo emulator app: flash entries,
plus SRAM entries for the text code (the game copies it to SRAM at boot, so a
restored game still has the old copy).
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # backup_font, image_recipes (python -I drops it)

# --- the two dumps this was worked out on --------------------------------------
# JP sheets (12x14 big, 8x9 small) at their header addresses
JP_HIRA_BIG, JP_HIRA_SMALL = 0x3778B0, 0x374814
JP_LATIN_BIG, JP_LATIN_SMALL = 0x372C60, 0x3734F4
JP_PUNCT_BIG, JP_PUNCT_SMALL = 0x3754D4, 0x3738A8
# EN sheets (same in EN Fairy v057, Magic v058, Wonder Garden v063), found by
# content: (width, height, cells, md5 of header+cells)
EN_SHEETS = {
    "latin_big": (10, 14, 29, "27421b68"),
    "punct_big": (10, 14, 29, "d6d73bdb"),
    "digits_big": (10, 14, 10, "f45968eb"),
}
EN_SMALL = {
    "latin_small": (8, 9, 26),
    "punct_small": (8, 9, 29),
    "digits_small": (8, 9, 10),
}
# code tweaks: ROM offset -> (expected JP bytes, new bytes)
SRAM_BASE_ROM = 0x1E3E2C  # SRAM 0xF8000000 = this ROM offset (text code block)
CODE = {
    0x1EC99A: ("0c33", "0a33"),  # big-font advance: adds r3,#12 -> #10
    0x1ECBA4: ("0335", "0135"),  # centring width big = 9+3 -> 9+1
    0x1ECB96: ("0c00a94200dd2c00", "2c00c046c046c046"),  # per-line cap: count = length
    0x1EC93E: ("1c78", "4024"),  # draw routine's caller-given cap (JP length): ldrb r4 -> movs r4,#64
}
FREE = (0x554000, 0x570000)
# pointers to strings are searched (and moved) in the code area and in the
# text code block the game copies to SRAM at boot (ROM 0x1E3E44-0x203AD2 =
# SRAM 0xF8000018-0xF801FCA6, measured against a running game)
SRAM_COPY = (0x1E3E44, 0x203AD2)
REF_AREA = SRAM_COPY[1]

# our English character set in the hiragana cells (code = cell + 1)
PUNCT_CELLS = {  # character -> cell in the EN punctuation sheet
    "-": 0x00, "~": 0x01, "…": 0x02, ",": 0x03, "(": 0x05, ")": 0x06, "“": 0x07, "”": 0x08,
    ".": 0x09, "'": 0x0A, "!": 0x0B, "?": 0x0C, "&": 0x0D, "○": 0x0E, "×": 0x0F, "♥": 0x10,
    "☼": 0x11, "★": 0x12, "@": 0x13, "♪": 0x14, "✣": 0x15, "↑": 0x16, "↘": 0x17, "→": 0x18,
    "←": 0x19, "⑥": 0x1A, " ": 0x1B, "%": 0x1C, "。": 0x04,
}
CHARS = [("latin", i) for i in range(26)] + [("digits", i) for i in range(10)] + \
        [("punct", c) for c in sorted(set(PUNCT_CELLS.values()))]
CHAR_OF = {}
for n, (kind, i) in enumerate(CHARS):
    if kind == "latin":
        CHAR_OF[chr(65 + i)] = n + 1
    elif kind == "digits":
        CHAR_OF[str(i)] = n + 1
for ch, cell in PUNCT_CELLS.items():
    CHAR_OF[ch] = CHARS.index(("punct", cell)) + 1
CHAR_OF['"'] = CHAR_OF["“"]
assert len(CHARS) <= 80


def sheet_at(rom, h):
    w, hh, n = rom[h], rom[h + 1], rom[h + 4]
    return w, hh, n, (w + 1) // 2 * hh


def find_sheets(rom, w, hh, n):
    out = []
    i = rom.find(bytes([w, hh, 2, 0, n]), 0x1E0000)
    while i >= 0:
        if rom[i + 5:i + 8] == b"\xff\x07\xe0":
            out.append(i)
        i = rom.find(bytes([w, hh, 2, 0, n]), i + 1)
    return out


def cells(rom, h):
    w, hh, n, cs = sheet_at(rom, h)
    return [rom[h + 10 + k * cs:h + 10 + (k + 1) * cs] for k in range(n)]


def en_fonts(en):
    """The English sheets, found by size and content (any EN On dump)."""
    got = {}
    for name, (w, hh, n, md5) in EN_SHEETS.items():
        for h in find_sheets(en, w, hh, n):
            _, _, _, cs = sheet_at(en, h)
            if hashlib.md5(en[h:h + 10 + n * cs]).hexdigest().startswith(md5):
                got[name] = h
                break
        else:
            sys.exit("English font not found in the EN dump (%s). Is it a Tamagotchi On dump?" % name)
    # small sheets: the only 8x9 sheets of those cell counts
    for name, (w, hh, n) in EN_SMALL.items():
        hs = find_sheets(en, w, hh, n)
        if not hs:
            sys.exit("English small font not found (%s)" % name)
        got[name] = hs[0]
    return got


def put_sheet(rom, h, w, new_cells, keep_count=True):
    """Write cells into the sheet at h (same or smaller cell size), set width."""
    _, hh, n, cs = sheet_at(rom, h)
    total = n * cs
    data = b"".join(new_cells)
    assert len(data) <= total, (hex(h), len(data), total)
    rom[h] = w
    if not keep_count:
        rom[h + 4] = len(new_cells)
    rom[h + 10:h + 10 + len(data)] = data


# letter-combo cells: '{KA}' in the English = ONE cell drawn with two condensed letters
# (backup_font.COMBOS). pair -> code, set by tg18_patch when its katakana sheets hold the
# combos; None = a '{KA}' is spelled out as the two plain letters.
COMBO_CODES = None
# condensed words: '{PRINCESS PALACE}' = the word's cells (backup_font.WORDS); word -> codes, set
# by tg18_patch with the combos; None = the word is spelled out in plain letters.
WORD_CODES = None


def encode(text):
    """English -> codes. '/' = new line, '[XX]' = raw code 0x04XX (icons etc.), '{KA}' = a
    letter combo (see COMBO_CODES), '{SOME WORDS}' = a condensed word (see WORD_CODES)."""
    out = b""
    i = 0
    while i < len(text):
        ch = text[i]
        i += 1
        if ch == "[" and text[i + 2:i + 3] == "]":
            out += bytes([4, int(text[i:i + 2], 16)])
            i += 3
            continue
        if ch == "{" and text.find("}", i) > i + 2:
            import backup_font
            j = text.find("}", i)
            word = text[i:j].upper()
            if word not in backup_font.WORDS:
                raise ValueError("no condensed word %r" % word)
            i = j + 1
            out += b"".join(bytes([4, c]) for c in WORD_CODES[word]) if WORD_CODES else encode(word)[:-2]
            continue
        if ch == "{" and text[i + 2:i + 3] == "}":
            import backup_font
            pair = text[i:i + 2].upper()
            if pair not in backup_font.COMBOS:
                raise ValueError("no letter combo %r" % pair)
            i += 3
            out += bytes([4, COMBO_CODES[pair]]) if COMBO_CODES else encode(pair)[:-2]
            continue
        if ch == "/":
            out += b"\x04\xff"
            continue
        c = CHAR_OF.get(ch.upper())
        if c is None:
            raise ValueError("no glyph for %r" % ch)
        out += bytes([4, c])
    return out + b"\0\0"


def string_refs(rom):
    """Every place the game points at the string area: target -> [(word
    offset, k)]. A plain pointer word has k = 0. Thumb code also loads
    'string - k' from a literal pool and adds k (ldr rX,=lit; adds rX,#k),
    so the literal is moved to new - k."""
    out = {}
    lo, hi = 0x20100000, 0x201E0000
    half = struct.unpack_from("<%dH" % (REF_AREA // 2 + 4), rom, 0)
    loaded = {((i + 2) & ~1) * 2 + (h & 0xFF) * 4 for i, h in enumerate(half) if h >> 11 == 9}
    for i in range(0, REF_AREA, 4):
        v = struct.unpack_from("<I", rom, i)[0]
        if lo <= v < hi:
            # 'ldr r1,[pc,#n]; movs r0,#0x1d; bl' reads as 201D49nn: code, not a pointer
            if i not in loaded and half[i // 2] >> 11 == 9 and half[i // 2 + 2] >> 11 == 30 and half[i // 2 + 3] >> 11 == 31:
                continue
            out.setdefault(v - 0x20000000, []).append((i, 0))
    for i in range(0, REF_AREA - 2, 2):
        hw = struct.unpack_from("<H", rom, i)[0]
        if hw & 0xF800 != 0x4800:
            continue
        lit = ((i + 4) & ~3) + (hw & 0xFF) * 4
        if lit + 4 > REF_AREA:
            continue
        v = struct.unpack_from("<I", rom, lit)[0]
        if not (lo - 0x400 <= v < hi):
            continue
        # follow the loaded value a few instructions: register copies and
        # adds (ldr r4,=lit; movs r3,r4; adds r3,#0x4c)
        regs = {(hw >> 8) & 7: 0}
        j = i + 2
        while j < i + 48 and regs:
            x = struct.unpack_from("<H", rom, j)[0]
            found = None
            if x & 0xF800 == 0x3000 and (x >> 8) & 7 in regs:      # adds rd,#k
                rd = (x >> 8) & 7
                regs[rd] += x & 0xFF
                found = regs[rd]
            elif x & 0xFFC0 == 0x0000 and (x >> 3) & 7 in regs:    # movs rd,rs
                regs[x & 7] = regs[(x >> 3) & 7]
            elif x & 0xFE00 == 0x1C00 and (x >> 3) & 7 in regs:    # adds rd,rs,#k
                regs[x & 7] = regs[(x >> 3) & 7] + ((x >> 6) & 7)
                found = regs[x & 7]
            elif x & 0xF800 == 0xF000:                              # bl: r0-r3 lost
                regs = {r: o for r, o in regs.items() if r >= 4}
                j += 2
            elif x & 0xFF00 in (0xBD00, 0xE000) or x & 0xFF87 == 0x4700:  # pop pc / b / bx
                break
            else:
                rd = x & 7
                if x & 0xF800 in (0x2000, 0x4800, 0x9800):         # movs/ldr rd,...
                    rd = (x >> 8) & 7
                stores = x & 0xF800 in (0x6000, 0x7000, 0x8000, 0x9000, 0x5000) or x & 0xFE00 == 0xB400
                if rd in regs and not stores:
                    del regs[rd]
            if found and lo <= v + found < hi:
                entry = (lit, found)
                lst = out.setdefault(v + found - 0x20000000, [])
                if entry not in lst:
                    lst.append(entry)
            j += 2
    # a literal word used for more than one target can't be moved for one
    uses = {}
    for t, lst in out.items():
        for w, k in lst:
            uses.setdefault(w, set()).add(t)
    shared = {w for w, ts in uses.items() if len(ts) > 1}
    return out, shared


IMG_MAGIC = bytes([1, 0xFF, 7, 0xE0])


def scan_images(d, lo=0x1E0000, hi=0x560000):
    """(offset, bytes) of every single-frame image (tools/tg18_images.py format)."""
    out, o = [], lo
    while o < hi:
        if d[o + 4:o + 8] == IMG_MAGIC and d[o + 3] == 0 and d[o] and d[o + 1] and d[o + 2]:
            w, h, n = d[o], d[o + 1], d[o + 2]
            size = 8 + 2 * n + ((w * (4 if n <= 16 else 8) + 7) // 8) * h
            out.append((o, bytes(d[o:o + size])))
            o += size + (size & 1)
        else:
            o += 2
    return out


def apply_images(rom, orig, en, table, free):
    """Put the official English images (table rows: jp offset, w, h, jp_len,
    jp_md5, en_len, en_md5) over the Japanese ones: in place when they fit,
    otherwise in free space with the pointers moved."""
    by_md5 = {hashlib.md5(b).hexdigest(): b for o, b in scan_images(en)}
    done = moved = missing = 0
    for line in open(table, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        off, jp_len, jp_md5, en_md5 = int(f[0], 16), int(f[3]), f[4], f[6]
        if hashlib.md5(orig[off:off + jp_len]).hexdigest() != jp_md5:
            print("image %06X: not the expected Japanese image, skipped" % off)
            continue
        b = by_md5.get(en_md5)
        if b is None:
            missing += 1
            continue
        if len(b) <= jp_len:
            rom[off:off + len(b)] = b
            done += 1
            continue
        refs = []
        p = struct.pack("<I", 0x20000000 + off)
        i = orig.find(p, 0, REF_AREA)
        while i >= 0:
            if i % 4 == 0:
                refs.append(i)
            i = orig.find(p, i + 1, REF_AREA)
        if not refs or free + len(b) > FREE[1]:
            print("image %06X: English one is bigger and can't be moved, skipped" % off)
            continue
        rom[free:free + len(b)] = b
        for r in refs:
            struct.pack_into("<I", rom, r, 0x20000000 + free)
        free = (free + len(b) + 3) & ~3
        moved += 1
    print("images: %d replaced, %d moved to free space, %d not in this English dump" % (done, moved, missing))
    return free


def room_at(orig, addr, n, refs_of):
    """Bytes a string at addr (n codes) may use in place: its codes, end
    marker and zero padding to a word boundary, or a whole fixed-size table
    slot, but never padding something else points at."""
    room = 2 * n + 2
    while room % 4 and orig[addr + room:addr + room + 2] == b"\0\0":
        room += 2
    k = addr + room
    while k < addr + 64 and orig[k] == 0:
        k += 1
    if orig[k] == 4 and (k - addr) % 2 == 0:
        room = k - addr
    for t in range(addr + 2 * n, addr + room):
        if t in refs_of:
            room = max(t - addr, 2 * n + 2)
            break
    return room


def fnv(b):
    h = 0xCBF29CE484222325
    for x in b:
        h ^= x
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def write_tpatch(old, new, path):
    """Eggtomo .tpatch (format in tools/build_patch.py): every changed run of
    flash, plus the runs inside the SRAM copy again at their SRAM address
    (offset | 1 << 31)."""
    runs, i, n = [], 0, FREE[1]
    while i < n:
        if old[i] == new[i]:
            i += 1
            continue
        j = i
        while j < n and old[j:j + 16] != new[j:j + 16]:
            j += 1  # a run ends after 16 unchanged bytes
        runs.append((i, j))
        i = j
    entries = [(a, old[a:b], new[a:b]) for a, b in runs]
    # changes inside the block the game copied to SRAM: patch that copy too
    for a, b in runs:
        lo, hi = max(a, SRAM_COPY[0]), min(b, SRAM_COPY[1])
        if lo < hi:
            entries.append(((lo - SRAM_BASE_ROM) | 0x80000000, old[lo:hi], new[lo:hi]))
    out = bytearray(b"TPATCH1\0") + struct.pack("<QI", fnv(old[:0x1E0000]), len(entries))
    for off, o, nw in entries:
        out += struct.pack("<IIQI", off, len(o), fnv(o), len(nw)) + nw
    open(path, "wb").write(out)
    print("tpatch: %d entries, %d KiB -> %s" % (len(entries), len(out) // 1024, path))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    jp_path, en_path, table, out_path = sys.argv[1:5]
    rom = bytearray(open(jp_path, "rb").read())
    if len(rom) != 0x800000 or rom[JP_HIRA_BIG:JP_HIRA_BIG + 5] != bytes([12, 14, 2, 0, 80]):
        sys.exit("Not the JP Sanrio Meets v056 dump this patch is for")
    for off, (old, new) in CODE.items():
        if rom[off:off + len(old) // 2].hex() != old:
            sys.exit("JP dump differs at %06X (not v056?)" % off)
    if en_path == "-":
        import backup_font
        lb, db, pb, ls, ds, ps = backup_font.sheets()
        print("font: Eggtomo backup font")
    else:
        en = open(en_path, "rb").read()
        f = en_fonts(en)
        lb, pb, db = cells(en, f["latin_big"]), cells(en, f["punct_big"]), cells(en, f["digits_big"])
        ls, ps, ds = cells(en, f["latin_small"]), cells(en, f["punct_small"]), cells(en, f["digits_small"])
        print("font: official English font from", en_path)

    def pick(big, kind, i):
        src = {"latin": lb, "digits": db, "punct": pb} if big else {"latin": ls, "digits": ds, "punct": ps}
        return src[kind][i]

    # our character set in the hiragana cells; blank cells after it
    blank_b, blank_s = bytes(70), bytes(36)
    big = [pick(True, k, i) for k, i in CHARS] + [blank_b] * (80 - len(CHARS))
    small = [pick(False, k, i) for k, i in CHARS] + [blank_s] * (80 - len(CHARS))
    put_sheet(rom, JP_HIRA_BIG, 10, big)
    put_sheet(rom, JP_HIRA_SMALL, 8, small)
    # Latin / punctuation codes the game itself uses (E0-F9, 51-6C)
    put_sheet(rom, JP_LATIN_BIG, 10, lb[:26])
    put_sheet(rom, JP_LATIN_SMALL, 8, ls[:26])
    put_sheet(rom, JP_PUNCT_BIG, 10, pb[:28])
    put_sheet(rom, JP_PUNCT_SMALL, 8, ps[:28])
    for off, (old, new) in CODE.items():
        b = bytes.fromhex(new)
        rom[off:off + len(b)] = b

    # strings
    orig = bytes(open(jp_path, "rb").read())
    refs_of, shared = string_refs(orig)
    free = FREE[0]
    moved = inplace = 0
    errors = []
    for ln, line in enumerate(open(table, encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        addr, text = int(parts[0], 16), parts[-1]
        if len(parts) < 2 or not text:
            continue
        if text == "{}":
            text = ""  # an empty string (the end marker only)
        if orig[addr] != 4:
            sys.exit("line %d: no Japanese string at %06X" % (ln, addr))
        n = 0
        while orig[addr + 2 * n] == 4:
            n += 1
        # a pointer into the middle of another string (the game reuses the
        # tail of "set time" as "settings"): always moved, never in place
        interior = orig[addr - 2] == 4
        try:
            e = encode(text)
        except ValueError as x:
            sys.exit("line %d: %s" % (ln, x))
        # room in place: the string, its end marker and the zero padding up to
        # the next 4-byte boundary (strings are word aligned)
        room = 2 * n + 2
        while room % 4 and orig[addr + room:addr + room + 2] == b"\0\0":
            room += 2
        # in a table of fixed-size slots (zeros, then the next string), the
        # whole slot is ours
        k = addr + room
        while k < addr + 64 and orig[k] == 0:
            k += 1
        if orig[k] == 4 and (k - addr) % 2 == 0:
            room = k - addr
        # ...but never padding something else points at (the game draws
        # blank lines with a pointer to a string's zero end marker)
        for t in range(addr + 2 * n, addr + room):
            if t in refs_of:
                # (a pointer at our own end marker: the English may end there
                # too, or earlier, leaving the old marker in place)
                room = max(t - addr, 2 * n + 2)
                break
        if len(e) <= room and not interior:
            rom[addr:addr + len(e)] = e
            inplace += 1
            continue
        refs = refs_of.get(addr, [])
        clash = [w for w, k in refs if w in shared]
        if clash:
            errors.append("line %d: %06X: %r doesn't fit and its pointer %06X is shared with other text"
                          % (ln, addr, text, clash[0]))
            continue
        if not refs:
            errors.append("line %d: %06X: %r is longer than the Japanese (%d letters fit) and has no pointer to move"
                          % (ln, addr, text, room // 2 - 1))
            continue
        if free + len(e) > FREE[1]:
            sys.exit("out of free space")
        rom[free:free + len(e)] = e
        for r, k in refs:
            struct.pack_into("<I", rom, r, 0x20000000 + free - k)
        free = (free + len(e) + 3) & ~3
        moved += 1
    if errors:
        print("\n".join(errors))
        sys.exit("%d strings don't fit: shorten them (nothing written)" % len(errors))
    print("strings: %d in place, %d moved" % (inplace, moved))

    # images with Japanese text: the official English image, found by content
    # in the English dump (translations/sanrio_images.tsv next to the table)
    img_table = os.path.join(os.path.dirname(table), "sanrio_images.tsv")
    if en_path != "-" and os.path.exists(img_table):
        free = apply_images(rom, orig, en, img_table, free)
    # images without official English (always) or without an English dump
    # (backup): recipes run on the user's own Japanese images
    rec_path = os.path.join(os.path.dirname(table), "sanrio_image_recipes.json")
    if os.path.exists(rec_path):
        import image_recipes as IR
        fonts = {"big": IR.Font(lb, db, pb, 10, 14, 10, PUNCT_CELLS), "small": IR.Font(ls, ds, ps, 8, 9, 9, PUNCT_CELLS)}
        n = IR.apply(rom, orig, rec_path, fonts, en_path != "-")
        print("image recipes: %d applied (%s font)" % (n, "official" if en_path != "-" else "backup"))
    open(out_path, "wb").write(rom)
    if len(sys.argv) > 5:
        write_tpatch(bytes(open(jp_path, "rb").read()), rom, sys.argv[5])
    print("free space used: %d of %d bytes" % (free - FREE[0], FREE[1] - FREE[0]))


if __name__ == "__main__":
    main()
