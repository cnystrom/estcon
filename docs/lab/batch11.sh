#!/bin/bash
# salvage and scouting ordered through the original's order screen, then turns
cd /workspace/esterian-conquest/lab
export DISPLAY=:197 MWAIT=15
while ! grep -q ALLDONE log/batch10.out; do sleep 5; done
o() { echo L:f L:o L:$1 L:$2 L:$3 L:$4 L: L:y L: L:q; }
./exp.py uS1 uS "salvage orders: F2 and F3 to (13,13), F4 to unowned (13,12)" $(o 2 15 13 13) $(o 3 15 13 13) $(o 4 15 13 12) > /dev/null 2>&1; echo uS1
./exp.py uT1 uT "scout orders: F1 system (5,15), F2 system (13,12), F3 sector (9,13), F4 sector (10,9)" $(o 1 11 5 15) $(o 2 11 13 12) $(o 3 10 9 13) $(o 4 10 10 9) > /dev/null 2>&1; echo uT1
for s in uS1 uT1; do ./mexp.py $s-t1 $s > /dev/null 2>&1; ./mexp.py $s-t2 $s-t1 > /dev/null 2>&1; echo "$s turns"; done
echo ALLDONE
