for t in 0 65 80 100; do
 ./exp.py g$t-set e25b-maint1 "set tax $t" L:n L:n L: L:Colony L:y L: L:p L:t L:$t >/dev/null 2>&1
 ./chain.sh g$t g$t-set 8
done
./chain.sh g50s e25b-maint1 3
