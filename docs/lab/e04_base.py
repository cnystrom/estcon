from dos import *
d=Dos(); n="L2A"
restore("e03c-joined-exited", n); game(d,n)
for i in range(6): d.shot(f"/tmp/e04-{i}.png"); d.key("Return", pause=1.5)
d.shot("/tmp/e04-6.png")
d.line("d"); d.line("y", pause=2)
for i in range(7,12): d.shot(f"/tmp/e04-{i}.png"); d.line("", pause=2)
d.stop()
