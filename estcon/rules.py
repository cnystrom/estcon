# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Game rules as pure functions.

Tags in comments say where each rule comes from:
  [DOC] the original player/sysop manuals
  [OBS] seen in play of the original (experiment ids are in FORMATS.md)
  [OURS] our best guess where the original is not known yet
"""
from __future__ import annotations

import math

from .formats import DD, CA, BB, SC, TT, ET, SB, ARMY, GB, UNIT_COST, SHIP_SPEED

# Missions [DOC]
NONE, MOVE, SEEK_HOME, PATROL, GUARD_SB, GUARD_WORLD, BOMBARD, INVADE, BLITZ, \
    VIEW, SCOUT_SECTOR, SCOUT_SYSTEM, COLONIZE, JOIN, RENDEZVOUS, SALVAGE = range(16)

MISSION_NAMES = {
    NONE: "None (hold position)", MOVE: "Move Fleet (only)", SEEK_HOME: "Seek Home",
    PATROL: "Patrol a Sector", GUARD_SB: "Guard a Starbase",
    GUARD_WORLD: "Guard/Blockade a World", BOMBARD: "Bombard a World",
    INVADE: "Invade a World", BLITZ: "Blitz a World", VIEW: "View a World",
    SCOUT_SECTOR: "Scout a Sector", SCOUT_SYSTEM: "Scout a Solar System",
    COLONIZE: "Colonize a World", JOIN: "Join Another Fleet",
    RENDEZVOUS: "Rendezvous at Sector", SALVAGE: "Salvage Fleet",
}

# ROE thresholds [DOC]: our strength / their strength needed to engage
ROE_RATIO = {0: None, 1: 0.0, 2: 4.0, 3: 3.0, 4: 2.0, 5: 1.5, 6: 1.0,
             7: 1 / 1.5, 8: 0.5, 9: 1 / 3, 10: -1.0}

STARDATES = 52             # [OBS m1-m4] in-year ticks; reports show "NN/YEAR"
MAX_FLEET_SHIPS = 3000     # [DOC]
CONQUEST_DELAY = 2         # [DOC] conquered planets produce nothing for 2 turns
CONQ = 94                  # planet byte holding the conquest countdown

# [OURS] combat values. [DOC] says CA ~ 3 DD, BB ~ 3 CA, SB a bit more than a
# BB and tougher, GB ~ BB firepower but easier to hit.
ATTACK = {DD: 1.0, CA: 3.0, BB: 9.0, SB: 10.0, GB: 9.0, SC: 0.0, TT: 0.0, ET: 0.0}
HULL = {DD: 1.0, CA: 3.0, BB: 9.0, SB: 15.0, GB: 6.0, SC: 1.0, TT: 2.0, ET: 3.0}


def mission_allowed(m: int, ships: dict, loaded_tt: int) -> bool:
    """Which missions a fleet may take, by what it carries [DOC]."""
    combat = ships.get(DD, 0) + ships.get(CA, 0) + ships.get(BB, 0)
    if m in (GUARD_SB, GUARD_WORLD, BOMBARD):
        return combat > 0
    if m == INVADE:
        return combat > 0 and loaded_tt > 0
    if m == BLITZ:
        return loaded_tt > 0
    if m in (SCOUT_SECTOR, SCOUT_SYSTEM):
        return ships.get(SC, 0) > 0
    if m == COLONIZE:
        return ships.get(ET, 0) > 0
    return True


def distance(x1, y1, x2, y2) -> float:
    """Straight-line distance in sectors [OURS]."""
    return math.hypot(x2 - x1, y2 - y1)


def eta_years(dist: float, speed: int) -> float:
    if speed <= 0:
        return math.inf
    return dist / speed


def down(x: float, original=None) -> int:
    """Whole-number game values round down; lab comparisons keep the old rounding."""
    from . import compat
    if compat.ORIGINAL:
        return round(x) if original is None else original(x)
    return math.floor(x)


def converting(p) -> bool:
    """An owned world still converting its factories after a conquest."""
    from . import compat
    if compat.ORIGINAL:
        return False
    return bool(p.owner and (p.raw[CONQ] or p.status == 0))


def revenue(production: float, tax: int) -> float:
    """Points a planet adds to its store each year [OBS e11, e25]."""
    return production * tax / 100.0


def spend_cap(production: float, stored: float, has_base: bool) -> float:
    """Points that may be spent on one planet in a year [DOC]."""
    cap = production * (5 if has_base else 1)
    return max(0.0, min(stored, cap))


def growth(production: float, potential: int, tax: int, has_base: bool, rnd) -> float:
    """Next year's current production.

    Fitted to the original's behaviour [OBS g-series, FORMATS.md section 5]:
    a 71-point colony followed for 8 years at 0, 50, 65, 80 and 100% tax,
    and the 100-point home world alongside it.

    * At or below 65% tax, production gains about
      potential * 0.00152 * (70 - tax)^1.06 a year, slowing as the planet
      nears its potential, with a random spread of about +/-25%.
    * Above 65% tax production falls; the yearly loss fraction is about
      0.00256 * (tax - 65)^1.42 (12% a year at 80% tax, 40% at 100%).
      Production never drops below 1.0.
    * [DOC] a starbase lets a planet stand 67-70% and grow faster;
      [OURS] we use a 70% limit and 1.5x growth with a base.
    """
    pot = float(potential)
    limit = 70 if has_base else 65
    if tax > limit:
        loss = DECLINE_K * (tax - limit) ** DECLINE_P
        loss *= 0.85 + 0.3 * rnd.random()
        return max(1.0, round(production * (1.0 - min(0.95, loss)), 3))
    if production >= pot:
        return pot
    base = pot * GROWTH_K * max(0.0, 70 - tax) ** GROWTH_P
    if has_base:
        base *= 1.5
    eff = production / pot
    gain = base * math.sqrt(max(0.0, 1.0 - eff)) * (0.75 + 0.5 * rnd.random())
    return min(pot, round(production + gain, 3))


GROWTH_K = 0.00152
GROWTH_P = 1.06
DECLINE_K = 0.00256
DECLINE_P = 1.42


def fleet_strength(ships: dict) -> float:
    s = sum(ATTACK.get(u, 0) * n for u, n in ships.items())
    kinds = sum(1 for u in (DD, CA, BB) if ships.get(u, 0) > 0)
    # [DOC] mixed fleets fight better; [OURS] +10% per extra combat type
    return s * (1 + 0.1 * max(0, kinds - 1))


def will_engage(roe: int, mine: float, theirs: float, they_defenseless: bool) -> bool:
    if roe <= 0:
        return False
    if roe == 1:
        return they_defenseless
    if roe >= 10:
        return True
    if theirs <= 0:
        return True
    return mine / theirs >= ROE_RATIO[roe]


def salvage_value(ships: dict) -> int:
    """[DOC] about half the purchase price; [OBS tC, uS1] half of each
    ship's cost rounded up to a whole point (CA 8, DD 3, BB 23, TT 3):
    a DD, CA, scout, ETAC and transport gave 32, a BB and 2 TT 29."""
    return sum(n * ((UNIT_COST[u] + 1) // 2) for u, n in ships.items())
