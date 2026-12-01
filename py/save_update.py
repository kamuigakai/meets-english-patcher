"""Carry a Meets save (game.flash) over to a newer version of the English patch.

    python -I tools/save_update.py <jp.bin> <en_on.bin|-> <old game.flash> <new game.flash> [new_english.bin]

A game.flash is the toy's whole 8 MiB flash: the game's code and text (with
the patch the save was made under) plus the pet's data. Emulators only load a
game.flash whose code matches the ROM in use, so after re-patching an old save
is refused. The game never writes below PATCH_FIXED_END (code, data and the
free space the patch uses), so that part is rebuilt from the new patched ROM
and everything above it (the pet) is kept. Only when the save clearly comes
from this ROM (>= 90% of its code area equals the plain Japanese ROM: a patch
changes far less); a save from another ROM is refused.

Same rule as the Eggtomo engine (native/src/engine.rs, load_save_flash).
"""
import os
import sys

FLASH_SIZE = 0x800000
CODE_CHECK_LEN = 0x1E0000   # what the emulators compare (tg18::CODE_CHECK_LEN)
PATCH_FIXED_END = 0x570000  # the game never writes below this


class SaveError(Exception):
    pass


def update_save(jp, patched, flash):
    """New game.flash bytes for `patched` (the new _english.bin), keeping the
    pet from `flash` (the old game.flash). jp = the plain Japanese ROM.
    Returns (new_flash, message). Raises SaveError when it can't be done."""
    n = CODE_CHECK_LEN

    def same(x):  # bytes of the code area equal to the plain ROM
        return sum(1 for a, b in zip(x[:n], jp[:n]) if a == b)

    if len(jp) != FLASH_SIZE or not jp.startswith(b"SPII"):
        raise SaveError("The Japanese ROM isn't an 8 MB Meets dump.")
    if len(patched) != FLASH_SIZE or same(patched) * 10 < n * 9:
        raise SaveError("The patched ROM doesn't belong to this Japanese ROM.")
    if len(flash) != FLASH_SIZE or not flash.startswith(b"SPII"):
        raise SaveError("That file isn't a Meets ROM or save: both are exactly 8 MB "
                        "(pick your patched ROM or game.flash, not game.flash.json or autosave.t18s).")
    s = same(flash)
    if s * 10 < n * 9:
        raise SaveError("That ROM or save is from a different game version (only %d%% of its code matches this Japanese ROM). "
                        "Pick the Japanese ROM you first patched for this save." % (s * 100 // n))
    if flash[:PATCH_FIXED_END] == patched[:PATCH_FIXED_END]:
        msg = "It already has this patch version: nothing needed changing."
    elif flash[:n] == jp[:n]:
        msg = "It was the unpatched Japanese game: it now has the English patch (the pet is kept)."
    else:
        msg = "Updated to this patch version (your pet is kept)."
    return patched[:PATCH_FIXED_END] + flash[PATCH_FIXED_END:], msg


def build_patched(jp_path, en_path, out_path):
    """Run the patcher (tools/tg18_patch.py) into out_path; en_path None = no English dump."""
    import contextlib
    import io
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tg18_patch
    argv, sys.argv = sys.argv, ["tg18_patch.py", jp_path, en_path or "-", out_path]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            tg18_patch.main()
    finally:
        sys.argv = argv


def main():
    if len(sys.argv) not in (5, 6):
        sys.exit(__doc__)
    jp_path, en_path, old_path, new_path = sys.argv[1:5]
    out_bin = sys.argv[5] if len(sys.argv) > 5 else new_path + ".rom.tmp"
    build_patched(jp_path, None if en_path == "-" else en_path, out_bin)
    try:
        new, msg = update_save(open(jp_path, "rb").read(), open(out_bin, "rb").read(), open(old_path, "rb").read())
    except SaveError as e:
        sys.exit("Not updated: %s" % e)
    finally:
        if len(sys.argv) == 5:
            os.remove(out_bin)
    open(new_path, "wb").write(new)
    print(msg)
    print("new save:", new_path)


if __name__ == "__main__":
    main()
