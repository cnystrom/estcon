#!/usr/bin/env python3
"""Replay each logged order-entry experiment in OUR player program from the
same base files, and diff the data files against what the original wrote."""
import sys, os, re, shutil, io, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from dos import diff_dirs, RS, SNAPS
from estcon.term import Term
from estcon.game import play
from estcon import compat
compat.ORIGINAL = True   # v1.5's text for the fixes in IMPROVEMENTS
SKIP = {"DORINFO1.DEF"}
def parse(log):
    base = keys = None
    for l in open(log):
        if l.startswith("base="): base = l[5:].strip()
        if l.startswith("keys="): keys = l[5:].strip()
    return base, keys
def to_lines(keys):
    out = []
    for k in re.split(r" (?=L:|Return\b)", keys):
        out.append("" if k == "Return" else k[2:])
    return out
def run(eid, extra_prefix=()):
    base, keys = parse(f"log/{eid}.txt")
    t = "/tmp/cmpui-" + eid
    shutil.rmtree(t, ignore_errors=True); shutil.copytree(os.path.join(SNAPS, base), t)
    lines = ["", *extra_prefix] + to_lines(keys) + ["q"] * 5 + ["y"]
    play(t, Term(io.StringIO("\n".join(lines) + "\n"), io.StringIO(), ansi=False), "CHRIS TEST")
    d = diff_dirs(os.path.join(SNAPS, eid), t)
    for k in list(d):
        if k in SKIP: d.pop(k)
    if "MESSAGES.DAT" in d and not isinstance(d["MESSAGES.DAT"], str):
        # bytes after a message line's length are leftover memory in the
        # original's records; they carry no meaning
        orig = open(os.path.join(SNAPS, eid, "MESSAGES.DAT"), "rb").read()
        ch = [(o, a, b) for o, a, b in d["MESSAGES.DAT"]["changes"]
              if not (o % 85 < 73 and o % 85 > orig[o - o % 85])]
        if ch: d["MESSAGES.DAT"]["changes"] = ch
        else: d.pop("MESSAGES.DAT")
    return {f: (v if isinstance(v, str) else [(o // RS[f], o % RS[f], a, b) if f in RS else (o, a, b) for o, a, b in v["changes"]]) for f, v in d.items()}
if __name__ == "__main__":
    ids = sys.argv[1:] or ["e06-build-ARMY", "e06-build-CA", "e06-build-ET", "e06-build-GB", "e06-build-SC",
        "e06-build-TT", "e07-tax65", "e10-order-f3-view", "e13-build-mix", "e15-comm-CA", "e15-comm-ET",
        "e15-comm-SC", "e15-comm-TT", "e16-build-BB", "e18-comm-BB", "e20-autopilot", "e22-msg-self",
        "e23-msg-2lines", "e24-build-SB", "e25-order-colonize", "e27-build-SB2", "e28-join", "e28b-merge", "e30-order-moves",
        "m1", "m2", "m3", "m4", "m5", "rd1", "uS1", "uT1"]
    ok = 0
    for e in ids:
        d = run(e)
        print(f"{e:22s}", "IDENTICAL" if not d else d)
        ok += not d
    print(f"{ok}/{len(ids)} identical")
