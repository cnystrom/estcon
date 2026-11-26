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
    COLONIZE: "Colonize a World", JOIN: "Join another fleet",
    RENDEZVOUS: "Rendezvous at Sector", SALVAGE: "Salvage",
}

# ROE thresholds [DOC]: our strength / their strength needed to engage
ROE_RATIO = {0: None, 1: 0.0, 2: 4.0, 3: 3.0, 4: 2.0, 5: 1.5, 6: 1.0,
             7: 1 / 1.5, 8: 0.5, 9: 1 / 3, 10: -1.0}

STARDATES = 100            # [OURS] in-year ticks; reports show "NN/YEAR"
MAX_FLEET_SHIPS = 3000     # [DOC]
CONQUEST_DELAY = 2         # [DOC] conquered planets produce nothing for 2 turns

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


def revenue(production: float, tax: int) -> float:
    """Points a planet adds to its store each year [OBS e11, e25]."""
    return production * tax / 100.0


def spend_cap(production: float, stored: float, has_base: bool) -> float:
    """Points that may be spent on one planet in a year [DOC]."""
    cap = production * (5 if has_base else 1)
    return max(0.0, min(stored, cap))


def growth(production: float, potential: int, tax: int, has_base: bool, rnd) -> float:
    """Next year's current production.

    [OBS g-series] A new colony starts at 1.0 and gains a few points a year;
    the gain varies from year to year (it is random in the original).
    Lower tax grows faster [DOC]; a starbase speeds growth [DOC]; above
    65% (about 70% with a base) production falls [DOC].
    The constants are fitted to the g-series runs; see FORMATS.md.
    """
    pot = float(potential)
    limit = 70 if has_base else 65
    if tax > limit:
        # [OURS] decline above the tolerated rate
        loss = (tax - limit) / 100.0 * production * (0.5 + rnd.random())
        return max(1.0, production - loss)
    if production >= pot:
        return pot
    rate = GROWTH_BASE + GROWTH_TAX * (100 - tax) / 100.0
    if has_base:
        rate *= 1.5
    gain = (pot - production) * rate * (0.6 + 0.8 * rnd.random())
    gain = max(gain, 0.001)
    return min(pot, round(production + gain, 3))


GROWTH_BASE = 0.02     # refitted from observation, see FORMATS.md
GROWTH_TAX = 0.04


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
    """[DOC] about half the purchase price."""
    return sum(UNIT_COST[u] * n for u, n in ships.items()) // 2
