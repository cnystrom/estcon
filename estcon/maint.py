# EC 2.0 - public domain (Unlicense). See LICENSE.
"""The yearly turn run ("maintenance")."""
from __future__ import annotations

import datetime
import math
import os
import random
import secrets
import textwrap

from . import real48
from . import rules as R
from .formats import (DD, CA, BB, SC, TT, ET, SB, ARMY, GB, UNIT_COST,
                      SHIP_SPEED, Fleet, Planet)
from .state import Game, fill_intel, view_intel, ordinal
from .formats import write_text
from . import ai, compat, config, lock, planets, spelling, turnlog

# result kinds [OBS e11, e25b]: 4 fleet movement, 5 colonize, 6 view.
# Others are [OURS].
K_MOVE, K_COLONY, K_VIEW, K_COMBAT, K_SCOUT, K_PLANET, K_EMPIRE = 4, 5, 6, 8, 9, 10, 11

# [OURS] we keep the conquest countdown in planet byte 94 (zero in every
# file the original wrote that we have seen)
CONQ = R.CONQ


def pround(x: float) -> int:
    """Whole-number report values round down. Lab comparisons keep Turbo
    Pascal Round: halves go away from zero [OBS oF1: 94.5 -> 95]."""
    if compat.ORIGINAL:
        return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)
    return math.floor(x)


def wrap(text: str) -> list[str]:
    """[OBS e11/e25b/e31] report lines keep their trailing space; a word is
    added while the line plus the word stays within 71 characters."""
    out, cur = [], ""
    # [OBS tC] a double space inside a text stays ("fleet.  We estimate")
    for w in text.strip().split(" "):
        if not w:
            if cur:
                cur += " "
            continue
        if cur.strip() and len(cur) + len(w) > 71:
            out.append(cur)
            cur = ""
        cur += w + " "
    # [OBS c-series] a text that ends in a space keeps it on its last line
    out.append(cur if text.endswith(" ") else cur.rstrip())
    return out


MOVE_TEXT = ("Move mission report: We have arrived at our destination and are "
             "awaiting new orders.")   # [OBS e11/e31]


def travel_years(g: Game, f: Fleet, mission: int, tx: int, ty: int, flag34: int,
                 speed: int | None = None, limit: int = 100,
                 join_host: int | None = None) -> int | None:
    """Years until the fleet would arrive, by the turn's own movement rules
    (Turn.move_tick on a copy of the fleet). [IMPROVEMENTS 4, done] the
    order screen's ETA. None if it would never arrive."""
    sim = Fleet(bytes(f.raw))
    sim.mission, sim.tx, sim.ty, sim.flag34 = mission, tx, ty, flag34
    if mission == R.JOIN:
        if join_host is not None:
            sim.join_host = join_host
        else:
            sim._join_ext = f._join_ext
    sim.speed = f.max_speed if speed is None else speed
    if sim.speed <= 0:
        return None
    t = Turn(g, random.Random(0))
    for i in range(limit * 52):
        t.stardate = i % 52 + 1
        if t.move_tick(sim):
            return i // 52 + 1
    return None


class Turn:
    _public_events = None      # optional public_events.Year; reads only
    # lab replays pin random draws by name (see docs/lab/combat_replay.py)
    pins: dict = {}

    def pick(self, key, draw):
        return self.pins[key] if key in self.pins else draw()

    def __init__(self, g: Game, rng: random.Random):
        self.g = g
        self.rng = rng
        self.stardate = 0
        self.done = set()          # fleets whose mission completed this year
        self.new_colonies = set()
        self.conquered = set()
        self.identified = set()
        self.kills = set()
        self.stall = set()         # finders that lose their next move         # (winner, loser, x, y): a fleet wiped out
        self.blocked_builds = set()   # worlds converting during this year
        self.conquests = []        # (conqueror, old owner, planet)    # (empire, fleet owner, fleet number) seen this year

    # ------------------------------------------------------------ reports
    def report(self, emp: int, kind: int, where: str, body: str, who: str = ""):
        g = self.g
        if not emp or emp > len(g.players) or g.player(emp).active != 1:
            return                # [OBS oN1] none for an empire nobody plays [OURS] or rogues
        head = f"{who or 'Report'}, {where}" if where else who
        sd = f"Stardate: {self.stardate}/{g.year}"
        head = head[: 71 - len(sd)].ljust(72 - len(sd)) + sd
        lines = []
        # a body is a text to wrap, or a list of texts to wrap and literal
        # lines given as 1-tuples [OBS tA: the scouting data lines]
        for part in ([body] if isinstance(body, str) else body):
            if compat.ORIGINAL:     # lab comparisons: the original's spelling
                part = ((spelling.to_original(part[0]),) if isinstance(part, tuple)
                        else spelling.to_original(part))
            lines += [part[0]] if isinstance(part, tuple) else wrap(part)
        g.add_result(emp, kind, [head] + lines + ["<end of transmission>"])

    def fleet_who(self, f: Fleet) -> str:
        return f"From your {ordinal(f.number)} Fleet"

    def where(self, x: int, y: int, depth: float = 1.0) -> str:
        # [OBS m4, m5] "System" only while the fleet is inside the solar
        # system (depth > 0); a fleet out in deep space in that sector is
        # "located in Sector(x,y)"
        # [OBS cA, cC] it is the depth alone: fleets placed at depth 1.0 in
        # a sector without a world were reported "in System(9,13)"
        return f"located in {'System' if depth > 0 else 'Sector'}({x},{y})"

    # ------------------------------------------------------------ helpers
    def has_base(self, p: Planet) -> bool:
        """A commissioned starbase of the owner orbits the planet."""
        return self.g.base_at(p.x, p.y, p.owner) is not None

    def hostile(self, a: int, b: int) -> bool:
        """Will empire a's forces attack empire b's?"""
        if a == b or not a or not b:
            return False
        return self.g.player(a).enemy(b)

    # ------------------------------------------------------------ phases
    def converting(self, p: Planet) -> bool:
        return (not compat.ORIGINAL and
                (R.converting(p) or self.g.planet_no(p) in self.blocked_builds))

    def builds(self):
        g = self.g
        for p in g.planets:
            if not p.owner:
                continue
            blocked = self.converting(p)
            for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB):
                n = p.queued(u)
                if not n:
                    continue
                if blocked:
                    p.set_queued(u, 0)       # discard without charging
                    continue
                cost = UNIT_COST[u] * n
                p.stored = max(0.0, p.stored - cost)
                if u == ARMY:
                    p.armies = p.armies + n
                elif u == GB:
                    p.batteries = p.batteries + n
                else:
                    p.set_stardock(u, p.stardock(u) + n)
                p.set_queued(u, 0)

    def fleets(self) -> list[Fleet]:
        return [f for f in self.g.fleets if f.owner and f.total_ships()]

    def target_planet(self, f: Fleet):
        return self.g.planet_at(f.tx, f.ty)

    # Missions whose destination is inside the target's solar system.
    # [OBS m4] colonize, view and "move into the system" enter the system;
    # the rest of this set is [OURS] by analogy.
    # [OBS tA] scout-system fleets stop on entering the sector
    ENTERING = {R.VIEW, R.COLONIZE, R.GUARD_WORLD, R.BOMBARD, R.INVADE, R.BLITZ,
                R.SALVAGE, R.SEEK_HOME}

    def enters(self, f: Fleet) -> bool:
        # [OBS m4, m5, cD-cG] byte 34 decides: a fleet whose byte 34 is 0
        # stops in deep space in the target sector whatever its mission
        # (a bombard order with byte 34 = 0 waited there all year)
        if f.mission == R.SEEK_HOME:
            return self.g.planet_at(f.tx, f.ty) is not None
        # [OBS tE-t1] also into an empty sector: a move with byte 34 = 1 to
        # (16,13), where there is no world, went to the centre and filled its
        # depth ("System(16,13)", stardate 44 rather than 31)
        return bool(f.flag34)

    def move_tick(self, f: Fleet) -> bool:
        """Advance one stardate (1/52 year). Returns True on arrival.

        [OBS m1-m4, e11, e25, e31] Each stardate a fleet gets speed/52 of
        movement. Field 25 is how deep the fleet is inside a solar system
        (1.0 = in orbit, 0.0 = deep space). Leaving a system uses up that
        depth first; what is left of the stardate moves the fleet in a
        straight line toward the centre of the target sector. A plain move
        ends as soon as the fleet crosses into the target sector. A fleet
        bound into a system goes to the centre and then fills its depth
        back up to 1.0. Every intermediate result is rounded to Real48."""
        if f.mission == R.NONE or (f.mission in (R.GUARD_WORLD, R.GUARD_SB) and
                                   (f.x, f.y) == (f.tx, f.ty) and f.tick >= 1.0):
            # [OBS oP1] a guard order given in orbit of its world (speed set)
            # "arrives" on stardate 1; one already on station (speed 0) idles
            return f.speed > 0
        if f.mission == R.SEEK_HOME:
            tp = self.g.planet_at(f.tx, f.ty)
            if tp is None or tp.owner != f.owner:
                home = self.nearest_owned(f)
                if home is None:
                    return False
                f.tx, f.ty = home.x, home.y
        if f.mission == R.JOIN:
            host = self.g.fleet_by_number(f.owner, f.join_host)
            if host is None:
                f.mission = R.NONE
                return False
            f.tx, f.ty = host.x, host.y
        sp = f.speed
        if sp <= 0:
            return False
        rnd = real48.rnd
        enter = self.enters(f)
        # [OBS cD-cG] a world mission with byte 34 = 0 still flies to the
        # centre of the target sector, then waits there in deep space
        centre_only = not enter and f.mission in self.ENTERING
        to_centre = enter or centre_only
        b = rnd(sp / 52.0)
        at_sector = (f.x, f.y) == (f.tx, f.ty)
        centre = f.fx == 0.5 and f.fy == 0.5
        # 1) leave the solar system (unless it is the one we are bound into)
        if f.tick > 0 and not (enter and at_sector and centre):
            if centre_only and at_sector and centre:
                return False
            d = rnd(f.tick - b)
            if d > 0:
                f.tick = d
                return False
            b = rnd(-d)
            f.tick = 0.0
            if not to_centre and at_sector:
                return True
        # 2) deep-space travel
        if centre_only and at_sector and centre:
            return False
        if not (enter and at_sector and centre):
            cx, cy = f.tx + 0.5, f.ty + 0.5
            px, py = rnd(f.x + f.fx), rnd(f.y + f.fy)
            dx, dy = rnd(cx - px), rnd(cy - py)
            dist = rnd(math.sqrt(rnd(rnd(dx * dx) + rnd(dy * dy))))
            if to_centre and dist <= b:
                px, py = cx, cy
                b = rnd(b - dist)
            else:
                if dist > 0:
                    px = rnd(px + rnd(rnd(b * dx) / dist))
                    py = rnd(py + rnd(rnd(b * dy) / dist))
                b = 0.0
            nx, ny = math.floor(px), math.floor(py)
            f.x, f.y = max(1, min(self.g.size, nx)), max(1, min(self.g.size, ny))
            f.fx, f.fy = rnd(px - f.x), rnd(py - f.y)
            if centre_only:
                return False
            if not enter:
                return (f.x, f.y) == (f.tx, f.ty)
            if b <= 0 and not (px == cx and py == cy):
                return False
        # 3) go into the system
        if f.mission in (R.BOMBARD, R.BLITZ) and rnd(f.tick + b) >= 1.0:
            # [OBS oD1, oK1] the depth keeps its last value (a blitz that
            # succeeds is set to 1.0 in assault)
            return True
        f.tick = rnd(f.tick + b)
        if f.mission == R.COLONIZE:
            # [OBS e25] colonizing counts as arrived with the depth a hair
            # under 1.0 (and keeps that value)
            return f.tick >= 1.0 - 1e-9
        if f.tick >= 1.0:
            f.tick = 1.0          # [OBS m4] clamped to exactly 1.0
            return True
        return False

    def nearest_owned(self, f: Fleet, away: bool = False):
        best = None
        for p in self.g.owned(f.owner):
            if away and ((p.x, p.y) == (f.x, f.y) or p.status == 0):
                continue      # [OBS oF1] fleeing, it skips the world it is at
            d = R.distance(f.x, f.y, p.x, p.y)
            if best is None or d < best[0]:
                best = (d, p)
        return best[1] if best else None

    # ------------------------------------------------------------ arrival
    def arrive(self, f: Fleet):
        g, m = self.g, f.mission
        self.done.add(f.index)
        p = self.target_planet(f)
        where = self.where(f.x, f.y, f.tick)
        who = self.fleet_who(f)
        if m in (R.MOVE, R.SEEK_HOME, R.PATROL, R.RENDEZVOUS):
            if m == R.RENDEZVOUS:
                self.rendezvous(f)
                if not f.total_ships():
                    return
            # [OBS tE-t2] "Seek-Home mission report: We have arrived ..."
            text = MOVE_TEXT if m != R.SEEK_HOME else \
                MOVE_TEXT.replace("Move mission", "Seek-Home mission")
            self.report(f.owner, K_MOVE, where, text, who)
            if p is not None and f.tick >= 1.0 and p.owner != f.owner:
                # [OBS m4, m5] arriving inside a solar system records what a
                # long range view would: name, owner, potential, year
                # [OBS tE-t2] not at one of our own worlds
                view_intel(g, g.intel_for(f.owner, g.planet_no(p)), p)
            if m != R.PATROL and not (m == R.RENDEZVOUS and not compat.ORIGINAL):
                f.mission = R.NONE
            # a rendezvous fleet that found nobody keeps its mission and
            # waits (speed 0) so fleets arriving later still merge with it
            f.speed = 0
        elif m == R.VIEW:
            self.view(f, p, who, where)
        elif m == R.COLONIZE:
            self.colonize(f, p, who, where)
        elif m == R.SCOUT_SYSTEM:
            self.scout(f, p, who, where)
        elif m == R.SCOUT_SECTOR:
            # [OBS tA] the fleet stays on its mission (contacts are reported
            # by the encounter code)
            self.report(f.owner, K_SCOUT, where,
                        "Scouting mission report: We have arrived at our destination "
                        "and are beginning to scout this sector.", who)
            f.speed = 0
        elif m == R.SALVAGE:
            self.salvage(f, p, who, where)
        elif m == R.JOIN:
            host = g.fleet_by_number(f.owner, f.join_host)
            if host is not None and (host.x, host.y) == (f.x, f.y):
                self.join_host_merge(f, host)
            elif not compat.ORIGINAL:
                # the host moved on: keep chasing it for the rest of the year
                self.done.discard(f.index)
        elif m in (R.BOMBARD, R.INVADE, R.BLITZ):
            self.assault(f, p, who, where)
        elif m in (R.GUARD_WORLD, R.GUARD_SB):
            f.speed = 0
            if m == R.GUARD_WORLD and p is not None:
                # [OBS oP1]
                self.fleet_report(f, f'We have arrived at planet "{p.name}" in '
                                     f'Sector({p.x},{p.y}) and are beginning our '
                                     f'guarding/blockading assignment.')

    def view(self, f, p, who, where):
        if p is None:
            self.report(f.owner, K_VIEW, where,
                        "Viewing report: there is no world in this sector.", who)
        else:
            it = self.g.intel_for(f.owner, self.g.planet_no(p))
            view_intel(self.g, it, p)
            # [OBS e11] unowned wording; owned wording [OURS]
            own = "is unowned" if not p.owner else \
                f"is owned by empire #{p.owner}"
            self.report(f.owner, K_VIEW, self.where(p.x, p.y),
                        f"Viewing mission report: We have entered System({p.x},{p.y}) "
                        f"and have completed a long range viewing analysis of the "
                        f"world found within. The world {own} but has a potential "
                        f"of {p.potential} points. Until ordered otherwise, we will "
                        f"be moving out of the solar system.", who)
            # [OBS e11, m4] the fleet then backs out of the system: its order
            # becomes a move to deep space in the same sector at full speed,
            # and a move report follows when it gets there
            f.mission, f.speed, f.flag34 = R.MOVE, f.max_speed, 0
            f.tx, f.ty = f.x, f.y
            self.done.discard(f.index)
            return
        f.mission, f.speed = R.NONE, 0

    def colonize(self, f, p, who, where):
        g = self.g
        if p is None:
            self.report(f.owner, K_COLONY, where,
                        "There is no world here to colonize.", who)
        elif p.owner:
            it = g.intel_for(f.owner, g.planet_no(p))
            view_intel(g, it, p)
            self.report(f.owner, K_COLONY, where,
                        f"This world is already owned by empire #{p.owner} "
                        f"and has a potential of {p.potential} points. We are "
                        f"leaving the system to wait for orders.", who)
        else:
            # [OBS e25] new colony: production 1.0, 1 army, status 2, named
            # "Not Named Yet"; the ETAC is not used up [DOC]
            p.owner = f.owner
            if not compat.ORIGINAL:
                p.raw[CONQ] = 0
            p.production = 1.0
            p.stored = 0.0
            p.armies = 1
            p.status = 2
            p.name = "Not Named Yet"
            self.new_colonies.add(g.planet_no(p))
            it = g.intel_for(f.owner, g.planet_no(p))
            fill_intel(g, it, p, full=True)
            # [OBS e25b] the time field reads just under 1.0 after colonizing
            f.raw[25:31] = bytes.fromhex("80b9ffffff7f")
            self.report(f.owner, K_COLONY, where,
                        "Colonization mission report: We have arrived at our "
                        "target world, successfully terraformed it, and have "
                        "started a new colony. We await new orders...", who)
        f.mission, f.speed = R.NONE, 0

    DOCK_UNITS = (DD, CA, BB, SC, TT, ET)

    def scout(self, f, p, who, where):
        """[OBS tA, tB] the scout waits in deep space at the edge of the
        sector, stays on its mission and reports again on stardate 1 of
        every later year."""
        g = self.g
        f.speed = 0
        if p is None:
            # [OURS] wording
            self.report(f.owner, K_SCOUT, where,
                        "Scouting mission report: There is no world in this sector.", who)
            return
        it = g.intel_for(f.owner, g.planet_no(p))
        if not p.owner:
            fill_intel(g, it, p, full=True)
            it.raw[33:35] = g.year.to_bytes(2, "little")
            self.report(f.owner, K_SCOUT, where,
                        f"Scouting mission report: We are in extended orbit around the "
                        f"world in System({p.x},{p.y}). The world is unowned but has a "
                        f"potential value of {p.potential} points.", who)
            return
        fill_intel(g, it, p, full=True)
        dock = {u: p.stardock(u) for u in self.DOCK_UNITS if p.stardock(u)}
        # [OBS uU1] an empty stardock is one more data line
        scan = (f"Scanning the planet's stardock, we detected "
                f"{self.ship_list(dock, order=self.DOCK_UNITS)}. " if dock
                else ("  The planet's stardock appears to be empty.",))
        self.report(f.owner, K_SCOUT, where, [
            f'Scouting mission report: We are in extended orbit around planet "{p.name}" '
            f'and have compiled the following data:',
            (f"  Owned by: {self.empire_label(p.owner)}",),
            (f"  Potential production: {p.potential} points",),
            (f"  Estimated present production: {pround(p.production)} points",),
            (f"  Estimated amount of stored goods: {pround(p.stored)} points",),
            (f"  Number of armies: {p.armies}",),
            (f"  Number of ground batteries: {p.batteries}",),
            scan], who)

    def salvage_here(self, f) -> bool:
        p = self.g.planet_at(f.x, f.y)
        return (f.mission == R.SALVAGE and (f.x, f.y) == (f.tx, f.ty) and f.tick >= 1.0
                and p is not None and p.owner == f.owner)

    def salvage_abort(self, f) -> bool:
        """[OBS tC] checked before each move: the target is no longer ours
        (or never was) -> head for the nearest world we own, still on the
        salvage mission."""
        p = self.g.planet_at(f.tx, f.ty)
        if p is not None and p.owner == f.owner:
            return False
        home = self.nearest_owned(f)
        tail = (f'Our new destination is planet "{home.name}" in System({home.x},{home.y}).'
                if home is not None else "")
        self.fleet_report(f, f"Since we no longer own the world in System({f.tx},{f.ty}), we "
                             f"are aborting our salvage mission. Until ordered otherwise, we "
                             f"are going to seek the safety of a friendly controlled world. "
                             + tail)
        if home is None:
            f.mission, f.speed = R.NONE, 0     # [OURS]
        else:
            f.tx, f.ty = home.x, home.y
        return True

    def salvage(self, f, p, who, where):
        """[OBS tC] in orbit of one of our worlds the fleet is scrapped for
        half its cost, rounded."""
        if p is None or p.owner != f.owner:
            self.salvage_abort(f)
            return
        val = R.salvage_value(f.ships())
        arm = f.tt_loaded
        # [OBS uS1] the armies aboard go down to the planet
        extra = (f" In addition, we have transferred the {self.armies_word(arm)} we were "
                 f"transporting to the planet's surface." if arm else "")
        self.fleet_report(f, f'We have arrived at planet "{p.name}" in System({p.x},{p.y}) '
                             f'and have begun salvaging our fleet.  We estimate that our '
                             f'fleet will yield {val} production point(s).' + extra)
        p.stored += val
        p.armies += arm
        self.g.delete_fleet(f)

    def join_host_merge(self, f: Fleet, host: Fleet):
        self.merge(host, f)
        self.report(f.owner, K_MOVE, self.where(host.x, host.y, host.tick),
                    f"Fleet {f.number} has joined fleet {host.number}.",
                    self.fleet_who(host))

    def meet(self):
        """After each stardate's moves, merge Join and Rendezvous fleets as
        soon as they share a sector with the fleet they are joining.

        A Join or Rendezvous fleet whose byte 34 is 1 (left over from an
        earlier order into a system) only "arrives" once it has gone on to
        the sector centre and into orbit, so it could sit in the host's
        sector, or at its rendezvous point, until the next year without
        merging. A rendezvous fleet that arrived alone also keeps its
        mission (speed 0) so fleets that arrive later still merge with it."""
        for f in self.fleets():
            if f.mission != R.JOIN:
                continue
            host = self.g.fleet_by_number(f.owner, f.join_host)
            if host is not None and host is not f and (host.x, host.y) == (f.x, f.y):
                self.join_host_merge(f, host)
        groups: dict = {}
        for f in self.fleets():
            if f.mission == R.RENDEZVOUS and (f.x, f.y) == (f.tx, f.ty):
                groups.setdefault((f.owner, f.tx, f.ty), []).append(f)
        for members in groups.values():
            if len(members) < 2:
                continue
            for f in members:
                if f.speed > 0:
                    # still moving in toward the centre/orbit: it has reached
                    # the rendezvous sector, so finish its arrival now
                    self.done.discard(f.index)
                    self.arrive(f)
            members = [f for f in members if f.total_ships()
                       and f.mission == R.RENDEZVOUS]
            if len(members) < 2:
                continue
            members.sort(key=lambda o: o.number)
            host = members[0]
            for o in members[1:]:
                self.merge(host, o)
            host.speed = 0

    def merge(self, host: Fleet, f: Fleet):
        for a in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(host, a, getattr(host, a) + getattr(f, a))
        host.max_speed = host.slowest()
        if host.speed > host.max_speed:
            host.speed = host.max_speed
        self.g.delete_fleet(f)

    def rendezvous(self, f: Fleet):
        here = [o for o in self.fleets() if o.owner == f.owner and
                (o.x, o.y) == (f.x, f.y) and o.mission == R.RENDEZVOUS and
                (o.tx, o.ty) == (f.tx, f.ty) and o is not f]
        if not here:
            return
        allf = sorted(here + [f], key=lambda o: o.number)
        host = allf[0]
        for o in allf[1:]:
            self.merge(host, o)
        if compat.ORIGINAL:
            host.mission = R.NONE
        # otherwise the merged fleet keeps waiting on the rendezvous, so
        # fleets arriving later still merge with it

    # ------------------------------------------------------------ combat
    def planet_defense(self, p: Planet) -> dict:
        d = {GB: p.batteries}
        n = sum(1 for b in self.g.bases if b.owner == p.owner and (b.x, b.y) == (p.x, p.y))
        if n:
            d[SB] = n
        return d

    def volley(self, attacker: dict, defender: dict) -> dict:
        """One exchange of fire; returns defender losses [OURS]."""
        fire = sum(R.ATTACK.get(u, 0) * n for u, n in attacker.items())
        fire *= 0.5 + self.rng.random() * 0.5
        losses = {}
        targets = [u for u, n in defender.items() if n > 0]
        while fire > 0 and targets:
            u = self.rng.choice(targets)
            hull = R.HULL[u] * (0.7 if u == GB else 1.0)
            if fire < hull and self.rng.random() > fire / hull:
                break
            fire -= hull
            losses[u] = losses.get(u, 0) + 1
            if defender[u] - losses[u] <= 0:
                targets.remove(u)
        return losses

    # ------------------------------------------------------------ fleet combat
    # [OBS c-, o-series] how ships are named in reports
    SHIP_NAMES = ((BB, "battleship"), (CA, "cruiser"), (DD, "destroyer"),
                  (SC, "scout"), (TT, "troop transport ship"), (ET, "ETAC ship"))
    SIZE_WORD = {DD: "small", SC: "small", CA: "medium", TT: "medium", ET: "large",
                 BB: "large"}     # [OBS] DD small; CA, TT medium; BB, ET large; SC [OURS]
    # [OBS 16 runs of cA/cC] first contact after 1-47 stardates, none in 5 of
    # 16 years: about 1/40 per stardate for the pair, i.e. 1/80 for each
    # fleet's own look [fit]
    P_CONTACT = 1 / 80
    HIT = 0.7                                         # [OURS fit]
    COMBAT_HULL = {DD: 1, CA: 2, BB: 6, SC: 1, TT: 1, ET: 1}   # [OURS fit; BB guessed]
    # [OBS oD-oF] reports from a fleet on these missions start with a prefix
    PREFIX = {R.GUARD_WORLD: "Guard/Blockade World", R.BOMBARD: "Bombardment",
              R.INVADE: "Invasion", R.BLITZ: "Blitz", R.SEEK_HOME: "Seek-Home",
              R.SCOUT_SECTOR: "Scouting", R.SCOUT_SYSTEM: "Scouting",       # [OBS tA]
              R.SALVAGE: "Salvage"}                                         # [OBS tC]
    VERB = {R.BOMBARD: "bombard", R.INVADE: "invade", R.BLITZ: "blitz"}

    @staticmethod
    def _join(parts):
        return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]

    def ship_list(self, ships: dict, armies: int = 0, tt_word: str | None = None,
                  order=None) -> str:
        """"6 battleships and 15 troop transport ships carrying 15 armies".
        [OBS tA] a stardock scan lists in unit order (destroyers first)."""
        parts = []
        names = self.SHIP_NAMES if order is None else \
            sorted(self.SHIP_NAMES, key=lambda un: order.index(un[0]) if un[0] in order else 99)
        for u, name in names:
            n = ships.get(u, 0)
            if not n:
                continue
            if u == TT and tt_word:
                name = tt_word
            if " " in name and name.endswith(" ship") and n != 1:
                text = f"{n} {name}s"
            else:
                text = f"{n} {name}{'s' if n != 1 else ''}"
            if u == TT and armies:
                text += f" carrying {armies} arm{'ies' if armies != 1 else 'y'}"
            parts.append(text)
        return self._join(parts) if parts else "no ships"

    def size_list(self, ships: dict) -> str:
        sizes = {}
        for u, n in ships.items():
            if n and u in self.SIZE_WORD:
                sizes[self.SIZE_WORD[u]] = sizes.get(self.SIZE_WORD[u], 0) + n
        return self._join([f"{sizes[w]} {w}" for w in ("large", "medium", "small") if w in sizes])   # [OBS oE1] largest first

    def empire_label(self, e: int) -> str:
        return f'"{self.g.player(e).name}", (Empire #{e})'

    @staticmethod
    def place(f: Fleet) -> str:
        return f"{'System' if f.tick > 0 else 'Sector'}({f.x},{f.y})"

    def prefix(self, f: Fleet) -> str:
        p = self.PREFIX.get(f.mission)
        return f"{p} mission report: " if p else ""

    def fleet_report(self, f: Fleet, body: str):
        self.report(f.owner, 0, self.where(f.x, f.y, f.tick), self.prefix(f) + body,
                    self.fleet_who(f))

    def threat(self, a: Fleet, b: Fleet):
        """The world of a's empire that b is on its way to attack, if any."""
        if b.mission in self.VERB:
            p = self.g.planet_at(b.tx, b.ty)
            if p is not None and p.owner == a.owner and (b.tx, b.ty) == (a.x, a.y):
                return p
        return None

    def own_system(self, f: Fleet) -> bool:
        p = self.g.planet_at(f.x, f.y)
        return p is not None and p.owner == f.owner and f.tick > 0

    def blocking(self, a: Fleet, b: Fleet) -> bool:
        """b guards the world a is on its way to bombard, invade or blitz."""
        return (a.mission in self.VERB and b.mission == R.GUARD_WORLD
                and (a.tx, a.ty) == (b.tx, b.ty) == (b.x, b.y))

    def battle(self, a: Fleet, b: Fleet, forced: bool = False):
        """a has found b in its sector.

        [OBS cA, cC, oD-oF] The finder gets a sensor-contact report and an
        identification report, then both sides get the outcome: a survivor
        a combat report from the fleet, a fleet that was wiped out a "lost
        all contact" report from the Fleet Command Center. At ROE 10 the
        fight went on until one side was gone. A fleet without guns
        scatters, loses a ship or two and runs for home at ROE 0. A fleet
        whose ROE forbids the fight either does not close in ("unable to
        intercept") or closes and then flees without loss. [OURS] which of
        those happens, and the attrition in fight(), are random."""
        g = self.g
        loc = self.place(a)
        moving = f"a translight speed of {b.speed}" if b.speed and b.mission != R.NONE \
            else "sublight speed"
        # [OBS oF1] no contact/identification reports about a fleet
        # without guns (it scatters at once)
        # [OBS oG1-t1-a] nor about a fleet the finder's empire has already
        # identified this year (another of its fleets met it before)
        key = (a.owner, b.owner, b.number)
        seen = key in self.identified
        self.identified.add(key)
        sa, sb = a.ships(), b.ships()
        world = self.threat(a, b)
        peace = not self.hostile(a.owner, b.owner) and world is None \
            and not self.blocking(a, b) and not self.own_system(a)
        # [OBS sC-t1] a fleet in one of its own systems engages whatever its ROE
        avoid = not peace and world is None and not self.own_system(a) and not R.will_engage(
            a.roe, R.fleet_strength(sa), R.fleet_strength(sb), R.fleet_strength(sb) == 0)
        if (peace or avoid) and not forced:
            # [OBS tA] at peace both sides just note each other (an unarmed
            # fleet too); [OBS tB-t2] at war a fleet whose ROE says avoid
            # reports and stays away
            if not seen:
                tail = (" Ignoring alien fleet..." if peace else
                        " In accordance with our ROE, we are avoiding this enemy fleet...")
                self.fleet_report(a, f"Sensor contact shows an alien fleet in {loc} traveling "
                                     f"at {moving}. Closing to check it out...")
                self.fleet_report(a, f"We have located and identified the alien fleet in {loc}. "
                                     f"It is the {ordinal(b.number)} Fleet of "
                                     f"{self.empire_label(b.owner)}. Their fleet contains "
                                     f"{self.size_list(sb)} vessel(s) of unknown type." + tail)
            return
        quiet = R.fleet_strength(b.ships()) == 0 or seen
        if not quiet:
            self.fleet_report(a, f"Sensor contact shows an alien fleet in {loc} traveling at "
                                 f"{moving}. Closing to check it out...")
        ident = (f"We have located and identified the alien fleet in {loc}. It is the "
                 f"{ordinal(b.number)} Fleet of {self.empire_label(b.owner)}. Their "
                 f"fleet contains {self.size_list(b.ships())} vessel(s) of unknown type.")
        willing = forced or R.will_engage(a.roe, R.fleet_strength(sa), R.fleet_strength(sb),
                                          R.fleet_strength(sb) == 0)
        flee_at_once = False
        if world is not None:
            ident += (f' The alien fleet seems to be preparing to {self.VERB[b.mission]} '
                      f'our planet "{world.name}".')
            choice = "fight" if willing else self.pick(
                "guard", lambda: self.rng.choice(("unable", "flee", "fight")))
            if choice == "unable":
                self.fleet_report(a, ident + " However, we are unable to intercept alien fleet. ")
                return
            flee_at_once = choice == "flee"
            self.fleet_report(a, ident + " Accelerating to intercept alien fleet...")
        else:
            # [OBS sC, oM1-t2-a] a faster fleet whose ROE says avoid gets away
            # (an unarmed one does not: oF1, oG1 transports were caught)
            escapes = not forced and R.fleet_strength(sb) > 0 and b.max_speed > a.max_speed and not R.will_engage(
                b.roe, R.fleet_strength(sb), R.fleet_strength(sa), R.fleet_strength(sa) == 0)
            if not self.hostile(a.owner, b.owner) and self.blocking(a, b):
                # [OBS oM1-t2-a] a neutral guard in the way of an assault
                text = " The alien fleet is blocking our path to the target world."
                go, nogo = " Accelerating to engage alien fleet...", None
            elif not self.hostile(a.owner, b.owner):
                # [OBS oM1] a neutral fleet inside one of our systems
                text = (" Even though the alien fleet belongs to a neutral empire, it is "
                        "within one of our star systems.")
                go, nogo = (" Accelerating to intercept the aliens...",
                            " However, we are unable to intercept the aliens. ")
            else:
                text = ""
                go, nogo = (" Accelerating to engage the enemy...",
                            " We are unable to intercept the enemy. ")
            if escapes and nogo:
                if not quiet:
                    self.fleet_report(a, ident + text + nogo)
                return
            if not quiet:
                self.fleet_report(a, ident + text + go)
        # [OBS oM1-t2-a] the finder spends its next stardate's move on the fight
        self.stall.add(a.index)
        sa0, sb0 = dict(sa), dict(sb)
        arm_a, arm_b = a.tt_loaded, b.tt_loaded
        if flee_at_once:
            fled_a, fled_b = True, False
        else:
            fled_a, fled_b = self.fight(a, b, sa, sb) or (False, False)
        # [OBS oF1, oG1] a fleet left without guns but with ships scatters;
        # when both lost their last guns only the found fleet scattered
        # (oG1-t2-a, one sample)
        scatter_b = R.fleet_strength(sb) == 0 and sum(sb.values()) > 0
        scatter_a = R.fleet_strength(sa) == 0 and sum(sa.values()) > 0 and not scatter_b
        self.apply_losses(a, sa)
        self.apply_losses(b, sb)
        if self._public_events is not None:
            self._public_events.battle(a, b, sa0, sb0, sa, sb, fled_a, fled_b, flee_at_once)
        for f, other, mine0, theirs0, mine, theirs, att, fled, ofled, scat, oscat, arm in (
                (a, b, sa0, sb0, sa, sb, True, fled_a, fled_b, scatter_a, scatter_b, arm_a),
                (b, a, sb0, sa0, sb, sa, False, fled_b, fled_a, scatter_b, scatter_a, arm_b)):
            lost = {u: mine0[u] - mine.get(u, 0) for u in mine0}
            killed = {u: theirs0[u] - theirs.get(u, 0) for u in theirs0}
            nk, nl = sum(killed.values()), sum(lost.values())
            o = f"the {ordinal(other.number)} Fleet of {self.empire_label(other.owner)}"
            if not f.total_ships():
                how = "intercepted" if att else "was attacked by"
                if not other.total_ships():
                    # [OBS cA r4, r6] both fleets gone
                    tail_txt = ("After reviewing the debris, we have concluded that both "
                                "sides destroyed each other.")
                else:
                    tail_txt = "The flight recorder " + (
                        f"recorded alien ship casualties of {self.ship_list(killed)}. " if nk
                        else "had no record of alien ships destroyed. ")
                self.report(f.owner, 0, "",
                            f"We lost all contact with the {ordinal(f.number)} Fleet shortly "
                            f"after it {how} {o} in {loc}. Records show the "
                            f"{ordinal(f.number)} Fleet was composed of {self.ship_list(mine0)}. "
                            f"According to a burnt flight recorder we recovered, the alien "
                            f"force initially contained {self.ship_list(theirs0)}. {tail_txt}",
                            "From your Fleet Command Center:")
                continue
            first = (f"We successfully intercepted {o}. We had {self.ship_list(mine0, arm)}."
                     if att else
                     f"We were attacked by {o} in {loc}. Our force contained "
                     f"{self.ship_list(mine0, arm)}.")
            if not sum(theirs.values()):
                end = "The aliens were completely destroyed."
            elif scat:
                end = ("To avoid the total destruction of our fleet, we were forced to "
                       "scatter. " + ("No alien ships were destroyed." if not nk else
                                      f"However, we were able to destroy "
                                      f"{self.ship_list(killed)}."))   # [OBS oG1-t2-a]
            elif oscat:
                end = (f"Though part of the alien fleet scattered, we were still able to "
                       f"destroy {self.ship_list(killed)}." if nk else
                       "Though we were unable to inflict losses, we did force the alien "
                       "fleet to scatter.")
            elif fled:
                end = ("After reviewing our ROE and the combat situation, we fled and were "
                       "unable to inflict any alien losses." if not nk else
                       f"After reviewing our ROE and the combat situation, we fled after "
                       f"destroying {self.ship_list(killed)}.")                     # [OURS] 2nd
            else:
                end = ("The aliens fled before us. No alien ships were destroyed." if not nk
                       else f"The aliens fled before us. We destroyed "
                            f"{self.ship_list(killed)}.")                           # [OURS] 2nd
            tail = f"We lost {self.ship_list(lost)}." if nl else "Luckily, we suffered no losses."
            body = f"{first} Alien force contained {self.ship_list(theirs0)}. {end} {tail} "
            if scat and f.mission != R.SEEK_HOME:
                home = self.nearest_owned(f, away=True)
                if home is not None:
                    body += (f"After reassembling our fleet, we've decided to seek the safety "
                             f"of a friendly controlled solar system at maximum speed. Until "
                             f"ordered otherwise, we are going to avoid contact with alien "
                             f"craft. Our new destination is planet \"{home.name}\", located "
                             f"in System({home.x},{home.y}). ")
                self.fleet_report(f, body)
                if home is None:
                    # [OBS oG1-t2-a] no world left to run to: a guard fleet
                    # gives up its mission and holds at ROE 0
                    if f.mission == R.GUARD_WORLD:
                        self.fleet_report(f, f"Since we have lost all of our warships in "
                                             f"combat, we must abort our mission of "
                                             f"guarding/blockading the world in "
                                             f"Sector({f.x},{f.y}). We are holding position "
                                             f"and awaiting new orders.")
                        f.mission, f.speed = R.NONE, 0
                    f.roe = 0
                if home is not None:
                    f.mission, f.tx, f.ty = R.SEEK_HOME, home.x, home.y
                    f.speed, f.roe = f.max_speed, 0
                    self.done.discard(f.index)
                    # [OBS oF1] it sets off within the same stardate
                    if self.move_tick(f):
                        self.arrive(f)
                continue
            self.fleet_report(f, body)
        for f, other in ((a, b), (b, a)):
            if not f.total_ships():
                self.kills.add((other.owner, f.owner, f.x, f.y))
                g.delete_fleet(f)

    def fight(self, a: Fleet, b: Fleet, sa: dict, sb: dict):
        """Attrition until one side is gone or breaks off; edits sa, sb and
        returns (a fled, b fled). [OURS] calibrated on the c-series."""
        fa, fb = R.fleet_strength(sa), R.fleet_strength(sb)
        if fa == 0 or fb == 0:
            # [OBS oF1] a fleet without guns scatters: 0-2 ships are caught
            side = sa if fa == 0 else sb
            for _ in range(self.rng.choice((0, 1, 1, 2))):
                pool = [u for u, n in side.items() for _ in range(n)]
                if len(pool) > 1:
                    side[self.rng.choice(pool)] -= 1
            return False, False
        # [OURS fit] simultaneous volleys: each point of firepower hits with
        # probability HIT on a random enemy ship; a ship dies when its hits
        # reach COMBAT_HULL. Fitted to 16 runs: equal DD fleets lose about 7
        # of 10 for the winner and sometimes both die (2 of 7), and 3 CA
        # beat 9 DD only 1 time in 5.
        while R.fleet_strength(sa) and R.fleet_strength(sb):   # [OBS oG1] then the rest scatter
            ha = sum(1 for _ in range(int(R.fleet_strength(sa))) if self.rng.random() < self.HIT)
            hb = sum(1 for _ in range(int(R.fleet_strength(sb))) if self.rng.random() < self.HIT)
            for side, hits in ((sb, ha), (sa, hb)):
                ships = [[u, 0] for u, n in side.items() for _ in range(n)]
                for _ in range(hits):
                    self.rng.choice(ships)[1] += 1
                alive = {}
                for u, d in ships:
                    if d < self.COMBAT_HULL.get(u, 1):
                        alive[u] = alive.get(u, 0) + 1
                for u in side:
                    side[u] = alive.get(u, 0)
            if not sum(sa.values()) or not sum(sb.values()):
                break
            fa, fb = R.fleet_strength(sa), R.fleet_strength(sb)
            if not R.will_engage(a.roe, fa, fb, fb == 0):
                return True, False
            if not R.will_engage(max(b.roe, 1), fb, fa, fa == 0):
                return False, True
        return False, False

    def apply_losses(self, f: Fleet, left: dict):
        loaded_frac = f.tt_loaded / max(1, f.tt + f.tt_loaded)
        tt = left.get(TT, 0)
        f.tt_loaded = min(f.tt_loaded, R.down(tt * loaded_frac))
        f.tt = tt - f.tt_loaded
        f.dd, f.ca, f.bb = left.get(DD, 0), left.get(CA, 0), left.get(BB, 0)
        f.sc, f.et = left.get(SC, 0), left.get(ET, 0)
        if f.total_ships():
            f.max_speed = f.slowest()
            f.speed = min(f.speed, f.max_speed)

    def encounters(self):
        """Every stardate each fleet may pick up an enemy fleet in its sector.
        [OBS cA, cC, cI] only between declared enemies, at random times;
        [OBS cA r3, cH] sometimes not at all in a year."""
        fl = self.fleets()
        for a in fl:
            for b in fl:
                if not a.total_ships() or not b.total_ships() or a.owner == b.owner \
                        or (a.x, a.y) != (b.x, b.y):
                    continue
                # [OBS cI] no fights between empires at peace, except [OBS
                # oM1] a guard against a fleet about to attack its world, an
                # assault fleet against a guard in its way, and a fleet in one
                # of its own systems
                # [OBS cD-cG, cB] a fleet out in deep space and one inside
                # the solar system of the same sector never met all year
                if (a.tick > 0) != (b.tick > 0):
                    continue
                # [OBS tA] empires at peace meet too (and just report);
                # [OBS tB-t2] so does a fleet whose ROE says avoid
                if self.rng.random() >= self.P_CONTACT:
                    continue
                self.battle(a, b)

    # ------------------------------------------------------------ starbases
    P_BASE_SPOT = 0.2      # [OURS fit] sA/sB: first sighting at stardates 2-7
    P_BASE_FIND = 1 / 40   # [OURS fit] sA/sB/sC: 5 attacks in 9 runs
    BASE_HULL = 30         # [OURS fit] 10 DD die without a scratch, 6 BB win losing 0-1

    def base_encounters(self, spot_phase: bool = False):
        """[OBS sA, sB, sC] a starbase reports each enemy fleet inside its
        system once a year; an enemy fleet in the system may attack it."""
        g = self.g
        for b in g.bases:
            if not b.owner:
                continue
            for f in self.fleets():
                if not b.owner:
                    break
                if not f.total_ships() or (f.x, f.y) != (b.x, b.y) or f.tick <= 0 \
                        or f.owner == b.owner:
                    continue
                key = ("base", b.owner, b.number, f.owner, f.number)
                if spot_phase:
                    if self.hostile(b.owner, f.owner) and key not in self.identified \
                            and self.rng.random() < self.P_BASE_SPOT:
                        self.base_spot(b, f)
                    continue
                if self.hostile(f.owner, b.owner) and R.fleet_strength(f.ships()) > 0 \
                        and f.roe > 0:
                    if self.rng.random() < self.P_BASE_FIND:
                        self.base_battle(f, b)
                elif ("noted", f.owner, f.number, b.owner, b.number) not in self.identified \
                        and self.rng.random() < self.P_BASE_FIND:
                    self.base_note(f, b)

    def base_note(self, f: Fleet, b):
        """[OBS uT1] a fleet of an empire at peace with the base's owner
        identifies the base (no sensor-contact report) and leaves it be,
        once a year (stardates 38 and 16 in two years); [OBS uU1] at war a
        fleet that will not attack (a scout at ROE 0) avoids it."""
        self.identified.add(("noted", f.owner, f.number, b.owner, b.number))
        tail = "Avoiding enemy base." if self.hostile(f.owner, b.owner) else "Ignoring alien base."
        self.fleet_report(f, f"We have located and identified the alien starbase in "
                             f"{self.place(f)}. It is Starbase {b.number} of "
                             f"{self.empire_label(b.owner)}. {tail}")

    def base_spot(self, b, f: Fleet):
        self.identified.add(("base", b.owner, b.number, f.owner, f.number))
        self.report(b.owner, 0, self.where(b.x, b.y),
                    f"We have located and identified an alien fleet in "
                    f"{self.place(f)}. It is the {ordinal(f.number)} Fleet of "
                    f"{self.empire_label(f.owner)}. Their fleet contains "
                    f"{self.size_list(f.ships())} vessel(s) of unknown type. We "
                    f"are alerting all fleets in the area.", f"From Starbase {b.number}")

    def base_battle(self, f: Fleet, b):
        g = self.g
        loc = self.place(f)
        base_who = f"From Starbase {b.number}"
        label = f"Starbase {b.number} of {self.empire_label(b.owner)}"
        self.fleet_report(f, f"Sensor contact shows an alien starbase in {loc} that seems to "
                             f"be guarding the world within. We are closing to obtain a "
                             f"positive identification...")
        self.fleet_report(f, f"We have located and identified the alien starbase in {loc}. "
                             f"It is {label}. Accelerating to attack enemy base...")
        ships0 = f.ships()
        ships = dict(ships0)
        base_left = self.base_fight(ships)
        lost = {u: ships0[u] - ships.get(u, 0) for u in ships0}
        nl = sum(lost.values())
        o = f"the {ordinal(f.number)} Fleet of {self.empire_label(f.owner)}"
        self.apply_losses(f, ships)
        if not base_left:
            if f.total_ships():
                tail = f"We lost {self.ship_list(lost)}." if nl else "Luckily, we suffered no losses."
                self.fleet_report(f, f"We successfully intercepted {label}. We had "
                                     f"{self.ship_list(ships0, f.tt_loaded)}. The aliens were "
                                     f"completely destroyed. {tail} ")
            rec = (f"recorded alien ship casualties of {self.ship_list(lost)}. " if nl
                   else "had no record of alien ships destroyed. ")
            self.report(b.owner, 0, "",
                        f"We lost all contact with Starbase {b.number} shortly after it was "
                        f"attacked by {o} in {loc}. According to a burnt flight recorder we "
                        f"recovered, the alien force initially contained "
                        f"{self.ship_list(ships0)}. The flight recorder {rec}",
                        "From your Fleet Command Center:")
            if self._public_events is not None:
                self._public_events.base_destroyed(b.owner, f.owner)
            b.owner = 0
        if not f.total_ships():
            if base_left:
                self.report(f.owner, 0, "",
                            f"We lost all contact with the {ordinal(f.number)} Fleet shortly "
                            f"after it intercepted {label} in {loc}. Records show the "
                            f"{ordinal(f.number)} Fleet was composed of {self.ship_list(ships0)}. "
                            f"The flight recorder had no record of alien ships destroyed. ",
                            "From your Fleet Command Center:")
                self.report(b.owner, 0, self.where(b.x, b.y),
                            f"We were attacked by {o} in {loc}. Alien force contained "
                            f"{self.ship_list(ships0)}. The aliens were completely destroyed. "
                            f"Luckily, we suffered no losses. ", base_who)
            g.delete_fleet(f)
        elif base_left:
            # [OURS] both still there: not seen yet
            self.fleet_report(f, f"We were unable to destroy {label}. "
                                 + (f"We lost {self.ship_list(lost)}. " if nl else ""))

    def base_fight(self, ships: dict) -> int:
        """Volleys between a starbase and a fleet until one is gone;
        edits ships, returns the base's remaining hull (0 = destroyed)."""
        hull = self.pick("base_hull", lambda: self.BASE_HULL)
        rounds = 0
        while hull > 0 and sum(ships.values()) and rounds < 20:
            rounds += 1
            hits_on_base = sum(1 for _ in range(int(R.fleet_strength(ships)))
                               if self.rng.random() < self.HIT)
            hits = sum(1 for _ in range(int(R.ATTACK[SB])) if self.rng.random() < self.HIT)
            pool = [[u, 0] for u, n in ships.items() for _ in range(n)]
            for _ in range(hits):
                if pool:
                    self.rng.choice(pool)[1] += 1
            alive = {}
            for u, d in pool:
                if d < self.COMBAT_HULL.get(u, 1):
                    alive[u] = alive.get(u, 0) + 1
            for u in ships:
                ships[u] = alive.get(u, 0)
            hull -= hits_on_base
        return max(0, hull)

    # ------------------------------------------------------------ assault
    @staticmethod
    def n_of(n: int, one: str, many: str) -> str:
        return f"{n} {one if n == 1 else many}"

    def armies_word(self, n: int) -> str:
        return self.n_of(n, "army", "armies")

    def defence_text(self, bat: int, arm: int) -> str:
        if not bat:
            return self.armies_word(arm)          # [OBS oG1] "defended by 2 armies"
        return (f"{self.n_of(bat, 'ground battery', 'ground batteries')} and "
                f"{self.armies_word(arm)}")

    def blockaders(self, f: Fleet, p: Planet) -> list[Fleet]:
        """Other empires' armed fleets on guard in orbit of this world."""
        return [b for b in self.fleets()
                if b.owner != f.owner and b.mission == R.GUARD_WORLD and b.combat()
                and (b.x, b.y) == (b.tx, b.ty) == (p.x, p.y) and b.tick >= 1.0]

    def clear_blockade(self, f: Fleet, p: Planet, where: str) -> bool:
        mission = f.mission
        for guard in self.blockaders(f, p):
            if not f.total_ships() or not f.owner or f.mission != mission:
                break
            if guard in self.blockaders(f, p):
                self.battle(guard, f, forced=True)
        if not f.total_ships() or not f.owner:
            return False
        remaining = self.blockaders(f, p)
        if f.mission != mission:
            return False                 # the attacker scattered
        if not remaining:
            return True
        verb = self.VERB[mission]
        self.fleet_report(f, f"The blockade of planet \"{p.name}\" in System({p.x},{p.y}) "
                             f"still holds. We could not {verb} the world and are awaiting new orders.")
        for e in sorted({b.owner for b in remaining} | {p.owner}):
            if e and e != f.owner:
                self.report(e, K_COMBAT, where,
                            f"The blockade of planet \"{p.name}\" in System({p.x},{p.y}) "
                            f"stopped the {ordinal(f.number)} Fleet of empire "
                            f"{self.empire_label(f.owner)} from reaching the world.", "")
        f.mission, f.speed = R.NONE, 0
        return False

    def assault(self, f: Fleet, p, who, where):
        """Bombard, invade or blitz on arrival in the target system.

        [OBS oD1, oE1, oF1] report wording and what changes in the files.
        [OURS] the numbers: losses and damage are random, calibrated on the
        two samples of each mission run so far."""
        g = self.g
        if p is None or p.owner == f.owner or not p.owner:
            f.mission, f.speed = R.NONE, 0      # [OURS]
            return
        m = f.mission
        old = p.owner
        if not compat.ORIGINAL and not self.clear_blockade(f, p, where):
            return
        bat0, arm0 = p.batteries, p.armies
        ships0, loaded0 = f.ships(), f.tt_loaded
        planet_who = f'From planet "{p.name}" in System({p.x},{p.y}):'
        fleet_txt = self.ship_list(ships0, loaded0, tt_word="troop transport")
        if m == R.BOMBARD:
            # [OBS oD1 x2] 1 army, 0-1% of the factories and 15% of the stored
            # goods were destroyed; both times the fleet was reported lost with
            # all hands, yet its record (5 CA, mission 6) stayed as it was
            karm = min(p.armies, 1)
            # [OBS oD1-t2-a] the factory loss is a fraction (100 -> 98.7),
            # reported rounded ("1%"); [OURS] drawn from 0-1.5%
            p0 = p.production
            p.production = self.pick("production", lambda: p0 * (1 - 0.015 * self.rng.random()))
            pct = pround((p0 - p.production) / p0 * 100) if p0 else 0
            p.armies -= karm
            p.stored = p.stored * 0.85
            self.assault_intel(f.owner, p, view=False)
            fac = f"{pct}% of the factories" if pct else "none of the factories"
            dmg = f"{self.armies_word(karm)}, {fac} and 15% of the stored goods (production points)"
            if not compat.ORIGINAL:
                # [IMPROVEMENTS 13, done] the fleet survives unchanged, so it
                # reports that, and the world does not claim it was destroyed
                self.report(f.owner, 0, self.where(f.x, f.y, f.tick),
                            f"{self.prefix_for(m)}We have bombarded planet \"{p.name}\" in "
                            f"System({p.x},{p.y}), owned by {self.empire_label(old)}. The target "
                            f"world was defended by {self.defence_text(bat0, arm0)}. We destroyed "
                            f"{dmg}. Our fleet of {self.ship_list(ships0)} suffered no losses.",
                            self.fleet_who(f))
                self.report(old, 0, "",
                            f"We have been bombarded by the {ordinal(f.number)} Fleet of empire "
                            f"{self.empire_label(f.owner)}. The bombarding fleet contained "
                            f"{self.ship_list(ships0)}. Our defensive force consisted of "
                            f"{self.defence_text(bat0, arm0)}. In the attack, we lost {dmg}. ",
                            planet_who)
                return
            # v1.5's text (lab comparisons only, compat.ORIGINAL)
            self.report(f.owner, 0, "",
                        f"We have lost all contact with the {ordinal(f.number)} Fleet shortly "
                        f"after it began its bombing run against planet \"{p.name}\" in "
                        f"System({p.x},{p.y}), currently owned by {self.empire_label(old)}. "
                        f"According to the fleet's last report, the target world was defended "
                        f"by {self.defence_text(bat0, arm0)}. We have confirmed that they "
                        f"managed to destroy {dmg}. Records show that the {ordinal(f.number)} "
                        f"Fleet was composed of {self.ship_list(ships0)}, with all hands "
                        f"presumed lost.", "From your Fleet Command Center:")
            self.report(old, 0, "",
                        f"We have been bombarded by the {ordinal(f.number)} Fleet of empire "
                        f"{self.empire_label(f.owner)}. The bombarding fleet initially contained "
                        f"{self.ship_list(ships0)}. The attackers were totally destroyed. Our "
                        f"defensive force consisted of {self.defence_text(bat0, arm0)}. In the "
                        f"attack, we lost {dmg}. ", planet_who)
            return
        # invade / blitz
        ships = dict(ships0)
        armies = loaded0
        inside = 0
        if m == R.INVADE:
            # stage 1: the warships silence the batteries [OBS oE1: 3-4 of
            # 6 BB lost to 4 batteries]
            def stage1():
                sh = dict(ships)
                for _ in range(bat0):
                    warships = [u for u in (DD, CA, BB) if sh.get(u)]
                    if not warships:
                        break
                    if self.rng.random() < 0.85:
                        sh[warships[0]] -= 1
                return sh
            ships = self.pick("inv_ships", stage1)
            if bat0 and not any(ships.get(u) for u in (DD, CA, BB)):
                # [OBS oI1] the batteries got every warship: nobody lands
                self.failed_assault(f, p, who, where, ships0, loaded0, ships, bat0, arm0,
                                    old, landed=False)
                return
            p.batteries = 0
            # stages 2-3: softened armies meet the landing [OBS oE1: 3-5 lost]
            lost_arm = self.pick("lost_arm", lambda: min(armies, int(arm0 * (0.3 + 0.2 * self.rng.random()))))
        else:
            # blitz: transports run past the batteries [OBS oF1: escorts all
            # lost, 17-21 of 30 TT, 8-12 armies killed inside]
            # [OBS bzA, bzB, bzE] with no ground batteries nothing fires on
            # the ships: every escort and transport survives, and only the
            # landed armies fight the defenders
            if bat0:
                for u in (DD, CA, BB):
                    ships[u] = 0
                tt_lost = self.pick("tt_lost", lambda: min(ships[TT], int(loaded0 * (0.55 + 0.15 * self.rng.random()))))
                inside = self.pick("inside", lambda: min(tt_lost, int(tt_lost * (0.45 + 0.15 * self.rng.random()))))
                ships[TT] -= tt_lost
                armies -= inside
            else:
                inside = 0
            if bat0:
                lost_arm = self.pick("lost_arm", lambda: inside + min(armies, int(arm0 * (0.3 + 0.4 * self.rng.random()))))
            else:
                # [OBS bzA, bzB, bzE] ground losses ran about 0.3-1.15 of the
                # defenders (3-7 of 10, 9-23 of 20, 26-37 of 35); [OURS fit]
                lost_arm = self.pick("lost_arm", lambda: min(armies, int(arm0 * (0.35 + 0.8 * self.rng.random()))))
                if loaded0 <= arm0:
                    # [OBS bzD, bzH] 20 armies against 40 and 40 against 60
                    # lost every time (6 of 6 each)
                    lost_arm = loaded0
        left = loaded0 - lost_arm
        if left <= 0:
            self.failed_assault(f, p, who, where, ships0, loaded0, ships, bat0, arm0, old)
            return
        if m == R.BLITZ:
            f.tick = 1.0
        verb, noun = ("invaded", "invading") if m == R.INVADE else ("blitzed", "blitzing")
        stored0 = p.stored
        if m == R.INVADE:
            got = self.pick("got", lambda: stored0 * 0.834)      # [OBS oE1: 29.2 from 35, twice]
            p.production = self.pick("production", lambda: p.production * (0.2 + 0.05 * self.rng.random()))   # 23-25 of 100
            bat_got = 0
        else:
            got = self.pick("got", lambda: stored0 * (1.27 + 0.09 * self.rng.random()))   # [OBS oF1: 44.6, 47 from 35]
            p.production = self.pick("production", lambda: p.production * (0.85 + 0.1 * self.rng.random()))  # 88, 95
            bat_got = self.pick("bat_got", lambda: self.rng.randint(1, bat0) if bat0 else 0)
            p.batteries = bat_got
        goods = f"{pround(got)} production point(s) worth of goods"
        if m == R.BLITZ and bat0:
            # [OBS oF1] the original put a space before the full stop (fixed)
            # [OBS bzA, bzB] a world with no batteries: "... worth of goods."
            goods += f" and {self.n_of(bat_got, 'ground battery', 'ground batteries')}"
        lost = {u: ships0[u] - ships.get(u, 0) for u in ships0}
        lost_parts = [self.n_of(lost[u], one, one + "s") for u, one in
                      ((BB, "battleship"), (CA, "cruiser"), (DD, "destroyer"), (SC, "scout"),
                       (TT, "troop transport"), (ET, "ETAC ship")) if lost.get(u)]
        if lost_arm:
            lost_parts.append(self.armies_word(lost_arm))
        lost_txt = self._join(lost_parts) if lost_parts else ""
        if inside:
            lost_txt += f", {inside} of which were killed inside their transports"
        p.owner = f.owner
        p.armies = left
        p.stored = got
        p.status = 0              # [OBS oE1, oF1] 0 after a conquest (2 otherwise)
        self.conquered.add(g.planet_no(p))
        if not compat.ORIGINAL:
            p.raw[CONQ] = R.CONQUEST_DELAY
            self.blocked_builds.add(g.planet_no(p))
        for u in (DD, CA, BB, SC, TT, ET, SB):
            p.set_stardock(u, 0)
        for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB):
            p.set_queued(u, 0)
        # [OBS oE1-oP1] byte 32: the old owner's number in the old owner's
        # record; the conqueror's is settled at the end of the year
        self.assault_intel(f.owner, p, view=True, mark=old)
        self.assault_intel(old, p, view=True, mark=old)
        self.conquests.append((f.owner, old, p))
        f.tt_loaded = 0
        self.apply_losses(f, ships)
        f.tt, f.tt_loaded = ships.get(TT, 0), 0
        f.mission, f.speed = R.NONE, 0
        self.report(f.owner, 0, where,
                    f"{self.prefix_for(m)}We have successfully {verb} and taken planet "
                    f"\"{p.name}\" from {self.empire_label(old)}. The target world was defended "
                    f"by {self.defence_text(bat0, arm0)}. In the attack, we managed to capture "
                    f"{goods}. Our force initially contained {fleet_txt}. "
                    + (f"In the raid, we lost {lost_txt}." if lost_txt else
                       "We suffered no losses.")      # [OBS oG1-t1-a]
                    + f" After the smoke cleared, we had {self.armies_word(left)} "
                    f"enforcing control on the planet. We are holding our position and are "
                    f"awaiting new orders.", who)
        self.report(old, 0, "",
                    f"We have been {verb} and conquered by the {ordinal(f.number)} Fleet of "
                    f"empire {self.empire_label(f.owner)}. The {noun} fleet initially contained "
                    f"{fleet_txt}. "
                    + (f"Before surrendering, we managed to destroy {lost_txt}." if lost_txt
                       else "We failed to inflict any alien casualties.")   # [OBS oG1-t1-a]
                    + f" Our "
                    f"defensive force consisted of {self.defence_text(bat0, arm0)}. When we "
                    f"realized that the battle was lost, we tried to destroy anything we "
                    f"thought the aliens could use. We estimate that the production of the "
                    f"world is down to {pround(p.production)} point(s) out of a possible "
                    f"{p.potential}. Unfortunately, the aliens managed to capture {goods}. ",
                    planet_who)

    def damage_text(self, karm: int, fac: int, goods: int) -> str:
        """[OBS oD1, oH1, oI1] what a raid destroyed on the planet."""
        parts = [self.armies_word(karm)] if karm else []
        parts.append(f"{fac}% of the factories" if fac else "none of the factories")
        parts.append(f"{goods}% of the stored goods (production points)" if goods
                     else "no stored goods worth mentioning")
        return self._join(parts)

    def failed_assault(self, f: Fleet, p, who, where, ships0, loaded0, ships, bat0, arm0,
                       old, landed=True):
        """[OBS oH1, oI1, oK1] an invasion or blitz that did not take the world."""
        m = f.mission
        fleet_txt = self.ship_list(ships0, loaded0, tt_word="troop transport")
        planet_who = f'From planet "{p.name}" in System({p.x},{p.y}):'
        karm = fac = goods = 0
        if m == R.BLITZ and not bat0:
            # [OBS bzA-t4, bzD, bzE, bzH] no batteries: the armies landed and
            # lost the ground battle. All of them die, the ships survive with
            # the transports empty, and the defenders lose some armies and
            # about 1% of the factories and 2% of the stored goods.
            lost_parts = [self.armies_word(loaded0)]
            karm = self.pick("def_lost", lambda: min(p.armies, int(loaded0 * 0.5 * self.rng.random())))
            p.armies -= karm
            p.production = p.production * 0.99
            p.stored = p.stored * 0.98
            f.tt, f.tt_loaded = f.tt + f.tt_loaded, 0
            f.mission, f.speed, f.roe = R.NONE, 0, 0
            self.assault_intel(f.owner, p, view=False)
            lost_txt = self._join(lost_parts)
            dmg = self.damage_text(karm, 1, 2)
            self.report(f.owner, 0, where,
                        f"{self.prefix_for(m)}Our blitz attempt was defeated. We failed to take "
                        f"planet \"{p.name}\" from {self.empire_label(old)}. The target world was "
                        f"defended by {self.defence_text(bat0, arm0)}. We managed to destroy {dmg}. "
                        f"Our force initially contained {fleet_txt}. In the raid, we lost "
                        f"{lost_txt}. We are holding our position and are awaiting new orders.", who)
            self.report(old, 0, "",
                        f"We have just repelled a blitz attack by the {ordinal(f.number)} Fleet "
                        f"of empire {self.empire_label(f.owner)}. The blitzing fleet initially "
                        f"contained {fleet_txt}. We managed to destroy {lost_txt}. Our defensive "
                        f"force consisted of {self.defence_text(bat0, arm0)}. In the attack, we "
                        f"lost {dmg}. ", planet_who)
            return
        if m == R.BLITZ:
            # [OBS oK1 x2] every transport lost; like a bombardment the fleet
            # is reported lost with all hands while its record stays as it
            # was, except ROE 0. [OURS] damage done by a failed blitz.
            karm = self.pick("def_lost", lambda: 0)
            p.armies -= karm
            f.roe = 0
            self.assault_intel(f.owner, p, view=False)   # [OBS oK1]
            dmg = self.damage_text(karm, 0, 0)
            got = (f"We have confirmed that they managed to destroy {dmg}." if karm else
                   "We have been unable to confirm any alien casualties.")
            if not compat.ORIGINAL:
                # [IMPROVEMENTS 15, done] the fleet is intact with its armies
                # still aboard (only its ROE is now 0), so it says so
                did = (f"We managed to destroy {dmg}." if karm else
                       "We were unable to inflict any casualties.")
                self.report(f.owner, 0, self.where(f.x, f.y, f.tick),
                            f"{self.prefix_for(m)}Our blitz attempt against planet \"{p.name}\" "
                            f"in System({p.x},{p.y}), owned by {self.empire_label(old)}, has "
                            f"failed. The target world was defended by "
                            f"{self.defence_text(bat0, arm0)}. {did} Our fleet of {fleet_txt} "
                            f"pulled back without losses, with the armies still aboard. Our ROE "
                            f"is now 0.", self.fleet_who(f))
                self.report(old, 0, "",
                            f"We have just repelled a blitz attack by the {ordinal(f.number)} Fleet "
                            f"of empire {self.empire_label(f.owner)}. The blitzing fleet "
                            f"contained {fleet_txt}. Our defensive force consisted of "
                            f"{self.defence_text(bat0, arm0)}. In the attack, we lost {dmg}. ",
                            planet_who)
                return
            # v1.5's text (lab comparisons only, compat.ORIGINAL)
            self.report(f.owner, 0, "",
                        f"We have lost all contact with the {ordinal(f.number)} Fleet shortly "
                        f"after it began its blitz attempt against planet \"{p.name}\" in "
                        f"System({p.x},{p.y}), owned by {self.empire_label(old)}. According "
                        f"to the fleet's last report, the target world was defended by "
                        f"{self.defence_text(bat0, arm0)}. {got} Records show that the "
                        f"{ordinal(f.number)} Fleet was composed of {fleet_txt}, with all "
                        f"hands presumed lost.", "From your Fleet Command Center:")
            self.report(old, 0, "",
                        f"We have just repelled a blitz attack by the {ordinal(f.number)} Fleet "
                        f"of empire {self.empire_label(f.owner)}. The blitzing fleet initially "
                        f"contained {fleet_txt}. The attackers were totally destroyed. Our "
                        f"defensive force consisted of {self.defence_text(bat0, arm0)}. In the "
                        f"attack, we lost {dmg}. ", planet_who)
            return
        lost = {u: ships0[u] - ships.get(u, 0) for u in ships0}
        lost_parts = [self.n_of(lost[u], one, one + "s") for u, one in
                      ((BB, "battleship"), (CA, "cruiser"), (DD, "destroyer"), (SC, "scout"),
                       (TT, "troop transport"), (ET, "ETAC ship")) if lost.get(u)]
        if landed:
            # [OBS oH1 x2] all landed armies lost; they killed 2-3 of the
            # defenders and damaged 2-3% of the factories and 8-21% of the
            # stored goods [OURS fit]
            lost_parts.append(self.armies_word(loaded0))
            karm = self.pick("def_lost", lambda: min(p.armies, int(loaded0 * (0.4 + 0.2 * self.rng.random()))))
            p0 = p.production
            p.production = self.pick("production", lambda: p0 * (1 - 0.02 - 0.01 * self.rng.random()))
            fac = pround((p0 - p.production) / p0 * 100) if p0 else 0
            goods = self.pick("stored_pct", lambda: self.rng.randint(5, 25))
            p.stored = p.stored * (1 - goods / 100)
            p.armies -= karm
            self.apply_losses(f, ships)
            f.tt, f.tt_loaded = f.tt + f.tt_loaded, 0
        else:
            self.apply_losses(f, ships)
        f.mission, f.speed = R.NONE, 0
        if not any((f.dd, f.ca, f.bb)):
            f.roe = 0                       # [OBS oI1] no warships left
        self.assault_intel(f.owner, p, view=False)       # [OBS oH1, oI1]
        lost_txt = self._join(lost_parts) if lost_parts else "nothing"
        dmg = self.damage_text(karm, fac, goods)
        did = (f"We managed to destroy {dmg}." if karm or fac or goods else
               "We were unable to inflict any noticeable damage or casualties.")
        self.report(f.owner, 0, where,
                    f"{self.prefix_for(m)}Our invasion attempt was defeated. We failed to take "
                    f"planet \"{p.name}\" from {self.empire_label(old)}. The target world was "
                    f"defended by {self.defence_text(bat0, arm0)}. {did} Our force initially "
                    f"contained {fleet_txt}. In the raid, we lost {lost_txt}. We are holding "
                    f"our position and are awaiting new orders.", who)
        self.report(old, 0, "",
                    f"We have just repelled an invasion attempt by the {ordinal(f.number)} "
                    f"Fleet of empire {self.empire_label(f.owner)}. The invading fleet "
                    f"initially contained {fleet_txt}. We managed to destroy {lost_txt}. Our "
                    f"defensive force consisted of {self.defence_text(bat0, arm0)}. In the "
                    f"attack, we lost {dmg}. ", planet_who)
        if not f.total_ships():
            self.g.delete_fleet(f)

    def assault_intel(self, e: int, p, view: bool, mark: int | None = None):
        """[OBS oD1, oE1, oF1] what a bombardment or conquest records about
        the world: name, owner, potential, armies, batteries and the year
        stamps at 22, 24 and 39; a conquest also marks byte 32 with 2 for
        both empires, and the conqueror gets the view stamp at 33."""
        g = self.g
        it = g.intel_for(e, g.planet_no(p))
        it.name, it.owner, it.potential = p.name, p.owner, p.potential
        it.year = it.year2 = it.year3 = g.year
        it.armies, it.batteries = p.armies, p.batteries
        if mark is not None:
            it.raw[32] = mark
        if view:
            it.raw[33:35] = g.year.to_bytes(2, "little")

    def prefix_for(self, m: int) -> str:
        p = self.PREFIX.get(m)
        return f"{p} mission report: " if p else ""

    # ------------------------------------------------------------ year end
    def economy(self):
        g = self.g
        for p in g.planets:
            if not p.owner:
                continue
            tax = g.player(p.owner).tax
            if p.status == 0 or (not compat.ORIGINAL and self.converting(p)):
                # [OBS oE1, oF1] a world conquered this year neither grows nor
                # earns; it waits CONQUEST_DELAY full turns after the capture
                if compat.ORIGINAL and g.planet_no(p) not in self.conquered:
                    p.status = 2
                continue
            if g.planet_no(p) in self.new_colonies:
                continue
            p.production = R.growth(p.production, p.potential, tax,
                                    self.has_base(p), self.rng)
            p.stored = round(p.stored + R.revenue(p.production, tax), 4)

    def move_bases(self):
        """[DOC] starbases move 1 sector a year [OURS straight-line step]."""
        for b in self.g.bases:
            if not b.owner or (b.x, b.y) == (b.tx, b.ty):
                continue
            dx = (b.tx > b.x) - (b.tx < b.x)
            dy = (b.ty > b.y) - (b.ty < b.y)
            b.x, b.y = b.x + dx, b.y + dy
            b.in_orbit = 1 if self.g.planet_at(b.x, b.y) else 0
            if (b.x, b.y) == (b.tx, b.ty):
                b.moving = 0
                self.report(b.owner, K_MOVE, self.where(b.x, b.y),
                            "Starbase report: we have reached our destination.",
                            f"From your Starbase {b.number}")

    def system_contact(self, f: Fleet, p):
        """[OBS sA-sC] a fleet in another empire's system records the world's
        name, owner, potential and the year at 22 (no view stamp at 33),
        even if it is destroyed later in the year (sA-t2, sB-t3)."""
        it = self.g.intel_for(f.owner, self.g.planet_no(p))
        it.name, it.owner, it.potential = p.name, p.owner, p.potential
        it.year = self.g.year

    def refresh_intel(self):
        g = self.g
        # [OBS m4, m5] a fleet inside a foreign solar system at the end of
        # the year keeps that world's view intel current
        for f in self.fleets():
            p = g.planet_at(f.x, f.y)
            if p is not None and f.tick > 0 and not p.owner:
                view_intel(g, g.intel_for(f.owner, g.planet_no(p)), p)
            elif p is not None and f.tick > 0 and p.owner != f.owner:
                self.system_contact(f, p)
        for pno, p in enumerate(g.planets, 1):
            if p.owner and pno not in self.conquered:
                it = g.intel_for(p.owner, pno)
                fill_intel(g, it, p, full=True)

    def players(self):
        g = self.g
        for e in range(1, len(g.players) + 1):
            pl = g.player(e)
            own = g.owned(e)
            pl.planets = len(own)
            # [OBS oD1, oE1, oF1] truncated: 98.7 -> 98, 124.7 -> 124
            pl.total_prod = int(sum(p.production for p in own))
            # [OBS oE1, oF1] no fleet deserted in the year its empire lost
            # its last world; later years are not observed yet

    ROGUE = 255            # [OBS tF-t1] PLAYER byte 0 of an empire run by the computer after /C
    SHIP_ATTR = {DD: "dd", CA: "ca", BB: "bb", SC: "sc", TT: "tt", ET: "et"}

    def computer_run(self, pl) -> bool:
        return pl.active == self.ROGUE or (pl.active == 1 and pl.autopilot)

    def autopilot(self):
        """[DOC] autopilot (and the computer's rogue empires) "mostly builds
        planetary defences"; those without standing orders take defensive
        positions. [OBS tE (autopilot), tF (rogues after ECMAINT /C)] at the
        start of each year, for the empire's home world:
        - tax 65%;
        - ships in the stardock join the fleet guarding home, a starbase in
          the stardock is commissioned (tE-t3, tF-t3, tF-t4);
        - idle or guarding fleets in orbit merge into the lowest-numbered one,
          which guards the world (mission 5), or the starbase (mission 4,
          byte 35 = base number) once there is one; rogue fleets get ROE 10;
        - an idle fleet elsewhere seeks home (tE-t2); one with orders keeps
          them (tE-t1);
        - builds: a starbase first when there is none and 50 points are in
          store (tE-t2, tF-t3), then armies, sometimes a ground battery or
          warships. The counts vary (tF: 17 armies vs 1 DD + 2 CA on the same
          world) [OURS] random split, pinned in lab replays ("auto")."""
        g = self.g
        level = config.difficulty(g.path)
        strats = {}
        if level != "classic":
            # [IMPROVEMENTS 17] each computer empire's hidden strategy (EC2.CFG)
            rogues = [e for e in range(1, len(g.players) + 1)
                      if g.player(e).active == self.ROGUE]
            if rogues:
                strats = ai.turn_strategies(g.path, rogues, g.year, self.rng)
        for e in range(1, len(g.players) + 1):
            pl = g.player(e)
            if not self.computer_run(pl):
                continue
            rogue = pl.active == self.ROGUE
            home = g.planets[pl.home - 1] if pl.home else None
            if home is None or home.owner != e:
                own = g.owned(e)
                home = own[0] if own else None
            if home is None:
                continue
            pl.tax = 65
            plan = ai.Planner(self, e, home, level, rogue, strats.get(e)) \
                if level != "classic" else None
            if plan:
                # [IMPROVEMENTS 17] easy/normal/hard (ai.py); classic is v1.5
                pl.tax = plan.tax()
                plan.before_merge()
                plan.commission_bases()
                plan.settle()
                if ai.RANK[level] >= ai.RANK["normal"]:
                    plan.scout()
            mine = [f for f in self.fleets() if f.owner == e]
            at_home = [f for f in mine if (f.x, f.y) == (home.x, home.y) and f.tick >= 1.0
                       and f.speed == 0 and f.mission in (R.NONE, R.GUARD_WORLD, R.GUARD_SB)]
            host = min(at_home, key=lambda f: f.number) if at_home else None
            if host is not None:
                for u, attr in self.SHIP_ATTR.items():
                    n = home.stardock(u)
                    if n:
                        setattr(host, attr, getattr(host, attr) + n)
                        home.set_stardock(u, 0)
                for f in sorted(at_home, key=lambda f: f.number):
                    if f is not host:
                        self.merge(host, f)
                host.max_speed = host.slowest()
            for _ in range(home.stardock(SB)):
                # [OBS tE-t3, tF-t4] byte 0 of a base the computer commissions is 1
                g.new_base(e, home).raw[0] = 1
            home.set_stardock(SB, 0)
            base = g.base_at(home.x, home.y, e)
            if host is not None:
                host.tx, host.ty, host.speed = home.x, home.y, 0
                if base is not None:
                    host.mission, host.raw[35] = R.GUARD_SB, base.number
                else:
                    host.mission = R.GUARD_WORLD
                if rogue:
                    host.roe = plan.guard_roe() if plan else 10
            for f in mine:
                if f.total_ships() and f.mission == R.NONE and (f.x, f.y) != (home.x, home.y):
                    f.mission, f.tx, f.ty, f.speed = R.SEEK_HOME, home.x, home.y, f.max_speed
            if plan:
                plan.mine = [f for f in self.fleets() if f.owner == e]
                if plan.can_war():
                    plan.attack()
                for pno, want in plan.builds(base is not None).items():
                    p = g.planets[pno - 1]
                    if self.converting(p):
                        continue
                    for u, n in want.items():
                        p.set_queued(u, p.queued(u) + n)
                continue
            # builds
            if self.converting(home):
                continue
            want = self.pins.get("auto", {}).get(e)
            if want is None:
                want = self.auto_builds(home, base is not None)
            for u, n in want.items():
                home.set_queued(u, home.queued(u) + n)

    def auto_builds(self, p, has_base: bool) -> dict:
        """[OURS] what the computer orders, within the points in store."""
        budget = int(p.stored)
        want = {}
        if not has_base and budget >= UNIT_COST[SB]:
            want[SB] = 1
            budget -= UNIT_COST[SB]
        if self.rng.random() < 0.5:
            # [OBS tE-t1r2, tF-t2r2] 35 points: 2 cruisers and a destroyer
            for u in (CA, DD):
                n = int(budget // UNIT_COST[u])
                if n:
                    want[u] = n
                    budget -= n * UNIT_COST[u]
            return want
        if budget >= UNIT_COST[GB] and self.rng.random() < 0.5:
            want[GB] = 1
            budget -= UNIT_COST[GB]
        n = int(budget // UNIT_COST[ARMY] * self.rng.uniform(0.7, 1.0))
        if n:
            want[ARMY] = n
        return want

    def ordered(self, sd, fleets):
        """Order in which fleets move on a stardate. [OBS e31] reverse
        record order; [OBS tA, tB] the same arrivals came out in other
        orders too, so lab replays may pin it ("order" pin)."""
        fleets = list(fleets)
        want = self.pins.get("order", {}).get(sd)
        if not want:
            return fleets
        key = {k: i for i, k in enumerate(want)}
        return sorted(fleets, key=lambda f: key.get((f.owner, f.number), len(key)))

    def run_year(self):
        g = self.g
        if not compat.ORIGINAL:
            for pno, p in enumerate(g.planets, 1):
                if not p.owner:
                    continue
                if p.status == 0 and not p.raw[CONQ]:
                    # A world conquered by an earlier version had no countdown.
                    p.raw[CONQ] = R.CONQUEST_DELAY
                if p.raw[CONQ]:
                    self.blocked_builds.add(pno)
                    p.raw[CONQ] -= 1
            for f in self.fleets():
                f.clamp_speed()
        self.autopilot()
        self.builds()
        # [OBS oD1, oH1] growth and income come before the fleets move: a
        # raid at stardate 21 took its share of the stored goods after this
        # year's income (85 -> 72 for 15%, 85 -> 78 for 8%) and the damaged
        # factories did not grow back the same year
        self.economy()
        # [OBS f3] an idle fleet at the centre of a solar system (e.g. newly
        # commissioned, byte 34 = 0) is in orbit after the turn
        idle = [f for f in self.fleets() if f.mission == R.NONE and f.speed == 0
                and f.fx == 0.5 and f.fy == 0.5 and f.tick == 1.0]   # [OBS cI] world or not
        for f in self.fleets():
            p = g.planet_at(f.x, f.y)
            if p is not None and f.tick > 0 and p.owner and p.owner != f.owner:
                self.system_contact(f, p)
            # [OBS tA, tB] a fleet without warships is set to ROE 0
            # (scouts at ROE 6 were at 0 after the turn and "avoided" an
            # enemy the next year); [OURS] done at the start of the year
            if not f.combat():
                f.roe = 0
        for sd in range(1, R.STARDATES + 1):
            self.stardate = sd
            stalled, self.stall = self.stall, set()   # only the next stardate
            # [OBS e31] fleets arriving on the same stardate report in
            # reverse record order (4th fleet before 1st)
            # [OBS tC] a salvage fleet already in orbit of its world is
            # scrapped before anything moves
            # [OBS tA-t2 vs tB-t2] standing scouts reported in either order
            for f in self.ordered(sd, self.fleets()):
                if f.mission == R.SCOUT_SYSTEM and f.speed == 0 and sd == 1 \
                        and (f.x, f.y) == (f.tx, f.ty) and f.index not in self.done:
                    # [OBS tA-t2, tB-t2] a scout on station reports every
                    # year on stardate 1
                    self.done.add(f.index)
                    self.scout(f, g.planet_at(f.x, f.y), self.fleet_who(f),
                               self.where(f.x, f.y, f.tick))
                    continue
                if self.salvage_here(f) and f.index not in self.done:
                    self.done.add(f.index)
                    self.salvage(f, g.planet_at(f.x, f.y), self.fleet_who(f),
                                 self.where(f.x, f.y, f.tick))
            for f in self.ordered(sd, reversed(self.fleets())):
                if f.mission == R.NONE:
                    continue
                if f.index in self.done:
                    continue
                if f.index in stalled:
                    continue
                if self.move_tick(f):
                    self.arrive(f)
                elif f.mission == R.SALVAGE:
                    # [OBS tC-t1] checked after the stardate's move: one step
                    # toward the old target, then 51 toward the new one
                    self.salvage_abort(f)
            if not compat.ORIGINAL:
                self.meet()
            # [OBS uU1-t2] a base's sighting comes before the fleets' fights
            # of the same stardate, its attacks after them (sC-t1)
            self.base_encounters(spot_phase=True)
            self.encounters()
            self.base_encounters()
        self.stardate = R.STARDATES
        for f in idle:
            if f.mission == R.NONE and f.fx == 0.5 and f.fy == 0.5:
                f.flag34 = 1
        self.move_bases()
        # [OBS oE1, oG1, oM1 vs oF1-t2, oG1-t2, oJ1, oN1] the conqueror's
        # byte 32 keeps the old owner's number only if it also wiped out a
        # fleet of the old owner in that system this year; otherwise 255
        for e, old, p in self.conquests:
            it = g.intel_for(e, g.planet_no(p))
            it.raw[32] = old if (e, old, p.x, p.y) in self.kills else 255
        if not compat.ORIGINAL:
            for pno, p in enumerate(g.planets, 1):
                if (p.owner and p.status == 0 and not p.raw[CONQ]
                        and pno not in self.conquered):
                    p.status = 2
            g.join_targets()
        self.refresh_intel()
        self.players()
        g.conquest.year = g.year + 1


def rankings(g: Game, prev: dict | None = None) -> str:
    prev = prev or {}
    now = datetime.datetime.now()
    rows = [(e, g.player(e)) for e in range(1, len(g.players) + 1) if g.player(e).active]
    def table(title, key):
        out = [f"by {title}:  (Previous Year's Information in Parentheses)",
               "-" * 79,
               "Empire Name             ID     Planets Owned     Current Production     Status",
               "-" * 79]
        for e, pl in sorted(rows, key=key):
            status = "Alive" if pl.planets or g.fleets_of(e) else "Dead"
            pp, pr = prev.get(e, (pl.planets, pl.total_prod))
            out.append(f"{pl.name[:23]:<24}{e:>2}{pl.planets:>9}  ({pp:>3})"
                       f"{pl.total_prod:>14}  ({pr:>5})        {status}")
        out.append("-" * 79)
        return out
    lines = ["EC 2.0: Player Rankings", "",
             f"Creation Date: {now:%m-%d-%Y, %I:%M %p}", "",
             f"Stardate: {g.year} A.D.", "", ""]
    lines += table("ID", lambda r: r[0]) + ["", ""]
    lines += table("Current Production", lambda r: -r[1].total_prod) + ["", ""]
    lines += table("Planets Owned", lambda r: -r[1].planets)
    return "\r\n".join(lines) + "\r\n"


def stamp_setup(g: Game, prev: dict | None = None):
    """[OBS e08] the original's turn run rewrites the per-empire slots of
    SETUP.DAT past the number of players with 0xF000 / 0xA0.
    [OBS f3] the slots of real empires get the production (word) and the
    planet count (byte) the empire had when the turn started."""
    n = g.nplayers
    for e, (planets, prod) in (prev or {}).items():
        if 1 <= e <= n:
            g.setup.raw[13 + 2 * (e - 1):15 + 2 * (e - 1)] = (prod & 0xFFFF).to_bytes(2, "little")
            g.setup.raw[63 + e - 1] = planets & 0xFF
    for i in range(n, 25):
        g.setup.raw[13 + 2 * i:15 + 2 * i] = (0xF000).to_bytes(2, "little")
        g.setup.raw[63 + i] = 160


def close(path: str, seed: int | None = None, backup: bool = True,
          write_rankings: bool = True, log: bool = True, rng=None) -> Game:
    """ECMAINT /C [DOC]: close the game, making every unclaimed empire
    computer-run. [OBS tF-t1] PLAYER byte 0 becomes 255; each of those
    empires is given a unique name from ai.AI_EMPIRE_NAMES and a hidden
    strategy (EC2.CFG). Computer-run seats already named "Rogues" in an
    older save are renamed on the next nightly turn (ai.rename_legacy_names).
    No year is played, but every owned
    world's record in its owner's intelligence database is refreshed
    with last year's stamp."""
    g = Game.load(path)
    if log:
        seed = new_seed() if seed is None else seed
        entry = turnlog.new_entry(g.year, 0, seed, turnlog.hashes(path), kind="close")
        turnlog.snapshot(path, g.year)
    if backup:
        g.backup()
    used = [pl.name for pl in g.players if pl.active]
    targets = [pl for pl in g.players if not pl.active]
    seats = [e for e, pl in enumerate(g.players, 1) if not pl.active]
    names = ai.pick_ai_empire_names(len(targets), used_names=used, rng=rng)
    for pl, name in zip(targets, names):
        pl.active = Turn.ROGUE
        pl.name = name
    if targets:
        # [IMPROVEMENTS 17] a hidden strategy each, in EC2.CFG
        ai.assign_strategies(path, seats, rng=rng, year=g.year)
        if config.planet_names(path):
            planets.name_computer_planets(g, rng=rng)        # their homeworlds
    for pno, p in enumerate(g.planets, 1):
        if p.owner:
            fill_intel(g, g.intel_for(p.owner, pno), p, full=True, year=g.year - 1)
    g.save()
    if log:
        entry["after"] = turnlog.hashes(path)
        turnlog.append(path, entry)
    if write_rankings:
        write_text(os.path.join(path, "RANKINGS.TXT"), rankings(g, {}))
    return g


def new_seed() -> int:
    """[IMPROVEMENTS 1] a fresh seed, logged so the turn can be replayed."""
    return secrets.randbelow(2 ** 31)


def run(path: str, years: int = 1, seed: int | None = None, backup: bool = True,
        write_rankings: bool = True, turn_cls=None, log: bool = True,
        wait: float = 0.0) -> Game:
    """Run the turn program. turn_cls lets a lab replay pin the random
    choices (contact time, attacker, losses) to what the original drew.

    [IMPROVEMENTS 1] Every run is seeded; without a seed a fresh one is
    drawn. With log=True the data files are copied to EC2TURNS/<year>/ and
    the seed and file hashes go to EC2TURNS/MAINT.LOG (turnlog.replay).
    [IMPROVEMENTS 9] It holds the game lock; lock.Busy if a player is in."""
    with lock.GameLock(path, "the turn program").acquire(wait=wait):
        return _run(path, years, seed, backup, write_rankings, turn_cls, log)


def _run(path, years, seed, backup, write_rankings, turn_cls, log) -> Game:
    g = Game.load(path)
    if log:
        seed = new_seed() if seed is None else seed
        entry = turnlog.new_entry(g.year, years, seed, turnlog.hashes(path))
        turnlog.snapshot(path, g.year)
    if backup:
        g.backup()
    prev = {}
    conquered = set()
    events = None
    if os.environ.get("ESTCON_PUBLIC_EVENTS"):
        try:
            from . import public_events
            events = public_events.start()
        except Exception:
            try:
                import sys
                print("Public events: collection unavailable.", file=sys.stderr)
            except Exception:
                pass
    for _ in range(years):
        prev = {e: (pl.planets, pl.total_prod) for e, pl in enumerate(g.players, 1)}
        rng = random.Random(seed if seed is None else seed * 7919 + g.year)
        g.relink_results()
        turn = (turn_cls or Turn)(g, rng)
        if events is not None:
            events.attach(turn)
        turn.run_year()
        if events is not None:
            events.finish_year(g)
        conquered |= turn.conquered
        g.compact_fleets()
        g.compact_bases()
    from . import dropin
    dropin.lapse_idle(g)                                           # [IMPROVEMENTS 18]
    # Older saves may still call every computer empire "Rogues"; rename
    # those seats now. A derived stream so a logged turn replay matches.
    name_rng = random.Random(None if seed is None else seed * 7919 + g.year + 17)
    ai.rename_legacy_names(g, rng=name_rng)
    # [IMPROVEMENTS 24] computer empires name the worlds they colonized or conquered
    if config.planet_names(path):
        planets.name_computer_planets(g, rng=name_rng, captured=conquered)
    stamp_setup(g, prev)
    g.save()
    if events is not None:
        try:
            events.publish(g)
        except Exception:
            pass
    if log:
        entry["after"] = turnlog.hashes(path)
        turnlog.append(path, entry)
    if write_rankings:
        write_text(os.path.join(path, "RANKINGS.TXT"), rankings(g, prev))
    return g
