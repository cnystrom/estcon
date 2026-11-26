from dos import *
d=Dos()
for n in ("L2A","L2B"):
    G=new_game(d,n); snapshot(G, SNAPS+"/e02-"+n)
d.stop()
