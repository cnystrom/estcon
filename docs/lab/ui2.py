#!/usr/bin/env python3
"""ui2: screens only. Intro question answered Y, then the partial starmap
in plain and ANSI mode, on a copy of oG1-t1-a. Screenshots to log/ui2-*.png"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dos
name = "UI2"
os.makedirs("/workspace/ec-run/v150u/" + name, exist_ok=True)
dos.restore(os.environ.get("UI2SNAP", "oG1-t1-a"), name); dos.dorinfo(name)
d = dos.Dos(); d.start(dos.dosdir(name), r"..\ECGAME DORINFO1.DEF", wait=6)
n = [0]
def shot(tag):
    n[0] += 1; d.shot(f"log/ui2-{n[0]:02d}-{tag}.png")
shot("start")
for k in sys.argv[1:]:
    if k.startswith("S:"):
        shot(k[2:])
    elif k.startswith("L:"):
        d.line(k[2:], pause=1.5)
    elif k.startswith("W:"):
        time.sleep(float(k[2:]))
    else:
        d.key(k, pause=0.8)
shot("end")
d.stop()
