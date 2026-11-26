#!/bin/bash
# o-series: world-mission orders through the ORIGINAL's order screen, then turns;
# plus more fleet-combat samples (contact timing and losses are random)
export DISPLAY=:197 MWAIT=15
./exp.py oE1 oE "invade order via original" L:f L:o L:3 L:7 L:5 L:15 L: L:y > /dev/null 2>&1; echo oE1
./exp.py oF1 oF "blitz order via original" L:f L:o L:3 L:8 L:5 L:15 L: L:y > /dev/null 2>&1; echo oF1
./exp.py oG1 oG "invade weak world via original" L:f L:o L:3 L:7 L:5 L:15 L: L:y > /dev/null 2>&1; echo oG1
for s in oD1 oE1 oF1 oG1; do for k in 1 2; do ./mexp.py ${s}-t$k-a $s > /dev/null 2>&1; echo "$s a$k"; done; done
for k in 4 5 6 7 8 9; do ./mexp.py cA-t1r$k cA > /dev/null 2>&1; echo "cA r$k"; done
for k in 4 5 6 7; do ./mexp.py cC-t1r$k cC > /dev/null 2>&1; echo "cC r$k"; done
echo ALLDONE
