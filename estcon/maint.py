# EC 2.0 - public domain (Unlicense). See LICENSE.
"""The yearly turn run ("maintenance")."""
from __future__ import annotations

import datetime
import os
import random
import textwrap

from . import rules as R
from .formats import (DD, CA, BB, SC, TT, ET, SB, ARMY, GB, UNIT_COST,
                      SHIP_SPEED, Fleet, Planet)
from .state import Game, fill_intel, view_intel, ordinal
from .formats import write_text

# result kinds [OBS e11, e25b]: 4 fleet movement, 5 colonize, 6 view.
# Others are [OURS].
K_MOVE, K_COLONY, K_VIEW, K_COMBAT, K_SCOUT, K_PLANET, K_EMPIRE = 4, 5, 6, 8, 9, 10, 11

# [OURS] we keep the conquest countdown in planet byte 94 (zero in every
# file the original wrote that we have seen)
CONQ = 94


def wrap(text: str) -> list[str]:
    """[OBS e11/e25b/e31] report lines keep their trailing space; a word is
    added while the line plus the word stays within 71 characters."""
    out, cur = [], ""
    for w in text.split():
        if cur and len(cur) + len(w) > 71:
            out.append(cur)
            cur = ""
        cur += w + " "
    out.append(cur.rstrip())
    return out


MOVE_TEXT = ("Move mission report: We have arrived at our destination and are "
             "awaiting new orders.")   # [OBS e11/e31]


class Turn:
    def __init__(self, g: Game, rng: random.Random):
        self.g = g
        self.rng = rng
        self.stardate = 0
        self.done = set()          # fleets whose mission completed this year
        self.new_colonies = set()

    # ------------------------------------------------------------ reports
    def report(self, emp: int, kind: int, where: str, body: str, who: str = ""):
        g = self.g
        if not emp or emp > len(g.players):
            return
        head = f"{who or 'Report'}, {where}"
        sd = f"Stardate: {self.stardate}/{g.year}"
        head = head[: 71 - len(sd)].ljust(72 - len(sd)) + sd
        g.add_result(emp, kind, [head] + wrap(body) + ["<end of transmission>"])

    def fleet_who(self, f: Fleet) -> str:
        return f"From your {ordinal(f.number)} Fleet"

    def where(self, x: int, y: int) -> str:
        p = self.g.planet_at(x, y)
        return f"located in {'System' if p else 'Sector'}({x},{y})"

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
    def builds(self):
        g = self.g
        for p in g.planets:
            if not p.owner:
                continue
            for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB):
                n = p.queued(u)
                if not n:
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

    def move_tick(self, f: Fleet) -> bool:
        """Advance one stardate. Returns True on arrival this tick."""
        if f.mission in (R.NONE, R.GUARD_WORLD, R.GUARD_SB) and \
                (f.x, f.y) == (f.tx, f.ty):
            return False
        if f.mission == R.SEEK_HOME:
            home = self.nearest_owned(f)
            if home is None:
                return False
            f.tx, f.ty = home.x, home.y
        if f.mission == R.JOIN:
            host = self.g.fleet_by_number(f.owner, f.raw[35])
            if host is None:
                f.mission = R.NONE
                return False
            f.tx, f.ty = host.x, host.y
        px = f.x - 1 + f.fx
        py = f.y - 1 + f.fy
        gx, gy = f.tx - 0.5, f.ty - 0.5
        d = R.distance(px, py, gx, gy)
        sp = f.speed or f.max_speed
        step = sp / R.STARDATES
        if d <= 1e-9:
            return (f.x, f.y) == (f.tx, f.ty) and f.index not in self.done
        if d <= step:
            px, py = gx, gy
        else:
            px += (gx - px) * step / d
            py += (gy - py) * step / d
        nx, ny = int(px) + 1, int(py) + 1
        f.x, f.y = max(1, min(self.g.size, nx)), max(1, min(self.g.size, ny))
        f.fx, f.fy = px - (f.x - 1), py - (f.y - 1)
        return d <= step

    def nearest_owned(self, f: Fleet):
        best = None
        for p in self.g.owned(f.owner):
            d = R.distance(f.x, f.y, p.x, p.y)
            if best is None or d < best[0]:
                best = (d, p)
        return best[1] if best else None

    # ------------------------------------------------------------ arrival
    def arrive(self, f: Fleet):
        g, m = self.g, f.mission
        self.done.add(f.index)
        # [OBS e11/e25b] byte 34 is 1 while a fleet sits inside a solar
        # system (in orbit) and 0 out in deep space
        f.flag34 = 1 if (m in (R.COLONIZE, R.GUARD_WORLD, R.SALVAGE) and
                         g.planet_at(f.x, f.y)) else 0
        p = self.target_planet(f)
        where = self.where(f.x, f.y)
        who = self.fleet_who(f)
        if m in (R.MOVE, R.SEEK_HOME, R.PATROL, R.RENDEZVOUS):
            if m == R.RENDEZVOUS:
                self.rendezvous(f)
                if not f.total_ships():
                    return
            self.report(f.owner, K_MOVE, where,
                        MOVE_TEXT, who)
            if m != R.PATROL:
                f.mission = R.NONE
            f.speed = 0
        elif m == R.VIEW:
            self.view(f, p, who, where)
        elif m == R.COLONIZE:
            self.colonize(f, p, who, where)
        elif m == R.SCOUT_SYSTEM:
            self.scout(f, p, who, where)
        elif m == R.SCOUT_SECTOR:
            self.report(f.owner, K_SCOUT, where, self.sector_scan(f), who)
            f.speed = 0
        elif m == R.SALVAGE:
            self.salvage(f, p, who, where)
        elif m == R.JOIN:
            host = g.fleet_by_number(f.owner, f.raw[35])
            if host is not None and (host.x, host.y) == (f.x, f.y):
                self.merge(host, f)
                self.report(f.owner, K_MOVE, where,
                            f"Fleet {f.number} has joined fleet {host.number}.",
                            self.fleet_who(host))
        elif m in (R.BOMBARD, R.INVADE, R.BLITZ):
            self.assault(f, p, who, where)
        elif m in (R.GUARD_WORLD, R.GUARD_SB):
            f.speed = 0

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
            # [OBS e11] a second, movement report follows when the fleet
            # reaches deep space in the same sector
            sd = self.stardate
            self.stardate = min(R.STARDATES, sd + 9)
            self.report(f.owner, K_MOVE, f"located in Sector({f.x},{f.y})",
                        MOVE_TEXT, who)
            self.stardate = sd
        f.mission, f.speed = R.NONE, 0
        f.tick = 0.0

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

    def scout(self, f, p, who, where):
        g = self.g
        if p is None:
            body = "Scouting report: no world in this system. " + self.sector_scan(f)
        else:
            it = g.intel_for(f.owner, g.planet_no(p))
            fill_intel(g, it, p, full=True)
            dock = ", ".join(f"{p.stardock(u)} {n}" for u, n in
                             ((DD, "DD"), (CA, "CA"), (BB, "BB"), (SC, "SC"),
                              (TT, "TT"), (ET, "ET"), (SB, "SB")) if p.stardock(u))
            body = (f"Scouting report: owner {('empire #' + str(p.owner)) if p.owner else 'none'}, "
                    f"potential {p.potential}, current production about "
                    f"{round(p.production)}, {p.armies} armies, {p.batteries} "
                    f"ground batteries. Stardock: {dock or 'empty'}. " + self.sector_scan(f))
        self.report(f.owner, K_SCOUT, where, body, who)
        f.mission, f.speed = R.NONE, 0

    def sector_scan(self, f) -> str:
        seen = [o for o in self.fleets() if o.owner != f.owner and (o.x, o.y) == (f.x, f.y)]
        if not seen:
            return "No alien fleets were seen."
        parts = [f"empire #{o.owner} fleet of {o.total_ships()} ships" for o in seen]
        return "Alien fleets seen: " + "; ".join(parts) + "."

    def salvage(self, f, p, who, where):
        if p is None or p.owner != f.owner:
            self.report(f.owner, K_MOVE, where,
                        "Salvage needs one of our own worlds. Mission cancelled.", who)
            f.mission, f.speed = R.NONE, 0
            return
        val = R.salvage_value(f.ships())
        p.stored = p.stored + val
        self.report(f.owner, K_MOVE, where,
                    f"Salvage report: the fleet was scrapped for {val} points.", who)
        self.g.delete_fleet(f)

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
        host.mission = R.NONE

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

    def battle(self, a: Fleet, b: Fleet):
        """Fleet battle in one sector [OURS rounds; DOC ROE]."""
        where = self.where(a.x, a.y)
        sa, sb = a.ships(), b.ships()
        sa_before, sb_before = dict(sa), dict(sb)
        for rnd in range(6):
            la = self.volley(sb, sa) if R.fleet_strength(sb) else {}
            lb = self.volley(sa, sb) if R.fleet_strength(sa) else {}
            for u, n in la.items():
                sa[u] = max(0, sa[u] - n)
            for u, n in lb.items():
                sb[u] = max(0, sb[u] - n)
            stra, strb = R.fleet_strength(sa), R.fleet_strength(sb)
            if not sum(sa.values()) or not sum(sb.values()):
                break
            # a side that would no longer engage tries to break off
            if not R.will_engage(max(a.roe, 1), stra, strb, strb == 0) or \
                    not R.will_engage(max(b.roe, 1), strb, stra, stra == 0):
                break
        self.apply_losses(a, sa)
        self.apply_losses(b, sb)
        for f, mine, theirs, mb, tb in ((a, sa, sb, sa_before, sb_before),
                                         (b, sb, sa, sb_before, sa_before)):
            other = b if f is a else a
            lost = sum(mb.values()) - sum(mine.values())
            killed = sum(tb.values()) - sum(theirs.values())
            self.report(f.owner, K_COMBAT, where,
                        f"Combat report: we fought a fleet of empire #{other.owner}. "
                        f"We lost {lost} of {sum(mb.values())} ships and destroyed "
                        f"{killed} of their {sum(tb.values())}.", self.fleet_who(f))
        for f in (a, b):
            if not f.total_ships():
                self.g.delete_fleet(f)

    def apply_losses(self, f: Fleet, left: dict):
        loaded_frac = f.tt_loaded / max(1, f.tt + f.tt_loaded)
        tt = left.get(TT, 0)
        f.tt_loaded = min(f.tt_loaded, round(tt * loaded_frac))
        f.tt = tt - f.tt_loaded
        f.dd, f.ca, f.bb = left.get(DD, 0), left.get(CA, 0), left.get(BB, 0)
        f.sc, f.et = left.get(SC, 0), left.get(ET, 0)
        if f.total_ships():
            f.max_speed = f.slowest()
            f.speed = min(f.speed, f.max_speed)

    def encounters(self):
        fl = self.fleets()
        bysec = {}
        for f in fl:
            bysec.setdefault((f.x, f.y), []).append(f)
        for (x, y), here in bysec.items():
            if len({f.owner for f in here}) < 2:
                continue
            p = self.g.planet_at(x, y)
            for a in here:
                for b in here:
                    if a.owner >= b.owner or not a.total_ships() or not b.total_ships():
                        continue
                    hostile = self.hostile(a.owner, b.owner) or self.hostile(b.owner, a.owner)
                    # [DOC] fleets attack intruders in their own systems and
                    # blockade runners
                    if p is not None and p.owner in (a.owner, b.owner):
                        hostile = True
                    if not hostile:
                        continue
                    stra, strb = R.fleet_strength(a.ships()), R.fleet_strength(b.ships())
                    # scouts are hard to notice [DOC]
                    if a.total_ships() == a.sc and self.rng.random() < 0.8:
                        continue
                    if b.total_ships() == b.sc and self.rng.random() < 0.8:
                        continue
                    ea = R.will_engage(a.roe, stra, strb, strb == 0)
                    eb = R.will_engage(b.roe, strb, stra, stra == 0)
                    if ea or eb:
                        self.battle(a, b)

    # ------------------------------------------------------------ assault
    def assault(self, f: Fleet, p, who, where):
        g = self.g
        if p is None or p.owner == f.owner:
            self.report(f.owner, K_PLANET, where, "No enemy world here to attack.", who)
            f.mission, f.speed = R.NONE, 0
            return
        defender = p.owner
        m = f.mission
        ships = f.ships()
        text = []
        # ground fire and bombardment
        if m in (R.BOMBARD, R.INVADE):
            for _ in range(6 if m == R.INVADE else 4):
                pdef = self.planet_defense(p)
                lp = self.volley(ships, pdef)
                p.batteries = max(0, p.batteries - lp.get(GB, 0))
                if sum(R.ATTACK.get(u, 0) * n for u, n in pdef.items()):
                    lf = self.volley(pdef, ships)
                    for u, n in lf.items():
                        ships[u] = max(0, ships[u] - n)
                if p.batteries == 0 and m == R.INVADE:
                    break
            fire = R.fleet_strength(ships)
            dmg = min(p.production, fire * (0.3 if m == R.BOMBARD else 0.1) * (0.5 + self.rng.random()))
            p.production = max(0.0, p.production - dmg)
            kill = min(p.armies, int(fire * 0.05 * self.rng.random()))
            p.armies -= kill
            if m == R.BOMBARD:
                for u in (DD, CA, BB, SC, TT, ET):
                    p.set_stardock(u, int(p.stardock(u) * self.rng.random() * 0.5))
                p.stored = p.stored * 0.5
            text.append(f"We bombarded the world, destroying about {round(dmg)} "
                        f"points of production and {kill} armies. "
                        f"{p.batteries} ground batteries remain.")
        if m in (R.INVADE, R.BLITZ):
            armies = f.tt_loaded
            if m == R.INVADE and p.batteries > 0:
                text.append("Ground batteries are still active, so our troops "
                            "could not land.")
                armies = 0
            elif m == R.BLITZ and p.batteries:
                # transports dodge the batteries; some are shot down [OURS]
                shot = sum(1 for _ in range(armies) if self.rng.random() <
                           min(0.5, p.batteries * 0.02))
                armies -= shot
                text.append(f"{shot} transports were lost to ground fire.")
            if armies > 0:
                f.tt_loaded -= f.tt_loaded  # all transports unload
                f.tt += armies
                att, dfn = armies, p.armies
                # defenders have a terrain edge [DOC]; blitz needs ~2:1
                edge = 1.5 if m == R.BLITZ else 1.1
                while att > 0 and dfn > 0:
                    if self.rng.random() < 1.0 / (1.0 + edge):
                        dfn -= 1
                    else:
                        att -= 1
                if dfn <= 0:
                    old = p.owner
                    p.owner = f.owner
                    p.armies = att
                    p.raw[CONQ] = R.CONQUEST_DELAY
                    if m == R.INVADE:
                        p.production = p.production * 0.75
                    for u in (DD, CA, BB, SC, TT, ET, SB):
                        p.set_stardock(u, 0)
                    for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB):
                        p.set_queued(u, 0)
                    fill_intel(g, g.intel_for(f.owner, g.planet_no(p)), p, full=True)
                    text.append(f"Our armies won! The world is ours with {att} "
                                f"armies left.")
                    self.report(old, K_PLANET, self.where(p.x, p.y),
                                f"Planet {p.name} has fallen to empire #{f.owner}.",
                                "Planetary report")
                else:
                    p.armies = dfn
                    text.append(f"Our armies were defeated. The defenders have "
                                f"{dfn} armies left.")
        self.apply_losses(f, ships) if m == R.BOMBARD or True else None
        self.report(f.owner, K_PLANET, where, " ".join(text) or "Attack complete.", who)
        if defender and defender != p.owner:
            pass
        elif defender:
            self.report(defender, K_PLANET, self.where(p.x, p.y),
                        f"Our world {p.name} was attacked by empire #{f.owner}. "
                        f"{p.armies} armies and {p.batteries} batteries remain.",
                        "Planetary report")
        if not f.total_ships():
            g.delete_fleet(f)
            return
        if m != R.BOMBARD:
            f.mission, f.speed = R.NONE, 0

    # ------------------------------------------------------------ year end
    def economy(self):
        g = self.g
        for p in g.planets:
            if not p.owner:
                continue
            tax = g.player(p.owner).tax
            if p.raw[CONQ]:
                p.raw[CONQ] -= 1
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

    def refresh_intel(self):
        g = self.g
        for pno, p in enumerate(g.planets, 1):
            if p.owner:
                it = g.intel_for(p.owner, pno)
                fill_intel(g, it, p, full=True)

    def players(self):
        g = self.g
        for e in range(1, len(g.players) + 1):
            pl = g.player(e)
            own = g.owned(e)
            pl.planets = len(own)
            pl.total_prod = int(round(sum(p.production for p in own)))
            if not own:
                # [DOC] fleets of an empire without planets start to defect
                for f in g.fleets_of(e):
                    if self.rng.random() < 0.25:
                        self.report(e, K_EMPIRE, self.where(f.x, f.y),
                                    "With no home worlds left, the crew has "
                                    "deserted and the fleet is lost.",
                                    self.fleet_who(f))
                        g.delete_fleet(f)

    def autopilot(self):
        """[DOC] autopilot mostly builds planetary defences [OURS details]."""
        g = self.g
        for e in range(1, len(g.players) + 1):
            pl = g.player(e)
            if not (pl.active and pl.autopilot):
                continue
            for p in g.owned(e):
                cap = R.spend_cap(p.production, p.stored, self.has_base(p))
                if cap >= 20 and p.batteries < 100:
                    p.set_queued(GB, p.queued(GB) + 1)
                    cap -= 20
                n = int(cap // 2)
                if n:
                    p.set_queued(ARMY, p.queued(ARMY) + n)

    # ------------------------------------------------------------ run
    def run_year(self):
        g = self.g
        self.autopilot()
        self.builds()
        # [OBS f3] an idle fleet at the centre of a solar system (e.g. newly
        # commissioned, byte 34 = 0) is in orbit after the turn
        idle = [f for f in self.fleets() if f.mission == R.NONE and f.speed == 0
                and f.fx == 0.5 and f.fy == 0.5 and f.tick == 1.0 and g.planet_at(f.x, f.y)]
        for sd in range(1, R.STARDATES + 1):
            self.stardate = sd
            for f in self.fleets():
                if f.mission in (R.NONE, R.GUARD_WORLD, R.GUARD_SB) and \
                        (f.x, f.y) == (f.tx, f.ty):
                    continue
                if f.index in self.done:
                    continue
                if self.move_tick(f):
                    self.arrive(f)
            if sd % 10 == 0:
                self.encounters()
        self.stardate = R.STARDATES
        for f in idle:
            if f.mission == R.NONE and f.fx == 0.5 and f.fy == 0.5:
                f.flag34 = 1
        self.move_bases()
        self.economy()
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


def run(path: str, years: int = 1, seed: int | None = None, backup: bool = True,
        write_rankings: bool = True) -> Game:
    g = Game.load(path)
    if backup:
        g.backup()
    prev = {}
    for _ in range(years):
        prev = {e: (pl.planets, pl.total_prod) for e, pl in enumerate(g.players, 1)}
        rng = random.Random(seed if seed is None else seed * 7919 + g.year)
        g.relink_results()
        Turn(g, rng).run_year()
        g.compact_fleets()
    stamp_setup(g, prev)
    g.save()
    if write_rankings:
        write_text(os.path.join(path, "RANKINGS.TXT"), rankings(g, prev))
    return g
