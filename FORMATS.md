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
| m1-m3 | four move orders each to empty sectors 1-5 away at speeds 1-6, then 2 turns | positions, fractions (13/19), field 25, move reports | movement model (section 6) |
| m4 | view at speeds 6 and 3, colonize at speed 1, move into a system at speed 3, 2 turns | as above, view/colonize reports | world missions; view backs out of the system |
| m5 | move with "Order Fleet into the system?" answered N and Y, 2 turns | byte 34 0 or 1 at the order; arrival depth | byte 34 = enter the system; N stops at the sector edge |
| ui1 | screens only: fleet menu, planet menu, move prompts, ANSI starmap | nothing | menu column starts and prompt texts (section 7) |
| cA-cI | two-empire scenarios written by EC 2.0's own save code (scen.py), then the original's turn, several reruns each (cA r2-r9, cC r2-r7) | fleets, RESULTS, PLANETS, DATABASE | contact is random; reports and their byte 0; combat outcomes (section 8) |
| oD1/oE1/oF1/oG1 | bombard, invade, blitz and invade-a-weak-world ordered through the original's order screen, then two independent turns each (-t1-a, -t2-a) | FLEETS 10/31/32/34 at the order; after the turn planets, fleets, RESULTS, DATABASE | world orders set byte 34 = 1; assault texts and effects (section 8) |
| oH1 | 2 CA + 5 TT/5 armies invade a world with 40 armies (no batteries) | FLEETS tt/tt_loaded/mission/speed; PLANETS armies, factories, stored; RESULTS; DATABASE | ground failure: all landed armies lost, transports emptied, mission 0, ROE kept while warships remain; planet loses 2-3 armies, 2-3% of factories (a fraction, reported rounded) and 8-21% of goods |
| oI1 | 1 DD + 5 TT invade a world with 10 batteries | FLEETS dd 1->0, ROE ->0 | battery failure: every warship lost, armies stay loaded, no damage to the world |
| oK1 | 5 TT blitz a world with 4 batteries, 40 armies | FLEETS ROE ->0 only; RESULTS | failed blitz is reported "with all hands presumed lost" but the record is intact apart from ROE 0; depth keeps its pre-step value (as bombard) |
| oJ1, oN1, oP1 | conquests with and without an old-owner fleet destroyed in the system that year; oN1 with a third, unplayed empire | DATABASE byte 32 in both records; RESULTS | byte 32 rule (section 3); unplayed empires get no reports; a guard order already in orbit at speed > 0 "arrives" at stardate 1 |
| oM1 | guard fleet and assault fleet of empires at peace; neutral fleet inside an empire's system | RESULTS; FLEETS | peacetime interceptions, "blocking our path", "neutral empire ... within one of our star systems", escape rule, the finder losing its next stardate |
| sA, sB, sC | E2 starbase at its home; E1 fleet of 10 DD (sA, sB) or 6 BB (sC) in the system; three turns each | BASES.DAT 35 -> 0 bytes when the base died; PLAYER 68/70; RESULTS; DATABASE | base sightings and battles (section 8); bases packed after the turn; PLAYER 70 = last base; system-contact intel (section 3) |
| rd1 | three reports at login, answer Y to "Delete this report" on the middle one | RESULTS +74 of the next report's first line, +78 of the previous report | single delete relinks both ways, lines stay in the file; "Report deleted." on screen; "n" at "Continue?" skips "All reports seen." |
| tA | scouts on scout-system to an owned and an unowned world, scout-sector to an empty sector, all with byte 34 = 0 (scenario-made); 2 turns | FLEETS position/speed; DATABASE; RESULTS | scout-sector stops on entering the sector ("beginning to scout this sector"); scout-system with byte 34 = 0 stops at the sector edge; full owned-world report and its intel (no stamp at 33); unowned report stamps 33 |
| tB | as tA with the empires at war, ROE 0 scouts | RESULTS | ROE avoidance (" In accordance to our ROE, we are avoiding this enemy fleet..."); standing scouts report again on stardate 1 of each year |
| tC | salvage orders to an own world, and to (13,12) that is not owned; 2 turns | FLEETS (record dropped on salvage), PLANETS stored; RESULTS | salvage value per ship ceil(cost/2); the "no longer own the world" abort runs after the stardate's move and retargets the nearest own world, mission kept |
| tD | salvage fleets placed with byte 34 = 0 | fleets sit at the sector centre, no reports | with byte 34 = 0 a salvage fleet stops in deep space |
| tE (t1-t3, t1r2) | E1 on autopilot with guarding fleets, a fleet with orders and idle fleets away from home | PLAYER tax 65; FLEETS merges, missions, ROE; PLANETS queue | autopilot rules (section 8b); year-1 build is 17 armies or 2 CA + 1 DD (random) |
| tF (t1-t4, t2r2) | ECMAINT /C on a game with two unclaimed empires, then 3 turns | PLAYER byte 0 0 -> 255, name "Rogues"; DATABASE owner records stamped year - 1; BASES byte 0 = 1 for a commissioned base | /C and rogue play (section 8b) |
| uS1 | salvage orders given on the original's order screen (F2 with 2 loaded armies, F4 aimed at unowned (13,12)) | FLEETS 31/32/33/34/37 at the order; RESULTS after the turn | the salvage order asks no coordinates (screens): it targets the nearest own world, "Destination is System (13,13)", "NEW ORDERS:  SALVAGE Fleet at System (x,y)"; the armies land on salvage |
| uT1 | scout-system orders on the original's screen to an enemy world with a starbase | byte 34 = 1, ROE -> 0 at the order (no warships) | screen orders enter the system (arrive stardate 18, "System" header); "Ignoring alien base." at peace |
| uU1 | as uT1 at war, empty stardock | RESULTS | "  The planet's stardock appears to be empty."; "Avoiding enemy base."; base sightings come before fleet contacts in a stardate |
| cI r10-r13 | the cI scenario rerun at peace | RESULTS only | peacetime contacts between armed fleets happen in 3 of 4 runs and end " Ignoring alien fleet..."; no fight |
| ui2 | login screens captured as screenshots and decoded to text by docs/lab/screen.py | none (screen only) | screen order: ANSI question, title, registration screen, "View Introduction?"; blank-line runs; ANSI starmap layout |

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
| 0 | u8 | joined (1); 255 = rogue (set by ECMAINT /C, name becomes "Rogues", old tail bytes kept) |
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
| 34 | u8 | 1 = enter the system (in orbit); a move with 1 into an empty sector also reaches "System" depth (tE) |
| 35 | u8 | join: host fleet number |
| 37 | u8 | ROE (0..10) |
| 38..50 | u16 | ships: BB, CA, DD, TT, armies loaded, ET, SC |
| 52 | u8 | unknown: 16 once after a rogue commissioned DD + 2 CA (tF-t3), 0 everywhere else |

A merged-away fleet keeps its record but is unlinked (e28b), so lists are walked by link, never scanned.

### BASES.DAT (35 bytes per starbase)
2 number u16, 4 owner, 5 next, 7 own record, 9 previous, 11/12 x/y, 13/19 fractions R48, 25 time R48, 31 moving, 32/33 target, 34 in orbit.
After a turn the file keeps only live bases (sC: 35 -> 0 bytes). PLAYER 68/70 are the first/last base; 70 is written by the turn.

### MESSAGES.DAT (85 bytes per line)
0 PStr[72] text, 73 i32 link, 77 i32 next message, 81 u16 year, 83 u8 line count, 84 u8 sender.

### RESULTS.DAT (84 bytes per line)
0 number of lines in the report, header and end line included, on every line of it (c-series: every combat report checked; earlier "kind" values 4/5/6 were these counts), 1 PStr[72] text, 74 i32 previous report (on every line), 78 i32 next report (first line only), 82 u16 year.
Deleting one report at login (rd1): the previous report's +78 and the next report's first-line +74 skip it; its lines stay in the file and later lines of the next report keep their old +74.

The original builds every line in one reused string buffer, so a short line keeps the tail of the longer lines before it after its length byte (e11, e25b, e31). EC 2.0 does the same. Message records show the same effect.

Report line breaks: a word is added while the line plus the word is at most 71 characters, and each line keeps its trailing space.

### DATABASE.DAT (100 bytes per empire per planet)
Record = (empire-1) * planets + (planet-1). 0 PStr[20] name ("UNKNOWN"), 21 owner (FF = unknown), 22/24/33/39 year stamps, 28 potential, 29 production, 30 stored u16, 35 armies, 37 batteries.
- A view stamps 22 and 33 (e11).
- Full knowledge stamps 22, 24 and 39 (e08, e25b).
- A conquest stamps 22/24/33/39 in both empires' records. Byte 32 in the old owner's record is the old owner's number (oN1: 3). In the conqueror's record it is the old owner's number only if the conqueror wiped out a fleet of the old owner in that system that year, otherwise 255; it is settled at year end. Predicted from oE1-oG1 before oJ1/oP1 were run, and confirmed by them.
- A fleet inside another empire's system at the start or end of the year writes only name, owner, potential and the year at 22 (sA-sC; also when the fleet dies later that year, sA-t2, sB-t3). No production, stored goods, armies or stamps at 24/33/39.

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

Harnesses in `docs/lab/` (run from the lab directory with the snapshots):

- `compare_ui.py`: keystroke experiments replayed in EC 2.0: **32 of 32 identical**, including the m1-m5 move/view/colonize orders, rd1 and the uS1/uT1 salvage and scout orders.
- `compare.py`: EC 2.0's turn on the original's bases: **18 of 23 identical, 3 more identical except random colony growth.** e31 differs in a fleet-order detail handled by a hypothesis; cI-t1 now differs because the original's random peacetime contact did not happen in that run while EC 2.0's draw makes one (cI reruns show it happens 3 times in 4).
- `combat_replay.py`: the c-, o- and s-series runs replayed in EC 2.0 with the random draws (contact stardate, finder, ships lost, goods captured, base sightings and attacks) pinned to what the original's reports show: **80 of 81 identical**, every .DAT file byte for byte. This now includes the t- and u-series (scouting, salvage, autopilot, rogues, /C), cI reruns and tE/tF build reruns, with the computer's build choice and the fleet order within a stardate pinned as well. The one difference is FLEETS byte 52 in tF-t3 (see the layout).
- `screencmp.py`: original screens (decoded from screenshots by `screen.py`) against EC 2.0's line output: rd1 3 of 4 screens identical (the fourth differs only by the original's blank-line run before the reports prompt); the sC-t2 starbase report screen (`screens-sC.json`) and both uS1 salvage-order screens (`screens-uS.json`) identical.
- Intended differences: EC 2.0 fixes the original's typos (`estcon/spelling.py`) and the false "lost with all hands" reports of bombardments and failed blitzes (IMPROVEMENTS 13, 15). `combat_replay.py` and `compare.py` set the lab-only switch `compat.ORIGINAL = True`, which writes v1.5's spelling (before wrapping) and v1.5's bombard/blitz texts, so RESULTS.DAT still compares byte for byte. `compare_ui.py` and `screencmp.py` set it too, which also brings back v1.5's straight-line ETA on the order screen (EC 2.0 shows the real arrival year, IMPROVEMENTS 4); `screencmp.py` fixes the original screens' spelling with `spelling.fix_screen` and treats undecoded glyphs and the trailing cursor as matching. Fleet, planet and every other record are the same either way. `screencmp.py` applies `spelling.fix_screen` to the original's decoded screens. Counts above are after this mapping.
- A new game made by EC 2.0 was joined and run by the original: every .DAT file equals EC 2.0's own turn byte for byte. Only the RANKINGS.TXT title differs ("EC 2.0", deliberate).
- A 4-turn EC 2.0 game loads in the original player and turn programs (f-series).

## 5. Growth fit (g-series)

The original's growth is random and seeded from the clock (the same start gave different results on reruns). EC 2.0 uses this fitted model:

- Yearly gain = potential × 0.00152 × (70 − tax)^1.06 × sqrt(1 − current/potential) × (0.75 + 0.5·r).
- Above 65% tax (70% with a starbase), loss fraction = 0.00256 × (tax − 65)^1.42 × (0.85 + 0.3·r), with production never below 1.0.
- r is uniform on 0..1.
- A new colony neither grows nor pays in its first year.

## 6. Movement (m-series, e30/e31)

- Each stardate (52 per year) a fleet has budget b = rnd(speed/52) sectors (Real48 rounding after every operation; results depend on the absolute position).
- Field 25 is depth inside a solar system (0 in deep space, 1.0 in orbit). Leaving uses up depth first; the rest moves the fleet: px = rnd(px + rnd(rnd(b*dx)/dist)) toward the target sector's centre.
- Byte 34 = 1: the fleet enters the system on arrival (depth grows to 1.0). A move with byte 34 = 0 stops when it enters the target sector. World missions are always ordered with byte 34 = 1 (oD1-oG1).
- Colonize arrives at depth >= 1-1e-9; bombard arrival keeps the depth before the step.
- Reports say "System" when depth > 0 and "Sector" otherwise, whether or not a planet is there.
- A view converts to a move back out at maximum speed (m4: back out at stardates 26 and 35).
- Arrival stardates seen: 31 and 44 along an axis, 26/52 for one sector at speeds 6/3; all match EC 2.0 (tests/test_movement.py).

## 7. Screens (ui1)

- Main menu columns start at 0/24/51, general menu 0/26/51, planet menu ("PLANET COMMANDS:") 0/20/39/60, fleet menu 0/21/41/61.
- Move order: "Enter destination: X coordinate or <A>bort:", then for a sector with a star "There's a solar system at (x,y)." and "Order Fleet into the system?" Y/[N].
- Input errors: 'Invalid Input - Answer "Y" or "N".' and 'Invalid Input - "x" is not a response.' (followed by a blank line), also for an out-of-range number (uS1 speed prompt).
- Order screen (ui1, uS1): current mission 0 reads "No standing orders"; location "Solar System at (x,y)" or "Sector (x,y)"; the right column of the mission list has its "<n>" right-aligned ending at column 45 (counting from 1). Salvage asks no coordinates (above).
- Login reports: "Reports: Current game year is N A.D.", each line with " -> " in front, "Delete this report Y/[N] ->" after each, "There are more reports. Continue? [Y]es, <N>o, <NS> (non-stop) ->" between them. Seen on the combat runs.
- The ANSI starmap draws with full-screen cursor positioning. Decoded from a screenshot (ui2), its content matches EC 2.0's map: "Map Center at Sector (x,y)", a crosshair through the chosen sector with "+" at the crossing, and the legend. EC 2.0 prints it line by line rather than with cursor positioning.
- Login order in the original: ANSI question, title art, the registration ("Test Drive") screen, "View Introduction? Y/[N]" (credits and story screens). EC 2.0 shows its own banner and no introduction.

## 8. Combat and assaults (c- and o-series)

Observed:
- Fleets meet only if their empires declared each other enemies (cI) and both are inside the system or both in deep space. Contact is random, about once in 40 stardates per pair.
- The finder gets "Sensor contact shows an alien fleet ... traveling at a translight speed of N" (or "sublight speed") and "We have located and identified ...", unless the target has no guns or the finder's empire already identified that fleet this year (oG1-t1-a).
- A guard fleet whose world is threatened says "The alien fleet seems to be preparing to {bombard|invade|blitz} our planet" and then either intercepts or "However, we are unable to intercept alien fleet."
- Report prefixes by mission: "Guard/Blockade World", "Bombardment", "Invasion", "Blitz", "Seek-Home" + " mission report: ".
- Size words in identification: DD small, CA and TT medium, BB and ET large.
- A fleet left without guns but with ships scatters; if both lost their last guns, only the found fleet scattered (one sample). It seeks the nearest other friendly world at maximum speed and ROE 0, setting off within the same stardate. A guard fleet with no world to run to aborts its mission ("Since we have lost all of our warships in combat ...") and holds at ROE 0.
- Wipe-outs produce a Fleet Command Center "We lost all contact ..." report; both sides gone gives "After reviewing the debris ...".
- Bombard (oD1): reported lost with all hands but the fleet record is unchanged; 1 army, 0-1% of factories and 15% of stored goods destroyed.
- Invade/blitz: texts as in tests/test_invasion.py, where the original wrote "conquored" and "1 ground battery ." (EC 2.0 fixes these, see section 4). Planet status byte 92 becomes 0. "We suffered no losses." / "We failed to inflict any alien casualties." when nothing was lost (oG1-t1-a).

- Turn order: builds, then economy (growth and income), then the 52 stardates of movement. With economy after movement oD1-t2 and oH1-t1 were 1 off in total production.
- Bombard factory loss is a fraction (100 -> 98.7), reported rounded.
- Failed assaults (oH1, oI1, oK1): see section 2. Texts: "Our invasion attempt was defeated. We failed to take planet ...", "We managed to destroy {N armies, X% of the factories / none of the factories and Y% of the stored goods (production points) / no stored goods worth mentioning}." or "We were unable to inflict any noticeable damage or casualties."; defender "We have just repelled an invasion attempt by ..." / "... a blitz attack by ...". All write the attacker's assault intel without a view.
- Peacetime (oM1): a guard intercepts a fleet threatening its world; an assault fleet attacks a guard blocking its target ("The alien fleet is blocking our path to the target world. Accelerating to engage alien fleet..."); a fleet in one of its own systems engages neutrals ("Even though the alien fleet belongs to a neutral empire, it is within one of our star systems." then "Accelerating to intercept the aliens..." or " However, we are unable to intercept the aliens. ").
- Escape: an armed target that is faster than the finder and whose ROE says avoid escapes (" We are unable to intercept the enemy. "). Unarmed fleets do not escape. The finder of a battle loses its next stardate's move (oM1-t2 conquest at 22, not 21).
- Starbases (sA-sC): a base spots each enemy fleet in its system once per year ("From Starbase N, located in System(x,y)" ... "We are alerting all fleets in the area."). A fleet attacks the base ("Sensor contact shows an alien starbase ... Accelerating to attack enemy base..."). Fleet wins: "We successfully intercepted Starbase N of E. We had X. The aliens were completely destroyed. We lost Y." and a Command Center report to the base owner with the "burnt flight recorder". Fleet loses: Command Center "We lost all contact with the Nth Fleet shortly after it intercepted Starbase N ..." and the base's "We were attacked by ...". Observed: 10 DD always died without hurting the base; 6 BB destroyed it losing 0-1 BB.

Our fits (marked [OURS] in the code): base sighting chance 0.2 per stardate, base attack chance 1/40 per stardate, base strength (30 hull points), the contact rate, the attrition model (simultaneous volleys, hit chance 0.7, hulls DD 1, CA 2, BB 6), battery and army losses in assaults, goods captured (0.834 x stored for invade, 1.27-1.36 x for blitz) and the production left.

## 8b. Scouting, salvage and computer play (t- and u-series)

- Scout sector: on entering the sector the fleet stops (speed 0, mission kept): "Scouting mission report: We have arrived at our destination and are beginning to scout this sector." Later reports of a scouting fleet start with "Scouting mission report: ".
- Scout system, owned world: wrapped intro, then literal lines "  Owned by:", "  Potential production:", "  Estimated present production:", "  Estimated amount of stored goods:", "  Number of armies:", "  Number of ground batteries:", then "Scanning the planet's stardock, we detected ..." (units in unit order, trailing space) or "  The planet's stardock appears to be empty.". Intel is complete, no stamp at 33. Unowned world: "The world is unowned but has a potential value of N points.", stamp at 33. A scout on station reports again on stardate 1 of each later year.
- Peace: armed fleets of empires at peace still make contact; both sides get the sensor line and the identification ends " Ignoring alien fleet...". War with an avoiding ROE outside the fleet's own systems: " In accordance to our ROE, we are avoiding this enemy fleet...". Inside its own system a fleet engages regardless of ROE (sC-t1).
- A fleet without warships is set to ROE 0 at the start of the turn and when ordered on the screen.
- A non-attacking fleet that finds a starbase reports once a year: "We have located and identified the alien starbase in loc. It is Starbase N of E. Ignoring alien base." (peace) or "Avoiding enemy base." (war). Base sightings run before fleet contacts in a stardate; base attacks and these notes after.
- Salvage: in orbit of an own world the fleet is scrapped for the sum of n x ceil(cost/2) (CA 8, DD 3, BB 23, TT 3, ET 10, SC 8) added to stored goods; loaded armies land (original: "In addition, we have transfered the N armies ..."; EC 2.0 spells it "transferred"). A fleet already in orbit is salvaged on stardate 1. At a world not owned (checked after each stardate's move): "Since we no longer own the world ..., we are aborting our salvage mission. Until ordered otherwise, we are going to seek to safety of a friendly controlled world. Our new destination is planet ..." (the original's wording; EC 2.0 writes "seek the safety of").
- Seek home arrival: "Seek-Home mission report: We have arrived at our destination and are awaiting new orders."; arriving at an own world does not stamp intel 33.
- Autopilot and rogues, at the start of the year: tax 65; docked ships join the lowest-numbered idle or guarding fleet at home, a docked starbase is commissioned (BASES byte 0 = 1); that fleet guards the world (mission 5) or the starbase (mission 4, byte 35 = base number); rogues use ROE 10; idle fleets away from home seek home; fleets with orders keep them. Builds are random: a starbase when none exists and 50 points are stored, otherwise 2 CA + 1 DD style ship builds or ground batteries and armies (year 1 with 35 points: 17 armies or 2 CA + 1 DD). Rogues and empires not joined get no reports.
- ECMAINT /C: unclaimed empires become rogues (PLAYER byte 0 = 255, name "Rogues"), no year is played, every owned world's intel record for its owner is refreshed with year - 1.

## 8c. EC 2.0's own files

New features keep their data out of the original's files. The original ignores all of
these, and the lab harness (`dos.diff_dirs`, `EC2_ONLY`) leaves them out of directory diffs.

- `EC2TURNS/<year>/`: copies of every `*.DAT` file and GALAXY.MAP as they were before the turn that started in that year (a `--close` run is logged too).
- `EC2TURNS/MAINT.LOG`: one JSON object per line: `year`, `years`, `seed`, `kind` ("turn" or "close"), `time` (local ISO time), `version`, `before` (file name -> SHA-256 of the copy) and `after` (the same for the files the turn wrote). `--replay` reruns from the copies with `seed` and compares hashes.
- `EC2SYSOP.MSG`: UTF-8 text, players' messages to the sysop. Each message is a header line ("--- To the sysop from Empire #N \"NAME\" (USER), year Y A.D., local date and time") then its lines, then a blank line.
- `EC2.LCK`: an OS file lock (`fcntl.flock` / `msvcrt.locking`) held while a player session or a turn runs. The file holds " NAME since TIME (pid N)" for the busy message. It may be left behind; only the OS lock counts.
- `EC2.CFG`: JSON sysop options, now only `{"difficulty": "classic|easy|normal|hard"}`. Missing or invalid means classic.

Changes inside the original's files, all within what v1.5 itself writes:

- Messages from the sysop are ordinary MESSAGES.DAT messages with sender byte 84 = 0 (no empire). A message to all empires is one message per recipient. Not yet checked how the original's player program names sender 0.
- At hard difficulty, rogue empires set PLAYER enemy flags on every active empire, as a player can. Computer-run empires at easy and above write fleet orders (colonize, view, invade) and builds the original's computer never chose; the record layouts are unchanged.

## 9. Not yet matched

- Exact random distributions: contact rate, combat attrition, assault losses, goods captured, production left, base sighting/attack chances and base strength (fits in section 8). Replays match only with these draws pinned.
- Random colony growth (3 compare.py bases).
- The original's login screens: registration/credits/story screens and "View Introduction?" (not reproduced: product and registration text), and two blank-line runs (before "CHRIS, you are ..." and before the reports prompt).
- The ANSI starmap's cursor positioning (content matches, section 7).
- Random parts of computer play: the build choice and amounts (pinned in replays; EC 2.0 draws its own [OURS] mix).
- The order of reports within one stardate and whether a peacetime contact happens (random in the original; pinned in replays).
- FLEETS byte 52 = 16 once in tF-t3 (meaning unknown).
