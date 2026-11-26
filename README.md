# Esterian Conquest 2.0 (EC 2.0)

A clean-room re-creation, in Python, of the BBS door game *Esterian Conquest* v1.5.
Author: Chris Nystrom. License: public domain (Unlicense). See `LICENSE`.

The aim is the v1.5 game exactly: the same rules, the same screens and the same
data files. Game files from the original can be played with EC 2.0, and the reverse.
Ideas for changes are kept in `IMPROVEMENTS.md` and are not built in.

## How it was made

No original program was decompiled, disassembled or hex-read. The rules come from
the original manuals. The file formats come only from watching the data files the
original writes: one change in play, then a byte diff of the game directory.
`FORMATS.md` lists every experiment and what moved, and the raw diff logs are in
`docs/experiments/`. The scripts that drove the original under DOSBox are in `docs/lab/`.
No original files are in this repository.

## Screen and report wording

EC 2.0 uses the original v1.5 wording on screens and in reports, with the original's
spelling mistakes and typos corrected (the list is in `estcon/spelling.py`). The
compatibility checks map these corrections back before comparing, so they count as
intended differences. The same holds for the original's bugs that EC 2.0 fixes
(bombardment and failed-blitz reports, the order screen's ETA): see IMPROVEMENTS.md,
items marked Done. The data files stay compatible with v1.5.

The rankings file's title line reads "EC 2.0: Player Rankings" on purpose. It is the one
deliberate difference from the original's output, and the compatibility checks allow for it.

## Requirements

Python 3.11 or newer. Standard library only.

## Use

```
python -m estcon new GAMEDIR [--players 4|9|16|25] [--seed N]
python -m estcon play GAMEDIR [--user "CHRIS NYSTROM"] [--plain]
python -m estcon maint GAMEDIR [--years N] [--seed N] [--no-backup]
python -m estcon door GAMEDIR DROPFILE        # BBS door over stdio (DOOR.SYS or DORINFOx.DEF)
python -m estcon telnet GAMEDIR [--host H] [--port P]
```

- `new` writes the game files: PLANETS, PLAYER, FLEETS, BASES, DATABASE, CONQUEST, SETUP, MESSAGES, RESULTS, IPBM and GALAXY.MAP.
- `play` is local console play. `--plain` turns ANSI colour off.
- `maint` runs the yearly turn (the original's ECMAINT). It copies `*.DAT` to `*.SAV` first and writes `RANKINGS.TXT`.
- `door` reads the drop file the BBS writes, for the user's name, ANSI choice and time left, then plays over stdin/stdout.
- `telnet` serves the game on a TCP port, one player per game at a time.

## Tests

```
python -m unittest discover -s tests
```

## Layout

- `estcon/real48.py`: Turbo Pascal 6-byte reals.
- `estcon/formats.py`: record layouts of every data file.
- `estcon/state.py`: load/save, new game, lists, intel.
- `estcon/rules.py`: costs, speeds, missions, economy.
- `estcon/maint.py`: the yearly turn.
- `estcon/term.py`: terminal I/O with type-ahead (console, door and telnet).
- `estcon/game.py`: the player program's menus.
- `estcon/doors.py`, `estcon/telnet.py`: door and telnet modes.

Rules sit in `rules.py`/`maint.py`, and screens sit in `game.py`/`term.py`.

## Status

This is an alpha checkpoint. Gaps against v1.5 are listed under "Not yet matched" in
`FORMATS.md`. In short: fleet movement timing, combat, invasion, bombing and detection
are still our own model, not yet fitted to the original.

## Planned later work

- More drop-file types (DOOR32.SYS, CHAIN.TXT) and multi-node play.
- Single-file builds (PyInstaller) for DOS-less sysops.
