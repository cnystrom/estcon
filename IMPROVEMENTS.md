# Suggested improvements

EC 2.0 plays like v1.5 and keeps its files compatible. Items marked **Done** are
fixes of the original's typos and bugs that EC 2.0 has made (in every mode); the rest
is a list for later decisions.

1. **Seeded, logged maintenance.** The original seeds its random numbers from the clock, so a turn can't be replayed. A `--seed` (which EC 2.0 already has for testing) plus a log would let sysops check disputed results.
2. **Clear the string tails in records.** The original leaves leftover bytes after short strings in MESSAGES and RESULTS records. EC 2.0 copies this for byte compatibility; a cleaner writer could zero them.
3. **Unlinked fleet records.** A merged fleet keeps its record in FLEETS.DAT, only unlinked. Records could be reused or compacted.
4. **ETA estimate. Done.** The original's order screen divides the straight-line distance by the maximum speed, which is often a year short (leaving the home system takes time; FORMATS.md, e30/e31). EC 2.0 runs the turn's own movement rules on a copy of the fleet (`maint.travel_years`), so the ETA is the year the fleet really arrives. Nothing in the files changes.
5. **Message addressees.** Messages can only go to joined empires, and there is no way to message the sysop or every empire at once.
6. **Help text.** Fuller help on each menu, and a short tutorial for new players.
7. **Larger fleets/bases cap and bigger maps** as a sysop option.
8. **Modern terminals.** UTF-8 box drawing as an option, and line editing in telnet mode.
9. **Door formats.** DOOR32.SYS and CHAIN.TXT, and multi-node play with file locking (listed as planned later work).
10. **Packaging.** A single-file build for sysops without Python.
11. ~~Review the wording before publishing.~~ Dropped: the original wording is not a concern for publishing.
12. **Report wording.** Some original report lines are terse. Wording could be clearer, but that would change the saved RESULTS text.
13. **Bombardment report. Done.** The original reports a bombarding fleet "lost with all hands" (and tells the world "The attackers were totally destroyed") while the fleet survives unchanged (oD1). EC 2.0's fleet now sends a "Bombardment mission report" of what it destroyed and that it had no losses, and the world's report no longer claims the attackers were destroyed. The files are unchanged.
14. **Spelling in reports. Done.** EC 2.0 fixes the original's typos: "conquored" -> "conquered", "transfered" -> "transferred", "seek to safety of" -> "seek the safety of", "In accordance to our ROE" -> "In accordance with our ROE", "alien crafts" -> "alien craft", "1 ground battery ." -> "1 ground battery.", "reports(s)?" -> "reports?", "5=show max produx" -> "5=show max prod.". The table is `estcon/spelling.py`; the lab comparisons map it back.
15. **Failed blitz. Done.** The original reports a failed blitz "lost with all hands" while the fleet survives intact with its armies aboard and ROE 0 (oK1). EC 2.0's fleet now sends a "Blitz mission report" saying the attempt failed and the fleet pulled back without losses; the world's report no longer claims the attackers were destroyed. The files are unchanged.
16. **Salvage destination.** The original's salvage order asks no coordinates and always picks the nearest world you own (uS1). A later version could let the player choose which world gets the salvage.
17. **Computer-run empires.** Autopilot and rogue empires build at random and only defend home (tE/tF). A smarter opponent would make rogues more interesting; not changed in EC 2.0.
