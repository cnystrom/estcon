# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Game state: the set of data files in one game directory."""
from __future__ import annotations

import json
import os
import random
import shutil

from .formats import (read_bytes, write_bytes, Planet, Player, Fleet, Base, Message, Result, Intel,
                      Conquest, Setup, read_records, write_records,
                      DD, CA, ET)

START_YEAR = 3000
GRID = {4: 18, 9: 27, 16: 36, 25: 45}  # classic default pairing
GALAXY_SIZES = (18, 27, 36, 45)
MIN_PLAYERS, MAX_PLAYERS = 2, 25
HOME_SEPARATION = 4
MAX_FLEETS = 500
JOINS = "EC2JOINS.JSON"     # join targets above 255; the original ignores it


def min_galaxy_for(players: int, separation: int = HOME_SEPARATION) -> int:
    """Smallest square map that can pack `players` homeworlds `separation` apart."""
    players = max(1, int(players))
    k = 1
    while k * k < players:
        k += 1
    return 1 + (k - 1) * separation


def default_galaxy_size(players: int) -> int:
    """Classic EC1 pairing when the caller does not pick a map size."""
    if players in GRID:
        return GRID[players]
    for cap, size in ((4, 18), (9, 27), (16, 36), (25, 45)):
        if players <= cap:
            return size
    return 45


def resolve_galaxy_size(players: int, size: int | None = None) -> int:
    """Validate a (players, map size) pair. ``size`` defaults to the classic pairing."""
    if not (MIN_PLAYERS <= int(players) <= MAX_PLAYERS):
        raise ValueError("players must be between 2 and 25")
    if size is None:
        size = default_galaxy_size(int(players))
    size = int(size)
    if size not in GALAXY_SIZES:
        raise ValueError("map size must be 18, 27, 36 or 45")
    need = min_galaxy_for(int(players))
    if size < need:
        raise ValueError(
            f"A {size}×{size} galaxy is too small for {players} empires "
            f"(need at least {need}×{need})"
        )
    return size


def _place_homes(rng, n: int, players: int, min_sep: int = HOME_SEPARATION):
    """Place homeworlds at least ``min_sep`` Chebyshev sectors apart."""
    homes = []
    for _ in range(max(4000, players * 800)):
        c = (rng.randint(1, n), rng.randint(1, n))
        if all(max(abs(c[0] - h[0]), abs(c[1] - h[1])) >= min_sep for h in homes):
            homes.append(c)
            if len(homes) == players:
                return homes
    cells = [(x, y) for y in range(1, n + 1) for x in range(1, n + 1)]
    rng.shuffle(cells)
    homes = []
    for c in cells:
        if all(max(abs(c[0] - h[0]), abs(c[1] - h[1])) >= min_sep for h in homes):
            homes.append(c)
            if len(homes) == players:
                return homes
    raise ValueError(
        f"Cannot place {players} homeworlds on a {n}×{n} map with spacing {min_sep}."
    )


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def default_setup() -> Setup:
    """Sysop option block with the defaults the original's setup writes."""
    s = Setup()
    r = s.raw
    r[0:5] = b"EC150"
    r[5:9] = bytes([4, 3, 4, 3])
    r[9:13] = bytes([1, 1, 1, 1])
    for i in range(25):
        r[13 + 2 * i:15 + 2 * i] = (100).to_bytes(2, "little")
    r[63:88] = bytes([1] * 25)
    r[512:516] = bytes([1, 10, 0, 1])
    return s


class Game:
    def __init__(self, path: str):
        self.path = path
        self.conquest = Conquest()
        self.setup = default_setup()
        self.planets: list[Planet] = []
        self.players: list[Player] = []
        self.fleets: list[Fleet] = []
        self.bases: list[Base] = []
        self.messages: list[Message] = []
        self.results: list[Result] = []
        self.intel: list[Intel] = []
        self.ipbm = b""

    # ------------------------------------------------------------ io
    def f(self, name):
        return os.path.join(self.path, name)

    @classmethod
    def load(cls, path: str) -> "Game":
        g = cls(path)
        g.conquest = Conquest(read_bytes(g.f("CONQUEST.DAT"))[:10])
        if os.path.exists(g.f("SETUP.DAT")):
            g.setup = Setup(read_bytes(g.f("SETUP.DAT"))[:522])
        g.planets = read_records(g.f("PLANETS.DAT"), Planet)
        g.players = read_records(g.f("PLAYER.DAT"), Player)
        g.fleets = read_records(g.f("FLEETS.DAT"), Fleet)
        g.bases = read_records(g.f("BASES.DAT"), Base)
        g.messages = read_records(g.f("MESSAGES.DAT"), Message)
        g.results = read_records(g.f("RESULTS.DAT"), Result)
        g.intel = read_records(g.f("DATABASE.DAT"), Intel)
        if os.path.exists(g.f("IPBM.DAT")):
            g.ipbm = read_bytes(g.f("IPBM.DAT"))
        if os.path.exists(g.f(JOINS)):
            with open(g.f(JOINS), encoding="utf-8") as fh:
                joins = json.load(fh)
            for key, e in joins.items():
                i = int(key)
                if 1 <= i <= len(g.fleets):
                    f = g.fleets[i - 1]
                    if (f.owner == e["owner"] and f.number == e["fleet"]
                            and f.mission == 13 and f.raw[35] == 0
                            and f.total_ships() and 255 < e["host"] <= 999):
                        f._join_ext = e["host"]
        return g

    def save(self, path: str | None = None):
        p = path or self.path
        os.makedirs(p, exist_ok=True)
        j = lambda n: os.path.join(p, n)
        write_bytes(j("CONQUEST.DAT"), bytes(self.conquest.raw))
        write_bytes(j("SETUP.DAT"), bytes(self.setup.raw))
        write_records(j("PLANETS.DAT"), self.planets)
        write_records(j("PLAYER.DAT"), self.players)
        write_records(j("FLEETS.DAT"), self.fleets)
        write_records(j("BASES.DAT"), self.bases)
        write_records(j("MESSAGES.DAT"), self.messages)
        write_records(j("RESULTS.DAT"), self.results)
        write_records(j("DATABASE.DAT"), self.intel)
        write_bytes(j("IPBM.DAT"), self.ipbm)
        write_bytes(j("GALAXY.MAP"), galaxy_map(self).encode("cp437"))
        joins = self.join_targets()
        if joins:
            data = json.dumps(joins, sort_keys=True, indent=1) + "\n"
            write_bytes(j(JOINS) + ".tmp", data.encode("utf-8"))
            os.replace(j(JOINS) + ".tmp", j(JOINS))
        elif os.path.exists(j(JOINS)):
            os.remove(j(JOINS))

    def join_targets(self) -> dict:
        """Extended join targets, dropping entries that no longer apply."""
        joins = {}
        for i, f in enumerate(self.fleets, 1):
            if f._join_ext is None:
                continue
            if (f.mission != 13 or f.raw[35] != 0 or not f.owner
                    or not f.index or not f.total_ships()):
                f._join_ext = None
                continue
            joins[str(i)] = {"owner": f.owner, "fleet": f.number, "host": f._join_ext}
        return joins

    def backup(self):
        """Copy each .DAT to .SAV, as the original's turn program does."""
        for n in ("PLANETS", "PLAYER", "FLEETS", "BASES", "MESSAGES",
                  "RESULTS", "DATABASE", "IPBM"):
            src = self.f(n + ".DAT")
            if os.path.exists(src):
                shutil.copyfile(src, self.f(n + ".SAV"))
        src = self.f(JOINS)
        dst = self.f("EC2JOINS.SAV")
        if os.path.exists(src):
            shutil.copyfile(src, dst)
        elif os.path.exists(dst):
            os.remove(dst)

    # ------------------------------------------------------------ queries
    @property
    def year(self) -> int:
        return self.conquest.year

    @property
    def nplayers(self) -> int:
        return self.conquest.players

    @property
    def size(self) -> int:
        # Classic games leave CONQUEST.DAT bytes 3..9 as 1 and infer size from
        # the player count. A custom map stores the edge length in byte 3
        # (18, 27, 36 or 45) so the turn engine and the original player
        # program stay coordinated without changing the 10-byte layout.
        stored = self.conquest.raw[3]
        if stored in GALAXY_SIZES:
            return int(stored)
        return GRID.get(self.nplayers, 18)

    def player(self, emp: int) -> Player:
        return self.players[emp - 1]

    def planet_at(self, x: int, y: int) -> Planet | None:
        for p in self.planets:
            if p.x == x and p.y == y:
                return p
        return None

    def planet_no(self, p: Planet) -> int:
        return self.planets.index(p) + 1

    def owned(self, emp: int) -> list[Planet]:
        return [p for p in self.planets if p.owner == emp]

    def intel_for(self, emp: int, pno: int) -> Intel:
        return self.intel[(emp - 1) * len(self.planets) + (pno - 1)]

    def fleets_of(self, emp: int) -> list[Fleet]:
        """Fleets of one empire in list order."""
        out, seen = [], set()
        i = self.player(emp).fleet_first
        while i and i not in seen and i <= len(self.fleets):
            seen.add(i)
            f = self.fleets[i - 1]
            if f.owner == emp and f.total_ships():
                out.append(f)
            i = f.next
        # [OBS e28b] a merged-away fleet keeps its record but is unlinked,
        # so only the linked list counts (no scan of the whole file)
        return sorted(out, key=lambda f: f.number)

    def fleet_by_number(self, emp: int, num: int) -> Fleet | None:
        for f in self.fleets_of(emp):
            if f.number == num:
                return f
        return None

    # ------------------------------------------------------------ edits
    def new_fleet(self, emp: int, x: int, y: int) -> Fleet:
        """Create an empty fleet for emp at (x, y) and link it in."""
        used = {f.number for f in self.fleets_of(emp)}
        num = 1
        while num in used:
            num += 1
        # reuse an empty record if there is one
        rec = None
        for i, f in enumerate(self.fleets):
            if f.total_ships() == 0 and not self._linked(f):
                rec = i + 1
                break
        f = Fleet()
        if rec is None:
            self.fleets.append(f)
            rec = len(self.fleets)
        else:
            self.fleets[rec - 1] = f
        f.number, f.owner, f.index = num, emp, rec
        f.x, f.y = x, y
        f.fx = f.fy = 0.5
        f.tick = 1.0
        f.tx, f.ty = x, y
        f.raw[52:54] = b"i1"          # constant seen on every commissioned fleet
        # append to the empire's list
        pl = self.player(emp)
        last = 0
        i, seen = pl.fleet_first, set()
        while i and i not in seen and i <= len(self.fleets):
            seen.add(i)
            last = i
            i = self.fleets[i - 1].next
        if last:
            self.fleets[last - 1].next = rec
            f.prev = last
        else:
            pl.fleet_first = rec
        pl.fleet_last = rec
        return f

    # ------------------------------------------------------------ starbases
    def bases_of(self, emp: int) -> list[Base]:
        out, seen = [], set()
        i = self.player(emp).base_first
        while i and i not in seen and i <= len(self.bases):
            seen.add(i)
            b = self.bases[i - 1]
            if b.owner == emp:
                out.append(b)
            i = b.next
        for b in self.bases:
            if b.owner == emp and b not in out:
                out.append(b)
        return sorted(out, key=lambda b: b.number)

    def base_at(self, x: int, y: int, owner: int | None = None) -> Base | None:
        for b in self.bases:
            if b.owner and b.x == x and b.y == y and (owner is None or b.owner == owner):
                return b
        return None

    def new_base(self, emp: int, p: Planet) -> Base:
        """Commission a starbase at planet p [OBS e26/e27c layout]."""
        used = {b.number for b in self.bases_of(emp)}
        num = 1
        while num in used:
            num += 1
        b = Base()
        rec = None
        for i, o in enumerate(self.bases):
            if not o.owner:
                rec = i + 1
                self.bases[i] = b
                break
        if rec is None:
            self.bases.append(b)
            rec = len(self.bases)
        b.number, b.owner, b.index = num, emp, rec
        b.x, b.y, b.tx, b.ty = p.x, p.y, p.x, p.y
        b.fx = b.fy = 0.5
        b.tick = 1.0
        b.in_orbit = 1
        pl = self.player(emp)
        last, i, seen = 0, pl.base_first, set()
        while i and i not in seen and i <= len(self.bases):
            seen.add(i)
            last = i
            i = self.bases[i - 1].next
        if last:
            self.bases[last - 1].next = rec
            b.prev = last
        else:
            pl.base_first = rec
        pl.base_last = rec
        return b

    @staticmethod
    def _list_tail(records, first: int) -> int:
        """Follow the actual links, also repairing tails left in older saves."""
        last, i, seen = 0, first, set()
        while i and i not in seen and i <= len(records):
            seen.add(i)
            last = i
            i = records[i - 1].next
        return last

    def delete_base(self, b: Base):
        pl = self.player(b.owner) if b.owner else None
        if b.prev:
            self.bases[b.prev - 1].next = b.next
        elif pl is not None and pl.base_first == b.index:
            pl.base_first = b.next
        if b.next:
            self.bases[b.next - 1].prev = b.prev
        if pl is not None:
            pl.base_last = self._list_tail(self.bases, pl.base_first)
        b.raw[:] = bytes(Base.SIZE)

    def live_fleet_count(self, emp: int) -> int:
        return len(self.fleets_of(emp)) + len(self.bases_of(emp))

    def _linked(self, f: Fleet) -> bool:
        return f.owner != 0 and f.index != 0

    def delete_fleet(self, f: Fleet, blank: bool = True):
        """Unlink a fleet (and blank its record unless blank=False)."""
        pl = self.player(f.owner) if f.owner else None
        if f.prev:
            self.fleets[f.prev - 1].next = f.next
        elif pl is not None and pl.fleet_first == f.index:
            pl.fleet_first = f.next
        if f.next:
            self.fleets[f.next - 1].prev = f.prev
        if pl is not None:
            pl.fleet_last = self._list_tail(self.fleets, pl.fleet_first)
        f._join_ext = None
        if blank:
            f.raw[:] = bytes(Fleet.SIZE)

    def relink_results(self):
        """[OBS f3] at the start of a turn the original sets the next-report
        link on every line of each kept report, not just its first line."""
        for e in range(1, len(self.players) + 1):
            i, seen = self.player(e).res_first, set()
            while i and i not in seen and i <= len(self.results):
                seen.add(i)
                nxt = self.results[i - 1].next
                j = i + 1
                while j <= len(self.results) and j != nxt and \
                        self.results[j - 1].flag == self.results[i - 1].flag and \
                        not self.results[j - 1].text.startswith("From ") and \
                        self.results[j - 1].text != "" and j not in seen:
                    self.results[j - 1].next = nxt
                    if self.results[j - 1].text == "<end of transmission>":
                        break
                    j += 1
                i = nxt

    def compact_fleets(self):
        """[OBS f3] after a turn the original rewrites FLEETS.DAT with each
        empire's fleets together, empire by empire in list order, and
        renumbers the links. Unlinked records are dropped [OURS]."""
        order = []
        for e in range(1, len(self.players) + 1):
            fl, i, seen = [], self.player(e).fleet_first, set()
            while i and i not in seen and i <= len(self.fleets):
                seen.add(i)
                f = self.fleets[i - 1]
                if f.owner == e and f.total_ships():
                    fl.append(f)
                i = f.next
            order.append((e, fl))
        new = []
        for e, fl in order:
            pl = self.player(e)
            if not fl:
                pl.fleet_first = pl.fleet_last = 0
                continue
            base = len(new)
            for k, f in enumerate(fl):
                f.index = base + k + 1
                f.prev = base + k if k else 0
                f.next = base + k + 2 if k < len(fl) - 1 else 0
                new.append(f)
            pl.fleet_first, pl.fleet_last = base + 1, base + len(fl)
        self.fleets[:] = new

    def compact_bases(self):
        """[OBS sC-t1, sA-t1] after a turn BASES.DAT holds only live bases,
        empire by empire in list order, links renumbered, and PLAYER.DAT
        68/70 point at each empire's first and last base."""
        new = []
        for e in range(1, len(self.players) + 1):
            bl = [b for b in self.bases_of(e) if b.owner == e]
            pl = self.player(e)
            if not bl:
                pl.base_first = pl.base_last = 0
                continue
            start = len(new)
            for k, b in enumerate(bl):
                b.index = start + k + 1
                b.prev = start + k if k else 0
                b.next = start + k + 2 if k < len(bl) - 1 else 0
                new.append(b)
            pl.base_first, pl.base_last = start + 1, start + len(bl)
        self.bases[:] = new

    def add_result(self, emp: int, kind: int, lines: list[str]):
        """Append a report (list of text lines) for an empire."""
        pl = self.player(emp)
        first = len(self.results) + 1
        # [OBS e11/e25b/e31] the original builds each line in one reused
        # 73-byte string buffer, so a short line keeps the tail of longer
        # earlier lines after its length byte; we keep the same buffer
        buf = self.__dict__.setdefault("_line_buf", bytearray(73))
        for k, t in enumerate(lines):
            b = t[:72].encode("cp437", "replace")
            buf[0] = len(b)
            buf[1:1 + len(b)] = b
            r = Result()
            r.raw[1:74] = buf
            # [OBS c-series] byte 0 is the report's line count (header and
            # "<end of transmission>" included), on every line of it
            r.kind, r.year = len(lines), self.year
            r.flag = pl.res_last     # [OBS e31] back link to the previous report
            self.results.append(r)
        if pl.res_last:
            self.results[pl.res_last - 1].next = first
        else:
            pl.res_first = first
        pl.res_last = first

    def reports(self, emp: int) -> list[list[Result]]:
        out = []
        i, seen = self.player(emp).res_first, set()
        while i and i not in seen and i <= len(self.results):
            seen.add(i)
            head = self.results[i - 1]
            group = [head]
            j = i + 1
            # [OBS f3] after a turn of the original, follow-on lines may
            # carry the same next link as the head, so accept 0 or that value
            while j <= len(self.results) and self.results[j - 1].next in (0, head.next) \
                    and j != head.next and self._result_owner_guess(j, head):
                group.append(self.results[j - 1])
                j += 1
            out.append(group)
            i = head.next
        return out

    def _result_owner_guess(self, j, head):
        # lines of one report are stored consecutively after its head and
        # share its kind and year
        r = self.results[j - 1]
        return r.kind == head.kind and r.year == head.year and not \
            r.text.startswith("From your") and not r.text.startswith("From ")

    def add_message(self, sender: int, to: int, lines: list[str]):
        pl = self.player(to)
        first = len(self.messages) + 1
        for t in lines:
            m = Message()
            m.text, m.year, m.lines, m.sender = t[:72], self.year, len(lines), sender
            self.messages.append(m)
        if pl.msg_last:
            self.messages[pl.msg_last - 1].next = first
        else:
            pl.msg_first = first
        pl.msg_last = first

    def messages_for(self, emp: int) -> list[list[Message]]:
        out = []
        i, seen = self.player(emp).msg_first, set()
        while i and i not in seen and i <= len(self.messages):
            seen.add(i)
            head = self.messages[i - 1]
            out.append(self.messages[i - 1:i - 1 + max(1, head.lines)])
            i = head.next
        return out

    def delete_report(self, emp: int, head_index: int):
        """Unlink one report (by the 1-based record of its first line) from
        the empire's chain. [OBS rd1] the previous report's next link and the
        next report's back link (first line only) skip it; its lines stay."""
        pl = self.player(emp)
        prev, i = 0, pl.res_first
        while i and i != head_index:
            prev, i = i, self.results[i - 1].next
        if not i:
            return
        nxt = self.results[i - 1].next
        if nxt:
            self.results[nxt - 1].flag = prev
        if prev:
            self.results[prev - 1].next = nxt
        else:
            pl.res_first = nxt
        if pl.res_last == i:
            pl.res_last = prev

    def clear_mail(self, emp: int):
        pl = self.player(emp)
        pl.msg_first = pl.msg_last = pl.res_first = pl.res_last = 0


# ---------------------------------------------------------------- galaxy map
def galaxy_map(g: Game) -> str:
    n = g.size
    stars = {(p.x, p.y) for p in g.planets}
    top = " -|" + "---|" * n
    sep = " -|" + "- -|" * n
    out = [top]
    for y in range(n, 0, -1):
        row = [" "] * (4 * n)
        for x in range(1, n + 1):
            if (x, y) in stars:
                row[4 * (x - 1) + 1] = "*"
        out.append(f"{y:<2}|" + "".join(row))
        out.append(sep)
    out.append("  " + "".join(f"{x:>3} " for x in range(1, n + 1)) + " ")
    return "\r\n".join(out) + "\r\n\f"


# ---------------------------------------------------------------- new game
def new_game(path: str, players: int = 4, seed: int | None = None,
             size: int | None = None, map_size: int | None = None) -> Game:
    """Create a fresh game, as the sysop utility's initialize does.

    ``size`` / ``map_size`` is an optional galaxy edge length (18, 27, 36 or
    45). When omitted, the classic EC1 pairing is used (4→18, 9→27, 16→36,
    25→45; other legal 2–25 counts pick the next classic bucket). Classic
    pairings still write CONQUEST.DAT bytes 3..9 as 1, so existing games
    stay byte-identical.
    """
    n = resolve_galaxy_size(players, size if size is not None else map_size)
    rng = random.Random(seed)
    g = Game(path)
    g.conquest.year = START_YEAR
    g.conquest.players = players
    g.conquest.raw[3:10] = bytes([1] * 7)
    if n != GRID.get(players, 18):
        g.conquest.raw[3] = n

    # [OURS] placement: 5 systems per player, homeworlds at least 4 apart
    cells = set()
    homes = _place_homes(rng, n, players)
    cells.update(homes)
    while len(cells) < 5 * players:
        cells.add((rng.randint(1, n), rng.randint(1, n)))
    order = sorted(cells, key=lambda c: (c[1], c[0]))
    home_owner = {c: i + 1 for i, c in enumerate(homes)}
    for (x, y) in order:
        p = Planet()
        p.x, p.y = x, y
        if (x, y) in home_owner:
            p.potential = 100
            p.production = 100.0
            p.stored = 35.0
            p.name = "Not Named Yet"
            p.armies, p.batteries, p.status = 10, 4, 2
            p.owner = home_owner[(x, y)]
        else:
            p.potential = rng.randint(10, 150)
            p.name = "Unowned"
        g.planets.append(p)

    for e in range(1, players + 1):
        pl = Player()
        pl.raw[1:26] = b" " * 25
        pl.raw[26] = 24
        pl.name = "In Civil Disorder"
        hp = next(p for p in g.planets if p.owner == e)
        pno = g.planet_no(hp)
        pl.home = pl.capital = pno
        pl.planets, pl.tax, pl.total_prod = 1, 0, 100
        g.players.append(pl)
        # starting fleets: 2 x (cruiser + ETAC), 2 x destroyer
        first = len(g.fleets) + 1
        for k in range(4):
            f = Fleet()
            f.number, f.owner = k + 1, e
            f.index = first + k
            f.prev = first + k - 1 if k else 0
            f.next = first + k + 1 if k < 3 else 0
            if k < 2:
                f.ca, f.et, f.max_speed = 1, 1, 3
            else:
                f.dd, f.max_speed = 1, 6
            f.x, f.y = hp.x, hp.y
            f.fx = f.fy = 0.5
            f.tick = 1.0
            f.mission, f.tx, f.ty = 5, hp.x, hp.y
            f.flag34 = 1
            f.roe = 6
            g.fleets.append(f)
        pl.fleet_first, pl.fleet_last = first, first + 3

    for e in range(1, players + 1):
        for pno, p in enumerate(g.planets, 1):
            it = Intel()
            if p.owner == e:
                fill_intel(g, it, p, full=True, year=0)
                it.name = "UNKNOWN"
                it.raw[0] = 0           # name left blank until the player joins
            else:
                it.name = "UNKNOWN"
                it.owner = 0xFF
                it.raw[28:33] = b"\xff" * 5
                it.raw[35:39] = b"\xff" * 4
            g.intel.append(it)
    g.save(path)
    return g


def fill_intel(g: Game, it: Intel, p: Planet, full: bool, year: int | None = None):
    """Record what an empire learns about planet p."""
    from . import rules
    y = g.year if year is None else year
    it.name = p.name
    it.owner = p.owner
    it.year = y
    it.year2 = y
    it.potential = p.potential
    if full:
        it.production = int(rules.down(p.production)) & 0xFF
        it.stored = int(rules.down(p.stored))
        it.raw[32] = 0xFF
        it.armies = p.armies
        it.batteries = p.batteries
        it.year3 = y


def view_intel(g: Game, it: Intel, p: Planet):
    """[OBS e11] a long range view records name, owner and potential, and
    stamps the year at offsets 22 and 33."""
    it.name = p.name
    it.owner = p.owner
    it.year = g.year
    it.potential = p.potential
    it.raw[33:35] = g.year.to_bytes(2, "little")
