#!/usr/bin/env python3
"""Run our turn program on an experiment's base snapshot and diff the result
against what the original ECMAINT wrote from the same base."""
import sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from dos import diff_dirs, RS, SNAPS
from estcon import maint
PAIRS = [("e03c-joined-exited", "e08-maint-noorders"), ("e10-order-f3-view", "e11-maint-view"),
         ("e05-build-1dd", "e12-maint-build-dd"), ("e13-build-mix", "e14-maint-mix"),
         ("e16-build-BB", "e17-maint-BB"), ("e24-build-SB", "e24b-maint-SB"),
         ("e25-order-colonize", "e25b-maint1"), ("e30-order-moves", "e31-maint-moves"), ("f2-orig-session", "f3-orig-maint"), ("f4-ec2-4turns-v2", "f5-orig-maint")]
SKIP = {"RANKINGS.TXT", "DORINFO1.DEF"}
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
    return bad
if __name__ == "__main__":
    for b, o in PAIRS:
        bad = compare(b, o)
        print(f"{o:24s}", "IDENTICAL" if not bad else "")
        for f, v in bad.items():
            print("   ", f, v if isinstance(v, str) else (len(v), v[:12]))
