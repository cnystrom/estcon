#!/usr/bin/env python3
"""mexp.py EID BASE [args]  -> run ECMAINT on a copy of BASE, snapshot+diff log"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dos import *
eid, base = sys.argv[1], sys.argv[2]; args = sys.argv[3] if len(sys.argv)>3 else "/I /R"
name = os.environ.get("G", "L2A")
restore(base, name); d = Dos()
d.start(dosdir(name), r"..\ECMAINT " + args, wait=3)
time.sleep(float(os.environ.get("MWAIT", "12")))
d.shot(f"/workspace/esterian-conquest/lab/log/{eid}.png"); d.stop()
out = SNAPS + "/" + eid; snapshot(gdir(name), out)
txt = f"# {eid}: ECMAINT {args}\nbase={base}\n" + fmt_diff(diff_dirs(SNAPS+"/"+base, out), RS) + "\n"
open(f"/workspace/esterian-conquest/lab/log/{eid}.txt", "w").write(txt); print(txt)
