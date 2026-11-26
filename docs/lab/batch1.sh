set -x
./exp.py e23-msg-2lines e03c-joined-exited "send 2-line message to self: 'Line one' / 'Line two'" L:g L:c L:1 "L:Line one" "L:Line two" L: L:s L:y
./exp.py e24-build-SB e17-maint-BB "build 1 starbase (unit 7) with 76 points" L:p L:b L:s L:7 L:1 L:0
./mexp.py e24b-maint-SB e24-build-SB
./exp.py e25-order-colonize e03c-joined-exited "fleet 1 (CA+ET) order 12 colonize world (13,12), default speed" L:f L:o L:1 L:12 L:13 L:12 L: L:y
./mexp.py e25b-maint1 e25-order-colonize
./mexp.py e25c-maint2 e25b-maint1
./mexp.py e25d-maint3 e25c-maint2
./mexp.py e25e-maint4 e25d-maint3
./mexp.py e25f-maint5 e25e-maint4
