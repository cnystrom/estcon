#!/bin/bash
cd /workspace/esterian-conquest/lab
o(){ echo "L:o L:$1 L:$2 L:$3 L:$4 L:$5 L:y"; }
oy(){ echo "L:o L:$1 L:1 L:$2 L:$3 L:$4 L:$5 L:y"; }   # move into a sector with a system: answer $4 (y/n)
run(){ id=$1; desc=$2; shift 2
  ./exp.py $id e03c-joined-exited "$desc" L:f "$@" L:q > /dev/null 2>&1
  MWAIT=14 ./mexp.py ${id}-t1 $id > /dev/null 2>&1
  MWAIT=14 ./mexp.py ${id}-t2 ${id}-t1 > /dev/null 2>&1
  echo "$id done"; }
run m4 "f3 view (16,11) s6; f4 view (11,15) s3; f1 colonize (13,12) s1; f2 move into system (13,12) s3" $(o 3 9 16 11 6) $(o 4 9 11 15 3) $(o 1 12 13 12 1) $(oy 2 13 12 y 3)
run m5 "f2 move (13,12) stay outside s3; f3 move into system (16,11) s6; f4 move into system (14,7) s6; f1 move (13,7) outside s3" $(oy 2 13 12 n 3) $(oy 3 16 11 y 6) $(oy 4 14 7 y 6) $(oy 1 13 7 n 3)
echo ALLDONE
