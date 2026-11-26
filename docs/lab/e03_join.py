from dos import *
d=Dos(); n="L2A"
snapshot(gdir(n), SNAPS+"/e03a-before-join")
game(d,n)
for i in range(4): d.shot(f"/tmp/e03-{i}.png"); d.key("Return", pause=2)
d.shot("/tmp/e03-4.png")
d.line("j"); d.line("y"); d.line("Alpha"); d.line("y", pause=2.5); d.shot("/tmp/e03-5.png")
d.key("Return", pause=2.5); d.shot("/tmp/e03-6.png")
d.line("Homeworld"); d.line("y", pause=2.5); d.shot("/tmp/e03-7.png")
snapshot(gdir(n), SNAPS+"/e03b-joined-in-session")
d.line("q"); d.line("y", pause=3); d.shot("/tmp/e03-8.png")
snapshot(gdir(n), SNAPS+"/e03c-joined-exited")
d.stop()
