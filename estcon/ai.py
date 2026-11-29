# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Difficulty levels for computer-run empires (IMPROVEMENTS 17).

The sysop picks one level per game (EC2.CFG, `estcon config`):

classic  the original's autopilot/rogue play, unchanged: defend home, random
         builds (Turn.autopilot, observed in tE/tF). The weakest.
easy     classic, plus: idle colony ships settle the nearest free world, and
         every world (not only home) builds its own defences.
normal   easy, plus expansion: tax 55%, colony ships and scouts are built and
         sent out, and defences grow with each world's worth.
hard     normal, plus war: transports and warships are built, and a strike
         force invades the weakest known enemy world it can beat. Rogue
         empires treat every other empire as an enemy.

The computer only uses what its own database knows about other worlds.
Everything is stored in the normal data files; nothing new is written."""
from __future__ import annotations

import random

from . import rules as R
from .formats import DD, CA, BB, SC, TT, ET, SB, ARMY, GB, UNIT_COST
from .state import MAX_FLEETS

LEVELS = ("classic", "easy", "normal", "hard")
RANK = {name: i for i, name in enumerate(LEVELS)}

# Catalog of computer-empire names (each fits Player.name = PStr(27, 20)).
# Older saved games may still have the legacy name "Rogues".
LEGACY_AI_NAME = "Rogues"
AI_EMPIRE_NAMES = (
    "Esterian Hegemony",
    "Stellar Concord",
    "Iron Syndicate",
    "Valkyrie Directorate",
    "Orion Dominion",
    "Cygnus Collective",
    "Draconis Imperium",
    "Aurelian League",
    "Vega Freeholds",
    "Solari Covenant",
    "Kestrel Armada",
    "Nebula Consortium",
    "Hyperion Ascendancy",
    "Centauri Republic",
    "Obsidian Compact",
    "Altair Sovereign",
    "Polaris Federation",
    "Helios Combine",
    "Taurus Vanguard",
    "Lyra Star Empire",
)


def _ai_name_variant(base: str, generation: int) -> str:
    """generation 1 is the catalog name; 2 appends " II", staying <= 20 characters."""
    if generation <= 1:
        return base
    if generation == 2:
        suffix = " II"
        return f"{base[:17].rstrip()}{suffix}"
    suffixes = {3: " III", 4: " IV", 5: " V"}
    suffix = suffixes.get(generation, f" {generation}")
    room = max(1, 20 - len(suffix))
    return f"{base[:room].rstrip()}{suffix}"


def is_stock_ai_name(name: str) -> bool:
    """True for a catalog name, a generated suffix variant, or the legacy 'Rogues'."""
    n = (name or "").strip()
    if not n:
        return False
    key = n.casefold()
    if key == LEGACY_AI_NAME.casefold():
        return True
    for base in AI_EMPIRE_NAMES:
        for gen in range(1, 6):
            if _ai_name_variant(base, gen).casefold() == key:
                return True
    return False


def pick_ai_empire_names(count, used_names=(), rng=None):
    """Return `count` unique catalog names, skipping any already in use.

    Names already used by existing or human empires are excluded
    (case-insensitive). If more names are needed than the 20-name catalog
    can supply, later names append " II" (then " III", ...) while staying
    at most 20 characters.
    """
    count = int(count)
    if count <= 0:
        return []
    rng = random if rng is None else rng
    used = {(n or "").strip().casefold() for n in used_names if (n or "").strip()}

    def take(name: str) -> bool:
        key = name.casefold()
        if not name or len(name) > 20 or key in used:
            return False
        used.add(key)
        return True

    out = []
    pool = [n for n in AI_EMPIRE_NAMES if n.casefold() not in used]
    rng.shuffle(pool)
    for name in pool:
        if len(out) >= count:
            break
        if take(name):
            out.append(name)

    generation = 2
    while len(out) < count and generation <= 5:
        bases = list(AI_EMPIRE_NAMES)
        rng.shuffle(bases)
        for base in bases:
            if len(out) >= count:
                break
            name = _ai_name_variant(base, generation)
            if take(name):
                out.append(name)
        generation += 1

    if len(out) < count:
        raise ValueError(f"could not invent {count} unique AI empire names")
    return out


def dist(a, b) -> float:
    return R.distance(a.x, a.y, b.x, b.y)


class Planner:
    def __init__(self, turn, e: int, home, level: str, rogue: bool):
        self.t, self.g, self.e, self.home = turn, turn.g, e, home
        self.level = RANK[level]
        self.rogue = rogue
        self.mine = [f for f in turn.fleets() if f.owner == e]

    # ------------------------------------------------------------ knowledge
    def known(self, p):
        return self.g.intel_for(self.e, self.g.planet_no(p))

    def free_worlds(self):
        """Worlds we believe unowned (or have never seen), nearest first."""
        out = []
        for p in self.g.planets:
            if p.owner == self.e:
                continue
            it = self.known(p)
            if it.owner in (0, 0xFF):
                out.append(p)
        return sorted(out, key=lambda p: (dist(self.home, p), self.g.planet_no(p)))

    def targeted(self, mission):
        return {(f.tx, f.ty) for f in self.mine if f.mission == mission}

    def can_add_fleet(self) -> bool:
        return self.g.live_fleet_count(self.e) < MAX_FLEETS

    def commission(self, p, ships: dict):
        f = self.g.new_fleet(self.e, p.x, p.y)
        for u, n in ships.items():
            attr = self.t.SHIP_ATTR[u]
            setattr(f, attr, getattr(f, attr) + n)
            p.set_stardock(u, p.stardock(u) - n)
        f.max_speed = f.slowest()
        f.roe = 6 if f.combat() else 0
        f.flag34 = 1
        self.mine.append(f)
        return f

    def order(self, f, mission, p):
        f.mission, f.tx, f.ty, f.speed, f.flag34 = mission, p.x, p.y, f.max_speed, 1

    # ------------------------------------------------------------ steps
    def before_merge(self):
        """Take colony ships and scouts out of the stardock before the
        classic step folds everything into the home guard (normal and up)."""
        if self.level < RANK["normal"]:
            return
        for u in (ET, SC):
            n = self.home.stardock(u)
            if n and self.can_add_fleet():
                for _ in range(n):
                    if self.can_add_fleet():
                        self.commission(self.home, {u: 1})

    def split(self, f, attr: str):
        """Detach one kind of ship from f into a new fleet."""
        n = self.g.new_fleet(self.e, f.x, f.y)
        setattr(n, attr, getattr(f, attr))
        setattr(f, attr, 0)
        n.fx, n.fy, n.tick = f.fx, f.fy, f.tick
        n.max_speed, f.max_speed = n.slowest(), f.slowest()
        n.roe = 0
        self.mine.append(n)
        return n

    def settle(self):
        """Idle colony ships go to the nearest free world nobody is heading
        for; a guard fleet that carries them lets them go."""
        busy = self.targeted(R.COLONIZE)
        # easy: one new colony order a year, close to home; normal: every
        # colony ship, within 10 sectors; hard: anywhere
        reach = {RANK["easy"]: 5, RANK["normal"]: 10}.get(self.level, 1e9)
        orders = 1 if self.level == RANK["easy"] else 1 << 30
        if self.level == RANK["easy"] and busy:
            return
        free = [p for p in self.free_worlds() if dist(self.home, p) <= reach]
        for f in list(self.mine):
            if orders <= 0:
                return
            if not f.et or f.mission not in (R.NONE, R.SEEK_HOME, R.GUARD_WORLD, R.GUARD_SB) \
                    or not free:
                continue
            spot = next((p for p in sorted(free, key=lambda p: dist(f, p))
                         if (p.x, p.y) not in busy), None)
            if spot is None:
                return
            if f.total_ships() != f.et:
                if not self.can_add_fleet():
                    return
                f = self.split(f, "et")
            self.order(f, R.COLONIZE, spot)
            busy.add((spot.x, spot.y))
            orders -= 1

    def scout(self):
        """Idle scouts view the nearest world we know nothing about."""
        busy = self.targeted(R.VIEW)
        for f in self.mine:
            if f.sc and not f.combat() and not f.et and f.mission in (R.NONE, R.SEEK_HOME):
                for p in self.free_worlds():
                    if self.known(p).owner == 0xFF and (p.x, p.y) not in busy:
                        self.order(f, R.VIEW, p)
                        busy.add((p.x, p.y))
                        break

    def enemies(self):
        pl = self.g.player(self.e)
        if self.rogue and self.level >= RANK["hard"]:
            for o in range(1, len(self.g.players) + 1):
                if o != self.e and self.g.player(o).active:
                    pl.set_enemy(o, True)
        return [o for o in range(1, len(self.g.players) + 1) if o != self.e and pl.enemy(o)]

    def attack(self):
        """Hard: a strike force from the home guard invades the weakest
        known enemy world it can beat."""
        foes = self.enemies()
        if not foes or not self.can_add_fleet():
            return
        guard = [f for f in self.mine if (f.x, f.y) == (self.home.x, self.home.y)
                 and f.mission in (R.GUARD_WORLD, R.GUARD_SB) and f.speed == 0]
        if not guard or self.targeted(R.INVADE):
            return
        g0 = guard[0]
        targets = []
        for p in self.g.planets:
            it = self.known(p)
            if it.owner in foes and p.owner != self.e:
                # unknown defences (a view report gives only owner and
                # potential): assume what a well-run world of that worth has
                pot = it.potential if it.potential != 0xFF else 100
                bat = it.batteries if it.batteries != 0xFFFF else 1 + pot // 40
                arm = it.armies if it.armies != 0xFFFF else 5 + pot // 5
                need_fire = bat * R.ATTACK[GB] * 2 + 1
                need_arm = int(arm * 1.5) + 3
                targets.append((need_fire + need_arm + dist(self.home, p), p, need_fire, need_arm))
        if not targets:
            return
        _, p, need_fire, need_arm = min(targets, key=lambda x: x[0])
        fire = lambda f: f.dd * R.ATTACK[DD] + f.ca * R.ATTACK[CA] + f.bb * R.ATTACK[BB]
        armies = min(g0.tt, self.home.armies - 5)     # keep a home garrison
        if fire(g0) < need_fire * 1.5 or armies < need_arm:
            return
        # take what is needed, keep the rest guarding home
        f = self.g.new_fleet(self.e, self.home.x, self.home.y)
        for attr, u in (("bb", BB), ("ca", CA), ("dd", DD)):
            while getattr(g0, attr) and fire(f) < need_fire * 1.5:
                setattr(g0, attr, getattr(g0, attr) - 1)
                setattr(f, attr, getattr(f, attr) + 1)
        g0.tt -= armies
        f.tt, f.tt_loaded = 0, armies
        self.home.armies -= armies
        g0.max_speed, f.max_speed = g0.slowest(), f.slowest()
        f.roe = 8
        self.mine.append(f)
        self.order(f, R.INVADE, p)

    def builds(self, has_base: bool) -> dict[int, dict[int, int]]:
        """Build orders per planet number."""
        g, out = self.g, {}
        for p in g.owned(self.e):
            budget = int(p.stored)
            want: dict[int, int] = {}

            def buy(u, n):
                nonlocal budget
                n = min(n, budget // UNIT_COST[u])
                if n > 0:
                    want[u] = want.get(u, 0) + n
                    budget -= n * UNIT_COST[u]

            is_home = p is self.home
            if is_home and not has_base:
                buy(SB, 1)
            # defences grow with the world's worth
            gb_goal = 1 + p.potential // (40 if self.level >= RANK["normal"] else 60)
            buy(GB, gb_goal - p.batteries)
            arm_goal = 5 + p.potential // (10 if self.level >= RANK["normal"] else 15)
            if is_home and self.level >= RANK["hard"]:
                arm_goal += 60                 # the strike force's armies
            buy(ARMY, arm_goal - p.armies)
            if is_home and self.level >= RANK["normal"]:
                free = self.free_worlds()
                etacs = sum(f.et for f in self.mine) + p.stardock(ET)
                if free and etacs < 2:
                    buy(ET, 1)
                unknown = [q for q in free if self.known(q).owner == 0xFF]
                scouts = sum(f.sc for f in self.mine) + p.stardock(SC)
                if unknown and scouts < 1:
                    buy(SC, 1)
            if is_home and self.level >= RANK["hard"]:
                tts = sum(f.tt for f in self.mine) + p.stardock(TT) + p.queued(TT)
                buy(TT, min(max(0, 60 - tts), int(budget * 0.4) // UNIT_COST[TT]))
            if is_home:
                # what is left: warships, the best this budget buys
                for u in (BB, CA, DD):
                    buy(u, budget // UNIT_COST[u])
            else:
                buy(ARMY, budget // UNIT_COST[ARMY] // 2)
            if want:
                out[g.planet_no(p)] = want
        return out
