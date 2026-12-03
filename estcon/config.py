# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Sysop options of one game, in EC2.CFG (JSON; the original ignores it).

difficulty: computer-run empires' level, "classic" (default, v1.5),
"easy", "normal" or "hard" (ai.py).
mode: "classic" (default, the original rules: open empires sit idle until
the sysop closes the game) or "drop-in" (open empires are computer-run and
newcomers take one over; dropin.py).
idle_turns: missed nightly turns before a drop-in player's empire is run by
the computer (0 = off). Default 3 in drop-in, 0 in classic.
ai_strategies: computer empire number -> its hidden strategy (ai.py);
never shown to players. ai_strategy_since: the year each was dealt.
ai_strategy_switch_chance: the yearly chance (default 0.02) that a
computer empire switches strategy, once it has kept one 5 years.
planet_names: true or false (planets.py). Computer-run empires name their
worlds from a theme that fits their empire name, and players can rename
their worlds (N on the PLANET menu). Absent, it is on unless the computer
difficulty is classic (the original's play), where worlds are named only by
players, once, when colonized."""
from __future__ import annotations

import json
import os

FILENAME = "EC2.CFG"
DEFAULTS = {"difficulty": "classic", "mode": "classic"}


def load(path: str) -> dict:
    cfg = dict(DEFAULTS)
    p = os.path.join(path, FILENAME)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            cfg.update(json.load(fh))
    return cfg


def save(path: str, **changes) -> dict:
    cfg = load(path)
    cfg.update(changes)
    with open(os.path.join(path, FILENAME), "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return cfg


def unset(path: str, *keys) -> dict:
    """Remove options from EC2.CFG (back to their defaults)."""
    cfg = load(path)
    for k in keys:
        cfg.pop(k, None)
    with open(os.path.join(path, FILENAME), "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return cfg


def difficulty(path: str) -> str:
    from .ai import LEVELS
    level = str(load(path).get("difficulty", "classic")).lower()
    return level if level in LEVELS else "classic"


def planet_names(path: str) -> bool:
    """Is planet naming on? An explicit `planet_names` in EC2.CFG decides;
    without it, naming is on unless the difficulty is classic (the original
    BBS play of computer empires, so a game made as before plays as before)."""
    from . import compat
    if compat.ORIGINAL:
        return False
    cfg = load(path)
    v = cfg.get("planet_names")
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v.strip().lower() in ("true", "on", "yes", "false", "off", "no"):
        return v.strip().lower() in ("true", "on", "yes")
    return difficulty(path) != "classic"
