# EC 2.0 - public domain (Unlicense). See LICENSE.
"""BBS drop files: DORINFOx.DEF and DOOR.SYS."""
from __future__ import annotations

import os

from .formats import read_bytes
from dataclasses import dataclass


@dataclass
class DropInfo:
    user: str
    ansi: bool
    minutes: int = 60
    node: int = 1
    source: str = ""


def read_dorinfo(path: str) -> DropInfo:
    """DORINFO1.DEF: line 7 first name, 8 last name, 10 graphics (0 = none),
    12 minutes left."""
    lines = read_bytes(path).decode("cp437", "replace").splitlines()
    get = lambda i, d="": lines[i].strip() if len(lines) > i else d
    user = f"{get(6)} {get(7)}".strip()
    try:
        ansi = int(get(9, "0") or 0) > 0
    except ValueError:
        ansi = False
    try:
        mins = int(get(11, "60") or 60)
    except ValueError:
        mins = 60
    return DropInfo(user=user, ansi=ansi, minutes=mins, source=path)


def read_doorsys(path: str) -> DropInfo:
    """DOOR.SYS (GAP 52-line format): line 4 node, 10 user name,
    19 minutes left, 20 graphics "GR"/"NG", 36 alias."""
    lines = read_bytes(path).decode("cp437", "replace").splitlines()
    get = lambda i, d="": lines[i].strip() if len(lines) > i else d
    user = get(35) or get(9)
    try:
        mins = int(get(18, "60") or 60)
    except ValueError:
        mins = 60
    try:
        node = int(get(3, "1") or 1)
    except ValueError:
        node = 1
    return DropInfo(user=user, ansi=get(19, "GR").upper() != "NG", minutes=mins,
                    node=node, source=path)


def read_drop(path: str) -> DropInfo:
    """Read a drop file, or search a directory for one."""
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            up = name.upper()
            if up == "DOOR.SYS" or (up.startswith("DORINFO") and up.endswith(".DEF")):
                return read_drop(os.path.join(path, name))
        raise FileNotFoundError(f"no DOOR.SYS or DORINFOx.DEF in {path}")
    if os.path.basename(path).upper() == "DOOR.SYS":
        return read_doorsys(path)
    return read_dorinfo(path)
