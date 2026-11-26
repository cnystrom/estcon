#!/usr/bin/env python3
"""Print empire-1 fleet positions and move reports for experiment snapshots."""
import sys
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from estcon.state import Game
for s in sys.argv[1:]:
    g = Game.load('snaps/' + s)
    print('==', s, 'year', g.year)
    for f in g.fleets_of(1):
        print(f'  f{f.number} s{f.speed}/{f.max_speed} m{f.mission} at ({f.x},{f.y}) pos=({f.x+f.fx:.4f},{f.y+f.fy:.4f}) tgt=({f.tx},{f.ty}) tick={f.tick:.4f} orb={f.flag34}')
    for grp in g.reports(1):
        print('  R', grp[0].kind, grp[0].text)
