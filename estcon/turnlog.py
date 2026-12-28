# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Seeded, logged, replayable maintenance (IMPROVEMENTS 1).

Every turn run records, in the game's EC2TURNS directory (a new directory the
original ignores):

- EC2TURNS/<year>/ : a copy of the game's data files before the turn;
- EC2TURNS/MAINT.LOG : one JSON line per run with the start year, the number
  of years, the random seed, the time, the EC 2.0 version and a SHA-256 of
  every data file before and after.

replay() reruns a logged turn from its copy with its seed and checks that
every data file comes out byte for byte as logged.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import tempfile

from . import __version__

DIRNAME = "EC2TURNS"
LOGNAME = "MAINT.LOG"


def data_files(path: str) -> list[str]:
    """The game's data files: every .DAT plus GALAXY.MAP."""
    return sorted(n for n in os.listdir(path)
                  if os.path.isfile(os.path.join(path, n))
                  and (n.upper().endswith(".DAT") or n.upper() in ("GALAXY.MAP", "EC2JOINS.JSON")))


def hashes(path: str) -> dict[str, str]:
    out = {}
    for n in data_files(path):
        with open(os.path.join(path, n), "rb") as fh:
            out[n] = hashlib.sha256(fh.read()).hexdigest()
    return out


def snapshot(path: str, year: int) -> str:
    d = os.path.join(path, DIRNAME, str(year))
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    for n in data_files(path):
        shutil.copyfile(os.path.join(path, n), os.path.join(d, n))
    # the sysop options (difficulty, the computer empires' strategies) too,
    # so replay() plays the turn the same way; not part of the hashes
    cfg = os.path.join(path, "EC2.CFG")
    if os.path.exists(cfg):
        shutil.copyfile(cfg, os.path.join(d, "EC2.CFG"))
    return d


def append(path: str, entry: dict):
    os.makedirs(os.path.join(path, DIRNAME), exist_ok=True)
    with open(os.path.join(path, DIRNAME, LOGNAME), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")


def entries(path: str) -> list[dict]:
    p = os.path.join(path, DIRNAME, LOGNAME)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def entry(path: str, year: int) -> dict:
    """The last logged run that started in `year`."""
    found = [e for e in entries(path) if e["year"] == year]
    if not found:
        raise KeyError(f"no logged turn for year {year} in {path}")
    return found[-1]


def new_entry(year: int, years: int, seed: int, before: dict, kind: str = "turn") -> dict:
    return {"year": year, "years": years, "seed": seed, "kind": kind,
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "version": __version__, "before": before}


def replay(path: str, year: int, out: str | None = None) -> tuple[bool, list[str]]:
    """Rerun the logged turn of `year` from its copy into `out` (a temporary
    directory by default). Returns (identical, names of files that differ)."""
    from . import maint
    e = entry(path, year)
    src = os.path.join(path, DIRNAME, str(year))
    out = out or tempfile.mkdtemp(prefix="estcon-replay-")
    os.makedirs(out, exist_ok=True)
    for n in os.listdir(src):
        shutil.copyfile(os.path.join(src, n), os.path.join(out, n))
    if hashes(out) != e["before"]:
        return False, ["(the saved copy does not match the logged files)"]
    if e.get("kind") == "close":
        maint.close(out, seed=e["seed"], backup=False, write_rankings=False, log=False)
    else:
        maint.run(out, years=e["years"], seed=e["seed"], backup=False,
                  write_rankings=False, log=False)
    got = hashes(out)
    want = e["after"]
    bad = sorted(n for n in set(got) | set(want) if got.get(n) != want.get(n))
    return not bad, bad
