from dos import *
import sys
G="/workspace/ec-run/v150u/L1"; S="/workspace/esterian-conquest/lab/snaps"
os.makedirs(G, exist_ok=True); os.makedirs(S, exist_ok=True)
for f in os.listdir(G): os.remove(os.path.join(G,f))
d=Dos()
d.start(r"\v150u\L1", r"..\ECUTIL")
d.key("F4"); d.key("x"); d.key("y", pause=1.5)
snapshot(G, S+"/e01a-setup-defaults")
def init(n="a"):
    d.key("F1"); d.key("y"); d.key(n); d.key("n", pause=1); d.key("Return", pause=4)
init("a"); snapshot(G, S+"/e01b-init4")
init("a"); snapshot(G, S+"/e01c-init4-again")
d.shot("/tmp/e01.png")
d.key("F10", pause=1); d.stop()
