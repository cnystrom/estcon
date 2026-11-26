#!/bin/bash
# byte-32 tests: conquest of empire 3's world; conquest with a defending fleet destroyed
cd /workspace/esterian-conquest/lab
export DISPLAY=:197 MWAIT=15
while ! grep -q ALLDONE log/batch8.out; do sleep 5; done
./exp.py oN1 oN "invade empire 3's home (7,6) via original" L:f L:o L:3 L:7 L:7 L:6 L: L:y > /dev/null 2>&1; echo oN1
./exp.py oP1 oP "invade, one guard DD in orbit" L:f L:o L:3 L:7 L:5 L:15 L: L:y > /dev/null 2>&1; echo oP1
for s in oN1 oP1; do for k in 1 2; do ./mexp.py ${s}-t$k-a $s > /dev/null 2>&1; echo "$s a$k"; done; done
echo ALLDONE
