#!/bin/bash
# peace contacts between armed fleets (cI reruns), autopilot/rogue reruns, scout vs empty stardock at war
cd /workspace/esterian-conquest/lab
export DISPLAY=:197 MWAIT=15
for r in 10 11 12 13; do ./mexp.py cI-t1r$r cI > /dev/null 2>&1; echo cI r$r; done
./mexp.py tE-t1r2 tE > /dev/null 2>&1; echo tE r2
./mexp.py tF-t2r2 tF-t1 > /dev/null 2>&1; echo tF r2
./exp.py uU1 uU "scout system order: F1 to (5,15), empty stardock, at war" L:f L:o L:1 L:11 L:5 L:15 L: L:y L: L:q > /dev/null 2>&1; echo uU1
./mexp.py uU1-t1 uU1 > /dev/null 2>&1; ./mexp.py uU1-t2 uU1-t1 > /dev/null 2>&1; echo uU1 turns
echo ALLDONE
