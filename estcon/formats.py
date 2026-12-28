# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Binary record layouts for the game data files.

Every layout here was learned by observation only: we changed one thing in
play, ran the original programs, and compared the files they wrote.  The
experiment log is FORMATS.md.  Records keep their raw bytes, so fields we do
not understand yet survive a load/save round trip unchanged.
"""
from __future__ import annotations

import os
from . import real48


class Field:
    def __init__(self, off: int):
        self.off = off

    def __set_name__(self, owner, name):
        self.name = name


class U8(Field):
    def __get__(self, rec, cls=None):
        return self if rec is None else rec.raw[self.off]

    def __set__(self, rec, v):
        rec.raw[self.off] = int(v) & 0xFF


class U16(Field):
    def __get__(self, rec, cls=None):
        return self if rec is None else int.from_bytes(rec.raw[self.off:self.off + 2], "little")

    def __set__(self, rec, v):
        rec.raw[self.off:self.off + 2] = (int(v) & 0xFFFF).to_bytes(2, "little")


class I32(Field):
    def __get__(self, rec, cls=None):
        return self if rec is None else int.from_bytes(rec.raw[self.off:self.off + 4], "little", signed=True)

    def __set__(self, rec, v):
        rec.raw[self.off:self.off + 4] = int(v).to_bytes(4, "little", signed=True)


class R48(Field):
    def __get__(self, rec, cls=None):
        return self if rec is None else real48.decode(bytes(rec.raw[self.off:self.off + 6]))

    def __set__(self, rec, v):
        rec.raw[self.off:self.off + 6] = real48.encode(float(v))


class PStr(Field):
    """Pascal string: length byte then up to `size` chars (cp437)."""

    def __init__(self, off: int, size: int):
        super().__init__(off)
        self.size = size

    def __get__(self, rec, cls=None):
        if rec is None:
            return self
        n = min(rec.raw[self.off], self.size)
        return bytes(rec.raw[self.off + 1:self.off + 1 + n]).decode("cp437")

    def __set__(self, rec, v):
        b = str(v).encode("cp437", "replace")[: self.size]
        rec.raw[self.off] = len(b)
        # the original leaves old bytes after the new length; we do the same
        rec.raw[self.off + 1:self.off + 1 + len(b)] = b


class Chars(Field):
    """Fixed char array, space padded."""

    def __init__(self, off: int, size: int):
        super().__init__(off)
        self.size = size

    def __get__(self, rec, cls=None):
        if rec is None:
            return self
        return bytes(rec.raw[self.off:self.off + self.size]).decode("cp437").rstrip(" ")

    def __set__(self, rec, v):
        b = str(v).encode("cp437", "replace")[: self.size].ljust(self.size, b" ")
        rec.raw[self.off:self.off + self.size] = b


class Record:
    SIZE = 0

    def __init__(self, raw: bytes | bytearray | None = None):
        if raw is None:
            raw = bytes(self.SIZE)
        assert len(raw) == self.SIZE, (type(self).__name__, len(raw))
        self.raw = bytearray(raw)

    def __repr__(self):
        return f"<{type(self).__name__} {bytes(self.raw).hex()}>"


# ---------------------------------------------------------------- units
# Build-menu unit numbers (1..10, 8 unused) as shown by the build screen.
DD, CA, BB, SC, TT, ET, SB, ARMY, GB = 1, 2, 3, 4, 5, 6, 7, 9, 10
UNIT_NAMES = {DD: "Destroyer", CA: "Cruiser", BB: "Battleship", SC: "Scout",
              TT: "Troop Transport", ET: "ETAC", SB: "Starbase",
              ARMY: "Army", GB: "Ground Battery"}
# plurals for screens ("How many Ground Batteries"); never build them with + "s"
UNIT_PLURALS = {u: n + "s" for u, n in UNIT_NAMES.items()}
UNIT_PLURALS.update({ARMY: "Armies", GB: "Ground Batteries"})
UNIT_COST = {DD: 5, CA: 15, BB: 45, SC: 15, TT: 5, ET: 20, SB: 50, ARMY: 2, GB: 20}
SHIP_SPEED = {DD: 6, CA: 5, BB: 4, SC: 6, TT: 5, ET: 3, SB: 1}
SHIPS = (DD, CA, BB, SC, TT, ET)
# Fleet composition on screen. The original BBS listed destroyers first
# (SHIPS order). The improved game lists warships largest first; scouts,
# transports and ETACs keep their relative place. Storage, Fleet.ships(),
# and combat-report wording are unchanged.
SHIPS_DISPLAY_IMPROVED = (BB, CA, DD, SC, TT, ET)


def display_ship_types(improved: bool = False) -> tuple:
    return SHIPS_DISPLAY_IMPROVED if improved else SHIPS


def ships_listed(ships: dict, improved: bool = False) -> list:
    """(unit, count) pairs in the display order for this ruleset, zeros omitted."""
    return [(u, ships[u]) for u in display_ship_types(improved) if ships.get(u)]


class Planet(Record):
    """PLANETS.DAT, 97 bytes per record, one per solar system."""
    SIZE = 97
    x = U8(0)
    y = U8(1)
    potential = U8(2)          # maximum production
    production = R48(3)        # current production (at 100% tax)
    stored = R48(9)            # stored production points
    name = PStr(15, 20)
    armies = U16(88)
    batteries = U16(90)
    status = U8(92)            # 2 on every owned planet seen so far
    owner = U8(93)             # empire number, 0 = unowned

    # build queue (units ordered this year): word per unit number 1..10
    def queued(self, unit: int) -> int:
        o = 36 + 2 * (unit - 1)
        return int.from_bytes(self.raw[o:o + 2], "little")

    def set_queued(self, unit: int, n: int):
        o = 36 + 2 * (unit - 1)
        self.raw[o:o + 2] = int(n).to_bytes(2, "little")

    # stardock (built, not yet commissioned): 4 bytes per ship type 1..7
    def stardock(self, unit: int) -> int:
        o = 56 + 4 * (unit - 1)
        return int.from_bytes(self.raw[o:o + 2], "little")

    def set_stardock(self, unit: int, n: int):
        o = 56 + 4 * (unit - 1)
        self.raw[o:o + 2] = int(n).to_bytes(2, "little")


class Player(Record):
    """PLAYER.DAT, 110 bytes per empire."""
    SIZE = 110
    active = U8(0)             # 1 = claimed by a player, 0 = open / civil disorder
    handle = Chars(1, 25)      # BBS user name of the owner
    name = PStr(27, 20)        # empire name
    msg_first = I32(48)        # first MESSAGES.DAT record for this empire (1-based)
    msg_last = I32(52)
    res_first = I32(56)        # first RESULTS.DAT record (1-based)
    res_last = I32(60)
    fleet_first = U16(64)      # head of this empire's fleet list (1-based FLEETS rec)
    fleet_last = U16(66)
    base_first = U16(68)       # head of this empire's starbase list (BASES rec)
    base_last = U16(70)        # tail of that list; written by the turn [OBS e27b, sA]
    home = U8(76)              # homeworld planet number (1-based)
    capital = U8(77)
    last_year = U16(78)        # last year the player gave orders
    planets = U8(80)           # planets owned (written by maint)
    tax = U8(81)               # empire tax rate %
    total_prod = U16(82)       # total current production, truncated
    autopilot = U8(109)

    def enemy(self, emp: int) -> bool:
        return bool(self.raw[83 + emp])

    def set_enemy(self, emp: int, flag: bool):
        self.raw[83 + emp] = 1 if flag else 0


class FleetMission(U8):
    def __set__(self, rec, v):
        super().__set__(rec, v)
        if rec.raw[self.off] != 13:       # rules.JOIN
            rec._join_ext = None


class Fleet(Record):
    """FLEETS.DAT, 54 bytes per fleet.  Fleets form a doubly linked list
    per empire (record numbers are 1-based)."""
    SIZE = 54
    number = U16(0)            # fleet ID shown to the player
    owner = U8(2)
    next = U16(3)
    index = U16(5)             # own record number
    prev = U16(7)
    max_speed = U8(9)
    speed = U8(10)
    x = U8(11)
    y = U8(12)
    fx = R48(13)               # position inside the sector, 0.5 = centre
    fy = R48(19)
    tick = R48(25)             # [OBS m1-m5] depth inside a solar system: 1.0 in orbit, 0.0 deep space
    mission = FleetMission(31)
    tx = U8(32)
    ty = U8(33)
    flag34 = U8(34)
    roe = U8(37)
    bb = U16(38)
    ca = U16(40)
    dd = U16(42)
    tt = U16(44)               # empty troop transports
    tt_loaded = U16(46)        # transports carrying one army each
    et = U16(48)
    sc = U16(50)

    _join_ext = None           # host fleet ID above 255, saved in EC2JOINS.JSON

    @property
    def join_host(self) -> int:
        if self.mission == 13 and self._join_ext is not None:
            return self._join_ext
        return self.raw[35]

    @join_host.setter
    def join_host(self, v: int):
        v = int(v)
        if not 0 <= v <= 999:
            raise ValueError("host fleet ID must be between 0 and 999")
        if v > 255:
            self.raw[35] = 0
            self._join_ext = v
        else:
            self.raw[35] = v
            self._join_ext = None

    def clamp_speed(self):
        if self.total_ships():
            self.max_speed = self.slowest()
            self.speed = min(self.speed, self.max_speed)

    def ships(self) -> dict:
        return {DD: self.dd, CA: self.ca, BB: self.bb, SC: self.sc,
                TT: self.tt + self.tt_loaded, ET: self.et}

    def total_ships(self) -> int:
        return self.dd + self.ca + self.bb + self.sc + self.tt + self.tt_loaded + self.et

    def combat(self) -> bool:
        return (self.dd + self.ca + self.bb) > 0

    def slowest(self) -> int:
        sp = [SHIP_SPEED[u] for u, n in self.ships().items() if n]
        return min(sp) if sp else 0


class Base(Record):
    """BASES.DAT, 35 bytes per starbase [OBS e26, e27c].  Like fleets, bases
    form a linked list per empire (head in PLAYER.DAT offset 68)."""
    SIZE = 35
    number = U16(2)
    owner = U8(4)
    next = U16(5)
    index = U16(7)
    prev = U16(9)
    x = U8(11)
    y = U8(12)
    fx = R48(13)
    fy = R48(19)
    tick = R48(25)
    moving = U8(31)
    tx = U8(32)
    ty = U8(33)
    in_orbit = U8(34)


class Message(Record):
    """MESSAGES.DAT, 85 bytes: one record per message line."""
    SIZE = 85
    text = PStr(0, 72)
    link_a = I32(73)
    next = I32(77)
    year = U16(81)
    lines = U8(83)             # number of lines in the whole message
    sender = U8(84)


class Result(Record):
    """RESULTS.DAT, 84 bytes per report line.  The first line of each report
    links to the first line of the next report for the same empire."""
    SIZE = 84
    kind = U8(0)               # 4 = fleet movement, 6 = view report, ...
    text = PStr(1, 72)
    flag = I32(74)
    next = I32(78)             # 1-based record of the next report (0 = end)
    year = U16(82)


class Intel(Record):
    """DATABASE.DAT, 100 bytes: what empire E knows about planet P.
    Record index = (E-1) * planets + (P-1)."""
    SIZE = 100
    name = PStr(0, 20)
    owner = U8(21)             # 0xFF = unknown, 0 = unowned
    year = U16(22)
    year2 = U16(24)
    potential = U8(28)         # 0xFF = unknown
    production = U8(29)
    stored = U16(30)
    armies = U16(35)
    batteries = U16(37)
    year3 = U16(39)


class Conquest(Record):
    """CONQUEST.DAT, 10 bytes."""
    SIZE = 10
    year = U16(0)
    players = U8(2)


class Setup(Record):
    """SETUP.DAT, 522 bytes: sysop options (mostly not mapped yet)."""
    SIZE = 522


FILES = {
    "PLANETS.DAT": Planet, "PLAYER.DAT": Player, "FLEETS.DAT": Fleet,
    "BASES.DAT": Base, "MESSAGES.DAT": Message, "RESULTS.DAT": Result,
    "DATABASE.DAT": Intel,
}


def read_records(path: str, cls) -> list:
    if not os.path.exists(path):
        return []
    data = read_bytes(path)
    n = len(data) // cls.SIZE
    return [cls(data[i * cls.SIZE:(i + 1) * cls.SIZE]) for i in range(n)]


def write_records(path: str, recs) -> None:
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        for r in recs:
            f.write(bytes(r.raw))
    os.replace(tmp, path)


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path: str, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)


def write_text(path: str, text: str) -> None:
    with open(path, "w", newline="", encoding="cp437", errors="replace") as f:
        f.write(text)
