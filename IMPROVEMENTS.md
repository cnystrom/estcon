# Suggested improvements (not implemented)

EC 2.0 plays exactly like v1.5. Nothing here is built in. It is a list for later
decisions only.

1. **Seeded, logged maintenance.** The original seeds its random numbers from the clock, so a turn can't be replayed. A `--seed` (which EC 2.0 already has for testing) plus a log would let sysops check disputed results.
2. **Clear the string tails in records.** The original leaves leftover bytes after short strings in MESSAGES and RESULTS records. EC 2.0 copies this for byte compatibility; a cleaner writer could zero them.
3. **Unlinked fleet records.** A merged fleet keeps its record in FLEETS.DAT, only unlinked. Records could be reused or compacted.
4. **ETA estimate.** The order screen's ETA uses straight-line distance over the maximum speed. Actual movement can take longer (see FORMATS.md, e30/e31), so the estimate could match the real movement.
5. **Message addressees.** Messages can only go to joined empires, and there is no way to message the sysop or every empire at once.
6. **Help text.** Fuller help on each menu, and a short tutorial for new players.
7. **Larger fleets/bases cap and bigger maps** as a sysop option.
8. **Modern terminals.** UTF-8 box drawing as an option, and line editing in telnet mode.
9. **Door formats.** DOOR32.SYS and CHAIN.TXT, and multi-node play with file locking (listed as planned later work).
10. **Packaging.** A single-file build for sysops without Python.
11. **Review the wording before publishing.** Screens and reports currently reuse the original v1.5 text (local use only). Before any public release, the wording must be reviewed and, where needed, rewritten.
12. **Report wording.** Some original report lines are terse. Wording could be clearer, but that would change the saved RESULTS text.
13. **Bombardment report.** The original reports a bombarding fleet "lost with all hands" while the fleet survives unchanged (oD1). EC 2.0 copies this; a fix would report the fleet's real state.
14. **Spelling in reports.** "conquored", "1 ground battery .", "transfered", "seek to safety of" and "In accordance to our ROE" are kept from the original for byte-identical RESULTS.DAT.
15. **Failed blitz.** A failed blitz is reported "lost with all hands" while the fleet survives intact in the files (oK1), like the bombard in item 13. A later version could report the fleet's real fate. Not changed in EC 2.0, which matches v1.5.
16. **Salvage destination.** The original's salvage order asks no coordinates and always picks the nearest world you own (uS1). A later version could let the player choose which world gets the salvage.
17. **Computer-run empires.** Autopilot and rogue empires build at random and only defend home (tE/tF). A smarter opponent would make rogues more interesting; not changed in EC 2.0.
