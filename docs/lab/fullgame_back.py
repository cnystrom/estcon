#!/usr/bin/env python3
"""EC 2.0 plays on files written by the original turn program (f3)."""
import io, sys, shutil
sys.path.insert(0,'/workspace/esterian-conquest/estcon')
from dos import SNAPS
from estcon.state import Game
from estcon.term import Term
from estcon.game import play
from estcon import maint
G='/workspace/esterian-conquest/lab/full/back'; shutil.rmtree(G, ignore_errors=True); shutil.copytree(SNAPS+'/f3-orig-maint', G)
out=io.StringIO()
lines=["","y","n","","d","y","","p;b;s;1;1;0","q","q","f","b","","q","q","y"]
play(G, Term(io.StringIO("\n".join(lines)+"\n"), out, ansi=False), "CHRIS TEST")
o=out.getvalue(); open('/workspace/esterian-conquest/lab/full/s-back.txt','w').write(o)
print("report lines shown:", o.count("\n-> "), "| end-of-transmission:", o.count("<end of transmission>"))
g=Game.load(G); col=[p for p in g.owned(1) if p.name=="Colony"][0]; print('queued DD on Colony', col.queued(1))
maint.run(G, seed=9); g=Game.load(G); col=[p for p in g.owned(1) if p.name=="Colony"][0]
print('after EC2 turn on original-made files: year', g.year, 'Colony dock DD', col.stardock(1), 'fleets', len(g.fleets_of(1)))
