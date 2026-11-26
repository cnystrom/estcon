#!/usr/bin/env python3
"""Build controlled two-empire test positions for the original's turn program.
Starts from b2-two-joined (CHRIS = empire 1 at (13,13), JANE DOE = empire 2
at (5,15), both joined) and edits ship counts, places and orders with EC 2.0's
writer (whose output is byte-identical to the original's for these fields).
Usage: scen.py NAME  -> snapshot snaps/NAME"""
import io, os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from dos import SNAPS, snapshot
from estcon.state import Game
from estcon.term import Term
from estcon.game import play
from estcon import rules as R

SPEED = {"bb": 4, "ca": 5, "dd": 6, "tt": 5, "et": 3, "sc": 6}

def base2():
    """e03c + JANE DOE joins as empire 2 (EC 2.0's join is byte-identical)."""
    out = os.path.join(SNAPS, "b2-two-joined")
    if os.path.exists(out):
        return out
    t = "/tmp/b2-build"; shutil.rmtree(t, ignore_errors=True)
    shutil.copytree(os.path.join(SNAPS, "e03c-joined-exited"), t)
    lines = ["", "j", "y", "Beta", "y", "", "Janeworld", "y", "q", "y"]
    play(t, Term(io.StringIO("\n".join(lines) + "\n"), io.StringIO(), ansi=False), "JANE DOE")
    snapshot(t, out)
    return out

def setfleet(g, emp, num, x, y, mission=0, tx=None, ty=None, roe=6, speed=None, **ships):
    f = g.fleet_by_number(emp, num)
    for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
        setattr(f, k, ships.get(k, 0))
    f.x, f.y = x, y
    f.fx = f.fy = 0.5
    f.tick = 1.0 if g.planet_at(x, y) else 0.0   # in orbit / deep space
    f.flag34 = 1 if g.planet_at(x, y) else 0
    f.max_speed = min(SPEED[k] for k in SPEED if ships.get(k) or (k == "tt" and ships.get("tt_loaded")))
    f.mission, f.roe = mission, roe
    f.tx, f.ty = (x if tx is None else tx), (y if ty is None else ty)
    f.speed = 0 if mission == 0 else (speed or f.max_speed)
    return f

def enemies(g):
    g.player(1).set_enemy(2, True)
    g.player(2).set_enemy(1, True)

def make(name, fn):
    src = base2()
    t = "/tmp/scen-" + name; shutil.rmtree(t, ignore_errors=True); shutil.copytree(src, t)
    g = Game.load(t); fn(g); g.save()
    snapshot(t, os.path.join(SNAPS, name))
    print("made", name)

SCEN = {}
def scen(f): SCEN[f.__name__] = f; return f

@scen
def cA(g):   # equal DD fleets meet in an empty sector, both hold, ROE 10, enemies
    enemies(g)
    setfleet(g, 1, 3, 9, 13, roe=10, dd=10)
    setfleet(g, 2, 3, 9, 13, roe=10, dd=10)

@scen
def cB(g):   # empire 1 moves 10 DD through empire 2's 10 DD (sector 9,13), ROE 10
    enemies(g)
    setfleet(g, 1, 3, 10, 13, mission=R.MOVE, tx=8, ty=13, roe=10, dd=10)
    setfleet(g, 2, 3, 9, 13, roe=10, dd=10)

@scen
def cC(g):   # 3 CA vs 9 DD meet (CA ~ 3 DD per the manual)
    enemies(g)
    setfleet(g, 1, 3, 9, 13, roe=10, ca=3)
    setfleet(g, 2, 3, 9, 13, roe=10, dd=9)

@scen
def cD(g):   # bombard empire 2's home (5,15: 10 armies, 4 batteries) with 5 CA from (6,15)
    enemies(g)
    setfleet(g, 1, 3, 6, 15, mission=R.BOMBARD, tx=5, ty=15, roe=10, ca=5)

@scen
def cE(g):   # invade empire 2's home with 6 BB + 15 TT carrying 15 armies, from (6,15)
    enemies(g)
    setfleet(g, 1, 3, 6, 15, mission=R.INVADE, tx=5, ty=15, roe=10, bb=6, tt_loaded=15)

@scen
def cF(g):   # blitz empire 2's home with 30 TT / 30 armies + 2 CA
    enemies(g)
    setfleet(g, 1, 3, 6, 15, mission=R.BLITZ, tx=5, ty=15, roe=10, ca=2, tt_loaded=30)

@scen
def cG(g):   # invade a weak world: empire 2 home stripped to 2 armies, 0 batteries; 2 CA + 5 TT/5 armies
    enemies(g)
    h = g.planets[g.player(2).home - 1]; h.armies, h.batteries = 2, 0
    setfleet(g, 1, 3, 6, 15, mission=R.INVADE, tx=5, ty=15, roe=10, ca=2, tt_loaded=5)

@scen
def cH(g):   # one-sided: 10 DD meet a lone unarmed TT fleet (ROE 0)
    enemies(g)
    setfleet(g, 1, 3, 9, 13, roe=10, dd=10)
    setfleet(g, 2, 3, 9, 13, roe=0, tt=3)

@scen
def cI(g):   # no enemy declared: 10 DD each in one sector, ROE 6
    setfleet(g, 1, 3, 9, 13, roe=6, dd=10)
    setfleet(g, 2, 3, 9, 13, roe=6, dd=10)

# bases for orders given through the ORIGINAL's order screen (exp.py), so
# that byte 34 and every other order field is what the original writes
@scen
def oD(g):   # 5 CA idle in deep space next to empire 2's home
    enemies(g)
    setfleet(g, 1, 3, 6, 15, roe=10, ca=5)

@scen
def oE(g):   # 6 BB + 15 loaded TT idle next to empire 2's home
    enemies(g)
    setfleet(g, 1, 3, 6, 15, roe=10, bb=6, tt_loaded=15)

@scen
def oF(g):   # 2 CA + 30 loaded TT
    enemies(g)
    setfleet(g, 1, 3, 6, 15, roe=10, ca=2, tt_loaded=30)

@scen
def oG(g):   # weak target: empire 2 home stripped to 2 armies, 0 batteries; 2 CA + 5 loaded TT
    enemies(g)
    h = g.planets[g.player(2).home - 1]; h.armies, h.batteries = 2, 0
    setfleet(g, 1, 3, 6, 15, roe=10, ca=2, tt_loaded=5)

def away(g, x=1, y=1):
    """empire 2's four fleets idle in deep space far from everything"""
    for n in (1, 2, 3, 4):
        f = g.fleet_by_number(2, n)
        ships = {k: getattr(f, k) for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc")}
        setfleet(g, 2, n, x, y, roe=6, **{k: v for k, v in ships.items() if v})

def home2(g, armies, batteries):
    h = g.planets[g.player(2).home - 1]; h.armies, h.batteries = armies, batteries
    return h

@scen
def oH(g):   # failed invasion on the ground: 40 armies, no batteries; 2 CA + 5 TT/5 armies
    enemies(g); away(g); home2(g, 40, 0)
    setfleet(g, 1, 3, 6, 15, roe=10, ca=2, tt_loaded=5)

@scen
def oI(g):   # failed invasion at the batteries: 10 batteries; 1 DD + 5 TT/5 armies
    enemies(g); away(g); home2(g, 10, 10)
    setfleet(g, 1, 3, 6, 15, roe=10, dd=1, tt_loaded=5)

@scen
def oK(g):   # failed blitz: 40 armies, 4 batteries; 5 TT/5 armies
    enemies(g); away(g); home2(g, 40, 4)
    setfleet(g, 1, 3, 6, 15, roe=10, tt_loaded=5)

@scen
def oJ(g):   # conquest with no defending fleets anywhere near (byte 32 test)
    enemies(g); away(g); home2(g, 2, 0)
    setfleet(g, 1, 3, 6, 15, roe=10, ca=2, tt_loaded=5)

@scen
def oM(g):   # conquest with the 4 defending fleets in orbit but no enemy declared (no combat)
    home2(g, 2, 0)
    setfleet(g, 1, 3, 6, 15, roe=10, ca=2, tt_loaded=5)

@scen
def sA(g):   # 10 DD (ROE 10) in orbit of empire 2's home, which has a starbase; no fleets of empire 2 there
    enemies(g); away(g)
    g.new_base(2, g.planets[g.player(2).home - 1])
    setfleet(g, 1, 3, 5, 15, roe=10, dd=10)

@scen
def sB(g):   # 2 DD (ROE 10) against the starbase
    enemies(g); away(g)
    g.new_base(2, g.planets[g.player(2).home - 1])
    setfleet(g, 1, 3, 5, 15, roe=10, dd=2)

@scen
def sC(g):   # 6 BB (ROE 10) against the starbase guarded by empire 2's fleets (guard starbase)
    enemies(g)
    g.new_base(2, g.planets[g.player(2).home - 1])
    setfleet(g, 1, 3, 5, 15, roe=10, bb=6)

@scen
def oN(g):   # conquest of empire 3's home (7,6) by empire 1: is byte 32 the old owner's number?
    g.player(1).set_enemy(3, True); g.player(3).set_enemy(1, True)
    for n in (1, 2, 3, 4):
        f = g.fleet_by_number(3, n)
        ships = {k: getattr(f, k) for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc")}
        setfleet(g, 3, n, 1, 18, roe=6, **{k: v for k, v in ships.items() if v})
    h = g.planets[g.player(3).home - 1]; h.armies, h.batteries = 2, 0
    setfleet(g, 1, 3, 8, 6, roe=10, ca=2, tt_loaded=5)

@scen
def oP(g):   # conquest where one defending DD (guard, in orbit) is likely destroyed
    enemies(g); away(g); home2(g, 2, 0)
    setfleet(g, 2, 3, 5, 15, mission=R.GUARD_WORLD, tx=5, ty=15, roe=10, dd=1)
    setfleet(g, 1, 3, 6, 15, roe=10, ca=2, tt_loaded=5)

def dock2(g):
    h = g.planets[g.player(2).home - 1]
    for u, n in ((1, 3), (2, 2), (4, 1)):     # 3 DD, 2 CA, 1 SC in empire 2's stardock
        h.set_stardock(u, n)
    return h

def scouts(g):
    dock2(g)
    g.new_base(2, g.planets[g.player(2).home - 1])
    setfleet(g, 2, 4, 9, 13, roe=6, dd=1)                                       # alien fleet in deep space
    setfleet(g, 1, 1, 6, 15, mission=R.SCOUT_SYSTEM, tx=5, ty=15, sc=1)         # empire 2's home
    setfleet(g, 1, 2, 12, 12, mission=R.SCOUT_SYSTEM, tx=13, ty=12, sc=1)       # unowned world
    setfleet(g, 1, 3, 10, 13, mission=R.SCOUT_SECTOR, tx=9, ty=13, sc=1)        # sector with empire 2's DD
    setfleet(g, 1, 4, 10, 10, mission=R.SCOUT_SECTOR, tx=10, ty=9, sc=1)        # empty sector

@scen
def tA(g):   # scouting at peace
    scouts(g)

@scen
def tB(g):   # scouting with the empires at war
    enemies(g); scouts(g)

@scen
def tC(g):   # salvage: own world from orbit and from next door, enemy world, unowned world
    setfleet(g, 1, 1, 13, 13, mission=R.SALVAGE, tx=13, ty=13, ca=1, et=1)
    setfleet(g, 1, 2, 12, 13, mission=R.SALVAGE, tx=13, ty=13, bb=1, dd=2, sc=1, tt=2)
    setfleet(g, 1, 3, 6, 15, mission=R.SALVAGE, tx=5, ty=15, dd=1)
    setfleet(g, 1, 4, 12, 12, mission=R.SALVAGE, tx=13, ty=12, dd=1)

@scen
def tD(g):   # salvage one fleet only: 1 BB + 2 loaded TT (2 armies) into own world from next door
    setfleet(g, 1, 2, 12, 13, mission=R.SALVAGE, tx=13, ty=13, bb=1, tt_loaded=2)

@scen
def tE(g):   # autopilot on for empire 1, one fleet with a standing move order
    g.player(1).autopilot = 1
    setfleet(g, 1, 3, 13, 13, mission=R.MOVE, tx=16, ty=13, dd=1)

@scen
def uS(g):   # salvage ordered through the original's screen: idle fleets near home and an unowned world
    setfleet(g, 1, 2, 12, 13, bb=1, tt_loaded=2)
    setfleet(g, 1, 3, 11, 13, dd=1, ca=1, sc=1, et=1, tt=1)
    setfleet(g, 1, 4, 12, 12, dd=1)

@scen
def uT(g):   # scouts ordered through the original's screen (peace)
    dock2(g)
    g.new_base(2, g.planets[g.player(2).home - 1])
    setfleet(g, 2, 4, 9, 13, roe=6, dd=1)
    setfleet(g, 1, 1, 6, 15, sc=1)
    setfleet(g, 1, 2, 12, 12, sc=1)
    setfleet(g, 1, 3, 10, 13, sc=1)
    setfleet(g, 1, 4, 10, 10, sc=1)

@scen
def uU(g):   # scout ordered through the screen against empire 2's home with an empty stardock, at war
    enemies(g)
    g.new_base(2, g.planets[g.player(2).home - 1])
    setfleet(g, 1, 1, 6, 15, sc=1)

if __name__ == "__main__":
    for n in sys.argv[1:] or SCEN:
        make(n, SCEN[n])
