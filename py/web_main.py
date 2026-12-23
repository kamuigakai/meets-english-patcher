"""Browser entry point (patcher.js): runs tg18_patch on /work/jp.bin
(+ /work/en.bin) and returns (ok, messages)."""
import contextlib
import io
import sys

import hashlib

import tg18_patch

# sha1 of the first 1 MiB (the code) -> version name, for the bug-report button
KNOWN = {
    "2e5752dced10ea2a": "Fairy", "42d108cd78626fb3": "Magic", "05b68a753195b860": "Fantasy",
    "7eef9d94f70e0029": "Pastel", "f797b001529a4ad7": "Sanrio", "fe4fc0e6019ea5d1": "Sweets",
    "f48f0399fb91e64d": "Fairy", "ca9d62a1494a416c": "Magic", "96ad1f93bef557d8": "Wonder Garden",
}


def identify(path):
    try:
        with open(path, "rb") as f:
            return KNOWN.get(hashlib.sha1(f.read(0x100000)).hexdigest()[:16], "Not sure")
    except OSError:
        return "None"


def run(have_en):
    sys.argv = ["tg18_patch.py", "/work/jp.bin", "/work/en.bin" if have_en else "-",
                "/work/out.bin", "/work/out.tpatch"]
    buf = io.StringIO()
    ok = True
    with contextlib.redirect_stdout(buf):
        try:
            tg18_patch.main()
        except SystemExit as e:
            ok = e.code in (None, 0)
            if isinstance(e.code, str):
                print(e.code)
        except Exception as e:  # noqa: BLE001 - shown to the user
            ok = False
            print("Error: %s" % e)
    return (ok, buf.getvalue() + ("\nDone." if ok else "\nNot patched."),
            identify("/work/jp.bin"), identify("/work/en.bin") if have_en else "None")


def omlang(have_en):
    """The language file for the Open Meets app, from the ROM that was just patched: /work/out.omlang."""
    import omlang as om
    read = lambda p: open(p, "rb").read()
    en = read("/work/en.bin") if have_en else None
    data, rep = om.build(read("/work/jp.bin"), read("/work/out.bin"), om.font_sheets(en))
    with open("/work/out.omlang", "wb") as f:
        f.write(data)
    return "%d texts and %d pictures in English." % (rep["entries"], rep["pictures"])


def open_meets_rom():
    """The ROM that was just patched, for the Open Meets app: /work/out_om.bin."""
    import open_meets
    with open("/work/jp.bin", "rb") as f:
        jp = f.read()
    with open("/work/out.bin", "rb") as f:
        patched = f.read()
    data = open_meets.build(jp, patched)
    with open("/work/out_om.bin", "wb") as f:
        f.write(data)
    return "ready. Use it in Open Meets only."


def check_save():
    """Look for damaged items in /work/check.flash: (message, [(id, line, ticked)])."""
    import save_check
    with open("/work/check.flash", "rb") as f:
        b = f.read()
    try:
        found, seen = save_check.check(b)
    except save_check.SaveError as e:
        return str(e), []
    if not found:
        return ("Nothing damaged: the room and all %d items look fine." % seen if b[save_check.SAVE + save_check.ROOM_CHOICE] == 0
                else "Nothing damaged: all %d items look fine." % seen), []
    rows = []
    for f in found:
        what = "The room" if f["kind"] == "room" else "The %s your pet is wearing" % f["kind"] if f["worn"] else "A %s" % f["kind"]
        how = ("repair it from the game's own copy" if f["mend"] == "copy" else
               "go back to the normal room" if f["kind"] == "room" else "take it out")
        rows.append((f["id"], "%s%s: %s. Fix: %s." % (what, " (%s)" % f["name"] if f["name"] else "", f["problem"], how), f["sure"]))
    return "%d of %d may be damaged. Your pet itself is not touched." % (len(found), seen), rows


def mend_save(ids):
    """Mend the chosen ones: /work/check.flash -> /work/mended.flash."""
    import save_check
    with open("/work/check.flash", "rb") as f:
        b = f.read()
    with open("/work/mended.flash", "wb") as f:
        f.write(save_check.mend(b, list(ids)))


def update(have_en):
    """Update a patched ROM or save: patch again (/work/out.bin), then rebuild /work/old.flash
    for it into /work/new.flash (save_update.py)."""
    import save_update
    ok, text, jp_ver, en_ver = run(have_en)
    if not ok:
        return ok, text, jp_ver, en_ver
    try:
        with open("/work/jp.bin", "rb") as f:
            jp = f.read()
        with open("/work/out.bin", "rb") as f:
            patched = f.read()
        with open("/work/old.flash", "rb") as f:
            old = f.read()
        new, msg = save_update.update_save(jp, patched, old)
    except save_update.SaveError as e:
        return False, "Not updated: %s" % e, jp_ver, en_ver
    with open("/work/new.flash", "wb") as f:
        f.write(new)
    return True, msg + "\nDone.", jp_ver, en_ver
