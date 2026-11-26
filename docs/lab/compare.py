#!/usr/bin/env python3
"""Run our turn program on an experiment's base snapshot and diff the result
against what the original ECMAINT wrote from the same base."""
import sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from dos import diff_dirs, RS, SNAPS
from estcon import maint, spelling
# EC 2.0 fixes the original's typos; compare in the original's spelling
maint.TEXT_HOOK = spelling.to_original
PAIRS = [("e03c-joined-exited", "e08-maint-noorders"), ("e10-order-f3-view", "e11-maint-view"),
         ("e05-build-1dd", "e12-maint-build-dd"), ("e13-build-mix", "e14-maint-mix"),
         ("e16-build-BB", "e17-maint-BB"), ("e24-build-SB", "e24b-maint-SB"),
         ("e25-order-colonize", "e25b-maint1"), ("e30-order-moves", "e31-maint-moves"), ("f2-orig-session", "f3-orig-maint"), ("f4-ec2-4turns-v2", "f5-orig-maint"),
         ("e25b-maint1", "e25c-maint2"), ("e25c-maint2", "e25d-maint3"),
         ("m1", "m1-t1"), ("m1-t1", "m1-t2"), ("m2", "m2-t1"), ("m2-t1", "m2-t2"),
         ("m3", "m3-t1"), ("m3-t1", "m3-t2"), ("m4", "m4-t1"), ("m4-t1", "m4-t2"),
         ("m5", "m5-t1"), ("m5-t1", "m5-t2"),
         ("cI", "cI-t1")]
SKIP = {"RANKINGS.TXT", "DORINFO1.DEF"}

def rankings_norm(path):
    """RANKINGS.TXT minus the two lines allowed to differ: the title (EC 2.0's
    deliberate difference) and the creation time stamp."""
    try:
        ls = open(path, "rb").read().decode("cp437").split("\r\n")
    except FileNotFoundError:
        return None
    return [l for i, l in enumerate(ls) if i != 0 and not l.startswith("Creation Date:")]

# fields that the original fills from its clock-seeded random numbers:
# planet current production (R48 at 3..8) and the intel copy of it (29)
RANDOM = {"PLANETS.DAT": set(range(3, 15)), "DATABASE.DAT": {29, 30, 31}}   # production, and stored points that follow from it
def compare(base, orig, verbose=False):
    t = "/tmp/cmp-" + orig
    shutil.rmtree(t, ignore_errors=True); shutil.copytree(os.path.join(SNAPS, base), t)
    maint.run(t, seed=1)
    d = diff_dirs(os.path.join(SNAPS, orig), t)
    bad = {}
    for f, v in d.items():
        if f in SKIP or f.endswith(".SAV"): continue
        if isinstance(v, str): bad[f] = v; continue
        rs = RS.get(f)
        bad[f] = [(o // rs, o % rs, a, b) if rs else (o, a, b) for o, a, b in v["changes"]]
    if rankings_norm(os.path.join(SNAPS, orig, "RANKINGS.TXT")) != rankings_norm(os.path.join(t, "RANKINGS.TXT")):
        bad["RANKINGS.TXT"] = "differs beyond title/date"
    return bad

def random_only(bad):
    return bad and all(f in RANDOM and not isinstance(v, str) and all(x[1] in RANDOM[f] for x in v)
                       for f, v in bad.items())
if __name__ == "__main__":
    pairs = [p for p in PAIRS if not sys.argv[1:] or p[1] in sys.argv[1:]]
    n_id = n_rand = 0
    for b, o in pairs:
        bad = compare(b, o)
        n_id += not bad; n_rand += bool(random_only(bad))
        print(f"{o:24s}", "IDENTICAL" if not bad else ("SAME EXCEPT RANDOM GROWTH" if random_only(bad) else ""))
        for f, v in bad.items():
            print("   ", f, v if isinstance(v, str) else (len(v), v[:12]))
    print(f"{n_id}/{len(pairs)} identical, {n_rand} more identical except random growth")
