# usage: chain.sh prefix base n   -> runs n maints in a row, snaps prefix-y1..yn
p=$1; b=$2; n=$3
for i in $(seq 1 $n); do ./mexp.py $p-y$i $b >/dev/null 2>&1; b=$p-y$i; done
