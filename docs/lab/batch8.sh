#!/bin/bash
# failed invasions/blitz, byte-32 tests and starbase combat; orders through the original
cd /workspace/esterian-conquest/lab
export DISPLAY=:197 MWAIT=15
inv(){ echo "L:f L:o L:3 L:$1 L:5 L:15 L: L:y"; }
./exp.py oH1 oH "invade (fails on the ground) via original" $(inv 7) > /dev/null 2>&1; echo oH1
./exp.py oI1 oI "invade (fails at the batteries) via original" $(inv 7) > /dev/null 2>&1; echo oI1
./exp.py oK1 oK "blitz (fails) via original" $(inv 8) > /dev/null 2>&1; echo oK1
./exp.py oJ1 oJ "invade, no defending fleets near" $(inv 7) > /dev/null 2>&1; echo oJ1
./exp.py oM1 oM "invade, defending fleets present, no enemies declared" $(inv 7) > /dev/null 2>&1; echo oM1
for s in oH1 oI1 oK1 oJ1 oM1; do for k in 1 2; do ./mexp.py ${s}-t$k-a $s > /dev/null 2>&1; echo "$s a$k"; done; done
for s in sA sB sC; do for k in 1 2 3; do ./mexp.py ${s}-t$k $s > /dev/null 2>&1; echo "$s t$k"; done; done
echo ALLDONE
