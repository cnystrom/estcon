# EC 2.0 - public domain (Unlicense). See LICENSE.
"""BBS drop files: DORINFOx.DEF, DOOR.SYS, DOOR32.SYS and CHAIN.TXT."""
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
    comm_type: int = 0        # DOOR32.SYS: 0 local, 1 serial, 2 telnet
    handle: int = 0           # DOOR32.SYS: the socket the BBS hands over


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


def _int(s: str, default: int) -> int:
    try:
        return int(s.strip() or default)
    except ValueError:
        return default


def read_door32(path: str) -> DropInfo:
    """DOOR32.SYS [IMPROVEMENTS 9]: 1 comm type (0 local, 1 serial, 2 telnet),
    2 comm or socket handle, 3 baud, 4 BBS name, 5 user record, 6 real name,
    7 alias, 8 security, 9 minutes left, 10 emulation (0 ASCII, 1 ANSI,
    2 Avatar, 3 RIP, 4 MaxGfx), 11 node."""
    lines = read_bytes(path).decode("cp437", "replace").splitlines()
    get = lambda i, d="": lines[i].strip() if len(lines) > i else d
    return DropInfo(user=get(6) or get(5), ansi=_int(get(9, "1"), 1) >= 1,
                    minutes=_int(get(8, "60"), 60), node=_int(get(10, "1"), 1),
                    source=path, comm_type=_int(get(0, "0"), 0), handle=_int(get(1, "0"), 0))


def read_chaintxt(path: str) -> DropInfo:
    """CHAIN.TXT (WWIV) [IMPROVEMENTS 9]: 1 user number, 2 alias, 3 real
    name, 14 ANSI (1/0), 16 seconds left; the node is not in the file."""
    lines = read_bytes(path).decode("cp437", "replace").splitlines()
    get = lambda i, d="": lines[i].strip() if len(lines) > i else d
    secs = _int(get(15, "3600").split(".")[0], 3600)
    return DropInfo(user=get(1) or get(2), ansi=get(13, "1") == "1",
                    minutes=max(1, secs // 60), source=path)


DROP_NAMES = ("DOOR32.SYS", "DOOR.SYS", "CHAIN.TXT")


def read_drop(path: str) -> DropInfo:
    """Read a drop file, or search a directory for one."""
    if os.path.isdir(path):
        names = {n.upper(): n for n in os.listdir(path)}
        for want in DROP_NAMES:
            if want in names:
                return read_drop(os.path.join(path, names[want]))
        for up, name in sorted(names.items()):
            if up.startswith("DORINFO") and up.endswith(".DEF"):
                return read_drop(os.path.join(path, name))
        raise FileNotFoundError(f"no DOOR32.SYS, DOOR.SYS, CHAIN.TXT or DORINFOx.DEF in {path}")
    base = os.path.basename(path).upper()
    if base == "DOOR32.SYS":
        return read_door32(path)
    if base == "CHAIN.TXT":
        return read_chaintxt(path)
    if base == "DOOR.SYS":
        return read_doorsys(path)
    return read_dorinfo(path)
