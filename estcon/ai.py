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
         empires treat every other empire as an enemy, unless their
         strategy keeps the peace.

Strategies (easy, normal and hard; classic ignores them): every computer
empire is dealt one of AI_STRATEGIES when it becomes computer-run (ECMAINT
/C, drop-in, a new EC2 game) and plays to it: diplomacy, tax, how far and
how fast it settles, which ships it buys, its defences, ROE, the odds it
wants before it attacks and how it picks a target. After a grace of
SWITCH_GRACE years an empire may switch to another strategy, with
ai_strategy_switch_chance a year (default 2%). Strategies are kept in
EC2.CFG ("ai_strategies"), never in the .DAT files, and never shown to
the players: they have to work them out from what an empire does.
An empire with no entry (an older game) is dealt one on its first turn.

The computer only uses what its own database knows about other worlds.
Everything else is stored in the normal data files."""
from __future__ import annotations

import random
from dataclasses import dataclass

from . import config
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


# Same value as dropin.ROGUE / maint.Turn.ROGUE (PLAYER.DAT active byte).
_ROGUE = 255


def rename_legacy_names(g, rng=None) -> int:
    """Give each computer-run empire still named 'Rogues' a unique catalog name.

    Older saved games were computerized before the catalog existed, so every
    computer seat may still say 'Rogues'. This renames those seats only.
    Player empires (including lapsed ones that kept their human name) are
    not touched, even if a player called their empire 'Rogues'. Computer
    empires that already have a catalog name are left alone. Returns how
    many were renamed. Caller saves.
    """
    targets = []
    used = []
    for pl in g.players:
        name = (pl.name or "").strip()
        if pl.active == _ROGUE and name.casefold() == LEGACY_AI_NAME.casefold():
            targets.append(pl)
        elif name:
            used.append(name)
    names = pick_ai_empire_names(len(targets), used_names=used, rng=rng)
    for pl, name in zip(targets, names):
        pl.name = name
    return len(targets)


# ------------------------------------------------------------ strategies
AI_STRATEGIES = (
    "peaceful",
    "isolationist",
    "expansionist",
    "militant",
    "dreadnought",
    "swarm",
    "fortress",
    "combined_arms",
    "raider",
    "opportunist",
)
SWITCH_CHANCE = 0.02       # default ai_strategy_switch_chance, per empire per year
SWITCH_GRACE = 5           # years a strategy is kept before it may switch
INF = float("inf")


@dataclass(frozen=True)
class Strategy:
    """How one computer empire plays. The defaults are the plain level
    play (no strategy: a player's own empire on autopilot)."""
    name: str = ""
    tax: int = 55
    war: str = "all"           # all (hard only), retaliate, neighbors, expand, weakest
    neighbors: int = 2         # how many nearest empires "neighbors" declares on
    reach: float | None = None     # colony reach in sectors; None = the level's
    by_potential: bool = False     # settle the richest free world first
    etacs: int = 2
    scouts: int = 1
    ships: tuple = (BB, CA, DD)    # warship buying order; "mix" = thirds
    gb: float = 1.0            # ground battery goal multiplier
    arm: float = 1.0           # army goal multiplier
    bases: bool = False        # starbases on the best colonies too
    guard_roe: int = 10        # home guard (rogue)
    field_roe: int | None = None   # other combat fleets; None = 6, strike 8
    threshold: float = 1.5     # firepower needed over the target's defences
    strikes: int = 1           # strike forces out at once
    tts: int | None = None     # transport goal; None = 60 on hard
    strike_reach: float = INF  # only attack worlds this close to home
    bombard: bool = False      # bombard first, then invade
    blitz: bool = False        # blitz worlds known to have no batteries


PLAIN = Strategy()
STRATEGIES = {
    "peaceful": Strategy("peaceful", tax=45, war="retaliate", field_roe=4, guard_roe=8,
                         tts=20),
    "isolationist": Strategy("isolationist", war="retaliate", reach=5, gb=2.0, arm=1.5,
                             guard_roe=9, field_roe=9, tts=20, strike_reach=8),
    "expansionist": Strategy("expansionist", tax=50, war="expand", reach=INF,
                             by_potential=True, etacs=4, scouts=2, tts=30),
    "militant": Strategy("militant", tax=63, war="neighbors", neighbors=3, etacs=1,
                         guard_roe=10, field_roe=10, threshold=1.2, strikes=2, tts=80,
                         blitz=True),
    "dreadnought": Strategy("dreadnought", war="neighbors", ships=(BB, CA), tts=40),
    "swarm": Strategy("swarm", war="neighbors", ships=(DD,), scouts=3, field_roe=7, tts=40),
    "fortress": Strategy("fortress", war="retaliate", gb=2.0, arm=2.0, bases=True,
                         threshold=2.0, tts=20),
    "combined_arms": Strategy("combined_arms", war="neighbors", ships="mix", threshold=1.4, tts=40),
    "raider": Strategy("raider", war="neighbors", ships=(CA, DD), bombard=True, tts=30),
    "opportunist": Strategy("opportunist", war="weakest", scouts=3, tts=40),
}


def _cfg_strategies(cfg: dict) -> dict[int, str]:
    raw = cfg.get("ai_strategies") or {}
    out = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            try:
                e = int(k)
            except (TypeError, ValueError):
                continue
            if v in STRATEGIES:
                out[e] = v
    return out


def strategies(path: str) -> dict[int, str]:
    """Empire number -> strategy key, from EC2.CFG (sysop/engine only)."""
    return _cfg_strategies(config.load(path))


def switch_chance(path_or_cfg) -> float:
    cfg = config.load(path_or_cfg) if isinstance(path_or_cfg, str) else path_or_cfg
    try:
        x = float(cfg.get("ai_strategy_switch_chance", SWITCH_CHANCE))
    except (TypeError, ValueError):
        return SWITCH_CHANCE
    return min(1.0, max(0.0, x))


def deal_strategies(empires, rng=None) -> dict[int, str]:
    """A strategy for each empire, from a shuffled deck of all ten, so a
    galaxy of ten computer empires gets ten different ones."""
    rng = random if rng is None else rng
    out, deck = {}, []
    for e in empires:
        if not deck:
            deck = list(AI_STRATEGIES)
            rng.shuffle(deck)
        out[int(e)] = deck.pop()
    return out


def _save_strategies(path, cfg, strats: dict, since: dict):
    changes = {"ai_strategies": {str(e): k for e, k in sorted(strats.items())},
               "ai_strategy_since": {str(e): y for e, y in sorted(since.items())}}
    if "ai_strategy_switch_chance" not in cfg:
        changes["ai_strategy_switch_chance"] = SWITCH_CHANCE
    config.save(path, **changes)


def _since(cfg) -> dict[int, int]:
    out = {}
    for k, v in (cfg.get("ai_strategy_since") or {}).items():
        try:
            out[int(k)] = int(v)
        except (TypeError, ValueError):
            pass
    return out


def assign_strategies(path: str, empires, rng=None, year: int = 0,
                      fixed: dict | None = None) -> dict[int, str]:
    """Deal (or, with `fixed`, set) the strategies of these empires and
    store them in EC2.CFG. Other empires' entries are kept."""
    cfg = config.load(path)
    strats, since = _cfg_strategies(cfg), _since(cfg)
    dealt = dict(fixed) if fixed else deal_strategies(empires, rng)
    for e, k in dealt.items():
        if k not in STRATEGIES:
            raise ValueError(f"unknown AI strategy {k!r}")
        strats[int(e)], since[int(e)] = k, int(year)
    _save_strategies(path, cfg, strats, since)
    return dealt


def forget_strategy(path: str, e: int):
    """A player took the empire over: drop its strategy."""
    cfg = config.load(path)
    strats, since = _cfg_strategies(cfg), _since(cfg)
    if strats.pop(int(e), None) is not None:
        since.pop(int(e), None)
        _save_strategies(path, cfg, strats, since)


def turn_strategies(path: str, empires, year: int, rng) -> dict[int, str]:
    """The strategies for this year's computer empires. An empire without
    one is dealt one now; one that has kept its strategy SWITCH_GRACE years
    switches to a different one with the game's switch chance. Changes go
    back to EC2.CFG. rng is only drawn from when there is something to do."""
    cfg = config.load(path)
    strats, since = _cfg_strategies(cfg), _since(cfg)
    chance = switch_chance(cfg)
    changed = False
    missing = [e for e in empires if e not in strats]
    if missing:
        for e, k in deal_strategies(missing, rng).items():
            strats[e], since[e] = k, year
        changed = True
    if chance > 0:
        for e in empires:
            if e in missing or year - since.get(e, year) < SWITCH_GRACE:
                continue
            if rng.random() < chance:
                strats[e] = rng.choice([k for k in AI_STRATEGIES if k != strats[e]])
                since[e] = year
                changed = True
    if changed:
        _save_strategies(path, cfg, strats, since)
    return {e: strats[e] for e in empires}


def dist(a, b) -> float:
    return R.distance(a.x, a.y, b.x, b.y)


class Planner:
    def __init__(self, turn, e: int, home, level: str, rogue: bool, strategy: str | None = None):
        self.t, self.g, self.e, self.home = turn, turn.g, e, home
        self.level = RANK[level]
        self.rogue = rogue
        self.strategy = strategy if strategy in STRATEGIES else None
        self.s = STRATEGIES.get(self.strategy, PLAIN)
        self.mine = [f for f in turn.fleets() if f.owner == e]

    # ------------------------------------------------------------ policy
    def tax(self) -> int:
        if self.strategy:
            return self.s.tax
        return 55 if self.level >= RANK["normal"] else 65

    def can_war(self) -> bool:
        """Hard goes to war; with a strategy, normal does too."""
        return self.level >= RANK["hard"] or (self.strategy is not None
                                               and self.level >= RANK["normal"])

    def guard_roe(self) -> int:
        return self.s.guard_roe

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

    def known_empires(self) -> dict[int, list]:
        """Other empire -> the worlds our database says it owns."""
        out: dict[int, list] = {}
        for p in self.g.planets:
            it = self.known(p)
            if it.owner not in (0, 0xFF, self.e):
                out.setdefault(it.owner, []).append((p, it))
        return out

    def strength(self, o, worlds) -> float:
        """What we believe an empire is worth; less if it is busy at war."""
        s = sum((it.potential if it.potential != 0xFF else 60) for _, it in worlds)
        pl = self.g.player(o)
        busy = any(pl.enemy(x) for x in range(1, len(self.g.players) + 1)
                   if x not in (o, self.e))
        return s * (0.6 if busy else 1.0)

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
        f.roe = (self.s.field_roe if self.s.field_roe is not None else 6) if f.combat() else 0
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

    def commission_bases(self):
        """Starbases built on colonies (fortress) go up where they were built."""
        for p in self.g.owned(self.e):
            if p is not self.home:
                for _ in range(p.stardock(SB)):
                    self.g.new_base(self.e, p).raw[0] = 1
                p.set_stardock(SB, 0)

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

    def reach(self) -> float:
        # easy: close to home; normal: within 10 sectors; hard: anywhere.
        # A strategy may set its own (isolationist short, expansionist none).
        if self.s.reach is not None:
            return self.s.reach
        return {RANK["easy"]: 5, RANK["normal"]: 10}.get(self.level, INF)

    def settle(self):
        """Idle colony ships go to the nearest free world nobody is heading
        for (the richest first, for an expansionist); a guard fleet that
        carries them lets them go."""
        busy = self.targeted(R.COLONIZE)
        # easy: one new colony order a year
        orders = 1 if self.level == RANK["easy"] else 1 << 30
        if self.level == RANK["easy"] and busy:
            return
        reach = self.reach()
        free = [p for p in self.free_worlds() if dist(self.home, p) <= reach]

        def rank(f, p):
            if self.s.by_potential:
                pot = self.known(p).potential
                return (-(pot if pot != 0xFF else 50), dist(f, p))
            return (dist(f, p),)

        for f in list(self.mine):
            if orders <= 0:
                return
            if not f.et or f.mission not in (R.NONE, R.SEEK_HOME, R.GUARD_WORLD, R.GUARD_SB) \
                    or not free:
                continue
            spot = next((p for p in sorted(free, key=lambda p: rank(f, p))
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
        """Idle scouts view the nearest world we know nothing about; with
        nothing unknown left, a strategy with several scouts keeps an eye
        on the other empires' worlds, the stalest report first."""
        busy = self.targeted(R.VIEW)
        watch = None
        for f in self.mine:
            if f.sc and not f.combat() and not f.et and f.mission in (R.NONE, R.SEEK_HOME):
                for p in self.free_worlds():
                    if self.known(p).owner == 0xFF and (p.x, p.y) not in busy:
                        self.order(f, R.VIEW, p)
                        busy.add((p.x, p.y))
                        break
                else:
                    if self.s.scouts < 2:
                        continue
                    if watch is None:
                        watch = sorted((it.year, dist(self.home, p), self.g.planet_no(p), p)
                                       for ws in self.known_empires().values() for p, it in ws)
                    for *_, p in watch:
                        if (p.x, p.y) not in busy and (p.x, p.y) != (f.x, f.y):
                            self.order(f, R.VIEW, p)
                            busy.add((p.x, p.y))
                            break

    def declare(self) -> list[int]:
        """Who this empire wants to be at war with (rogues only)."""
        g, n = self.g, len(self.g.players)
        live = [o for o in range(1, n + 1) if o != self.e and g.player(o).active]
        hostile = [o for o in live if g.player(o).enemy(self.e)]
        war = self.s.war if self.strategy else "all"
        if war == "retaliate":
            return hostile
        if war == "all" or (self.level >= RANK["hard"] and war in ("neighbors", "expand")):
            return live if self.level >= RANK["hard"] else hostile
        known = {o: ws for o, ws in self.known_empires().items() if o in live}
        if war == "weakest":
            if not known:
                return hostile
            weakest = min(known, key=lambda o: (self.strength(o, known[o]), o))
            return sorted(set(hostile) | {weakest})
        if war == "expand":
            reach = self.reach()
            if any(dist(self.home, p) <= reach for p in self.free_worlds()):
                return hostile          # still land to take
        near = sorted(known, key=lambda o: (min(dist(self.home, p) for p, _ in known[o]), o))
        return sorted(set(hostile) | set(near[:self.s.neighbors]))

    def enemies(self):
        pl = self.g.player(self.e)
        if self.rogue and self.can_war():
            want = self.declare()
            if self.s.war == "weakest":
                # an opportunist drops a war it no longer needs: it only
                # fights the weakest empire (and whoever fights it)
                for o in range(1, len(self.g.players) + 1):
                    if o not in want:
                        pl.set_enemy(o, False)
            for o in want:
                pl.set_enemy(o, True)
        return [o for o in range(1, len(self.g.players) + 1) if o != self.e and pl.enemy(o)]

    def attack(self):
        """Hard (or normal with a strategy): a strike force from the home
        guard invades the weakest known enemy world it can beat. A raider
        bombards it first; a militant blitzes a world without batteries."""
        foes = self.enemies()
        if not foes or not self.can_add_fleet():
            return
        guard = [f for f in self.mine if (f.x, f.y) == (self.home.x, self.home.y)
                 and f.mission in (R.GUARD_WORLD, R.GUARD_SB) and f.speed == 0]
        if not guard:
            return
        out = self.targeted(R.INVADE) | self.targeted(R.BLITZ)
        if len(out) >= self.s.strikes:
            return
        bombarded = self.targeted(R.BOMBARD)
        g0 = guard[0]
        targets = []
        for p in self.g.planets:
            it = self.known(p)
            if it.owner in foes and p.owner != self.e and (p.x, p.y) not in out \
                    and dist(self.home, p) <= self.s.strike_reach:
                # unknown defences (a view report gives only owner and
                # potential): assume what a well-run world of that worth has
                pot = it.potential if it.potential != 0xFF else 100
                bat = it.batteries if it.batteries != 0xFFFF else 1 + pot // 40
                arm = it.armies if it.armies != 0xFFFF else 5 + pot // 5
                need_fire = bat * R.ATTACK[GB] * 2 + 1
                need_arm = int(arm * 1.5) + 3
                targets.append((need_fire + need_arm + dist(self.home, p), p, need_fire, need_arm,
                                bat))
        if not targets:
            return
        _, p, need_fire, need_arm, bat = min(targets, key=lambda x: (x[0], self.g.planet_no(x[1])))
        fire = lambda f: f.dd * R.ATTACK[DD] + f.ca * R.ATTACK[CA] + f.bb * R.ATTACK[BB]
        if self.s.bombard and (p.x, p.y) not in bombarded and bat > 0:
            # soften it up with fast cruisers and destroyers, BBs stay home
            if g0.ca * R.ATTACK[CA] + g0.dd * R.ATTACK[DD] < need_fire:
                return
            f = self.g.new_fleet(self.e, self.home.x, self.home.y)
            for attr, u in (("ca", CA), ("dd", DD)):
                while getattr(g0, attr) and fire(f) < need_fire:
                    setattr(g0, attr, getattr(g0, attr) - 1)
                    setattr(f, attr, getattr(f, attr) + 1)
            g0.max_speed, f.max_speed = g0.slowest(), f.slowest()
            f.roe = self.s.field_roe if self.s.field_roe is not None else 8
            self.mine.append(f)
            self.order(f, R.BOMBARD, p)
            return
        if (p.x, p.y) in bombarded:
            need_fire = need_fire // 2 + 1          # the raiders are already there
        armies = min(g0.tt, self.home.armies - 5)     # keep a home garrison
        if fire(g0) < need_fire * self.s.threshold or armies < need_arm:
            return
        # take what is needed, keep the rest guarding home
        f = self.g.new_fleet(self.e, self.home.x, self.home.y)
        for attr, u in (("bb", BB), ("ca", CA), ("dd", DD)):
            while getattr(g0, attr) and fire(f) < need_fire * self.s.threshold:
                setattr(g0, attr, getattr(g0, attr) - 1)
                setattr(f, attr, getattr(f, attr) + 1)
        g0.tt -= armies
        f.tt, f.tt_loaded = 0, armies
        self.home.armies -= armies
        g0.max_speed, f.max_speed = g0.slowest(), f.slowest()
        f.roe = self.s.field_roe if self.s.field_roe is not None else 8
        self.mine.append(f)
        it = self.known(p)
        blitz = self.s.blitz and it.batteries == 0
        self.order(f, R.BLITZ if blitz else R.INVADE, p)

    def builds(self, has_base: bool) -> dict[int, dict[int, int]]:
        """Build orders per planet number."""
        g, s, out = self.g, self.s, {}
        war = self.can_war()
        tt_goal = 0
        if war:
            tt_goal = s.tts if self.strategy and s.tts is not None else 60
            if self.strategy is None and self.level < RANK["hard"]:
                tt_goal = 0
        best = sorted(g.owned(self.e), key=lambda p: -p.potential)[:3]
        for p in g.owned(self.e):
            if self.t.converting(p):
                continue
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
            elif s.bases and p in best and p.potential >= 50 \
                    and g.base_at(p.x, p.y, self.e) is None and not p.stardock(SB):
                buy(SB, 1)
            # defences grow with the world's worth
            gb_goal = int((1 + p.potential // (40 if self.level >= RANK["normal"] else 60)) * s.gb)
            buy(GB, gb_goal - p.batteries)
            arm_goal = int((5 + p.potential // (10 if self.level >= RANK["normal"] else 15)) * s.arm)
            if is_home:
                arm_goal += tt_goal            # the strike force's armies
            buy(ARMY, arm_goal - p.armies)
            if is_home and self.level >= RANK["normal"]:
                free = self.free_worlds()
                if s.reach is not None:
                    free = [q for q in free if dist(self.home, q) <= s.reach]
                etacs = sum(f.et for f in self.mine) + p.stardock(ET) + p.queued(ET)
                if free and etacs < s.etacs:
                    buy(ET, min(s.etacs - etacs, 2))
                unknown = [q for q in self.free_worlds() if self.known(q).owner == 0xFF]
                scouts = sum(f.sc for f in self.mine) + p.stardock(SC) + p.queued(SC)
                if (unknown or s.scouts > 1) and scouts < s.scouts:
                    buy(SC, 1)
            if is_home and tt_goal:
                tts = sum(f.tt for f in self.mine) + p.stardock(TT) + p.queued(TT)
                buy(TT, min(max(0, tt_goal - tts), int(budget * 0.4) // UNIT_COST[TT]))
            if is_home:
                # what is left: warships, as the strategy likes them
                if s.ships == "mix":
                    buy(BB, budget // 3 // UNIT_COST[BB])
                    buy(CA, budget // 2 // UNIT_COST[CA])
                    buy(DD, budget // UNIT_COST[DD])
                else:
                    for u in s.ships:
                        buy(u, budget // UNIT_COST[u])
            else:
                buy(ARMY, budget // UNIT_COST[ARMY] // 2)
            if want:
                out[g.planet_no(p)] = want
        return out
