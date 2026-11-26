#!/usr/bin/env python3
"""screencmp.py: compare what the original showed (screenshots read back with
screen.py) with what EC 2.0 prints for the same keys from the same files.
EC 2.0's line output is laid onto an 80x24 screen the way a terminal scrolls."""
import io, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
import screen
from dos import SNAPS
from estcon.term import Term
from estcon.game import play
from estcon import spelling, compat
# v1.5's straight-line ETA and report texts (EC 2.0 fixes, IMPROVEMENTS)
compat.ORIGINAL = True

class Out(Exception):
    pass

def ours(base, keys, user="CHRIS TEST"):
    t = "/tmp/scmp"; shutil.rmtree(t, ignore_errors=True); shutil.copytree(os.path.join(SNAPS, base), t)
    out = io.StringIO()
    term = Term(io.StringIO(""), out, ansi=False)
    queue = list(keys)
    def rl():
        if not queue:
            raise Out
        s = queue.pop(0); out.write(s + "\n"); return s
    term._readline = rl
    try:
        play(t, term, user)
    except (Out, EOFError, SystemExit):
        pass
    lines = out.getvalue().replace("\r", "").split("\n")
    return [l[:80] for l in lines[-24:]]

def compare(png, base, keys):
    # EC 2.0 fixes the original's typos: compare in EC 2.0's spelling
    orig = [spelling.fix_screen(l.rstrip()) for l in screen.read(png)[:24]]
    mine = [l.rstrip() for l in ours(base, keys)]
    mine = [""] * (24 - len(mine)) + mine
    # the original's cursor may sit after the prompt; compare row by row
    # "\u00bf" is a glyph screen.py could not decode: it matches any one character
    def same(o, m):
        o, m = o.rstrip(), m.rstrip()
        if o.endswith("\u00bf") and len(o) > len(m):
            o = o[:-1].rstrip()          # the blinking cursor after a prompt
        return len(o) == len(m) and all(a == b or a == "\u00bf" for a, b in zip(o, m))
    bad = [(i, o, m) for i, (o, m) in enumerate(zip(orig, mine)) if not same(o, m)]
    return bad

if __name__ == "__main__":
    import json
    for png, base, keys in json.load(open(sys.argv[1])):
        bad = compare(png, base, keys)
        print(f"{os.path.basename(png):28s}", "IDENTICAL" if not bad else f"{len(bad)} rows differ")
        for i, o, m in bad[:6]:
            print(f"   {i:2d} orig: {o!r}\n      ours: {m!r}")
