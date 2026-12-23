"""English patch for any JP Tamagotchi Meets dump (tg18 JP: Fairy, Magic,
Fantasy, Pastel, Sanrio, Sweets), built from the user's own dumps.

    python -I tools/tg18_patch.py <jp.bin> <en_on.bin|-> <out.bin> [out.tpatch]

Everything ROM-specific is found by pattern (profile()): the font sheets, the
text-code tweak sites, the SRAM copy segments and the free flash. Text comes
from the translation memory (Japanese text -> English, translations/tm_*.tsv
and translations/sanrio_en.tsv), images from translations/images_*.tsv and
the recipes (both keyed by the Japanese image's md5, so one entry covers every
ROM that has the image). The English font and images come from the user's
English dump when one is given ('-' = our backup font, recipes only).
How each piece works: RESUME.md (SANRIO TEXT / IMAGES / IMAGE RECIPES) and
tools/build_text_patch.py (helpers shared with this file).
"""
import glob
import hashlib
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_text_patch as B  # noqa: E402
from tg18_text import strings, ch as jp_char  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(HERE, "..", "translations")

# code sites (worked out on Sanrio, found by their surrounding instructions):
# (window before, window after, old bytes, new bytes)
SITES = {
    "advance": ("b04618e02d4b4b441a009b88", "93800235013c2406240e2b78", "0c33", "0a33"),  # big font 12 -> 10 px
    "centring": ("a94200dd2c000925002f00d1", "65438021491b491009040914", "0335", "0135"),  # centring width 9+3 -> 9+1
    "line_cap": ("0025013502346678002efad1", "0925002f00d1033565438021", "0c00a94200dd2c00", "2c00c046c046c046"),  # per-line cap: count = length
    # the drawing loop stops at the right screen edge (x >= 120) instead of at a letter count: x is a byte,
    # so a longer line wrapped round and came back in from the left as green / blue blocks
    "edge_stop": ("9b880c3393800235", "2b78002b", "013c2406240e", "b488783ce40f"),
    "draw_cap": ("039201930eab20cb1f7810ab", "020083008446634499003f4b", "1c78", "4024"),  # draw routine's caller-given cap -> 64
}


def find_site(rom, before, after, old):
    pat = bytes.fromhex(before) + bytes.fromhex(old) + bytes.fromhex(after)
    hits = []
    i = rom.find(pat, 0x1C0000, 0x210000)
    while i >= 0:
        hits.append(i + len(before) // 2)
        i = rom.find(pat, i + 1, 0x210000)
    return hits


def sheet_at(rom, w, h, n, seg):
    pat = bytes([w, h, 2, 0, n])
    out = []
    i = rom.find(pat, 0x1E0000)
    while i >= 0:
        if rom[i + 5:i + 8] == b"\xff\x07\xe0" and rom.find(struct.pack("<I", 0x20000000 + i), seg[0], seg[1]) >= 0:
            out.append(i)
        i = rom.find(pat, i + 1)
    return out


def profile(rom):
    """Where this ROM keeps what the patch changes."""
    if len(rom) != 0x800000 or struct.unpack_from("<I", rom, 0x370)[0] != 0xF8000018:
        sys.exit("Not a Tamagotchi Meets/On dump (8 MiB, SRAM copy table at 0x36C)")
    s1, d1, n1, s2, d2, n2 = struct.unpack_from("<6I", rom, 0x36C)
    segs = [(s1 - 0x20000000, d1 - 0xF8000000, n1), (s2 - 0x20000000, d2 - 0xF8000000, n2)]
    code = (segs[0][0], segs[0][0] + segs[0][2])
    p = {"segs": segs}
    for name, (w, h, n) in {"hira_b": (12, 14, 80), "punct_b": (12, 14, 28), "latin_b": (12, 14, 26),
                            "hira_s": (8, 9, 80), "punct_s": (8, 9, 28), "latin_s": (8, 9, 26),
                            "kata_b": (12, 14, 81), "kata_s": (8, 9, 81)}.items():
        c = sheet_at(rom, w, h, n, code)
        if len(c) != 1:
            sys.exit("This isn't an unpatched Japanese Meets dump.\n"
                     "Already patched it? Pick your original Japanese dump, and use the card "
                     "\"Update a patched ROM or save\" to keep your pet.\n"
                     "(font sheet %s: %d found)" % (name, len(c)))
        p[name] = c[0]
    p["sites"] = {}
    for name, (bef, aft, old, new) in SITES.items():
        c = find_site(rom, bef, aft, old)
        if len(c) != 1:
            sys.exit("code site %s not found (%d): unsupported version" % (name, len(c)))
        p["sites"][name] = (c[0], old, new)
    end = 0x570000
    while rom[end - 1] == 0xFF:
        end -= 1
    p["free"] = ((end + 0xFFF) & ~0xFFF, 0x570000)
    # pointers to strings live in the code area, the copied segments and the
    # data tables right after them
    p["ref_area"] = segs[1][0] + segs[1][2] + 0x16000
    return p


def sram_of(p, off):
    """SRAM offset of a ROM byte the game copied to SRAM, or None."""
    for src, dst, n in p["segs"]:
        if src <= off < src + n:
            return dst + off - src
    return None


def jp_key(text):
    """The key a Japanese string is looked up by: a fingerprint, so the
    published table holds only our English, never the game's text."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def load_tm():
    """jp_key(Japanese text) -> English variants, longest first (the same words
    can need a shorter form where a slot is tight; '|' separates variants).
    Published patcher: translations/tm.tsv (key, English). Working copy:
    sanrio_en.tsv, then tm_*.tsv (with the Japanese column)."""
    tm = {}
    pub = os.path.join(TR, "tm.tsv")
    files = [pub] if os.path.exists(pub) else [os.path.join(TR, "sanrio_en.tsv")] + sorted(glob.glob(os.path.join(TR, "tm_*.tsv")))
    for f in files:
        for line in open(f, encoding="utf-8"):
            if line.startswith("#") or not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            jp, en = parts[-2], parts[-1]
            key = jp if f == pub else jp_key(jp)
            for v in en.split("|"):
                if v and v not in tm.setdefault(key, []):
                    tm[key].append(v)
    for key in tm:
        tm[key].sort(key=lambda v: -len(v))
    return tm


SKIP = re.compile(r"ダミー|さくじょ|D\[FB\]|^\[")
# labels the game reads from the middle of another string (Sanrio list; the
# same text in other versions is used the same way); as jp_key fingerprints
INTERIOR = {"aff0c417fcfaf6e8", "d7aaa10d335263dd", "4173e237886c3e8b", "b0699e5e3db305b9", "35206e78999e3d52",
            "89db3626278c351f", "e85587b1264f69e6", "93152d314b905b43", "0f74b8e91d3ebddd", "70851a939cbed39e",
            "56377d14d4ef532a",  # 'の' (tail of 'アプリとの'): after the owner's name on the status page
            "91714b00e5a3169d"}  # 'こ' (tail of 'れいぞうこ'): Sanrio mushroom quiz counter after the number


ITEM_FIELD = 20  # bytes: 9 letters + end marker


def item_field(rom, a, n):
    """An item record's name (at +0x5E): room up to 20 bytes, all zero after the name. (Elsewhere in a
    record the same bytes are numbers, e.g. where a basket is held.)"""
    return rom[a - 0x5E:a - 0x57] == b"TAMAGO\0" and 2 * n + 2 <= ITEM_FIELD and all(b == 0 for b in rom[a + 2 * n:a + ITEM_FIELD])


def string_list(rom, refs):
    """(address, japanese) to translate: every string start, plus the known
    mid-string labels where something points at them."""
    out = []
    starts = set()
    for a, t, c in strings(rom, 0x100000, 0x1E0000):
        starts.add(a)
        if c >= 2 and not SKIP.search(t):
            out.append((a, t))
    # item names: a fixed 20-byte field in each item record (before its icon)
    for a, t, c in strings(rom, 0x1E0000, 0x560000):
        if c >= 2 and not SKIP.search(t) and item_field(rom, a, c):
            out.append((a, t))
    for t in refs:
        if t in starts or not (0x100000 <= t < 0x1E0000) or rom[t] != 4 or rom[t - 2] != 4:
            continue
        s, k = "", t
        while rom[k] == 4:
            s += jp_char(rom[k + 1])
            k += 2
        if jp_key(s) in INTERIOR:
            out.append((t, s))
    return out


def apply_item_sums(rom, orig):
    """Every item record (TAMAGO header, length at +0x4A, 0x81 at +0x4E) ends with the 16-bit sum of
    its bytes; the English name and pictures change that sum. Writes the right ones -> how many."""
    n = 0
    for m in re.finditer(b"TAMAGO\0", orig):
        a = m.start()
        end = a + struct.unpack_from(">H", orig, a + 0x4A)[0] - 2
        if orig[a + 0x4E] == 0x81 and struct.unpack_from(">H", orig, end)[0] == sum(orig[a:end]) & 0xFFFF:
            struct.pack_into(">H", rom, end, sum(rom[a:end]) & 0xFFFF)
            n += 1
    return n



def main():
    if hasattr(sys.stdout, "reconfigure"):  # not in the browser (Pyodide)
        sys.stdout.reconfigure(encoding="utf-8")
    jp_path, en_path, out_path = sys.argv[1:4]
    orig = open(jp_path, "rb").read()
    rom = bytearray(orig)
    p = profile(orig)
    B.REF_AREA = p["ref_area"]
    B.FREE = p["free"]
    # fonts
    if en_path == "-":
        import backup_font
        lb, db, pb, ls, ds, ps = backup_font.sheets()
        en = None
        print("font: the patch's own backup font")
    else:
        en = open(en_path, "rb").read()
        f = B.en_fonts(en)
        lb, pb, db = B.cells(en, f["latin_big"]), B.cells(en, f["punct_big"]), B.cells(en, f["digits_big"])
        ls, ps, ds = B.cells(en, f["latin_small"]), B.cells(en, f["punct_small"]), B.cells(en, f["digits_small"])
        print("font: official English font from", os.path.basename(en_path))

    def pick(big, kind, i):
        return ({"latin": lb, "digits": db, "punct": pb} if big else {"latin": ls, "digits": ds, "punct": ps})[kind][i]

    big = [pick(True, k, i) for k, i in B.CHARS]
    small = [pick(False, k, i) for k, i in B.CHARS]
    if NAME_COMBOS:
        # condensed words (backup_font.WORDS): their cells at their codes, after the combos in the
        # katakana sheets, then after our characters in the hiragana sheets
        import backup_font
        words = word_codes(len(backup_font.COMBOS))
        cb, cs = backup_font.combo_cells(True), backup_font.combo_cells(False)
        for w, codes in words.items():
            for c, kb, ks in zip(codes, backup_font.word_cells(w, True), backup_font.word_cells(w, False)):
                sb, ss, first = (big, small, 1) if c <= 0x50 else (cb, cs, 0x77)
                assert len(sb) == c - first
                sb.append(kb)
                ss.append(ks)
    big += [bytes(70)] * (80 - len(big))
    small += [bytes(36)] * (80 - len(small))
    B.put_sheet(rom, p["hira_b"], 10, big)
    B.put_sheet(rom, p["hira_s"], 8, small)
    B.put_sheet(rom, p["latin_b"], 10, lb[:26])
    B.put_sheet(rom, p["latin_s"], 8, ls[:26])
    B.put_sheet(rom, p["punct_b"], 10, pb[:28])
    B.put_sheet(rom, p["punct_s"], 8, ps[:28])
    if NAME_COMBOS:
        # the katakana sheets (codes 77-C7, unused by our English) hold the picker's letter combos
        import backup_font
        B.put_sheet(rom, p["kata_b"], 10, cb + [bytes(70)] * (81 - len(cb)))
        B.put_sheet(rom, p["kata_s"], 8, cs + [bytes(36)] * (81 - len(cs)))
        B.COMBO_CODES = {c: 0x77 + i for i, c in enumerate(backup_font.COMBOS)}  # '{KA}' in the English
        B.WORD_CODES = words  # '{PRINCESS PALACE}' in the English
    for name, (off, old, new) in p["sites"].items():
        rom[off:off + len(new) // 2] = bytes.fromhex(new)

    # strings: decide in place / moved, then place moved ones (old slots of
    # other moved strings first, then free space; identical English shared)
    refs_of, shared = B.string_refs(orig)
    tm = load_tm()
    todo = string_list(orig, refs_of)
    moved, holes, errors, missing = [], [], [], 0
    inplace = 0
    tmap = []  # (final address, byte length, Japanese, English) for TEXTMAP
    for addr, jp in todo:
        variants = tm.get(jp_key(jp))
        if not variants:
            missing += 1
            continue
        n = 0
        while orig[addr + 2 * n] == 4:
            n += 1
        interior = orig[addr - 2] == 4
        try:
            enc = [(t, B.encode(t)) for t in ("" if v == "{}" else v for v in variants)]
        except ValueError as x:
            errors.append("%06X %s: %s" % (addr, jp, x))
            continue
        room = ITEM_FIELD if addr >= 0x1E0000 else B.room_at(orig, addr, n, refs_of)
        refs = refs_of.get(addr, []) if addr < 0x1E0000 else []
        movable = bool(refs) and not [w for w, k in refs if w in shared]
        text, e = enc[0]  # the longest variant ...
        if not interior and len(e) > room and not movable:
            fit = [(t, b) for t, b in enc if len(b) <= room]  # ... or the longest that fits
            if fit:
                text, e = fit[0]
        if len(e) <= room and not interior:
            rom[addr:addr + len(e)] = e
            inplace += 1
            tmap.append((addr, len(e), jp, text))
            continue
        if [w for w, k in refs if w in shared]:
            errors.append("%06X %s -> %r: doesn't fit (%d letters) and its pointer is shared" % (addr, jp, text, room // 2 - 1))
            continue
        if not refs:
            errors.append("%06X %s -> %r: doesn't fit (%d letters) and has no pointer" % (addr, jp, text, room // 2 - 1))
            continue
        moved.append((addr, e, refs))
        tmap.append((addr, e, jp, text))
        # its old slot is free unless something points inside it
        if not interior and not any(t in refs_of for t in range(addr + 2, addr + room)):
            holes.append([addr, room])
    placed, free = {}, p["free"][0]
    holes.sort(key=lambda h: h[1])
    for addr, e, refs in sorted(moved, key=lambda m: -len(m[1])):
        if e in placed:
            at = placed[e]
        else:
            at = None
            for h in holes:
                if h[1] >= len(e) and h[0] != addr:
                    at = h[0]
                    rest = (len(e) + 3) & ~3
                    h[0] += rest
                    h[1] -= rest
                    break
            if at is None:
                at = free
                free = (free + len(e) + 3) & ~3
                if free > p["free"][1]:
                    sys.exit("out of free space")
            rom[at:at + len(e)] = e
            placed[e] = at
        for i, t in enumerate(tmap):
            if t[0] == addr and isinstance(t[1], (bytes, bytearray)):
                tmap[i] = (at, len(e), t[2], t[3])
        for r, k in refs:
            struct.pack_into("<I", rom, r, 0x20000000 + at - k)
    if errors:
        print("\n".join(errors))
        sys.exit("%d strings don't fit: shorten them in the translation memory (nothing written)" % len(errors))
    print("strings: %d in place, %d moved (%d shared copies), %d without a translation yet"
          % (inplace, len(moved), len(moved) - len(placed), missing))
    # holes we wrote into must not be stale: fine, they're only reached via the new pointers

    # images
    import image_recipes as IR
    fonts = {"big": IR.Font(lb, db, pb, 10, 14, 10, B.PUNCT_CELLS), "small": IR.Font(ls, ds, ps, 8, 9, 9, B.PUNCT_CELLS)}
    EN_FONTS.update(fonts)
    free, fallback = apply_images(rom, orig, en, free, p)
    rec_path = os.path.join(TR, "sanrio_image_recipes.json")
    apply_quiz_tag(rom, orig)
    apply_pose(rom, orig)
    free, n = apply_hidden_text(rom, orig, free, p)
    print("no half-drawn text: %s" % ("yes" if n else "no (code not found)"))
    n = IR.apply_by_md5(rom, orig, rec_path, fonts, en is not None, force=fallback)
    print("image recipes: %d applied" % n)
    rows = apply_picker(rom, orig)
    free, n = apply_suffix_copies(rom, orig, refs_of, tm, free, p)
    print("name picker: %s, name suffix copies: %d" % ("%d English rows" % rows if rows else "NOT FOUND", n))
    print("family photo copy: %d" % apply_family_copy(rom, orig, refs_of))
    free, n = apply_letter_lines(rom, orig, free, p)
    print("letter screen lines: %d" % n)
    free, n = apply_item_message(rom, orig, refs_of, free, p)
    print("pal item message: %d" % n)
    n = apply_code_tweaks(rom, orig, en is not None)
    if n:
        print("gameplay tweaks: %d applied" % n)
    if os.environ.get("TG18_KEEP_PREFILL") != "1":  # test only: =1 leaves the Japanese name suggestion in
        print("baby name starts empty: %s" % ("yes" if apply_name_prefill(rom, orig) else "code NOT FOUND"))
    print("item sums: %d" % apply_item_sums(rom, orig))
    open(out_path, "wb").write(rom)
    if os.environ.get("TEXTMAP"):  # research: where each translated string ended up
        with open(os.environ["TEXTMAP"], "w", encoding="utf-8") as f:
            json.dump([{"at": a, "len": n, "jp": j, "en": t} for a, n, j, t in tmap], f, ensure_ascii=False)
    if len(sys.argv) > 4:
        write_tpatch(orig, rom, sys.argv[4], p)
    print("free space used: %d of %d bytes" % (free - p["free"][0], p["free"][1] - p["free"][0]))


# The game paints text into the screen buffer first, as palette numbers, and turns them into colours
# when it draws the whole picture over it a moment later. A toy that shows the buffer in between (the
# Meets game running on a Paradise) flashed dark blue bars over every speech bubble, the next item's
# name over the item still on screen, and a lone name label on a black screen when it woke up. Now the
# painter hides the text in the lowest colour bits of the picture that is still showing (4 bits a pixel
# = a number in a small list of this picture's palette numbers), and right before the pass that draws the
# picture the text's pixels get those palette numbers. That pass and the pixel fetch must stay exactly as
# they are: the Paradise emulators (T18Emu, TamaNest) recognise them by a fingerprint, draw natively and
# then never show a half-drawn picture; with a changed ROM they fall back to slow drawing. The code goes
# in the space of the old painter (copied to SRAM at start) and the free flash, found by pattern: the
# same routines in all six versions.
TEXT_PAINT = bytes.fromhex("f0b55f4656464d464446f0b485b082468b4602929846")


INK_LIST = 0xF8008FEC  # u16 count, 16 x u16 palette number: unused gap between the two copied segments (all six)


def thumb(code, base):
    """Tiny Thumb assembler: ints are halfwords, strings labels, tuples ('b' | 'beq' ..., label),
    ('bl', label or address), ('ldr', register, value). Literals go at the end."""
    conds = {"beq": 0, "bne": 1, "bhs": 2, "blo": 3, "bhi": 8, "bls": 9, "bge": 10, "ble": 13}
    size = lambda c: 0 if isinstance(c, str) else 4 if isinstance(c, tuple) and c[0] == "bl" else 2
    at, pos = {}, base
    for c in code:
        if isinstance(c, str):
            at[c] = pos
        pos += size(c)
    pool = (pos + 3) & ~3
    values = sorted({c[2] for c in code if isinstance(c, tuple) and c[0] == "ldr"})
    out, pos = b"", base
    for c in code:
        if isinstance(c, str):
            continue
        if isinstance(c, int):
            h = [c]
        elif c[0] == "ldr":
            h = [0x4800 | c[1] << 8 | (pool + 4 * values.index(c[2]) - ((pos + 4) & ~3)) >> 2]
        else:
            d = at.get(c[1], c[1]) - pos - 4
            if c[0] == "bl":
                h = [0xF000 | (d >> 12) & 0x7FF, 0xF800 | (d >> 1) & 0x7FF]
            elif c[0] == "b":
                assert -2048 <= d < 2048
                h = [0xE000 | (d >> 1) & 0x7FF]
            else:
                assert -256 <= d < 256
                h = [0xD000 | conds[c[0]] << 8 | (d >> 1) & 0xFF]
        out += struct.pack("<%dH" % len(h), *h)
        pos += 2 * len(h)
    return out + b"\xC0\x46" * ((pool - pos) // 2) + struct.pack("<%dI" % len(values), *values), at


def apply_hidden_text(rom, orig, free, p):
    src, dst, ln, src2, dst2 = struct.unpack_from("<5I", orig, 0x36C)
    lo = src & 0xFFFFFF
    hi = lo + ln
    H = lambda o: struct.unpack_from("<H", orig, o)[0]
    W = lambda o: struct.unpack_from("<I", orig, o)[0]
    ram = lambda o: o - lo + dst                       # flash offset -> SRAM address
    litat = lambda o: ((ram(o) + 4) & ~3) + (H(o) & 0xFF) * 4 - dst + lo  # 'ldr rX,[pc,#n]' -> its word

    def bl_to(o):
        a, b = H(o), H(o + 2)
        if a >> 11 != 0x1E or b >> 11 != 0x1F:
            return -1
        d = ((a & 0x7FF) << 12) | ((b & 0x7FF) << 1)
        return o + 4 + d - ((d & 0x400000) << 1)

    paint = orig.find(TEXT_PAINT, lo, hi)
    if paint < 0 or orig.find(TEXT_PAINT, paint + 1, hi) >= 0 or not dst + ln <= INK_LIST <= dst2 - 34:
        return free, 0
    fetch = bl_to(paint + 0x50)  # the pixel fetch: (x, y) -> palette number
    end = paint + 0x96           # the painter's own literal (the screen buffer's pointer) follows
    # the composer (y0, y1, x0, x1): 'bl fetch' followed by the three palette look-ups; its start; its only call
    comp = next((o for o in range(end, min(end + 0x200, hi), 2)
                 if bl_to(o) == fetch and H(o + 4) == 0xAB08 and H(o + 6) == 0x8018), -1)
    start = next((o for o in range(comp, end, -2) if H(o) == 0xB5F0), -1)
    calls = [o for o in range(lo, hi, 2) if bl_to(o) == start]
    bx_r3 = next((o for o in range(paint - 0x800, end + 0x800, 2) if H(o) == 0x4718), -1)
    # the fetch starts with 'ldr r3,=layer list; ldrb r4,[r3,#count]': the count, then the 20-byte layers
    head = next((o for o in range(fetch + 8, fetch + 24, 2) if H(o) >> 8 == 0x4B and H(o + 2) & 0xF83F == 0x781C), -1)
    if comp < 0 or start < 0 or len(calls) != 1 or bx_r3 < 0 or head < 0:
        return free, 0
    layers, count = W(litat(head)), H(head + 2) >> 6 & 31

    # low bits of the pixel in ra -> its palette number in ra (rb = spare, rl = INK_LIST)
    number = lambda ra, rb, rc, rl: [
        ra << 3 | rb | 31 << 6, 0x0800 | rb << 3 | rb | 31 << 6,         # blue 0 -> bit 0
        ra << 3 | rc | 25 << 6, 0x0800 | rc << 3 | rc | 30 << 6, rc << 3 | rc | 1 << 6, 0x4300 | rc << 3 | rb,  # green 0-1 -> 1-2
        0x0800 | ra << 3 | ra | 11 << 6, ra << 3 | ra | 31 << 6, 0x0800 | ra << 3 | ra | 28 << 6, 0x4300 | ra << 3 | rb,  # red 0 -> 3
        rb << 3 | rb | 1 << 6, 0x1800 | rl << 6 | rb << 3 | rb, 0x8840 | rb << 3 | ra]  # ldrh ra,[list + 2 * number + 2]
    # free flash, called by the painter for the pixel x = r5, y = r4, before and after its fetch:
    # show: text already hidden there gets its palette number back (the fetch may read it: text on text)
    base = 0x20000000 + free
    show, _ = thumb([
        ("ldr", 1, W(end)), 0x6809, 0x01E2, 0x1952, 0x0052, 0x188F,  # r7 = the pixel
        0x883E, 0x0030, ("ldr", 3, INK_LIST), *number(0, 1, 2, 3), 0x8038, 0x4770], base)  # r6 = as it was
    # hide: r0 = the text's palette number -> its place in the list, in the low bits of the old picture
    hide, _ = thumb([
        0x803E, ("ldr", 3, INK_LIST), 0x8819, 0x2200,        # r1 = count, r2 = 0
        "find", 0x428A, ("bhs", "new"), 0x0056, 0x18F6, 0x8876, 0x4286, ("beq", "got"), 0x3201, ("b", "find"),
        "new", 0x2A10, ("blo", "add"), 0x220F, ("b", "got"),
        "add", 0x0056, 0x18F6, 0x8070, 0x1C51, 0x8019,       # list[r2] = r0; count = r2 + 1
        "got", 0x2001, 0x4010, 0x2106, 0x4011, 0x0109, 0x4308,  # bit 0 -> blue 0, bits 1-2 -> green 0-1
        0x2108, 0x400A, 0x0212, 0x4310,                      # bit 3 -> red 0
        0x883B, ("ldr", 2, 0x861), 0x4393, 0x4303, 0x803B, 0x4770], base + len(show))
    # unhide: before the picture is drawn, the box around the text layers (flag bit 12), inside the part
    # that is drawn ([sp] = y0, y1, x0, x1): every pixel gets its palette number, as the old painter left it
    unhide, _ = thumb([
        ("ldr", 0, INK_LIST), 0x8800, 0x2800, ("beq", "out"),
        ("ldr", 4, layers), 0x7800 | count << 6 | 4 << 3 | 5, 0x3400 | count + 4,  # r5 = layers, r4 = the first
        0x2080, 0x2100, 0x2280, 0x2300,                      # r0-r1 = x from, to; r2-r3 = y from, to
        "layer", 0x2D00, ("beq", "box"), 0x89E6, 0x0B76, ("blo", "next"),
        0x2604, 0x5FA6, 0x4286, ("bge", "a"), 0x0030, "a", 0x7A27, 0x19F6, 0x428E, ("ble", "b"), 0x0031,
        "b", 0x2606, 0x5FA6, 0x4296, ("bge", "c"), 0x0032, "c", 0x7A67, 0x19F6, 0x429E, ("ble", "next"), 0x0033,
        "next", 0x3414, 0x3D01, ("b", "layer"),
        "box", 0x9E02, 0x42B0, ("bge", "d"), 0x0030, "d", 0x9E03, 0x3601, 0x42B1, ("ble", "e"), 0x0031,
        "e", 0x9E00, 0x42B2, ("bge", "f"), 0x0032, "f", 0x9E01, 0x3601, 0x42B3, ("ble", "g"), 0x0033,
        "g", 0x1A09, ("ble", "out"), 0x1A9B, ("ble", "out"),  # r1 = width, r3 = rows
        ("ldr", 4, W(end)), 0x6824, 0x01D2, 0x1812, 0x0052, 0x18A4, ("ldr", 0, INK_LIST),  # r4 = first pixel
        "row", 0x000D, "pixel", 0x8826, *number(6, 7, 2, 0), 0x8026, 0x3402, 0x3D01, ("bne", "pixel"),
        0x25FF, 0x3501, 0x004A, 0x1AAD, 0x1964, 0x3B01, ("bne", "row"),  # next row: 256 - 2 * width on
        "out", 0x4770], base + len(show) + len(hide))
    # SRAM: painter(r0 = y0, r1 = y1, r2 = x0, r3 = x1), clipped at the screen edges
    code, at = thumb([
        0xB5FF, 0x0004,                                      # push {r0-r7,lr}; movs r4,r0
        "yloop", 0x9801, 0x4284, ("bhi", "done"), 0x9D02,
        0x2D7F, ("bls", "xloop"), 0x2500,                    # starts left of the screen: from x = 0
        "xloop", 0x9803, 0x4285, ("bhi", "nexty"), 0x2D7F, ("bhi", "nexty"),
        ("ldr", 3, base + 1), ("bl", ram(bx_r3)), 0x0028, 0x0021, ("bl", ram(fetch)),
        ("ldr", 3, base + len(show) + 1), ("bl", ram(bx_r3)), 0x3501, ("b", "xloop"),
        "nexty", 0x3401, ("b", "yloop"),
        "done", 0xB004, 0xBCF0, 0xBC01, 0x4700,              # add sp,#16; pop {r4-r7}; pop {r0}; bx r0
        # the call of the composer: the text's palette numbers, the picture, then empty the list
        "draw", 0xB5FF, ("ldr", 3, base + len(show) + len(hide) + 1), ("bl", ram(bx_r3)),
        0x9800, 0x9901, 0x9A02, 0x9B03, ("bl", ram(start)),
        ("ldr", 0, INK_LIST), 0x2100, 0x8001, ("b", "done")], ram(paint))
    assert paint + len(code) <= end, len(code)
    stubs = show + hide + unhide
    if free + len(stubs) > p["free"][1]:
        sys.exit("out of free space")
    rom[free:free + len(stubs)] = stubs
    rom[paint:paint + len(code)] = code
    d = at["draw"] - ram(calls[0]) - 4
    struct.pack_into("<2H", rom, calls[0], 0xF000 | (d >> 12) & 0x7FF, 0xF800 | (d >> 1) & 0x7FF)
    return (free + len(stubs) + 3) & ~3, 1


# The trampoline game's thought bubble (72x50, 4 bpp, 9 colours; in that game's own data, not covered by
# the picture scan; all six versions): the katakana for POSE at the bottom -> POSE in the same colours.
POSE_HEAD, POSE_MD5 = bytes.fromhex("4832090001ff07e0ffff6000"), "cf274728d9c75793f7cc75e457ec8a06"
POSE_ART = ("########. .#######. .######## #########", "######### ######### ######### #########",
            "######### ######### ######### #########", "###...### ###...### ###...... ###......",
            "###...### ###...### ###...... ###......", "######### ###...### ########. ########.",
            "######### ###...### ######### ########.", "########. ###...### .######## ########.",
            "###...... ###...### ......### ###......", "###...... ###...### ......### ###......",
            "###...... ######### ######### #########", "###...... ######### ######### #########",
            "###...... .#######. ########. #########")


def apply_pose(rom, orig):
    import hashlib
    a = orig.find(POSE_HEAD, 0x100000, 0x1F0000)
    if a < 0 or hashlib.md5(orig[a:a + 24 + 1800]).hexdigest() != POSE_MD5:
        return 0
    ink = {}
    for y, row in enumerate(POSE_ART):
        for k, part in enumerate(row.split(" ")):
            for x, c in enumerate(part):
                if c == "#":
                    ink[14 + 12 * k + x, 28 + y] = (8, 8, 8, 5, 5, 5, 7, 7, 7, 6, 6, 6, 6)[y]
    near = lambda x, y, r: any((x + i, y + j) in ink for i in range(-r, r + 1) for j in range(-r, r + 1) if abs(i) + abs(j) < 2 * r or r == 1)
    for y in range(25, 45):
        for x in range(8, 66):
            v = ink.get((x, y)) or (4 if near(x, y, 2) and not near(x, y, 1) else 1)
            i = a + 24 + y * 36 + x // 2
            rom[i] = (rom[i] & 0xF0 | v) if x % 2 == 0 else (rom[i] & 0x0F | v << 4)
    return 1


# "Got a pal item!" is two strings, a line each; the second ("Got it!") is also used on its own by two
# other screens. English needs the words the other way round: YOU GOT A / PAL ITEM, so on this screen
# (the second string's pointer right after the first one's) line 2 gets a string of its own.
ITEM_KEYS = ("a83af2156c8f1931", "fe0810545b4bac37")


def apply_item_message(rom, orig, refs_of, free, p):
    at = {jp_key(t): a for a, t, c in strings(orig, 0x100000, 0x1E0000) if jp_key(t) in ITEM_KEYS}
    if len(at) < 2:
        return free, 0
    second = [w for w, k in refs_of.get(at[ITEM_KEYS[1]], []) if not k
              and any(0 < w - v <= 8 for v, j in refs_of.get(at[ITEM_KEYS[0]], []))]
    e = B.encode("PAL ITEM")
    if free + len(e) > p["free"][1]:
        sys.exit("out of free space")
    rom[free:free + len(e)] = e
    for w in second:
        struct.pack_into("<I", rom, w, 0x20000000 + free)
    return (free + len(e) + 3) & ~3, len(second)


# Sanrio's PAL QUIZ: the question bubble (120x37, 4 bpp, 4 colours; in the quiz code's own data, which
# the picture scan doesn't cover) has a dark tag with the kanji for "question" -> a white Q on the tag.
QUIZ_BUBBLE = bytes.fromhex("7825040001ff07e0ffff6000033f")
QUIZ_Q = ("..#####..", ".##...##.", "##.....##", "##.....##", "##.....##", "##..##.##", ".##..###.", "..######.", "......###")


def apply_quiz_tag(rom, orig):
    a = orig.find(QUIZ_BUBBLE, 0x100000, 0x1E0000)
    if a < 0 or orig.find(QUIZ_BUBBLE, a + 1, 0x1E0000) >= 0:
        return 0
    p = a + len(QUIZ_BUBBLE)
    # the tag's own pixels (row 3, x 4-23: dark edge, strokes, dark edge), or leave it alone
    if orig[p + 3 * 60 + 2:p + 3 * 60 + 12] != bytes.fromhex("12111211121112112112"):
        return 0
    for y in range(3, 14):
        for x in range(5, 21):
            gx, gy = x - 8, y - 4
            v = 1 if 0 <= gy < len(QUIZ_Q) and 0 <= gx < 9 and QUIZ_Q[gy][gx] == "#" else 2
            i = p + y * 60 + x // 2
            rom[i] = (rom[i] & 0xF0 | v) if x % 2 == 0 else (rom[i] & 0x0F | v << 4)
    return 1


# Small gameplay tweaks for reading English, per ROM (keyed by a fingerprint of its code:
# sha1 of the first 1 MiB). Each is applied only where the original bytes are found.
CODE_TWEAKS = {
    # Sanrio: the friend quiz shows each question for 6 ticks of 0.4 s (2.4 s): too short to read
    # English. 0x17FF48 "mov r3,#6" -> "mov r3,#16" (6.4 s; even, so Kitty's mouth ends on the
    # same frame; the answer screen keeps its own 10 s; scoring unchanged, checked in the emulator).
    "f797b001529a4ad7": [(0x17FF48, "0630a0e3", "1030a0e3")],
}
# Status page + profile layout as in the official English On (same code there, other constants).
# Each ROM has 2 status functions; in each: pet name in the small font from x 5 (was the big font
# from x 11: 12-13 letter names ran into / under the gender sign), the second name line too, the
# owner line from x 5 (its font flag is computed as 0xF - 0xE = 1: kept 1), the gender sign top
# right (y 0x0C, was after the name). Profile: the birthday template is centred at x 0x22 (the
# official 50-px "cake /" template replaces the 82-px one with the kanji, images_fairy.tsv; so
# only with an English dump ("en"); without one a recipe redraws the 82-px template instead).
# Sites found by instruction pattern (work/en_pics/sites.py); 2 bytes each (Thumb immediates).
LAYOUT_TWEAKS = {
    # fairy
    "2e5752dced10ea2a": [(0x159DC4, "1122", "0b22"), (0x159DE4, "4846", "0120"), (0x159E1C, "6121", "0c21"), (0x159F48, "0f23", "0b23"), (0x159F56, "0e3b", "0a3b"), (0x159FDC, "4346", "0123"), (0x15A1BC, "1122", "0b22"), (0x15A1DC, "4846", "0120"), (0x15A214, "6121", "0c21"), (0x15A34C, "0f23", "0b23"), (0x15A35A, "0e3b", "0a3b"), (0x15A3D0, "4346", "0123"), (0x15A89C, "3320", "2220", "en")],
    # magic
    "42d108cd78626fb3": [(0x15B808, "1122", "0b22"), (0x15B828, "4846", "0120"), (0x15B860, "6121", "0c21"), (0x15B98C, "0f23", "0b23"), (0x15B99A, "0e3b", "0a3b"), (0x15BA20, "4346", "0123"), (0x15BC00, "1122", "0b22"), (0x15BC20, "4846", "0120"), (0x15BC58, "6121", "0c21"), (0x15BD90, "0f23", "0b23"), (0x15BD9E, "0e3b", "0a3b"), (0x15BE14, "4346", "0123"), (0x15C2E0, "3320", "2220", "en")],
    # fantasy
    "05b68a753195b860": [(0x161D24, "1122", "0b22"), (0x161D44, "4846", "0120"), (0x161D7C, "6121", "0c21"), (0x161EA8, "0f23", "0b23"), (0x161EB6, "0e3b", "0a3b"), (0x161F3C, "4346", "0123"), (0x16211C, "1122", "0b22"), (0x16213C, "4846", "0120"), (0x162174, "6121", "0c21"), (0x1622AC, "0f23", "0b23"), (0x1622BA, "0e3b", "0a3b"), (0x162330, "4346", "0123"), (0x1627FC, "3320", "2220", "en")],
    # pastel
    "7eef9d94f70e0029": [(0x168A9C, "1122", "0b22"), (0x168ABC, "4846", "0120"), (0x168AF4, "6121", "0c21"), (0x168C20, "0f23", "0b23"), (0x168C2E, "0e3b", "0a3b"), (0x168CB4, "4346", "0123"), (0x168E94, "1122", "0b22"), (0x168EB4, "4846", "0120"), (0x168EEC, "6121", "0c21"), (0x169024, "0f23", "0b23"), (0x169032, "0e3b", "0a3b"), (0x1690A8, "4346", "0123"), (0x169574, "3320", "2220", "en")],
    # sanrio
    "f797b001529a4ad7": [(0x15B1B4, "1122", "0b22"), (0x15B1D4, "4846", "0120"), (0x15B20C, "6121", "0c21"), (0x15B338, "0f23", "0b23"), (0x15B346, "0e3b", "0a3b"), (0x15B3CC, "4346", "0123"), (0x15B5AC, "1122", "0b22"), (0x15B5CC, "4846", "0120"), (0x15B604, "6121", "0c21"), (0x15B73C, "0f23", "0b23"), (0x15B74A, "0e3b", "0a3b"), (0x15B7C0, "4346", "0123"), (0x15BC8C, "3320", "2220", "en")],
    # sweets
    "fe4fc0e6019ea5d1": [(0x15FB68, "1122", "0b22"), (0x15FB88, "4846", "0120"), (0x15FBC0, "6121", "0c21"), (0x15FCEC, "0f23", "0b23"), (0x15FCFA, "0e3b", "0a3b"), (0x15FD80, "4346", "0123"), (0x15FF60, "1122", "0b22"), (0x15FF80, "4846", "0120"), (0x15FFB8, "6121", "0c21"), (0x1600F0, "0f23", "0b23"), (0x1600FE, "0e3b", "0a3b"), (0x160174, "4346", "0123"), (0x160640, "3320", "2220", "en")],
}
for _k, _v in LAYOUT_TWEAKS.items():
    CODE_TWEAKS.setdefault(_k, []).extend(_v)
# Friends book page as in the official English On: the relation strip is the official 122x16
# banner at the top (was a 16x122 vertical kana strip, images_fairy.tsv; also placed so on the
# friend list screen that uses the same strips), name from x 7 at y 0x16 below it (EN 0x14 for its big font; was x 0x18:
# ~10 letters), gender sign y 0x2F, '?'/pet picture y 0x43. Unlike EN, the name is in the small
# font (user's call 2026-11-28: 13-letter names fit; EN's big font clips the 13th). Only with an English dump
# (without one the Japanese strips and layout stay). Sites: work/en_pics/sites2.py.
BOOK_TWEAKS = {
    # fairy
    "2e5752dced10ea2a": [(0x15B940, "0823", "0c23", "en"), (0x15B944, "0023", "0123", "en"), (0x15B94A, "1033", "0f33", "en"), (0x15B94C, "0822", "1622", "en"), (0x15B94E, "1821", "0721", "en"), (0x15B96E, "2022", "2f22", "en"), (0x15B976, "4832", "3932", "en"), (0x15BA48, "4022", "0a22", "en"), (0x15BA50, "343a", "3632", "en"), (0x15BA5A, "2432", "103a", "en"), (0x15BB12, "3c22", "4322", "en"), (0x15E134, "4021", "0a21", "en"), (0x15E13C, "0c20", "4020", "en")],
    # magic
    "42d108cd78626fb3": [(0x15D384, "0823", "0c23", "en"), (0x15D388, "0023", "0123", "en"), (0x15D38E, "1033", "0f33", "en"), (0x15D390, "0822", "1622", "en"), (0x15D392, "1821", "0721", "en"), (0x15D3B2, "2022", "2f22", "en"), (0x15D3BA, "4832", "3932", "en"), (0x15D48C, "4022", "0a22", "en"), (0x15D494, "343a", "3632", "en"), (0x15D49E, "2432", "103a", "en"), (0x15D556, "3c22", "4322", "en"), (0x15FB78, "4021", "0a21", "en"), (0x15FB80, "0c20", "4020", "en")],
    # fantasy
    "05b68a753195b860": [(0x1638BA, "0823", "0c23", "en"), (0x1638BE, "0023", "0123", "en"), (0x1638C4, "1033", "0f33", "en"), (0x1638C6, "0822", "1622", "en"), (0x1638C8, "1821", "0721", "en"), (0x1638E8, "2023", "2f23", "en"), (0x163A62, "4022", "0a22", "en"), (0x163A6A, "0c20", "4020", "en"), (0x163B2A, "3c21", "4321", "en"), (0x166188, "4021", "0a21", "en"), (0x166190, "0c20", "4020", "en")],
    # pastel
    "7eef9d94f70e0029": [(0x16A638, "0823", "0c23", "en"), (0x16A63C, "0023", "0123", "en"), (0x16A642, "1033", "0f33", "en"), (0x16A644, "0822", "1622", "en"), (0x16A646, "1821", "0721", "en"), (0x16A666, "2022", "2f22", "en"), (0x16A66E, "4832", "3932", "en"), (0x16A740, "4022", "0a22", "en"), (0x16A748, "343a", "3632", "en"), (0x16A752, "2432", "103a", "en"), (0x16A80A, "3c22", "4322", "en"), (0x16CEA4, "4021", "0a21", "en"), (0x16CEAC, "0c20", "4020", "en")],
    # sanrio
    "f797b001529a4ad7": [(0x15CD32, "0823", "0c23", "en"), (0x15CD36, "0023", "0123", "en"), (0x15CD3C, "1033", "0f33", "en"), (0x15CD3E, "0822", "1622", "en"), (0x15CD40, "1821", "0721", "en"), (0x15CD64, "2022", "2f22", "en"), (0x15CD6C, "4832", "3932", "en"), (0x15CE46, "4022", "0a22", "en"), (0x15CE4E, "343a", "3632", "en"), (0x15CE58, "2432", "103a", "en"), (0x15CF14, "3c22", "4322", "en"), (0x15F58C, "4021", "0a21", "en"), (0x15F594, "0c20", "4020", "en")],
    # sweets
    "fe4fc0e6019ea5d1": [(0x161706, "0823", "0c23", "en"), (0x16170A, "0023", "0123", "en"), (0x161710, "1033", "0f33", "en"), (0x161712, "0822", "1622", "en"), (0x161714, "1821", "0721", "en"), (0x161734, "2022", "2f22", "en"), (0x16173C, "4832", "3932", "en"), (0x16180E, "4022", "0a22", "en"), (0x161816, "343a", "3632", "en"), (0x161820, "2432", "103a", "en"), (0x1618D8, "3c22", "4322", "en"), (0x163F74, "4021", "0a21", "en"), (0x163F7C, "0c20", "4020", "en")],
}
for _k, _v in BOOK_TWEAKS.items():
    CODE_TWEAKS.setdefault(_k, []).extend(_v)


# Name picker (owner name, baby name): the JP firmware cycles 25 rows (10 hiragana rows with
# small/voiced variants, symbols, icons, 10 katakana rows, digits, A-Z, the end row), each a
# 0x04xx string ended by FFFE 0000, through 25 pointer literals (one per row, in a pool the
# row function reads with 'ldr r4,[pc]' stubs) and a row count set by 'movs r1,#0x19;
# movs r3,#0x38'. English picker: our rows below (in our code set, like all translated text)
# written over the hiragana rows, the first pointers aimed at them, the end row kept last.
PICKER_ROWS = ["ABCDEFG", "HIJKLMN", "OPQRSTU", "VWXYZ", "01234", "56789", "!?-.'&~", "♥♪★☼@"]
PICKER_ROW0 = "04010402040304040405046c042f0430043104320433046cfffe"  # あいうえお_ぁぃぅぇぉ_
# Letter combos (backup_font.COMBO_ROWS: KA, MA, TH, ...) as extra picker rows. A toy without this
# patch shows them as katakana (linking, a friend's book), an English toy as odd characters.
NAME_COMBOS = os.environ.get("TG18_COMBOS", "1") != "0"
# The baby-name check screen shows the name without the TCHI suffix (see apply_suffix_copies).
CHECK_NAME_ONLY = os.environ.get("TG18_CHECK_NAME_ONLY", "1") != "0"


def word_codes(n_combos):
    """Codes for the condensed words' cells (backup_font.WORDS), in order: the katakana sheets'
    codes after the combos (up to 0xC7), then the hiragana sheets' after our characters (up to
    0x50). Both are unused by our English (a Japanese name from a linked toy shows them as marks)."""
    import backup_font
    free = list(range(0x77 + n_combos, 0xC8)) + list(range(len(B.CHARS) + 1, 0x51))
    out = {}
    for w in backup_font.WORDS:
        n = backup_font.word_len(w)
        if len(free) < n:
            sys.exit("no codes left for the condensed word %r" % w)
        out[w], free = free[:n], free[n:]
    return out


def apply_picker(rom, orig):
    a = orig.find(bytes.fromhex(PICKER_ROW0), 0x100000, 0x1E0000)
    if a < 0 or orig.find(bytes.fromhex(PICKER_ROW0), a + 1, 0x1E0000) >= 0:
        return 0
    lit = orig.find(struct.pack("<I", 0x20000000 + a), 0x100000, 0x1E0000)
    cnt = orig.find(bytes.fromhex("19213823"), lit, lit + 0x2000)
    if lit < 0 or cnt < 0:
        return 0
    ptrs = [struct.unpack_from("<I", orig, lit + 4 * k)[0] - 0x20000000 for k in range(25)]
    if not all(a <= p < 0x1E0000 and orig[p] == 4 for p in ptrs) or orig[ptrs[24]:ptrs[24] + 2] != b"\x04\xfe":
        return 0
    at, end = a, ptrs[10]  # hiragana rows region (up to the symbols row)
    for k, row in enumerate(PICKER_ROWS):
        e = b"".join(struct.pack(">H", 0x400 + B.CHAR_OF[c]) for c in row) + b"\x04\x6c\xff\xfe\0\0"
        assert at + len(e) <= end
        rom[at:at + len(e)] = e
        struct.pack_into("<I", rom, lit + 4 * k, 0x20000000 + at)
        at = (at + len(e) + 3) & ~3
    rows = len(PICKER_ROWS)
    if NAME_COMBOS:
        # letter-combo rows (one cell = two letters, codes 77.. = the katakana sheets, see main),
        # pages of 5 split by a blank like the game's kana rows; written over the old symbol /
        # katakana / digit / A-Z rows (nothing else points there; only if nothing was placed there)
        import backup_font
        at, end = ptrs[10], ptrs[24]
        if rom[at:end] == orig[at:end]:
            code = {c: 0x77 + i for i, c in enumerate(backup_font.COMBOS)}
            for row in backup_font.COMBO_ROWS:
                e = b"".join(struct.pack(">H", 0x400 + code[c]) + (b"\x04\x6c" if i % 5 == 4 else b"")
                             for i, c in enumerate(row))
                e += (b"" if e.endswith(b"\x04\x6c") else b"\x04\x6c") + b"\xff\xfe\0\0"
                assert at + len(e) <= end
                rom[at:at + len(e)] = e
                struct.pack_into("<I", rom, lit + 4 * rows, 0x20000000 + at)
                at = (at + len(e) + 3) & ~3
                rows += 1
    struct.pack_into("<I", rom, lit + 4 * rows, 0x20000000 + ptrs[24])
    rom[cnt] = rows + 1
    return rows


def apply_suffix_copies(rom, orig, refs_of, tm, free, p):
    """The 'っち' after a pet's name is appended by copying 5 bytes (2 letters + 1 end byte)
    into a zeroed 25/24/20-byte buffer after the (max 5-letter) name; English 'TCHI' needs 9
    (as in the English On: movs r2,#9). Patched at every 'movs r2,#5; ldr r1,=っち'.
    Two places have no room for that after a 5-6 letter name: the link data (18 bytes, then the next
    value sent to the other toy) and the baby naming (20 bytes). They are the two whose literal is used
    twice; they get TCHI condensed into 2 cells, so the copy stays 5 bytes as in the Japanese."""
    n = 0
    sites = []
    short = None
    for a, t, c in strings(orig, 0x100000, 0x1E0000):
        if t != "っち" or len(tm.get(jp_key(t), [""])[0]) != 4:
            continue
        for lit, k in refs_of.get(a, []):
            here = []
            for i in range(lit - 1020, lit, 2):
                h = struct.unpack_from("<H", orig, i)[0]
                if h >> 8 == 0x49 and ((i + 4) & ~3) + (h & 0xFF) * 4 == lit and orig[i - 2:i] == b"\x05\x22":
                    here.append(i)
            if len(here) == 2 and NAME_COMBOS:
                if short is None:
                    e = B.encode("{TCHI}")
                    if len(e) != 6 or free + 8 > p["free"][1]:
                        sys.exit("no room for the short name suffix")
                    rom[free:free + 6] = e
                    short, free = free, free + 8
                struct.pack_into("<I", rom, lit, 0x20000000 + short)
            else:
                for i in here:
                    rom[i - 2] = 9
            n += len(here)
            sites += here
    # The baby-name check screen draws the first 6 + 2 letters of name + suffix as sprites 13 px
    # apart from an 8-slot table, so a 5-6 letter name shows 'BANANATC' (10 sprites would not fit
    # the screen and would overrun the table). CHECK_NAME_ONLY: that screen copies no suffix
    # (movs r2,#0) and shows the name alone ('BANANA'). Its copy is the second of the two sites
    # 0x1A apart in the naming code (all six versions; the first one is another branch, unchanged;
    # checked on Sanrio: 5- and 6-cell names; the family photo caption keeps TCHI).
    if CHECK_NAME_ONLY:
        for i in sites:
            if i - 0x1A in sites:
                rom[i - 2] = 0
    return free, n


FAMILY_KEY = "6cde1262dfba7d11"  # jp_key of the photo caption word (FAMILY, 5 kana)
FAMILY_COPY = ("2a0003cb03c2198811809b789370", "2a0003cb03c219681160" "9b889380")


def apply_family_copy(rom, orig, refs_of):
    """Family photo, 2nd line: the game copies the caption word with 11 bytes (5 letters + end byte)
    over the name buffer (18 bytes zeroed). 'FAMILY' needs 14: the inline copy (ldm/stm 8,
    ldrh/strh 2, ldrb/strb 1) becomes ldm/stm 8, ldr/str 4, ldrh/strh 2 (same 12 bytes of code;
    the ldr needs the string 4-aligned: the moved strings are). Found at 'ldr r3,=<that word>'.
    The name line above it: 8 letters + TCHI fill the 24-byte buffer at the top of the stack frame, so the
    end mark fell on a saved register and what followed counted as two more letters (title too far left).
    The frame gets 8 bytes more, the whole buffer is cleared and the end mark is copied whole (10 bytes)."""
    old, new = (bytes.fromhex(h) for h in FAMILY_COPY)
    n = 0
    H = lambda o: struct.unpack_from("<H", orig, o)[0]

    def frame(at):
        sub = next(o for o in range(at, at - 0x400, -2) if H(o) >> 7 == 0x161)      # sub sp,#n
        end = next(o for o in range(at, at + 0x400, 2) if H(o) >> 8 == 0xBD or H(o) & 0xFF87 == 0x4700)  # return
        size = (H(sub) & 0x7F) * 4
        adds = [o for o in range(sub, end, 2) if H(o) == 0xB000 | size // 4]        # add sp,#n
        top = max((H(o) & 0xFF) * 4 for o in range(sub, end, 2) if H(o) >> 11 in (0x12, 0x13, 0x15))  # uses of the frame
        copy = [o for o in range(sub, at, 2) if H(o) == 0x2205 and rom[o] == 9]     # the suffix: movs r2,#9
        zero = [o for o in range(sub, at, 2) if orig[o:o + 6] == b"\x12\x22\x00\x21\x05\xa8"]  # clears 18 bytes of it
        if size == 0x2C and top == 0x14 and len(adds) == len(copy) == len(zero) == 1:
            rom[zero[0]] = 0x20
            for o in [sub] + adds:
                rom[o] += 2
            rom[copy[0]] = 10

    for a, t, c in strings(orig, 0x100000, 0x1E0000):
        if jp_key(t) != FAMILY_KEY:
            continue
        for lit, k in refs_of.get(a, []):
            if k or struct.unpack_from("<I", rom, lit)[0] % 4:
                continue
            for i in range(lit - 1020, lit, 2):
                h = struct.unpack_from("<H", orig, i)[0]
                if h >> 8 == 0x4B and ((i + 4) & ~3) + (h & 0xFF) * 4 == lit and orig[i + 2:i + 2 + len(old)] == old:
                    rom[i + 2:i + 2 + len(new)] = new
                    n += 1
                    frame(i)
    return n


# Letter screen (EDIT MSG): five 8-letter lines one after the other in memory with no end marks, drawn
# with 'at most 8 letters'. The draw_cap site drops that limit (English names are longer), so a line
# ran on into the next ones: past the right edge, back in from the left as garbled inverse blocks.
# That loop's draw pointer goes to a stub that copies one line (8 letters + end mark) and draws the copy.
LETTER_LOOP = bytes.fromhex("08230293073b0193089b0093c0233521")
LETTER_STUB = bytes.fromhex(
    "f0b5" "88b0" "0d9c" "0e9d" "0195" "03ad" "0095" "0826" "0296"  # push; sub sp,#32; text, size -> own args
    "2788" "2f80" "0234" "0235" "013e" "f9d1" "2e80"                # copy 8 letters, end mark
    "034c" "00f007f8" "08b0" "f0bc" "02bc" "0847")                  # call the draw routine; return


def apply_letter_lines(rom, orig, free, p):
    hits = [m.start() for m in re.finditer(re.escape(LETTER_LOOP), orig[:p["ref_area"]])]
    if len(hits) != 1:
        return free, 0
    at = hits[0] + len(LETTER_LOOP)  # ldr r6, [pc, #..]
    h = struct.unpack_from("<H", orig, at)[0]
    lit = ((at + 4) & ~3) + (h & 0xFF) * 4
    users = [i for i in range(lit - 1020 & ~1, lit, 2) if struct.unpack_from("<H", orig, i)[0] >> 11 == 9
             and ((i + 4) & ~3) + (struct.unpack_from("<H", orig, i)[0] & 0xFF) * 4 == lit]
    if h >> 8 != 0x4E or users != [at]:
        return free, 0
    stub = LETTER_STUB + bytes(-len(LETTER_STUB) % 4)
    draw = struct.unpack_from("<I", orig, lit)[0]
    code = stub + struct.pack("<I", draw) + bytes.fromhex("2047")  # literal; bx r4
    if free + len(code) > p["free"][1]:
        return free, 0
    rom[free:free + len(code)] = code
    struct.pack_into("<I", rom, lit, 0x20000000 + free + 1)
    return (free + len(code) + 3) & ~3, 1


def apply_code_tweaks(rom, orig, have_en=True):
    key = hashlib.sha1(bytes(orig[:0x100000])).hexdigest()[:16]
    n = 0
    for off, old, new, *only in CODE_TWEAKS.get(key, []):
        if only == ["en"] and not have_en:
            continue
        o, w = bytes.fromhex(old), bytes.fromhex(new)
        if bytes(orig[off:off + len(o)]) == o:
            rom[off:off + len(w)] = w
            n += 1
    return n


# Baby naming (gen 2+): the Japanese game starts the name field with a piece of each parent's
# name (pet +0x26A / +0x270, kana copied from the character's table when it grew up). In our
# font the kana cells hold letters and letter pairs, so it showed junk like "47MA". The English
# toys keep those pieces empty, so their field starts empty. Found by content (same code in all
# six): ldr r4 ; ldr r3 ; adds r1,r4,r3 ; movs r2,#6 ; add r0,sp,#0x38 ; ldr r3 ; bl (copy the
# 1st piece) ; movs r3,#n ; lsls r3,#2 ; mov ip,r3 ; add r4,ip ; ldr r3,[r4] ; str r3,[sp,#0x40] ;
# ldrh r3,[r4,#4] ; strh r3,[r5,#4] (copy the 2nd piece) ; movs r6,#0. The first instruction
# becomes "b" to the movs r6,#0: both pieces stay empty (their buffers are zeroed just before).
NAME_PREFILL = re.compile(rb".\x4c.\x4b\xe1\x18\x06\x22\x0e\xa8.\x4b.\xf0.\xff.\x23\x9b\x00\x9c\x46\x64\x44"
                          rb"\x23\x68\x10\x93\xa3\x88\xab\x80\x00\x26", re.S)


def apply_name_prefill(rom, orig):
    hits = [m.start() for m in NAME_PREFILL.finditer(bytes(orig[:0x1E0000]))]
    if len(hits) != 1:
        return 0
    rom[hits[0]:hits[0] + 2] = (0xE000 | ((0x20 - 4) >> 1)).to_bytes(2, "little")  # b +0x20
    return 1


def apply_images(rom, orig, en, free, p):
    """Official English images (translations/images_*.tsv: jp_md5 -> en_md5),
    found by content in both dumps."""
    if en is None:
        return free, set()
    import image_recipes as IR
    jp_by_md5 = {}
    # scan_all also finds the images whose last 2 bytes are the next image's header (room = len - 2):
    # those 2 bytes are left alone (the game reads the header there in both dumps)
    for o, b, room in IR.scan_all(orig):
        jp_by_md5.setdefault(hashlib.md5(b).hexdigest(), []).append((o, len(b), room))
    en_by_md5 = {hashlib.md5(b).hexdigest(): b for o, b, room in IR.scan_all(en)}
    pairs = {}
    for f in sorted(glob.glob(os.path.join(TR, "images_*.tsv"))):
        for line in open(f, encoding="utf-8"):
            if line.startswith("#") or not line.strip():
                continue
            c = line.rstrip("\n").split("\t")
            pairs[c[0]] = c[1]
    done = moved = missing = 0
    fallback = set()
    for jm, emd in pairs.items():
        b = en_by_md5.get(emd)
        for off, ln, room in jp_by_md5.get(jm, []):
            if b is None:
                missing += 1
                continue
            if len(b) <= ln:
                rom[off:off + min(len(b), room)] = b[:room]
                edit_en_image(rom, emd, off)
                done += 1
                continue
            refs = []
            ptr = struct.pack("<I", 0x20000000 + off)
            i = orig.find(ptr, 0, p["ref_area"])
            while i >= 0:
                if i % 4 == 0:
                    refs.append(i)
                i = orig.find(ptr, i + 1, p["ref_area"])
            if not refs or free + len(b) > p["free"][1]:
                print("image %06X: English one is bigger and can't be moved: using our recipe" % off)
                fallback.add(jm)
                continue
            rom[free:free + len(b)] = b
            edit_en_image(rom, emd, free)
            for r in refs:
                struct.pack_into("<I", rom, r, 0x20000000 + free)
            free = (free + len(b) + 3) & ~3
            moved += 1
    print("images: %d replaced, %d moved, %d not in this English dump" % (done, moved, missing))
    return free, fallback


# Small fixes drawn over an official English image after it is placed (recipe ops, see
# image_recipes.py; our own pixels only), keyed by the English image's md5.
EN_IMAGE_EDITS = {
    # letter screen header (the Japanese says 'unsent'): the official image reads UNSEND; its D becomes
    # the font's own T (bar 8x2, stem 2 px at +3), so it reads UNSENT. The game draws this image
    # 4 px early (px_shift), the ops use the picture as shown.
    "2c7a6a118b4eddeb2b5c1d5adf122e9c": [{"px_shift": 4}, {"clear": [50, 0, 10, 14], "index": 0},
                                         {"clear": [50, 1, 8, 2], "index": 1}, {"clear": [53, 1, 2, 12], "index": 1}],
    # status page: the game puts the age where the Japanese has its one-letter 'years old'; the official
    # Y/O is three letters wide and ran into the number -> a small YR, as in our own version
    "f35ad9bb23b15b7b315e3f0371b9362d": [{"clear": [90, 80, 29, 15], "index": 1},
                                         {"text": "YR", "box": [102, 82, 16, 10], "index": 5, "font": "small", "align": "left"}],
    # the same on the LINEAGE card: a 24 px Y/O centred on the 8 px Japanese sign ran into the number
    "069c7c7fcd1f2b5d0c3f7b66411cc6b4": [{"px_shift": 4}, {"ink": [1, 0]}, {"clear": [0, 0, 24, 8], "index": 0},
                                         {"text": "YR", "box": [8, 0, 16, 8], "index": 1, "font": "small", "align": "left"}],
}


EN_FONTS = {}  # the fonts for the text in those edits (set by main)


def edit_en_image(rom, emd, at):
    ops = EN_IMAGE_EDITS.get(emd)
    if ops:
        import image_recipes as IR
        IR.apply_one(rom, bytes(rom), "en", {"ops": ops}, TR, fonts=EN_FONTS, off=at)
        for op in ops:
            if "ink" in op:  # (index, colour): the shifted drawing shows the palette's last bytes as dots
                struct.pack_into(">H", rom, at + 8 + 2 * op["ink"][0], op["ink"][1])


def write_tpatch(old, new, path, p):
    """Eggtomo .tpatch: changed flash runs, plus the same runs again at
    their SRAM address (offset | 1 << 31) where the game copied them."""
    runs, i, n = [], 0, p["free"][1]
    while i < n:
        if old[i] == new[i]:
            i += 1
            continue
        j = i
        while j < n and old[j:j + 16] != new[j:j + 16]:
            j += 1
        runs.append((i, j))
        i = j
    entries = [(a, old[a:b], new[a:b]) for a, b in runs]
    for a, b in runs:
        for src, dst, ln in p["segs"]:
            lo, hi = max(a, src), min(b, src + ln)
            if lo < hi:
                entries.append(((dst + lo - src) | 0x80000000, old[lo:hi], new[lo:hi]))
    out = bytearray(b"TPATCH1\0") + struct.pack("<QI", B.fnv(old[:0x1E0000]), len(entries))
    for off, o, nw in entries:
        out += struct.pack("<IIQI", off, len(o), B.fnv(o), len(nw)) + nw
    open(path, "wb").write(out)
    print("tpatch: %d entries, %d KiB -> %s" % (len(entries), len(out) // 1024, path))


if __name__ == "__main__":
    main()
