#!/bin/bash
# combat calibration: each scenario through the original ECMAINT
export DISPLAY=:197 MWAIT=15
for s in cA cB cC cD cE cF cG cH cI; do ./mexp.py ${s}-t1 $s > /dev/null 2>&1; echo "$s done"; done
for s in cA cC cE cF cD; do for k in 2 3; do ./mexp.py ${s}-t1r$k $s > /dev/null 2>&1; echo "$s r$k done"; done; done
echo ALLDONE
