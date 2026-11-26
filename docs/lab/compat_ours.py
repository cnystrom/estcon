#!/usr/bin/env python3
"""Compatibility check, our files -> original programs.
Creates a game with OUR code, then lets the ORIGINAL ECGAME join it and
ECMAINT run a turn on it, with screenshots; then diffs what the original's
turn wrote against what our turn program writes from the same files."""
import sys, os, shutil, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from dos import *
from estcon.state import new_game
from estcon import maint
name = "C1"; G = gdir(name); LOG = "/workspace/esterian-conquest/lab/log"
shutil.rmtree(G, ignore_errors=True); os.makedirs(G)
new_game(G, 4, seed=int(sys.argv[1]) if len(sys.argv) > 1 else 5)
snapshot(G, SNAPS + "/c1a-ours-new")
d = Dos()
game(d, name)
for i in range(4): d.key("Return", pause=2)
d.shot(LOG + "/c1-firsttime.png")
d.line("j"); d.line("y"); d.line("Alpha"); d.line("y", pause=2.5)
d.key("Return", pause=2.5)
d.line("Homeworld"); d.line("y", pause=2.5)
d.shot(LOG + "/c1-joined.png")
d.line("d", pause=2); d.shot(LOG + "/c1-detail.png"); d.key("Return", pause=1.5)
d.line("f"); d.line("b", pause=2); d.shot(LOG + "/c1-fleets.png"); d.line("q")
d.line("q"); d.line("y", pause=3)
snapshot(G, SNAPS + "/c1b-orig-joined")
d.start(dosdir(name), r"..\ECMAINT /I /R", wait=3); time.sleep(12)
d.shot(LOG + "/c1-maint.png"); d.stop()
snapshot(G, SNAPS + "/c1c-orig-maint")
t = "/tmp/c1-ours-maint"; shutil.rmtree(t, ignore_errors=True)
shutil.copytree(SNAPS + "/c1b-orig-joined", t); maint.run(t, seed=1)
print(fmt_diff(diff_dirs(SNAPS + "/c1c-orig-maint", t), RS))
