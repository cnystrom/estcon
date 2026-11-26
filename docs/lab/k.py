#!/usr/bin/env python3
"""interactive CLI around one persistent DOSBox on :197.
k.py start NAME [restoreSnap]  -> restore and log into game, at main menu
k.py keys K1 K2 ... (T:text, or 'L:text' = text+Return)   k.py shot PATH   k.py snap NAME LABEL  k.py stop"""
import sys, json, os, subprocess, time
sys.path.insert(0, os.path.dirname(__file__))
import dos
ST="/tmp/lab-dos.json"
cmd=sys.argv[1]
d=dos.Dos()
if cmd=="start":
    name=sys.argv[2]
    if len(sys.argv)>3: dos.restore(sys.argv[3], name)
    if os.path.exists(ST):
        try: os.kill(json.load(open(ST))["pid"], 15)
        except Exception: pass
    dos.dorinfo(name)
    d.start(dos.dosdir(name), r"..\ECGAME DORINFO1.DEF", wait=6)
    d.line("n", pause=3)
    for i in range(3): d.key("Return", pause=1.5)
    d.proc.__class__  # keep running detached
    json.dump({"pid": d.proc.pid, "win": d.win}, open(ST,"w"))
    os._exit(0)
st=json.load(open(ST)); d.win=st["win"]
if cmd=="keys":
    for k in sys.argv[2:]:
        if k.startswith("L:"): d.line(k[2:], pause=1.5)
        else: d.key(k, pause=0.8)
elif cmd=="shot":
    d.shot(sys.argv[2])
elif cmd=="stop":
    os.kill(st["pid"],15)
elif cmd=="snap":
    dos.snapshot(dos.gdir(sys.argv[2]), dos.SNAPS+"/"+sys.argv[3])
