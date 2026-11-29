"""English for images with Japanese text, made from the user's own JP image
at build time (no Bandai art in the patch): a recipe clears the text area
with a background colour and writes English with a font's glyphs, in the
image's own palette; an overlay pastes a small picture we drew (PNG, colours
matched to the image's palette, transparent = keep).

Recipe file (translations/sanrio_image_recipes.json):
  { "<jp offset hex>": {"when": "always" | "no_en", "note": "...",
      "ops": [ {"clear": [x, y, w, h], "index": i},
               ("index": "auto" = the area's most common colour)
               {"text": "LINE/LINE", "box": [x, y, w, h], "index": i,
                "outline": j (optional), "font": "big"|"small", "align": "center"|"left",
                "adv": letter spacing in px (optional, default = the font's)},
               {"erase": [x, y, w, h], "index": i or [i, ...], "from_row": r | "with": i
                | "fill": "grid" (text over a grid/checkerboard: lines and cells rebuilt)},
               {"line": [x0, y0, x1, y1], "index": i, "width": px},
               {"overlay": "file.png", "at": [x, y]} ] } }
"always" = no official English exists (Sanrio-only), "no_en" = only when no
English dump is given (otherwise the official image is used).
Image format: palette u16 BE RGB565 at +8, then 4 bpp LOW nibble first for
<= 16 colours (checked in the game 2026-11-27: high-first scrambles drawn
text), else 8 bpp.
"""
import json
import os

MAGIC = bytes([1, 0xFF, 7, 0xE0])


def read(rom, off):
    w, h, n = rom[off], rom[off + 1], rom[off + 2]
    assert rom[off + 4:off + 8] == MAGIC, hex(off)
    pal = [int.from_bytes(rom[off + 8 + 2 * i:off + 10 + 2 * i], "big") for i in range(n)]
    bits = 4 if n <= 16 else 8
    row = (w * bits + 7) // 8
    p = off + 8 + 2 * n
    px = []
    for y in range(h):
        r = rom[p + y * row:p + (y + 1) * row]
        px.append([(r[x // 2] & 15 if x % 2 == 0 else r[x // 2] >> 4) if bits == 4 else r[x] for x in range(w)])
    return {"w": w, "h": h, "n": n, "pal": pal, "px": px, "bits": bits, "row": row, "data": p}


def write(rom, off, img):
    p, row = img["data"], img["row"]
    for y in range(img["h"]):
        out = bytearray(row)
        for x, v in enumerate(img["px"][y]):
            if img["bits"] == 4:
                out[x // 2] |= v if x % 2 == 0 else (v << 4)
            else:
                out[x] = v
        rom[p + y * row:p + (y + 1) * row] = out


def rgb(v):
    r, g, b = (v >> 11) & 31, (v >> 5) & 63, v & 31
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


def glyph_rows(cell, w, h):
    """Font cell (4 bpp, LOW nibble first) -> rows of 0/1."""
    bpr = (w + 1) // 2
    return [[(cell[y * bpr + x // 2] >> (4 if x & 1 else 0)) & 15 != 0 for x in range(w)] for y in range(h)]


class Font:
    """Glyphs by character from the sheets build_text_patch uses."""

    def __init__(self, latin, digits, punct, w, h, advance, punct_cells):
        self.g, self.w, self.h, self.adv = {}, w, h, advance
        for i, c in enumerate(latin):
            self.g[chr(65 + i)] = glyph_rows(c, w, h)
        for i, c in enumerate(digits):
            self.g[str(i)] = glyph_rows(c, w, h)
        for ch, cell in punct_cells.items():
            if cell < len(punct):
                self.g[ch] = glyph_rows(punct[cell], w, h)

    def ink_rows(self):
        """Rows that hold ink in any letter (to centre text vertically)."""
        rows = [y for g in self.g.values() for y in range(self.h) if any(g[y])]
        return min(rows), max(rows)


def draw_text(img, font, text, box, index, outline=None, align="center", vertical=False, adv=None):
    if vertical:
        # one letter per line (for vertical banners)
        text = "/".join(ch for ch in text.replace("/", ""))
    colours, k = index, 0
    if isinstance(index, list):
        index = index[0]
    lines = text.split("/")
    adv = adv or font.adv  # "adv" in a text op = tighter letter spacing for narrow boards
    top, bot = font.ink_rows()
    lh = bot - top + 1 + 2
    x0, y0, bw, bh = box
    y = y0 + (bh - (lh * len(lines) - 2)) // 2 - top
    for line in lines:
        width = len(line) * adv - (adv - font.w + 1)
        x = x0 + (bw - width) // 2 if align == "center" else x0
        for ch in line.upper():
            g = font.g.get(ch)
            if isinstance(colours, list) and ch != " ":
                index = colours[k % len(colours)]  # a list of colours cycles per letter
                k += 1
            if g:
                for gy in range(font.h):
                    for gx in range(font.w):
                        if g[gy][gx]:
                            if outline is not None:
                                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                                    put(img, x + gx + dx, y + gy + dy, outline, only_if_not=index)
                            put(img, x + gx, y + gy, index)
            x += adv
        y += lh


def put(img, x, y, v, only_if_not=None):
    if 0 <= x < img["w"] and 0 <= y < img["h"]:
        if only_if_not is not None and img["px"][y][x] == only_if_not:
            return
        img["px"][y][x] = v


def backup_fonts():
    """The backup font as Font objects (for previews / builds without EN)."""
    import backup_font
    from build_text_patch import PUNCT_CELLS
    lb, db, pb, ls, ds, ps = backup_font.sheets()
    return {"big": Font(lb, db, pb, 10, 14, 10, PUNCT_CELLS), "small": Font(ls, ds, ps, 8, 9, 9, PUNCT_CELLS)}


def apply_one(rom, orig, key, r, base, fonts=None, off=None):
    from PIL import Image
    fonts = fonts or backup_fonts()
    off = int(key, 16) if off is None else off
    img = read(orig, off)
    shift = next((op["px_shift"] for op in r.get("ops", []) if "px_shift" in op), 0)  # an op of its own (the release keeps ops whole)
    if shift:
        # the game draws this image from pixel data that starts 'px_shift' pixels before where the
        # header says (e.g. the LINK menu 'meets' logo: drawn 4 px early, the last 4 columns of
        # each row showing at the start of the next): ops work on the picture as the game shows it
        w, flat = img["w"], [v for row in img["px"] for v in row]
        shown = [0] * shift + flat[:-shift]
        img["px"] = [shown[y * w:(y + 1) * w] for y in range(img["h"])]
    art = os.path.join(base, "sanrio_art", "%s.png" % key)
    if r.get("art", True) is not None and r.get("art_at") and os.path.exists(art):
        # a hand-polished overlay (tools/export_overlays.py): its own pixels
        # only, palette indices as drawn (transparent = keep)
        ov = Image.open(art)
        tr = ov.info.get("transparency")
        ax, ay = r["art_at"]
        for yy in range(ov.height):
            for xx in range(ov.width):
                v = ov.getpixel((xx, yy))
                if v != tr and v < img["n"]:
                    put(img, ax + xx, ay + yy, v)
        write(rom, off, img)
        return
    for op in r["ops"]:
        if "clear" in op:
            x, y, w, h = op["clear"]
            v = op["index"]
            if v == "auto":  # the area's most common colour (the board behind the text)
                from collections import Counter
                v = Counter(img["px"][yy][xx] for yy in range(y, min(y + h, img["h"]))
                            for xx in range(x, min(x + w, img["w"]))).most_common(1)[0][0]
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    put(img, xx, yy, v)
        elif "erase" in op:
            # remove only the text colours, filling each pixel from the same
            # column of a clean row (keeps patterned backgrounds)
            x, y, w, h = op["erase"]
            ids = op["index"] if isinstance(op["index"], list) else [op["index"]]
            src = op.get("from_row", 0)
            if op.get("fill") == "grid":
                # text over a grid / checkerboard: rows and columns that are (nearly) one colour
                # outside the text (within the erase box) are grid lines and give that colour; any
                # other text pixel takes the nearest clean pixel of its own cell (searching
                # up/down/left/right, not across lines)
                from collections import Counter
                W, H = img["w"], img["h"]
                mask = {(xx, yy) for yy in range(max(y, 0), min(y + h, H))
                        for xx in range(max(x, 0), min(x + w, W)) if img["px"][yy][xx] in ids}

                def line(cells):
                    c = Counter(img["px"][b][a] for a, b in cells if (a, b) not in mask)
                    if c:
                        v, n = c.most_common(1)[0]
                        if n >= 0.85 * sum(c.values()):
                            return v
                    return None
                lrow = {yy: line([(xx, yy) for xx in range(max(x, 0), min(x + w, W))]) for yy in range(H)}
                lcol = {xx: line([(xx, yy) for yy in range(max(y, 0), min(y + h, H))]) for xx in range(W)}
                new = {}
                for xx, yy in mask:
                    if lrow[yy] is not None:
                        new[xx, yy] = lrow[yy]
                        continue
                    if lcol[xx] is not None:
                        new[xx, yy] = lcol[xx]
                        continue
                    best = None
                    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                        k = 1
                        while 0 <= xx + k * dx < W and 0 <= yy + k * dy < H:
                            a, b = xx + k * dx, yy + k * dy
                            if lrow[b] is not None or lcol[a] is not None:
                                break
                            if (a, b) not in mask:
                                if best is None or k < best[0]:
                                    best = (k, img["px"][b][a])
                                break
                            k += 1
                    if best:
                        new[xx, yy] = best[1]
                for (xx, yy), v in new.items():
                    img["px"][yy][xx] = v
                continue
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    if 0 <= xx < img["w"] and 0 <= yy < img["h"] and img["px"][yy][xx] in ids:
                        img["px"][yy][xx] = op["with"] if "with" in op else img["px"][src][xx]
        elif "text" in op:
            draw_text(img, fonts[op.get("font", "small")], op["text"], op["box"], op["index"],
                      op.get("outline"), op.get("align", "center"), op.get("vertical", False), op.get("adv"))
        elif "line" in op:
            # a straight line of "width" px (the font has no '/': date slash)
            x0, y0, x1, y1 = op["line"]
            n = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(n + 1):
                x = round(x0 + (x1 - x0) * i / n)
                y = round(y0 + (y1 - y0) * i / n)
                for d in range(op.get("width", 1)):
                    put(img, x + d, y, op["index"])
        elif "overlay" in op:
            ov = Image.open(os.path.join(base, op["overlay"])).convert("RGBA")
            pal = [rgb(v) for v in img["pal"]]
            ax, ay = op["at"]
            for yy in range(ov.height):
                for xx in range(ov.width):
                    c = ov.getpixel((xx, yy))
                    if c[3] < 128:
                        continue
                    i = min(range(len(pal)), key=lambda k: sum((pal[k][j] - c[j]) ** 2 for j in range(3)))
                    put(img, ax + xx, ay + yy, i)
    if shift:
        w, shown = img["w"], [v for row in img["px"] for v in row]
        flat = shown[shift:] + [0] * shift
        img["px"] = [flat[y * w:(y + 1) * w] for y in range(img["h"])]
    write(rom, off, img)


def apply(rom, orig, recipes_path, fonts, have_en):
    """Run the recipes on rom (in place). fonts = {"big": Font, "small": Font}."""
    rec = json.load(open(recipes_path, encoding="utf-8"))
    base = os.path.dirname(recipes_path)
    done = 0
    for key, r in rec.items():
        if key.startswith("_") or (r.get("when") == "no_en" and have_en):
            continue
        apply_one(rom, orig, key, r, base, fonts)
        done += 1
    return done


def scan_all(d):
    """build_text_patch.scan_images plus the images it steps over: with an odd colour count an
    image's last 2 bytes are the next image's header (the game hall result banners 'やったね!',
    'まだまだ〜', EN 'READY…'), so the next image starts 2 bytes before the computed end.
    Sorted (offset, bytes, room); room = bytes that can be written without touching the next
    image's header."""
    from build_text_patch import scan_images
    out = {o: b for o, b in scan_images(d)}
    todo = list(out)
    while todo:
        o = todo.pop()
        s = o + len(out[o]) - 2
        if s not in out and d[s + 4:s + 8] == MAGIC and d[s + 3] == 0 and d[s] and d[s + 1] and d[s + 2]:
            w, h, n = d[s], d[s + 1], d[s + 2]
            out[s] = bytes(d[s:s + 8 + 2 * n + ((w * (4 if n <= 16 else 8) + 7) // 8) * h])
            todo.append(s)
    offs = sorted(out)
    res = []
    for i, o in enumerate(offs):
        nxt = offs[i + 1] if i + 1 < len(offs) else o + len(out[o])
        res.append((o, out[o], min(len(out[o]), nxt - o)))
    return res


def apply_by_md5(rom, orig, recipes_path, fonts, have_en, force=()):
    """Like apply(), for any ROM: each recipe runs on every image whose bytes
    match its jp_md5 (the same image sits at other offsets in other versions)."""
    import hashlib
    rec = json.load(open(recipes_path, encoding="utf-8"))
    base = os.path.dirname(recipes_path)
    at = {}
    for o, b, room in scan_all(orig):
        at.setdefault(hashlib.md5(b).hexdigest(), []).append((o, len(b), room))
    done = 0
    for key, r in rec.items():
        if key.startswith("_") or (r.get("when") == "no_en" and have_en and r.get("jp_md5") not in force):
            continue
        for off, ln, room in at.get(r.get("jp_md5"), []):
            # an image whose last 2 bytes are the next image's header: keep those 2 bytes as they are
            keep = bytes(rom[off + room:off + ln])
            apply_one(rom, orig, key, r, base, fonts, off)
            rom[off + room:off + ln] = keep
            done += 1
    return done
