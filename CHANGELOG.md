# Changelog

All notable changes to Esterian Conquest 2.0. Dates are in America/Denver time.

## Unreleased

## 2.3.6 - 2026-12-30

- **Windows console colours.** Local play now turns on colour support in the Windows console and restores the previous console mode on exit. If colour support cannot be turned on, the game starts without colours.
- **Windows turn-in-progress message.** A player opening a game while a turn is running now sees who is using the game.
- **Modern terminal output on Windows.** Local play with --modern-term now writes UTF-8 when its output is redirected.
- **Installation instructions.** WINDOWS.txt, README.md and the manual no longer name outdated download files.
- **Tests on Windows.** Fixed seven tests that failed because of differences between Windows and Linux.

**Known issue:** In the classic Windows console, starting with --plain and then pressing A still shows raw color codes.

No gameplay changes.

## 2.3.5 - 2026-12-30

- **Optional public events file.** A sysop can have the game write a small file after each year listing worlds that changed hands, new wars, the largest fleet battle, and fallen homeworlds and starbases. It includes no fleet sizes or locations and is off by default.
- **Fixed fleet and starbase lists.** The game now keeps track of the last fleet and the last starbase in each empire's list whenever one is added or removed. This applies to both classic and improved modes, and existing saves still work.

## 2.3.4 - 2026-12-28

### Fixed
- **Join and Rendezvous fleets merge in the turn they meet.** A Join fleet whose byte 34 was 1 (left over from an earlier order into a system) only counted as arrived after going on to the sector centre and into orbit, so it could end the year in the host fleet's sector without merging. A joiner that reached the sector where the host had been, after the host moved on, was marked finished and stopped chasing the host for the rest of the year. A Rendezvous fleet that arrived first cleared its mission, so fleets arriving later, in the same year or in later years, never merged with it, and byte 34 = 1 likewise delayed its arrival until orbit. After each stardate's movement, a Join fleet in the same sector as its host now merges with it, and Rendezvous fleets in their rendezvous sector merge into the lowest-numbered one. A Rendezvous fleet that arrives alone keeps its Rendezvous mission at speed 0 and waits, so fleets arriving later merge with it; giving it new orders ends the wait. Both classic and improved games.
- **Blitz against a world with no ground batteries no longer destroys escorts or transports.** A blitz on a world defended only by armies destroyed every escort and 55-70% of the troop transports, with the armies killed inside them; those losses were fitted to a world that had batteries. With no batteries, only the landed armies fight: every escort and transport survives, whether the blitz is won or lost, and a failed blitz kills all the landed armies and leaves the transports empty, as the original v1.5 maintenance program does. The report no longer says "and 0 ground batteries". Worlds with ground batteries keep the previous behaviour. Both classic and improved games.

## 2.3.3 - 2026-12-28

### Fixed
- **Whole-number values round down.** Displayed production, stored points, efficiency, and similar whole-number values now use floor instead of nearest rounding, in both classic and improved games. Stored decimal precision, salvage ceilings, and ETA ceilings are unchanged.
- **Conquered worlds wait two full turns before they can build.** A newly conquered world keeps a countdown and cannot build during the capture year or the next two turns; building is allowed on the third turn after capture. Queued builds during that wait are discarded without charge. Worlds conquered by an earlier version, which had no countdown, get the same delay.
- **Join orders accept host fleet IDs above 255.** Host fleet IDs up to 999 are kept in `EC2JOINS.JSON`, while IDs up to 255 stay in the fleet record. Invalid host IDs are rejected before confirmation. An unexpected command error is logged, unsaved changes are discarded, and the player returns to the main menu instead of losing the session. WebSocket disconnect reasons are logged.
- **ETAC fleets no longer keep speed 6 after a join.** An immediate join merge recomputes the host fleet's maximum speed and caps its current speed. Fleets already saved above their maximum speed are corrected at the start of the turn and when orders are entered.
- **Fleet-order ETAs match the speed and destination actually used.** A group order shows the longest ETA across the selected fleets at the speed that will be used, and recalculates after a custom speed. The standalone ETA calculator asks whether to enter a system when the target sector has a planet, and labels sector-edge and system-entry estimates so they agree with fleet orders.
- **A blockade stops bombardment, invasion, and blitz until it is cleared.** Before an arriving fleet bombards, invades, or blitzes, every hostile guarding fleet in orbit fights it. The landing happens only if the attacker survives and no blocking guard remains, including when a guard is damaged but still there. Blitz no longer slips past.

### Changed
- **Improved-mode ETA calculator defaults to the fleet's destination.** When the calculator is opened for a fleet that already has orders, the X and Y prompts default to that destination. For a Join mission they default to the host fleet's current position if that fleet still exists. Classic mode still defaults to the fleet's current location. The calculation still starts from the fleet's current location.

## 2.3.2 - 2026-12-17

### Changed
- **The web game and its instructions are on separate pages.** `/play/` now shows only what is needed to play: the sign-in form, the terminal and its status line, and a short link bar to Instructions and the Scoreboard. The instructions (the introduction, how to sign in, what you will see first and what to type, this galaxy's drop-in rules, and how turns work) moved unchanged to their own page, `/play/instructions/`, which links back to the game. The signed-out message in the browser is unchanged.

## 2.3.1 - 2026-12-03

### Changed
- **Fleet ship lists show warships largest first in the improved game.** The fleet list Ships column, the fleet review, and the empire detail report now list ships as BB, CA, DD, then scouts, transports and ETACs (for example `2BB 2CA 2DD 1TT` instead of `2DD 2CA 2BB 1TT`). Original and classic mode, and `compat.ORIGINAL`, keep the original destroyer-first order. Combat reports were already largest-first and are unchanged. Saved games and fleet file layouts are unchanged.

## 2.3.0 - 2026-12-02

### Added
- **Planet names.** Computer-run empires now name their worlds: every colony they found, every homeworld of an empire the computer takes over, and every world they conquer gets a name that fits the empire (Lyra Star Empire: Sheliak, Aladfar, Harp's Rest; Vega Freeholds: Homestead, Free Harbor, Open Range). No computer-chosen name repeats within a game, and a name a player gave a world is never reused. Worlds that are already computer-owned but still "Not Named Yet" in older saved games are named at the next nightly turn. Players can rename any world they own with `N>ame a Planet` on the PLANET menu; a world a player conquers keeps its name until they change it. The public scoreboard lists each empire's capital. `--planet-names on|off|auto` on `new` and `config` (`planet_names` in `EC2.CFG`); `auto` is on at easy, normal and hard. At classic difficulty, `--classic original|improved` picks the BBS original (the default, and any existing classic game, so nothing changes under live players) or the improved game with naming. IMPROVEMENTS 24, `estcon/planets.py`.

### Fixed
- **Existing "Rogues" computer empires are renamed on the nightly turn.** Older saved games that were already computer-run before the catalog existed kept the name "Rogues" on every computer seat. Nightly maintenance now assigns those seats unique catalog names. Player empires, including lapsed ones that kept their human name, are not touched, even if a player called their empire "Rogues". Computer empires that already have a catalog name are left alone. The seats stay takeable.

### Changed
- **Computer empires get unique sci-fi names.** When the sysop closes a classic game, or when a drop-in game computerizes open seats, each computer-run empire is assigned a unique name from a 20-name catalog (for example Stellar Concord, Iron Syndicate) instead of every one being called "Rogues". Names already used by players are skipped. A 25-player galaxy that needs more than 20 computer names appends " II" while staying within the 20-character empire-name limit. Older saved games that still say "Rogues" are renamed on the next nightly turn, and stay takeable.
- **Hide the 60-minute login line except in BBS dropfile mode.** Web, telnet, and local play no longer show "You have 60 minutes left to play." on login. The line still appears when a BBS dropfile sets a remaining-time value (for example, "You have 45 minutes left to play.").
- **Visible labels say 2.2, not 2.0.** The play page back-link, titles, scoreboard header and footer, and the in-game login banner now read Esterian Conquest 2.2 (the banner no longer also prints `(version 2.2.0)`). Docs, the changelog, and the rankings-file title ("EC 2.0: Player Rankings") are unchanged.
- **A blank Enter goes back up one menu.** At any submenu (GENERAL, PLANET, FLEET, BUILD, COMMISSION, MESSAGE, STARBASE) a blank Enter now returns to the menu above, in classic and drop-in, on the web, telnet and the BBS door. A blank Enter at an order prompt that has no documented default (for example a fleet number, or "which empire") cancels that order and returns to the menu, with nothing recorded. The main menu and the first-time menu still ignore a blank Enter, so it never quits. Documented defaults are unchanged, including Enter for a random drop-in empire. IMPROVEMENTS 22.
- **ROE help at the prompt.** When commissioning a combat fleet, or changing a fleet's ROE (`C` then `R` on the FLEET menu), the prompt offers `? for help`. `?` or `H` prints the 0-10 scale (never fight, defenceless only, 4:1 down to 1:3, always fight), notes that a fleet in a system you own engages regardless of ROE and that mixed warship fleets get +10% strength per extra type, and asks again. A blank Enter keeps the default shown in brackets (6 when commissioning, the current ROE when changing). IMPROVEMENTS 23.

## 2.2.0 - 2026-11-28

### Changed
- **Simultaneous play.** Any number of players can now be in a game at the same time (web, telnet and BBS door nodes), as in v1.5. A session no longer holds the game lock (`EC2.LCK`) for the whole visit, only for the moment each command reads or writes the files. Every menu key re-reads the game, so each screen shows other players' latest orders; every order is merged into the files at once, field by field, so nobody's orders are lost. If another player changed the very same thing a moment earlier, the order is refused with a message and the current game is shown. Sending a message and taking over a drop-in empire check and write in one step: if two newcomers claim the same empire at once, exactly one gets it and the other is told and picks again. The nightly turn still has the game to itself; a command during it is asked to try again in a minute (it waits up to 10 seconds first), and a session open across the turn is told the new year (an unsaved order from the old year is dropped). The "game in use, wait up to 5 minutes?" prompt is gone. Classic and drop-in modes, lapse and return, and the scoreboard work as before; the scoreboard no longer falls back to a cached copy while someone plays. IMPROVEMENTS 19, `estcon/live.py`.
- **Generic menu wording.** "Q>uit back to BBS" is now "Q>uit the game" and "Leave the game and return to the BBS?" is "Leave the game?", in every mode. The web idle sign-out says "(your empire is saved)" instead of "to let others play". IMPROVEMENTS 20.

### Fixed
- **Starmap: the view is centred exactly on the sector the player asks for.** In a 27 x 27 galaxy, asking for 22,25 used to pin the 17 x 17 window to 11-27 (and a header that printed the window centre stayed on (19,19)). The window now stays on 22,25; cells off the galaxy are `~` (Unknown Space). A centre outside 1..size is refused with a clear error, and the keypad will not move the centre off the board. The header shows that centre, with the original's "Col: x, Row: y" at the right of the line. IMPROVEMENTS 21.

## 2.1.0 - 2026-11-28

### Added
- **Web play.** `estcon web` serves the game to browsers: players sign in with a name and PIN, then play in a terminal (xterm.js over a WebSocket) running the same session as telnet. Idle sessions are signed out so others can play. The sysop can be notified (ntfy push or e-mail) once per new player and at most once per player per day. `estcon webadmin` lists or deletes web sign-ins and sends a test notice. systemd units, a Caddy snippet and install notes are in `packaging/web/`. xterm.js is not bundled (install it beside the service). A public scoreboard is at `/play/scores/`: the game year, the next nightly turn, the game mode and computer difficulty, and each empire's name, who runs it (player, computer, or open), planets owned and current production, ranked the same way as `RANKINGS.TXT`.
- **Game modes.** `--mode classic|drop-in` on `new` and `config`, stored in `EC2.CFG`. Classic (the default) is the original BBS rules: open empires sit idle until the sysop closes the game. Drop-in makes every open empire computer-run from the start (the existing rogue/autopilot code, at the game's difficulty), and a newcomer takes one over mid-game: they pick from a list, or press Enter for a random one, see its worlds and fleets, and confirm. `--idle-turns N` (default 3 in drop-in, off in classic): after N missed nightly turns the computer runs that player's empire at the game's difficulty; they get it back on sign-in, with the reports from that time, unless a newcomer has taken it over (they are told, and can take another). A typical public web game is started with `--mode drop-in --difficulty easy`. IMPROVEMENTS 18.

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
