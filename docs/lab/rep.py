#!/usr/bin/env python3
"""rep.py SNAP... : print every empire's reports in a snapshot"""
import sys; sys.path.insert(0,'/workspace/esterian-conquest/estcon')
from dos import SNAPS
from estcon.state import Game
for s in sys.argv[1:]:
    g=Game.load(SNAPS+'/'+s); print("=====",s)
    for e in range(1, len(g.players)+1):
        for r in g.reports(e):
            print(f"[E{e}]"); print("\n".join(l.text for l in r))
