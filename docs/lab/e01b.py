from dos import *
G="/workspace/ec-run/v150u/L1"; S="/workspace/esterian-conquest/lab/snaps"
d=Dos()
d.start(r"\v150u\L1", r"..\ECUTIL")
d.key("F1"); d.key("y"); d.shot("/tmp/e01b1.png"); d.key("a"); d.key("n", pause=1); d.key("Return", pause=4)
snapshot(G, S+"/e01d-init4-newsession")
d.key("F10", pause=1); d.stop()
