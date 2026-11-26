# EC data file formats, learned by observation

Public domain (Unlicense). Author: Chris Nystrom.

## 1. Method

- The original v1.5 runs in DOSBox 0.74 on a private X display, driven by scripted keystrokes (`docs/lab/`).
- Before each experiment the game directory is restored from a named snapshot. One thing is changed in play, the program exits, and the new directory is diffed byte by byte against the snapshot.
- Each log in `docs/experiments/<id>.txt` names the base snapshot, the exact keys sent and every byte that moved (file, offset, record number, offset in record, old -> new).
- Maintenance experiments run the original turn program on a snapshot and diff the result the same way.
- The original programs were never decompiled, disassembled or hex-read. Only the data files they write were read.
- The rules come from the v1.10/v1.50 manuals. Where neither the manuals nor observation decide a rule, the code marks it `[OURS]`.

Two checks keep the layouts honest:

- `docs/lab/compare_ui.py` replays each logged keystroke experiment in EC 2.0 from the same base snapshot and diffs EC 2.0's files against the original's.
- `docs/lab/compare.py` runs EC 2.0's turn on each maintenance base and diffs the result against the original's.

## 2. Experiment log

Byte counts are the bytes that changed. "rec" numbers start at 0.

| Id | Change made in play | What moved | Learned |
|---|---|---|---|
| e01a/b | utility: defaults, then init a 4-player game | all files created | file set, sizes (planet 97, player 110, fleet 54, intel 100 bytes) |
| e02 | init two games | differences only in random fields | which bytes are random (placement, potentials) |
| e03 | first login and join (name, empire, home name) | PLAYER rec0 handle/name/year/tax; PLANETS home name; DATABASE own-home record | player record, intel record, join writes tax 50 |
| e05 | build 1 DD | PLANETS rec13+36 0->1 | build queue word per unit at 36+2*(unit-1) |
| e06-* | build 1 of each unit (CA, SC, TT, ET, ARMY, GB) | one byte each at 36+2*(unit-1) | unit numbers 1..10 (8 unused) |
| e07 | tax 50->65 | PLAYER+81 | tax byte |
| e08 | turn with no orders | CONQUEST year, intel years, SETUP slots, .SAV copies, RANKINGS.TXT | turn bookkeeping; SETUP slots past the player count become F000/A0 |
| e09 | fleet 1 ROE 6->3 | FLEETS rec0+37 | ROE byte |
| e10 | fleet 3 view world (13,12) | FLEETS +31 mission 9, +32/33 target | mission and target bytes |
| e11 | turn after e10 | fleet position/fraction/time fields, RESULTS 2 reports, intel for the viewed world | Real48 position fractions; view intel fields 22/33; report record layout |
| e12 | turn with 1 DD queued | queue -> stardock 56+4*(unit-1), stored points drop by cost | builds land in stardock at the turn |
| e13/e14 | build a mix, then turn | queue words, stored points | armies and batteries go straight to the planet |
| e15-* | commission 1 ship of each type into a new fleet | FLEETS new record, PLANETS stardock, PLAYER fleet list | fleet record layout: ship counts at 38..50, list links |
| e16-e18 | build, turn, commission a BB | as above | BB unit 3 |
| e19 | load 1 army onto a TT fleet | FLEETS +46, PLANETS armies | loaded-army count |
| e20 | autopilot on | PLAYER+109 | autopilot byte |
| e21 | declare empire 3 an enemy | PLAYER+86 | enemy flags at 83+empire |
| e22/e23 | message to own empire, 1 and 2 lines | MESSAGES records, PLAYER 48/52 | message record; lines are linked; leftover bytes after short lines |
| e24/e24b | build a starbase, then turn | queue 36+12, stardock | starbase is unit 7 |
| e25..e25f | colonize (13,12), then 5 turns | new colony fields, RESULTS colonize report, growth of the colony | colony starts at production 1.0 with 1 army; no growth the first year |
| e26/e27* | commission 1st and 2nd starbase | BASES record, PLAYER base list | starbase record layout |
| e28 | fleet 4 "join fleet 3" when together, answer N to merge now | FLEETS rec3 +31 mission 13, +35 host number 3, +10 speed 6 | join target byte 35 |
| e28b | same, answer Y to merge now | host DD count +1, host next link 0, PLAYER fleet_last 4->3; merged record left as is | merge-now unlinks without blanking |
| e29 | message to empire 2 (not joined) | nothing | only joined empires may be addressed ("Invalid response") |
| e30 | four move orders at speeds 6 and 3 | +31 mission 1, +32/33 target, +10 speed, +34 0 | a move order clears byte 34 (in orbit) |
| e31 | turn after e30 | positions, fractions, 3 move reports | report back links (+74); movement timing data (section 6) |
| g0, g50r, g50s, g65, g80, g100 | tax 0/50/65/80/100, 3-8 turns each | production, stored points | growth and tax-loss curves (section 5) |
| f1/f2 | 4-turn game made and played only by EC 2.0, then a session of the original player program on it (reports, detailed report, fleet list) | nothing written by the original | the original reads EC 2.0's planets, fleets, reports and empire totals |
| f3 | original turn program on f2 | FLEETS repacked (EC 2.0's commissioned fleet 5, record 17, moved to record 5 and all links renumbered); PLAYER fleet first/last; SETUP slot 1 = 116 / 2; RESULTS next link on every kept line; idle new fleet gets byte 34 = 1 | fleet file packing ("Packing fleet database" on its screen), SETUP slots = start-of-turn production/planets |
| f4/f5 | same check on the corrected EC 2.0 game | only the random colony growth differs | |
| c1 | game made by EC 2.0, joined and run by the original | (compared) | the original accepts EC 2.0's files; its turn equals EC 2.0's byte for byte |

## 3. Record layouts

All numbers are little-endian. R48 is a Turbo Pascal 6-byte real. PStr[n] is a length byte plus n bytes. Linked lists use 1-based record numbers, with 0 for none.

### PLANETS.DAT (97 bytes per planet)
| Off | Type | Field |
|---|---|---|
| 0, 1 | u8 | x, y |
| 2 | u8 | potential |
| 3 | R48 | current production |
| 9 | R48 | stored points |
| 15 | PStr[20] | name ("Unowned", "Not Named Yet") |
| 36 + 2(u-1) | u16 | build queue for unit u |
| 56 + 4(u-1) | u16 | stardock count for unit u |
| 88 | u16 | armies |
| 90 | u16 | ground batteries |
| 92 | u8 | status (2 = owned) |
| 93 | u8 | owner empire |

Unit numbers: 1 DD, 2 CA, 3 BB, 4 SC, 5 TT, 6 ET, 7 SB, 9 army, 10 battery.

### PLAYER.DAT (110 bytes per empire)
| Off | Type | Field |
|---|---|---|
| 0 | u8 | joined (1) |
| 1..25 | chars | BBS handle, then byte 26 = 24 |
| 27 | PStr[20] | empire name |
| 48 / 52 | i32 | first / last message |
| 56 / 60 | i32 | first / last report |
| 64 / 66 | u16 | first / last fleet |
| 68 | u16 | first starbase |
| 76 / 77 | u8 | home / capital planet number |
| 78 | u16 | last year played |
| 80 | u8 | planets owned |
| 81 | u8 | tax % |
| 82 | u16 | total production |
| 83 + e | u8 | 1 = empire e declared an enemy |
| 109 | u8 | autopilot |

### FLEETS.DAT (54 bytes per fleet)
| Off | Type | Field |
|---|---|---|
| 0 | u16 | fleet number (per empire) |
| 2 | u8 | owner |
| 3 / 7 | u16 | next / previous record |
| 5 | u16 | own record number |
| 9 / 10 | u8 | maximum / current speed |
| 11, 12 | u8 | sector x, y |
| 13, 19 | R48 | fraction inside the sector (0.5 = centre) |
| 25 | R48 | time field (1.0 at rest; set to 0 after a move) |
| 31 | u8 | mission (0..15) |
| 32, 33 | u8 | target x, y |
| 34 | u8 | 1 = in orbit of a solar system |
| 35 | u8 | join: host fleet number |
| 37 | u8 | ROE (0..10) |
| 38..50 | u16 | ships: BB, CA, DD, TT, armies loaded, ET, SC |

A merged-away fleet keeps its record but is unlinked (e28b), so lists are walked by link, never scanned.

### BASES.DAT (35 bytes per starbase)
2 number u16, 4 owner, 5 next, 7 own record, 9 previous, 11/12 x/y, 13/19 fractions R48, 25 time R48, 31 moving, 32/33 target, 34 in orbit.

### MESSAGES.DAT (85 bytes per line)
0 PStr[72] text, 73 i32 link, 77 i32 next message, 81 u16 year, 83 u8 line count, 84 u8 sender.

### RESULTS.DAT (84 bytes per line)
0 kind (4 move, 5 colonize, 6 view), 1 PStr[72] text, 74 i32 previous report (on every line), 78 i32 next report (first line only), 82 u16 year.

The original builds every line in one reused string buffer, so a short line keeps the tail of the longer lines before it after its length byte (e11, e25b, e31). EC 2.0 does the same. Message records show the same effect.

Report line breaks: a word is added while the line plus the word is at most 71 characters, and each line keeps its trailing space.

### DATABASE.DAT (100 bytes per empire per planet)
Record = (empire-1) * planets + (planet-1). 0 PStr[20] name ("UNKNOWN"), 21 owner (FF = unknown), 22/24/33/39 year stamps, 28 potential, 29 production, 30 stored u16, 35 armies, 37 batteries.
- A view stamps 22 and 33 (e11).
- Full knowledge stamps 22, 24 and 39 (e08, e25b).

### CONQUEST.DAT (10 bytes)
0 u16 year, 2 players, 3..9 = 1.

### SETUP.DAT (522 bytes)
"EC150" header, then a word per empire at 13+2(e-1) and a byte per empire at 63+(e-1).
- Real empires: the turn writes the production and planet count the empire had when the turn started (f3), i.e. the "previous year" figures.
- Slots past the player count become F000/A0 at each turn (e08).

### Fleet file packing
After each turn the fleet file is rewritten with each empire's fleets together, empire by empire, in list order, and every link is renumbered (f3).

### GALAXY.MAP
ASCII grid. EC 2.0's output is byte-identical to the original's.

## 4. Compatibility results so far

- Keystroke experiments replayed in EC 2.0: **24 of 24 identical** to the original's files (builds, tax, ROE, commissions, starbases, messages, autopilot, view/colonize/move orders, join and merge).
- Turns: EC 2.0's turn on the original's snapshots is identical for no orders, DD build, mixed build, BB build and starbase upkeep.
  - View and colonize turns differ only in the stardate digits printed in the report header (section 6).
  - The move turn (e31) differs in positions and stardates.
- A new game made by EC 2.0 was joined by the original player program and run by the original turn program. Every .DAT file equals EC 2.0's own turn byte for byte. Only the RANKINGS.TXT title differs ("EC 2.0" vs the original's name).
- A 4-turn game played only in EC 2.0 (colony, view, builds, a commissioned fleet, kept reports) loads in the original player program, which shows the same reports, totals and fleets. The original turn program runs on it. EC 2.0's turn on the same files matches the original's except for the random growth of one colony (f3/f5).
- EC 2.0 plays on the files the original's turn wrote, runs a further turn, and the result passes a load/save round trip.

## 5. Growth fit (g-series)

The original's growth is random and seeded from the clock (the same start gave different results on reruns). EC 2.0 uses this fitted model:

- Yearly gain = potential × 0.00152 × (70 − tax)^1.06 × sqrt(1 − current/potential) × (0.75 + 0.5·r).
- Above 65% tax (70% with a starbase), loss fraction = 0.00256 × (tax − 65)^1.42 × (0.85 + 0.3·r), with production never below 1.0.
- r is uniform on 0..1.
- A new colony neither grows nor pays in its first year.

## 6. Not yet matched

**Movement timing (e30/e31).** Facts observed:

- Speed 6 → System 1 sector away: arrival at stardate 26.
- Speed 3, same trip: arrival at stardate 52.
- Speed 6, sector 3 away: report at stardate 31, ends at fraction 2/26 into the target sector.
- Speed 3, sector 2 away (along x, and along y): report at stardate 44, fraction 1/26.
- Speed 3, sector 4.24 away diagonally: after one turn it had moved exactly 2.0 sectors.
- The order screen's ETA is ceil(distance / max speed) years.

System arrivals fit distance × 156 / speed stardates, but the sector moves don't fit that rule yet. More single-fleet runs (several distances and speeds) are needed.

**Our own model, not yet fitted:**
- Combat, invasion, blitz and bombing results
- Detection
- Scouting and salvage reports
- Rogue/autopilot play
- Report wording for those events

These need two-player experiments.
