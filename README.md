# Esterian Conquest 1 (EC1 v2.3.3)

A clean-room re-creation, in Python, of the BBS door game *Esterian Conquest* v1.5.
Author: Chris Nystrom. License: public domain (Unlicense). See `LICENSE`.

Current version: **EC1 v2.3.3** (package 2.3.3; GitHub release assets are still 2.3.1 until the 2.3.3 release is published). Downloads (source `.tar.gz` and Windows `.zip`):
<https://github.com/cnystrom/estcon/releases>

## Documentation

- [Manual](docs/manual.md) ([HTML](docs/manual.html)): the player's guide, the sysop's
  guide (install, running a game, door and telnet play, every command), and what is
  different from v1.5.
- [How to play: a sample game](docs/walkthrough.md) ([HTML](docs/walkthrough.html)):
  a seeded two-player game from the first login to a first battle, with real screens.
- [CHANGELOG.md](CHANGELOG.md): what changed in each release.
- [IMPROVEMENTS.md](IMPROVEMENTS.md): changes from v1.5, done and proposed.
- [FORMATS.md](FORMATS.md): the data file formats and how they were learned.

## Credits

Esterian Conquest 1 is inspired by *Esterian Conquest*, the DOS BBS door game by Bentley C. Griffith
(Griffith International, 1990-1992), with the Player's Guide by Joel B. Cohen. All credit
for the original game design goes to them. Esterian Conquest 1 is an independent, unofficial
re-creation: it contains none of the original's code, files or manuals, and is not
affiliated with or endorsed by the original's authors. "Esterian Conquest" is a trademark
of its owner.

The aim is the v1.5 game exactly: the same rules, the same screens and the same
data files. Game files from the original can be played with EC1 v2.3, and the reverse.
Changes beyond v1.5 are listed in `IMPROVEMENTS.md`; those marked Done are built in.
New features keep any extra data in new files the original ignores (`EC2TURNS/`,
`EC2SYSOP.MSG`, `EC2.LCK`, `EC2.CFG`), so the game files stay compatible.

## How it was made

No original program was decompiled, disassembled or hex-read. The rules come from
the original manuals. The file formats come only from watching the data files the
original writes: one change in play, then a byte diff of the game directory.
`FORMATS.md` lists every experiment and what moved, and the raw diff logs are in
`docs/experiments/`. The scripts that drove the original under DOSBox are in `docs/lab/`.
No original files are in this repository.

## Screen and report wording

EC1 v2.3 uses the original v1.5 wording on screens and in reports, with the original's
spelling mistakes and typos corrected (the list is in `estcon/spelling.py`). The
compatibility checks map these corrections back before comparing, so they count as
intended differences. The same holds for the original's bugs that EC1 v2.3 fixes
(bombardment and failed-blitz reports, the order screen's ETA): see IMPROVEMENTS.md,
items marked Done. The data files stay compatible with v1.5.

The rankings file's title line still reads "EC 2.0: Player Rankings" on purpose
(an on-disk compatibility string; user-facing branding is EC1 v2.3); the
compatibility checks allow for it. The full list of differences from v1.5 (fixes, new
features, and v1.5 features not carried over) is in Part 3 of the [manual](docs/manual.md).

## Requirements

Python 3.11 or newer. Standard library only; nothing to install.

## Install

From a source release (`estcon-2.3.0.tar.gz`) or a clone:

```
tar xzf estcon-2.3.0.tar.gz
cd estcon-2.3.0
python3 -m estcon new games/one --players 4
python3 -m estcon play games/one
```

Or install it as a command with `pip install .` (then use `estcon ...` in place of
`python -m estcon ...`).

On Windows, unzip `estcon-2.3.0-windows.zip`, install Python 3.11 or newer from
python.org (tick "Add python.exe to PATH"), and run `run.bat` (see `WINDOWS.txt`; in the
source tree both are in `packaging/windows/`).

## Use

```
python -m estcon new GAMEDIR [--players 4|9|16|25] [--seed N] [--difficulty LEVEL] [--mode classic|drop-in] [--idle-turns N] [--planet-names on|off|auto] [--classic original|improved]
python -m estcon config GAMEDIR [--difficulty classic|easy|normal|hard] [--mode classic|drop-in] [--idle-turns N] [--planet-names on|off|auto] [--classic original|improved]
python -m estcon play GAMEDIR [--user "CHRIS NYSTROM"] [--plain] [--modern-term]
python -m estcon maint GAMEDIR [--years N] [--seed N] [--no-backup] [--close] [--wait SECONDS]
python -m estcon maint GAMEDIR --replay YEAR [--out DIR]
python -m estcon turns GAMEDIR
python -m estcon sysop GAMEDIR [--to EMPIRE|all --message LINE [--message LINE ...]]
python -m estcon door GAMEDIR DROPFILE [--modern-term]
python -m estcon telnet GAMEDIR [--host H] [--port P] [--modern-term]
python -m estcon web GAMEDIR --state DIR [--host H] [--port P] [--prefix /play] [--idle SECONDS] [--vendor DIR]
```

- `new` writes the game files: PLANETS, PLAYER, FLEETS, BASES, DATABASE, CONQUEST, SETUP, MESSAGES, RESULTS, IPBM and GALAXY.MAP.
- `--mode` (default `classic`, the original rules): `drop-in` makes every open empire computer-run and lets a newcomer take one over mid-game; Enter picks a random one. `--idle-turns` (default 3 in drop-in) is how many missed nightly turns before the computer runs a player's empire (IMPROVEMENTS 18).
- `play` is local console play. `--plain` turns ANSI colour off.
- `maint` runs the yearly turn (the original's ECMAINT). It copies `*.DAT` to `*.SAV` first and writes `RANKINGS.TXT`. `--close` is ECMAINT /C.
- `door` reads the drop file the BBS writes (DOOR32.SYS, DOOR.SYS, CHAIN.TXT or DORINFOx.DEF; give the file or the node directory) for the user's name, ANSI choice, time left and node, then plays over stdin/stdout.
- `telnet` serves the game on a TCP port.
- `web` serves the game to web browsers: a sign-in page (player name and PIN) and a terminal (xterm.js) on a WebSocket running the same session as telnet. It can notify the sysop (ntfy push or e-mail) when a player joins or first plays each day. Install notes: `packaging/web/INSTALL.md`.

### Logged, replayable turns

Every `maint` run draws a seed (or uses `--seed`), copies the data files as they were
before the turn to `EC2TURNS/<year>/` and appends a line to `EC2TURNS/MAINT.LOG`
(seed, time, version and a SHA-256 of each file). `estcon turns GAMEDIR` lists the
runs. `estcon maint GAMEDIR --replay 3005` reruns the turn that started in 3005 from
the saved copies with the same seed, in a scratch directory (or `--out DIR`), and checks
that the result matches what the game directory holds now. A sysop can use it to settle
a disputed result.

### Help and tutorial

On any menu, `H` shows the menu as before and then asks "Details on which command?".
Type a command letter for a paragraph on what it does, `?` for the tutorial, or Enter
to go back. New players also get `T>utorial for new players` on the first menu: seven short pages
on the goal, points and taxes, building, fleets and orders, the map, war, and what to
do each turn.

### Messages to the sysop and to every empire

When the message menu asks for an empire ID, `S` writes to the sysop and `*` writes to
every joined empire at once. Messages to the sysop go to `EC2SYSOP.MSG`, a plain text
file; the sysop reads it with `estcon sysop GAMEDIR`. The sysop answers one empire or
all of them with `estcon sysop GAMEDIR --to 3 --message "..."` (or `--to all`); these
arrive like any other message, from "the Sysop".

### Multi-node play and locking

The game directory is guarded by a lock file, `EC2.LCK` (an OS file lock, so it is
released if a node crashes). Any number of players can be in a game at once: each
command holds the lock only for a moment, re-reads the game and merges its orders
into the files, so nobody's orders are lost. `maint` holds the lock for the whole
turn; `--wait SECONDS` makes it wait if the lock is busy. Several nodes can therefore
share one game safely, with simultaneous play. DOOR32.SYS is read for the node number; when it passes a socket
(comm type 2) EC1 v2.3 talks on that socket directly (POSIX only; on Windows use the
BBS's stdio redirection).

### Modern terminals (`--modern-term`, default off)

Off, EC1 v2.3 sends CP437 exactly as the original. With `--modern-term` on `play`,
`door` or `telnet`, the output is UTF-8 and the starmap and rules use box-drawing
characters. Over telnet it also turns on line editing: Backspace/Delete, left/right
arrows, Home/End, Ctrl-A/Ctrl-E, Ctrl-U and up/down history. It does not depend on
any other option.

### Computer-run empires (`--difficulty`, default classic)

The sysop sets how autopilot and rogue empires play, with `estcon new ... --difficulty`
or later with `estcon config GAMEDIR --difficulty LEVEL`:

- `classic` (default): exactly the original's random builds; they only defend home. The weakest.
- `easy`: also settles one nearby free world at a time.
- `normal`: settles further and in parallel, scouts unknown worlds, buys colony and scout ships, taxes for growth.
- `hard`: settles anywhere, declares war on every empire (rogues only; an autopilot keeps its owner's enemies), builds troop ships and invades enemy worlds it can beat.

The setting is kept in `EC2.CFG`. Without that file the game is classic.

Planet names (`--planet-names on|off|auto`, default `auto`): computer empires name the worlds they colonize or conquer from a list that fits their empire's name (no name twice in a game), and players rename their own worlds with `N` on the PLANET menu. `auto` is on at easy, normal and hard. At `--difficulty classic`, `--classic original|improved` picks the BBS original (the default, and any existing classic game) or the improved game with naming; `estcon config` shows `classic: original` or `classic: improved` (IMPROVEMENTS 24).

## Tests

```
python -m unittest discover -s tests
```

## Rebuilding the docs

```
python3 tools/walkthrough.py                                  # replays the sample game
python3 tools/mkhtml.py docs/manual.md docs/walkthrough.md    # needs: pip install markdown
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
- `estcon/lock.py`: the game lock. `estcon/turnlog.py`: turn log and replay.
- `estcon/sysop.py`: sysop messages. `estcon/helptext.py`: menu help and tutorial.
- `estcon/config.py`, `estcon/ai.py`: sysop options and the computer players above classic.
- `estcon/spelling.py`, `estcon/compat.py`: typo table and the lab-only v1.5 switch.
- `packaging/windows/`: `run.bat` and `WINDOWS.txt` for the Windows zip.
- `docs/`: the manual, the walkthrough, screenshots (`shots/`), the experiment logs and lab scripts.
- `tools/`: `walkthrough.py` (plays the sample game and writes `docs/walkthrough.md`),
  `capture.py` (scripted sessions), `mkhtml.py` (Markdown to HTML; needs `pip install markdown`),
  `shots.py`/`ansishot.py` (screenshots).

Rules sit in `rules.py`/`maint.py`, and screens sit in `game.py`/`term.py`.

## Status

Version 2.3.3. Movement, combat, invasion, bombardment, scouting, salvage and computer
play are fitted to the original's observed behaviour, and its data files load in EC1 v2.3
and the reverse. What is still not matched (mostly the original's exact random
distributions) is listed under "Not yet matched" in `FORMATS.md`.

## Planned later work

- Single-file builds (PyInstaller) for sysops without Python.
