#!/usr/bin/env python3
# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Make screenshots of our game for the docs: play scripted sessions with
the input echoed (as a terminal would) and render the last screen."""
import io, os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estcon.state import new_game, Game
from estcon.term import Term
from estcon.game import play
from estcon import maint
import ansishot


class EchoIn:
    """Input that echoes what is 'typed', and stops at a marker."""
    def __init__(self, lines, out):
        self.lines, self.out = list(lines), out

    def readline(self):
        if not self.lines:
            return ""
        l = self.lines.pop(0)
        if l == "<SNAP>":
            return ""
        return l + "\n"


def shot(path, lines, out_png, user="CHRIS TEST"):
    out = io.StringIO()
    t = Term(EchoIn(lines, out), out, ansi=True)
    t.inp.echoes = True
    # echo typed input like a terminal would
    orig = t._readline
    def rl():
        s = orig()
        t.out.write(s + "\n")
        return s
    t._readline = rl
    play(path, t, user)
    ansishot.to_png(ansishot.render(out.getvalue()), out_png)


if __name__ == "__main__":
    dest = sys.argv[1]
    os.makedirs(dest, exist_ok=True)
    g = "/tmp/estcon-shots"
    shutil.rmtree(g, ignore_errors=True)
    new_game(g, 4, seed=5)
    J = ["", "", "j", "y", "Alpha", "y", "", "Homeworld", "y"]
    shot(g, ["", "", "<SNAP>"], f"{dest}/ours-first-time.png")
    shot(g, ["t", "", "<SNAP>"], f"{dest}/ours-tutorial.png")
    shot(g, J + ["<SNAP>"], f"{dest}/ours-main-menu.png")
    shot(g, ["", "d", "y", "<SNAP>"], f"{dest}/ours-empire-report.png")
    shot(g, ["", "p", "b", "s", "<SNAP>"], f"{dest}/ours-build.png")
    shot(g, ["", "f", "o", "3", "<SNAP>"], f"{dest}/ours-missions.png")
    shot(g, ["", "f", "b", "<SNAP>"], f"{dest}/ours-fleets.png")
    shot(g, ["", "f", "o", "3", "1", "10", "10", "", "<SNAP>"], f"{dest}/ours-order.png")
    shot(g, ["", "g", "c", "2", "<SNAP>"], f"{dest}/ours-message-to.png")
    shot(g, ["", "h", "f", "<SNAP>"], f"{dest}/ours-help.png")
    shot(g, ["", "g", "c", "*", "Treaty talks at 3010, all welcome.", "", "<SNAP>"],
         f"{dest}/ours-message-all.png")
    maint.run(g, seed=1)
    shot(g, ["", "v", "", "", "<SNAP>"], f"{dest}/ours-starmap.png")
