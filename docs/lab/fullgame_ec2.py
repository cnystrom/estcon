#!/usr/bin/env python3
"""Full local game in EC 2.0 only: new game, sessions, 4 turns, save/load
round trips. Writes transcripts to lab/full/ and leaves the game in
lab/full/game for the original programs to read."""
import io, os, sys, shutil, filecmp
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from estcon.state import new_game, Game
from estcon.term import Term
from estcon.game import play
from estcon import maint, rules as R

OUT = "/workspace/esterian-conquest/lab/full"; G = OUT + "/game"
shutil.rmtree(G, ignore_errors=True); new_game(G, 4, seed=11)

def session(tag, lines):
    out = io.StringIO()
    t = Term(io.StringIO("".join(l + "\n" for l in lines)), out, ansi=False)
    try:
        play(G, t, "CHRIS TEST")
    except Exception as e:
        out.write(f"\n[session ended: {type(e).__name__}]\n")
    open(f"{OUT}/{tag}.txt", "w").write(out.getvalue())
    return out.getvalue()

def roundtrip(tag):
    """load + save into a copy must give identical bytes"""
    c = OUT + "/rt"; shutil.rmtree(c, ignore_errors=True); shutil.copytree(G, c)
    Game.load(c).save()
    bad = [f for f in sorted(os.listdir(G)) if f.endswith(".DAT") and
           not filecmp.cmp(os.path.join(G, f), os.path.join(c, f), shallow=False)]
    print(f"{tag}: load/save round trip", "IDENTICAL" if not bad else f"DIFFERS {bad}")

def state(tag):
    g = Game.load(G); pl = g.player(1); home = g.planets[pl.home - 1]
    fl = [(f.number, f.x, f.y, f.mission, dict((k, v) for k, v in f.ships().items() if v)) for f in g.fleets_of(1)]
    print(f"{tag}: year {g.year} planets {pl.planets} prod {pl.total_prod} stored@home {home.stored:.1f} "
          f"queue DD {home.queued(1)} dock DD {home.stardock(1)} fleets {fl}")
    return g

roundtrip("new")
g = Game.load(G)
home = g.planets[0]
session("s1-join", ["", "j", "y", "Alpha", "y", "", "Homeworld", "y", "q", "y"])
g = state("after join")
pl = g.player(1); home = g.planets[pl.home - 1]
others = sorted(((R.distance(home.x, home.y, p.x, p.y), i, p) for i, p in enumerate(g.planets) if not p.owner), key=lambda t: t[:2])
tgt, tgt2 = others[0][2], others[1][2]
print("colonize target", (tgt.x, tgt.y), "view target", (tgt2.x, tgt2.y))
session("s2-orders", ["", "p;b;s;1;2;0", "q", "q",
                      "f", "o", "1", "12", str(tgt.x), str(tgt.y), "", "y", "",
                      "o", "3", "9", str(tgt2.x), str(tgt2.y), "", "y", "", "q", "q", "y"])
state("after orders"); roundtrip("orders")
for yr in range(1, 5):
    maint.run(G, seed=yr)
    state(f"after turn {yr}"); roundtrip(f"turn {yr}")
    if yr == 1:
        session("s3-after-turn1", ["n", "n", "", "Colony", "y", "", "p", "c", "f", "1", "2", "0", "", "", "q", "q", "q", "y"] + ["q", "y"] * 3)
    else:
        session(f"s{yr+2}-turn{yr}", ["n", "n", "", "", "d", "y", "", "q", "y"] + ["q", "y"] * 3)
g = state("final")
print("reports/messages for empire 1:", len(g.reports(1)))
