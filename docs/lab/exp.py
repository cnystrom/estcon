#!/usr/bin/env python3
"""exp.py EID BASE "description" key1 key2 ...   (keys as k.py) -> snapshot+diff log"""
import sys, subprocess, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dos import *
eid, base, desc, keys = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
name = os.environ.get("G", "L2A")
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), "k.py")
subprocess.run([K, "start", name, base], check=True)
subprocess.run([K, "keys"] + keys, check=True)
subprocess.run([K, "shot", f"/workspace/esterian-conquest/lab/log/{eid}.png"])
subprocess.run([K, "keys", "L:q", "L:q", "L:q", "L:q", "L:y"]); time.sleep(3)
subprocess.run([K, "stop"])
out = SNAPS + "/" + eid; snapshot(gdir(name), out)
txt = f"# {eid}: {desc}\nbase={base}\nkeys={' '.join(keys)}\n" + fmt_diff(diff_dirs(SNAPS+"/"+base, out), RS) + "\n"
open(f"/workspace/esterian-conquest/lab/log/{eid}.txt", "w").write(txt); print(txt)
