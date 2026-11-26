#!/usr/bin/env python3
"""repdiff.py CASE: report lines of the original vs EC 2.0's replay (/tmp/crep-CASE)"""
import sys, difflib; sys.path.insert(0,'/workspace/esterian-conquest/estcon')
from dos import SNAPS
from estcon.state import Game
def lines(p):
    g = Game.load(p); out = []
    for e in range(1, len(g.players)+1):
        for r in g.reports(e): out += [f"E{e} " + l.text for l in r]
    return out
for c in sys.argv[1:]:
    print("==", c)
    for l in difflib.unified_diff(lines(SNAPS+'/'+c), lines('/tmp/crep-'+c), 'orig', 'ours', n=1, lineterm=''): print(l)
