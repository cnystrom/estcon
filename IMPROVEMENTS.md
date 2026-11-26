# Suggested improvements

EC 2.0 plays like v1.5 and keeps its files compatible. Items marked **Done** are built
into version 2.0.0: fixes of the original's typos and bugs, and new features (some
behind an option). The rest are ideas for later. The manual's Part 3
(`docs/manual.md`) sums up the differences for players and sysops.

1. **Seeded, logged maintenance. Done.** Every turn is seeded (from `secrets` unless `--seed` is given), the data files before the turn are copied to `EC2TURNS/<year>/`, and `EC2TURNS/MAINT.LOG` records seed, time, version and file hashes. `estcon turns` lists runs; `estcon maint --replay YEAR` reruns one and checks it. The original ignores the new files.
2. **Clear the string tails in records.** The original leaves leftover bytes after short strings in MESSAGES and RESULTS records. EC 2.0 copies this for byte compatibility; a cleaner writer could zero them.
3. **Unlinked fleet records.** A merged fleet keeps its record in FLEETS.DAT, only unlinked. Records could be reused or compacted.
4. **ETA estimate. Done.** The original's order screen divides the straight-line distance by the maximum speed, which is often a year short (leaving the home system takes time; FORMATS.md, e30/e31). EC 2.0 runs the turn's own movement rules on a copy of the fleet (`maint.travel_years`), so the ETA is the year the fleet really arrives. Nothing in the files changes.
5. **Message addressees. Done.** `S` at the empire prompt writes to the sysop (`EC2SYSOP.MSG`, read with `estcon sysop`), `*` writes to every joined empire. The sysop writes back with `estcon sysop --to N|all`; those messages are normal MESSAGES.DAT messages with sender 0.
6. **Help text. Done.** `H` on any menu now offers a paragraph on each command, and a seven-page tutorial (`?` there, or `T` on the first menu of a new player). `estcon/helptext.py`.
7. **Larger fleets/bases cap and bigger maps** as a sysop option.
8. **Modern terminals. Done, behind `--modern-term` (default off).** UTF-8 box drawing for the starmap and rules, and in telnet mode line editing with arrows, Home/End, Ctrl-A/E/U and history. Off, the output is CP437 as the original.
9. **Door formats. Done.** DOOR32.SYS (including socket handover on POSIX) and CHAIN.TXT are read, and `EC2.LCK` locks the game: one player session at a time across nodes, others are told who is in and may wait; `maint --wait` waits for players to leave. Sessions are exclusive, not simultaneous.
10. **Packaging.** A single-file build for sysops without Python.
11. ~~Review the wording before publishing.~~ Dropped: the original wording is not a concern for publishing.
12. **Report wording.** Some original report lines are terse. Wording could be clearer, but that would change the saved RESULTS text.
13. **Bombardment report. Done.** The original reports a bombarding fleet "lost with all hands" (and tells the world "The attackers were totally destroyed") while the fleet survives unchanged (oD1). EC 2.0's fleet now sends a "Bombardment mission report" of what it destroyed and that it had no losses, and the world's report no longer claims the attackers were destroyed. The files are unchanged.
14. **Spelling in reports. Done.** EC 2.0 fixes the original's typos: "conquored" -> "conquered", "transfered" -> "transferred", "seek to safety of" -> "seek the safety of", "In accordance to our ROE" -> "In accordance with our ROE", "alien crafts" -> "alien craft", "1 ground battery ." -> "1 ground battery.", "reports(s)?" -> "reports?", "5=show max produx" -> "5=show max prod.". The table is `estcon/spelling.py`; the lab comparisons map it back.
15. **Failed blitz. Done.** The original reports a failed blitz "lost with all hands" while the fleet survives intact with its armies aboard and ROE 0 (oK1). EC 2.0's fleet now sends a "Blitz mission report" saying the attempt failed and the fleet pulled back without losses; the world's report no longer claims the attackers were destroyed. The files are unchanged.
16. **Salvage destination.** The original's salvage order asks no coordinates and always picks the nearest world you own (uS1). A later version could let the player choose which world gets the salvage.
17. **Computer-run empires. Done, as a sysop option.** `--difficulty classic|easy|normal|hard` (on `new`, or `estcon config`), kept in `EC2.CFG`. Classic (default, and when the file is missing) is v1.5's random builds. Easy also settles a nearby world at a time; normal settles further, scouts and taxes for growth; hard also declares war (rogues), builds troop ships and invades. In 20-year all-rogue test games (4 empires, 4 seeds) classic held 4 worlds, easy 9-16, normal 15-20, hard 18-20 with 4-6 conquests; only hard conquers. `estcon/ai.py`.
