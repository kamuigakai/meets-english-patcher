# Tamagotchi Meets English Patcher

An unofficial fan translation of the six Japanese Tamagotchi Meets versions
(Fairy, Magic, Fantasy, Pastel, Sanrio, Sweets) into English.

**Use it in your browser:** open the site, pick your own Japanese ROM dump
(and, optionally, an English Tamagotchi On dump), press Patch. The patching runs
entirely in your browser tab; your files are never uploaded.

> **Not tested on a real toy.** The patch is made and tested for emulators only.
> Writing any modified firmware to a real Tamagotchi can stop it working (it may
> not start again). If you try it anyway: keep a backup of your original dump,
> and it is entirely at your own risk.

## What you get
- `<your rom>_english.bin`: the patched ROM, for emulators.
- `<your rom>.tpatch`: the same patch for the Eggtomo emulator app (coming later;
  put it next to the original Japanese ROM, with the same name).
- `<your rom>_open_meets.bin` (press **Make the Open Meets ROM** after patching): the
  patched ROM for the Open Meets Android app, which only takes ROMs it recognises.
  16 bytes of unused leftover text are changed so it has the original's fingerprint.
  Use it in Open Meets only, for a version you haven't added there yet: the app keeps
  whichever ROM of a version came first. Names can be typed in English.
- `<your rom>.omlang` (press **Make the Open Meets language file** after patching): English
  for a version that is already in Open Meets. Give the app your
  original Japanese ROM, import this file under *Chinese translation > Import Chinese
  patch*, then close and reopen the app. It holds one language file at a time, so import
  again when you switch versions. Typing names stays in Japanese letters there.
  The file is made from your own ROM: keep it for yourself, like the ROM.

## Updating a patched ROM or save (keeps your pet)
Don't patch an already patched ROM again: it is refused. The page's **Update a
patched ROM or save** card swaps in the newest translation and keeps the pet. Give it
your **original Japanese dump** (and the same English dump choice as before) and either

- **an already patched ROM with a pet in it** (8 MB, for example read back from a
  toy): you get `<your rom>_updated.bin`, the whole game with the new translation
  and the same pet. Tested as files only: writing it to a real toy is untested; or
- **an emulator save** (`game.flash`, which holds a copy of the whole game, so
  emulators refuse it after you patch again): you get a new `game.flash` and the
  patched ROM that goes with it.

A pet in a Japanese dump you never patched is fine: patching keeps the save in it.

For an emulator save:

1. Back up your save folder first, and close the emulator normally while it
   still runs the old patched ROM (so the pet is put away into `game.flash`).
2. Put the new `_english.bin` in place of the old one, with the same file name.
3. In the save folder: replace `game.flash`, keep `game.flash.json` (the
   clock), delete `autosave.t18s` (a snapshot of the old game; it can't be
   updated). Old save slots (`slot1-3.t18s`) won't load either.

A save from a different ROM is refused. Works with tg18-emu-win (the
nijiiro-egg Meets/On emulator for Windows) and the Eggtomo app (coming later);
other emulators may store saves differently and aren't supported.

## Checking a save for damage
The page's **Check my save** card looks through the 8 MB file a pet lives in (a save
exported from Paramix Studio's T18Emu, a ROM with a pet in it, or `game.flash`) for a
damaged room, accessory, food or item. Such an item can turn the screen green, blue or
black, or draw a block over the pet's head. Items the game itself has are repaired from
its own copy; downloads and gifts are taken out. Only the items you tick are changed,
and you get a new file. Tested in an emulator only.

## Coming later
- A **Meets combo patcher**: all of your own Meets dumps into one ROM, with every
  version's characters, items and minigames together.
- **Eggtomo**, an emulator app that will also run the Tamagotchi Smart.

Both are in progress, no dates yet.

## With or without an English dump
- **With** an English Tamagotchi On dump, the patch copies the official English
  font and the official English pictures from it. Fairy and Magic give the
  same result with every picture; Wonder Garden works but lacks 12 of them
  (those 12 stay in Japanese).
- **Without** one, it uses its own font and redrawn pictures.

## What's in this repository
Only the patcher and our own work: the translation (English only, keyed by
a fingerprint of the game's text), tables of picture fingerprints, and our
hand-drawn picture fixes. **No ROM data, fonts, pictures or text from the
games.** You need your own dumps.

The browser version loads Python (Pyodide) from the jsDelivr CDN.

## Made with AI assistance
The patcher code and the translation drafts were written with the help of an AI
assistant, then checked and corrected by hand (in emulators). Please report anything
that reads wrong.

## Not affiliated
Tamagotchi is a trademark of Bandai. This project is not made, endorsed or
supported by Bandai.

## Licence
The patcher, the translation and our hand-drawn pictures are licensed under
**Creative Commons Attribution-NonCommercial-ShareAlike 4.0** (see `LICENSE`):
you may share and change them, crediting this project, not for money, and
changed versions must use the same licence.

**Additional permission:** you may sell physical Tamagotchi toys that you have
patched yourself. You may not sell, or charge for, the patcher, the patch, or
any patched ROM or save files.

Patched ROMs still contain the game itself, which belongs to Bandai: never
share them, whatever this licence says.
