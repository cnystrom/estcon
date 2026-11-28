# Changelog

All notable changes to Esterian Conquest 2.0. Dates are in America/Denver time.

## Unreleased

- Web play: `estcon web` serves the game to browsers (sign-in with player name and PIN, terminal over a WebSocket, idle sign-out, sysop notices by ntfy or e-mail with one notice per new player and per player per day). `estcon webadmin` lists or deletes web sign-ins and sends a test notice. systemd units, a Caddy snippet and install notes in `packaging/web/`. xterm.js is not bundled.
- Game modes: `--mode classic|drop-in` on `new` and `config` (EC2.CFG). Classic, the default, is the original. In drop-in games every open empire is computer-run and a newcomer takes one over (chooses from a list; Enter picks a random one). IMPROVEMENTS 18.
- Scoreboard page uses Webby's paperback scoreboard.css and the site header/menu (no play.css).
- Public scoreboard at `/play/scores/`: game year, next nightly turn, mode, computer difficulty, and each empire's name, who runs it (player, computer, or open), planets and production, ranked the same way as RANKINGS.TXT (planets, then production).
- Drop-in: Enter at the join prompt picks a random computer empire (still confirmed); a player who misses `--idle-turns` nightly turns (default 3) has their empire run by the computer and gets it back on sign-in, unless a newcomer took it.

## 2.0.1 - 2026-11-26

### Fixed
- Unit plurals: the build prompt said "How many Ground Batterys" and "How many Armys".
  It now says "Ground Batteries" and "Armies". All unit plurals now come from one table,
  `formats.UNIT_PLURALS`, which the build, commission and fleet screens use. This is
  also fixed in the lab's v1.5 comparison mode, and `spelling.py` maps it for the
  screen comparisons.

### Documentation
- New manual, `docs/manual.md` and `docs/manual.html`: the player's and sysop's guide,
  following the layout of the v1.5 guides and updated for 2.0. Covers install
  (Windows `run.bat`; `pip install .` on Linux, BSD and macOS), local, door and telnet play, the
  lock file, `--modern-term`, difficulty levels, help and tutorial, sysop messages,
  the turn log and replays, every `estcon` command, and the differences from v1.5.
- New walkthrough, `docs/walkthrough.md` and `docs/walkthrough.html`: a seeded
  two-player sample game. Every screen is captured from the game by
  `tools/walkthrough.py`, which can replay it. The walkthrough now has the
  player bring up the starmap (and other reports) before acting on coordinates
  or other facts, so each fact appears on a real screen first.
- New tools: `tools/capture.py` (scripted sessions), `tools/walkthrough.py`,
  `tools/mkhtml.py` (Markdown to standalone HTML).
- README, IMPROVEMENTS and the Windows `WINDOWS.txt` brought up to date and linked to the manual.

## 2.0.0 - 2026-11-26

First public release. Plays and saves like *Esterian Conquest* v1.5: same rules,
screens and data files, so games move between v1.5 and EC 2.0 in both directions.

### Fixed (compared with v1.5)
- Typos on screens and in reports (conquored, transfered, "seek to safety of",
  "In accordance to", "alien crafts", "1 ground battery .", "reports(s)?",
  "5=show max produx").
- Bombardment reports no longer say the fleet was "lost with all hands" when it
  survived.
- Failed blitz reports no longer say the fleet was "lost with all hands"; they report
  that it pulled back.
- The order screen's arrival estimate (ETA) uses the real movement rules, so it shows
  the year the fleet really arrives.

### Added
- Seeded, logged, replayable maintenance: `EC2TURNS/`, `estcon turns`,
  `estcon maint --replay YEAR`, `--seed`.
- Help details on every menu command, and a seven-page tutorial for new players.
- Messages to the sysop (`S`) and to every empire (`*`); `estcon sysop` to read and
  reply.
- DOOR32.SYS (with socket hand-over on Unix-like systems) and CHAIN.TXT drop files;
  the `EC2.LCK` game lock for multi-node BBSes (one player session at a time);
  `maint --wait`.
- `--modern-term`: UTF-8 box drawing and telnet line editing (off by default).
- Difficulty levels for computer-run empires: classic (v1.5, default), easy, normal,
  hard (`new --difficulty`, `estcon config`, stored in `EC2.CFG`).
- Built-in telnet server and local console play.
- `pip install .` gives an `estcon` command; Windows zip with `run.bat`.
