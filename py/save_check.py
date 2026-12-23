"""Look for damaged rooms, accessories, food and items in a Meets save, and mend them (the pet is kept).

    python -I py/save_check.py <save.bin | game.flash> [mended file]

The file is the toy's whole 8 MiB flash: the game, and from SAVE on the pet's data. Items the pet owns are
item records ("TAMAGO": from the shop, gifts, downloads) in slots of fixed size. A damaged
record can fill the screen with one colour or draw a block over the pet's head, because the game doesn't
check them. An item that is also in the game itself is compared with that copy and mended from it. Any other
(a download, a gift) must have readable pictures and the right sum, and can only be taken out.
"""
import struct
import sys

FLASH_SIZE = 0x800000
SAVE = 0x5E0000
MAGIC = b"TAMAGO\0"
# kind, first slot, slot size, slots, number of the first counter (2 bits each: how many pieces)
AREAS = [("food", 0x050000, 0x800, 22, 0), ("accessory", 0x060000, 0x2000, 16, 37), ("item", 0x0A0000, 0x2000, 24, 53)]
COUNTERS = 0x21E053
ROOM, ROOM_SIZE = 0x0F0000, 0x4000
ROOM_CHOICE = 0x21E070      # 0 = the record at ROOM, 8 = the built-in room
WORN = 0x21E076             # the accessory the pet wears: slot + 1, 0 = none
PARAMS = 0x21E000
LETTERS = {**{0x01 + i: chr(65 + i) for i in range(26)}, **{0xE0 + i: chr(65 + i) for i in range(26)},
           **{0xC6 + i: chr(48 + i) for i in range(10)}, 0x40: " ", 0x6C: " ", 0x28: "-"}


class SaveError(Exception):
    pass


def _u16(b, o):
    return struct.unpack_from(">H", b, o)[0]


def _pictures_ok(rec, at):
    """count, then per picture: length, width, height, colours, 3 more bytes, colours x 2 bytes, 4 bits per dot."""
    if at + 2 > len(rec):
        return False
    count = _u16(rec, at)
    if not 1 <= count <= 32:
        return False
    at += 2
    for _ in range(count):
        if at + 8 > len(rec):
            return False
        length, w, h, colours = _u16(rec, at), rec[at + 2], rec[at + 3], rec[at + 4]
        dots, end = w * h // 2, at + 2 + length
        if not (w and h and 1 <= colours <= 16) or end > len(rec):
            return False
        gap = end - dots - (at + 8 + 2 * colours)
        if not 0 <= gap <= 4:
            return False
        if any((d & 15) >= colours or (d >> 4) >= colours for d in rec[end - dots:end]):
            return False
        at = end
    return True


def _length(b, o, room):
    """Length of the record at o, or 0 if it can't be one."""
    n = struct.unpack_from(">I", b, o + 0x48)[0]
    return n if b[o:o + 7] == MAGIC and 0x210 <= n <= room else 0


def _sum_ok(rec):
    return sum(rec[:-2]) & 0xFFFF == _u16(rec, len(rec) - 2)


def _name(rec):
    out = ""
    for i in range(0x5E, 0x72, 2):
        if rec[i:i + 2] == b"\0\0":
            break
        out += LETTERS.get(rec[i + 1], "?")
    out = out.strip()
    return out if out and out.count("?") * 2 <= len(out) else ""


def _game_items(b):
    """Every item record of the game itself, by its file name."""
    out, i = {}, b.find(MAGIC, 0, SAVE)
    while i >= 0:
        n = _length(b, i, 0x4000)
        if n:
            out[b[i + 0x34:i + 0x48]] = b[i:i + n]
        i = b.find(MAGIC, i + 1, SAVE)
    return out


def _body(rec):
    """The part of a record that is drawn. What comes before may differ: texts and numbers of the edition it came from."""
    return rec[0x200:-2]


def _problem(b, o, size, kind, game):
    """(problem, how to mend it: copy / remove, sure?) or None."""
    n = _length(b, o, size)
    twin = game.get(b[o + 0x34:o + 0x48]) if b[o:o + 7] == MAGIC else None
    if twin and len(twin) <= size:
        if n != len(twin) or _body(b[o:o + n]) != _body(twin):
            return "it differs from the game's own copy", "copy", True
        return None
    if not n:
        return "it can't be read", "remove", True
    rec = b[o:o + n]
    at = 0x202 + _u16(rec, 0x200) if kind == "accessory" else 0x200
    if not _pictures_ok(rec, at):
        return "its picture can't be read", "remove", True
    if not _sum_ok(rec):
        return "its check number is wrong, so part of it may have changed", "remove", False
    return None


def _count(b, number):
    return b[SAVE + COUNTERS + (number >> 2)] >> (number & 3) * 2 & 3


def check(b):
    """What looks damaged: a list of dicts (id, kind, name, problem, mend, sure, worn), and how many were looked at."""
    if len(b) != FLASH_SIZE or not b.startswith(b"SPII"):
        raise SaveError("That file isn't a Meets save: it has to be exactly 8 MB "
                        "(a save exported from the emulator, a ROM with your pet in it, or game.flash).")
    if set(b[SAVE + PARAMS:SAVE + PARAMS + 0x60]) <= {0, 0xFF}:
        raise SaveError("There is no pet in this file yet, so there is nothing to check.")
    game, found, seen = _game_items(b), [], 0
    worn = b[SAVE + WORN]

    def look(ident, o, size, kind, is_worn):
        p = _problem(b, o, size, kind, game)
        if p:
            name = _name(b[o:o + 0x80]) if b[o:o + 7] == MAGIC else ""
            found.append(dict(id=ident, kind=kind, name=name, problem=p[0], mend=p[1], sure=p[2], worn=is_worn))

    if b[SAVE + ROOM_CHOICE] == 0:
        seen += 1
        look("room", SAVE + ROOM, ROOM_SIZE, "room", True)
    for kind, base, size, slots, first in AREAS:
        for n in range(slots):
            is_worn = kind == "accessory" and worn == n + 1
            if _count(b, first + n) or is_worn:
                seen += 1
                look("%s:%d" % (kind, n), SAVE + base + n * size, size, kind, is_worn)
    return found, seen


def mend(b, ids):
    """New bytes with the chosen problems mended. Only the slots named in ids change."""
    b, todo = bytearray(b), [f for f in check(bytes(b))[0] if f["id"] in ids]
    game = _game_items(bytes(b))
    for f in todo:
        if f["id"] == "room":
            o, size = SAVE + ROOM, ROOM_SIZE
        else:
            kind, n = f["id"].split(":")
            _, base, size, _, first = next(a for a in AREAS if a[0] == kind)
            n = int(n)
            o = SAVE + base + n * size
        if f["mend"] == "copy":
            twin = game[bytes(b[o + 0x34:o + 0x48])]
            b[o:o + len(twin)] = twin
            continue
        b[o:o + size] = b"\xff" * size
        if f["id"] == "room":
            b[SAVE + ROOM_CHOICE] = 8
            continue
        number = first + n
        b[SAVE + COUNTERS + (number >> 2)] &= ~(3 << (number & 3) * 2) & 0xFF
        if f["worn"]:
            b[SAVE + WORN] = 0
    return bytes(b)


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        b = f.read()
    try:
        found, seen = check(b)
    except SaveError as e:
        sys.exit(str(e))
    print("%d looked at, %d with a problem" % (seen, len(found)))
    for f in found:
        print(f)
    if len(sys.argv) == 3 and found:
        with open(sys.argv[2], "wb") as f:
            f.write(mend(b, [x["id"] for x in found]))


if __name__ == "__main__":
    main()
