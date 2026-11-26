#!/usr/bin/env python3
"""cdump.py SNAP...  fleets, home planets and reports after a combat run"""
import sys; sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from estcon.state import Game
for s in sys.argv[1:]:
    g = Game.load('snaps/' + s)
    print('=====', s, 'year', g.year)
    for f in g.fleets:
        if f.owner and f.total_ships():
            print(f'  E{f.owner} F{f.number} ({f.x},{f.y}) m{f.mission} t({f.tx},{f.ty}) sp{f.speed}/{f.max_speed} roe{f.roe} '
                  f'BB{f.bb} CA{f.ca} DD{f.dd} TT{f.tt}+{f.tt_loaded} ET{f.et} SC{f.sc} f34={f.flag34} d={f.tick:.4f}')
    for e in (1, 2):
        p = g.planets[g.player(e).home - 1]
        print(f'  home{e} ({p.x},{p.y}) own{p.owner} arm{p.armies} bat{p.batteries} prod{p.production:.1f} st{p.stored:.0f} name={p.name}')
    for e in (1, 2):
        for grp in g.reports(e):
            print(f'  R{e} k{grp[0].kind}:', ' | '.join(l.text for l in grp))
