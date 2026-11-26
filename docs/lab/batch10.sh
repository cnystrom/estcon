#!/bin/bash
# scouting (tA peace, tB war), salvage (tC, tD), autopilot (tE), rogues after /C (tF)
cd /workspace/esterian-conquest/lab
export DISPLAY=:197 MWAIT=15
for s in tA tB tC tD; do ./mexp.py $s-t1 $s > /dev/null 2>&1; ./mexp.py $s-t2 $s-t1 > /dev/null 2>&1; echo $s; done
./mexp.py tE-t1 tE > /dev/null 2>&1; ./mexp.py tE-t2 tE-t1 > /dev/null 2>&1; ./mexp.py tE-t3 tE-t2 > /dev/null 2>&1; echo tE
./mexp.py tF-t1 b2-two-joined "/C /I /R" > /dev/null 2>&1
./mexp.py tF-t2 tF-t1 > /dev/null 2>&1; ./mexp.py tF-t3 tF-t2 > /dev/null 2>&1; ./mexp.py tF-t4 tF-t3 > /dev/null 2>&1; echo tF
echo ALLDONE
