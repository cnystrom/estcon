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
difficulty is classic, where a classic game stays the original BBS play
(worlds named only by players, once, when colonized) unless the sysop sets
the classic flag to improved (`estcon new|config --classic improved`)."""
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


ORIGINAL, IMPROVED = "original", "improved"


def _as_bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v.strip().lower() in ("true", "on", "yes", "false", "off", "no"):
        return v.strip().lower() in ("true", "on", "yes")
    return None


def planet_names(path: str) -> bool:
    """Is planet naming on? An explicit `planet_names` in EC2.CFG decides;
    without it, naming is on unless the difficulty is classic. A classic
    game with no setting stays the original BBS play, so existing and new
    classic games are unchanged until the sysop sets `--classic improved`."""
    from . import compat
    if compat.ORIGINAL:
        return False
    cfg = load(path)
    v = _as_bool(cfg.get("planet_names"))
    if v is not None:
        return v
    return difficulty(path) != "classic"


def classic_rules(path: str) -> str:
    """`original` or `improved`. Easy, normal and hard are the improved game
    (unless planet_names is explicitly off). A classic game is original
    unless planet_names is on (`--classic improved`)."""
    return IMPROVED if planet_names(path) else ORIGINAL


def set_classic_rules(path: str, rules: str) -> dict:
    """Set the classic original/improved flag. `improved` turns planet naming
    on; `original` turns it off (and, at classic difficulty, removes the
    key so the default stays original)."""
    rules = str(rules or "").strip().lower()
    if rules not in (ORIGINAL, IMPROVED):
        raise ValueError("classic rules must be original or improved")
    if rules == IMPROVED:
        return save(path, planet_names=True)
    if difficulty(path) == "classic":
        return unset(path, "planet_names")
    return save(path, planet_names=False)
