#!/bin/bash
# movement calibration: 4 order sets, each followed by two turns of the original
cd /workspace/esterian-conquest/lab
o(){ echo "L:o L:$1 L:$2 L:$3 L:$4 L:$5 L:y"; }
run(){ id=$1; desc=$2; shift 2
  ./exp.py $id e03c-joined-exited "$desc" L:f "$@" L:q > /dev/null 2>&1
  MWAIT=14 ./mexp.py ${id}-t1 $id > /dev/null 2>&1
  MWAIT=14 ./mexp.py ${id}-t2 ${id}-t1 > /dev/null 2>&1
  echo "$id done"; }
run m1 "f3 (14,13) s6; f4 (13,14) s1; f1 (12,13) s3; f2 (13,16) s2" $(o 3 1 14 13 6) $(o 4 1 13 14 1) $(o 1 1 12 13 3) $(o 2 1 13 16 2)
run m2 "f3 (17,13) s6; f4 (13,18) s5; f1 (11,13) s1; f2 (10,13) s3" $(o 3 1 17 13 6) $(o 4 1 13 18 5) $(o 1 1 11 13 1) $(o 2 1 10 13 3)
run m3 "f3 (18,13) s4; f4 (14,14) s6; f1 (15,15) s3; f2 (9,13) s2" $(o 3 1 18 13 4) $(o 4 1 14 14 6) $(o 1 1 15 15 3) $(o 2 1 9 13 2)
run m4 "f3 view (16,11) s6; f4 view (11,15) s3; f1 colonize (13,12) s1; f2 move to system (13,12) s3" $(o 3 9 16 11 6) $(o 4 9 11 15 3) $(o 1 12 13 12 1) $(o 2 1 13 12 3)
echo ALLDONE
