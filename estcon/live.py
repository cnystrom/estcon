# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 19] Simultaneous play: the game lock is held per command.

Before 2.2 a player session held EC2.LCK for the whole visit, so only one
player could be in the game.  Now a session keeps a working copy of the game
and talks to the files only in short locked steps (`Live.sync`):

1. take EC2.LCK (waiting up to a few seconds),
2. load the files as they are now,
3. if the player changed anything since the last step, merge those changes
   into what is on disk, field by field, and write the result,
4. update the working copy in place to the merged state, release the lock.

Every menu key does a sync, so each command starts from current data, and
every save does one, so each order is written at once.  Record objects keep
their identity across a sync (their bytes are updated), so a screen that is
holding a planet or fleet keeps working on the current version of it.

Merge rule (three-way, per field): base = the files as of the last sync,
mine = the working copy, fresh = the files now.  A field the player did not
change takes fresh; a field the player changed is written if nobody else
changed it, or if they changed it to the same value; otherwise the order
conflicts and is not recorded (`Changed`), and the working copy becomes the
fresh state.  Records the player appended (messages, fleets, bases) go after
any records other players appended meanwhile, with their links renumbered.

Steps that must check and change together (sending a message, taking over a
drop-in empire, a classic join) pass a function to sync, which runs on the
fresh merged state while the lock is still held.

The turn program still holds the lock for its whole run.  A player command
during it waits a few seconds and then is told the turn is being run
(`Busy`); the change stays pending.  When the turn is done the next sync sees
the new year (`NewTurn`): a pending change from the old year is dropped,
because the turn has already moved everything on."""
from __future__ import annotations

from . import lock
from .formats import (U8, U16, I32, R48, PStr, Chars, Field,
                      Player, Fleet, Base, Message, Result)
from .state import Game

WAIT = 10.0            # seconds a command waits for the lock
POLL = 0.02
LISTS = ("planets", "players", "fleets", "bases", "messages", "results", "intel")
SINGLES = ("conquest", "setup")

# fields that hold 1-based record numbers into one of the lists
LINKS = {
    Player: {"msg_first": "messages", "msg_last": "messages",
             "res_first": "results", "res_last": "results",
             "fleet_first": "fleets", "fleet_last": "fleets",
             "base_first": "bases", "base_last": "bases"},
    Fleet: {"next": "fleets", "prev": "fleets", "index": "fleets"},
    Base: {"next": "bases", "prev": "bases", "index": "bases"},
    Message: {"next": "messages"},
    Result: {"next": "results", "flag": "results"},
}


class Changed(Exception):
    """The order could not be recorded; msg says why (for the player)."""

    def __init__(self, msg: str):
        super().__init__(msg)
        self.msg = msg


class Conflict(Changed):
    pass


class NewTurn(Changed):
    def __init__(self, year: int, lost: bool):
        msg = f"The nightly turn has been run: it is now the year {year} A.D."
        if lost:
            msg += " Your last order was for the old year, so it was not recorded."
        super().__init__(msg)
        self.year, self.lost = year, lost


class Busy(Changed):
    def __init__(self, holder: str, pending: bool):
        if "turn program" in holder:
            msg = "The nightly turn is being run right now. Please try again in a minute."
        else:
            msg = "The game is busy for a moment. Please try again."
        if pending:
            msg += " Your last order is not saved yet; it will be tried again with your next command."
        super().__init__(msg)
        self.holder = holder


# ------------------------------------------------------------------ fields
def _size(f: Field) -> int:
    if isinstance(f, PStr):
        return f.size + 1
    if isinstance(f, Chars):
        return f.size
    if isinstance(f, U8):
        return 1
    return {U8: 1, U16: 2, I32: 4, R48: 6}[type(f)]


_UNITS: dict = {}


def units(cls) -> list[tuple[int, int]]:
    """Merge units of a record type: each field's bytes (overlapping fields
    joined), and each run of bytes no field names, as one unit, so a number
    is never half taken from one side and half from the other."""
    if cls in _UNITS:
        return _UNITS[cls]
    spans = []
    for klass in cls.__mro__:
        for v in vars(klass).values():
            if isinstance(v, Field):
                spans.append([v.off, min(cls.SIZE, v.off + _size(v))])
    spans.sort()
    joined: list[list[int]] = []
    for s in spans:
        if joined and s[0] < joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], s[1])
        else:
            joined.append(s)
    out, at = [], 0
    for s, e in joined:
        if s > at:
            out.append((at, s))
        out.append((s, e))
        at = e
    if at < cls.SIZE:
        out.append((at, cls.SIZE))
    _UNITS[cls] = out
    return out


def _links(cls):
    for name, target in LINKS.get(cls, {}).items():
        f = vars(cls)[name]
        yield f.off, _size(f), isinstance(f, I32), target


def _rebase(cls, raw: bytearray, base: bytes | None, nb: dict, delta: dict) -> bytearray:
    """Renumber links in a record of ours that point at records we appended."""
    raw = bytearray(raw)
    for off, n, signed, target in _links(cls):
        d = delta.get(target, 0)
        if not d:
            continue
        v = int.from_bytes(raw[off:off + n], "little", signed=signed)
        if base is not None and bytes(raw[off:off + n]) == bytes(base[off:off + n]):
            continue
        if v > nb[target]:
            raw[off:off + n] = (v + d).to_bytes(n, "little", signed=signed)
    return raw


def merge_record(cls, base: bytes, mine: bytes, fresh: bytes) -> bytearray:
    out = bytearray(fresh)
    for s, e in units(cls):
        b, m, f = base[s:e], mine[s:e], fresh[s:e]
        if m == b:
            continue
        if f == b or f == m:
            out[s:e] = m
        else:
            raise Conflict("Another player changed something your last order touched, "
                           "so it was not recorded. You are now seeing the current game.")
    return out


# ------------------------------------------------------------------ snapshots
def snapshot(g: Game) -> dict:
    s = {n: bytes(getattr(g, n).raw) for n in SINGLES}
    s["ipbm"] = bytes(g.ipbm)
    s["joins"] = [f._join_ext for f in g.fleets]
    for n in LISTS:
        s[n] = [bytes(r.raw) for r in getattr(g, n)]
    return s


def restore(g: Game, snap: dict):
    """Discard unsaved changes by restoring a snapshot in place."""
    from .formats import Planet, Intel
    classes = {"planets": Planet, "players": Player, "fleets": Fleet, "bases": Base,
               "messages": Message, "results": Result, "intel": Intel}
    for n in SINGLES:
        getattr(g, n).raw[:] = snap[n]
    g.ipbm = snap["ipbm"]
    for n in LISTS:
        have = getattr(g, n)
        out = []
        for i, raw in enumerate(snap[n]):
            rec = have[i] if i < len(have) else classes[n]()
            rec.raw[:] = raw
            if n == "fleets":
                rec._join_ext = snap["joins"][i]
            out.append(rec)
        have[:] = out


def merge(base: dict, g: Game, fresh: Game) -> Game:
    """fresh with the changes g made since base. Raises Conflict."""
    mine = snapshot(g)
    now = snapshot(fresh)
    for n in SINGLES:
        if mine[n] != base[n]:
            getattr(fresh, n).raw[:] = merge_record(type(getattr(g, n)), base[n], mine[n], now[n])
    if mine["ipbm"] != base["ipbm"]:
        if now["ipbm"] not in (base["ipbm"], mine["ipbm"]):
            raise Conflict("Another player changed something your last order touched, "
                           "so it was not recorded. You are now seeing the current game.")
        fresh.ipbm = mine["ipbm"]
    nb = {n: len(base[n]) for n in LISTS}
    delta = {}
    for n in LISTS:
        if len(mine[n]) < nb[n] or len(now[n]) < nb[n]:
            raise Conflict("The game files changed underneath your last order, "
                           "so it was not recorded. You are now seeing the current game.")
        delta[n] = len(now[n]) - nb[n]
    for n in LISTS:
        objs, fl = getattr(g, n), getattr(fresh, n)
        for i in range(nb[n]):
            if mine[n][i] == base[n][i]:
                continue
            cls = type(objs[i])
            m = _rebase(cls, mine[n][i], base[n][i], nb, delta)
            fl[i].raw[:] = merge_record(cls, base[n][i], m, now[n][i])
        for i in range(nb[n], len(mine[n])):
            rec = objs[i]                      # our own object: it keeps its identity
            rec.raw[:] = _rebase(type(rec), mine[n][i], None, nb, delta)
            fl.append(rec)
    for i in range(nb["fleets"]):
        b, m, f = base["joins"][i], mine["joins"][i], now["joins"][i]
        if m != b:
            if f != b and f != m:
                raise Conflict("Another player changed something your last order touched, "
                               "so it was not recorded. You are now seeing the current game.")
            fresh.fleets[i]._join_ext = m
        # A join target and the mission that uses it must come from compatible changes.
        if (m != b or f != b) and m != f:
            other = now["fleets"][i] if m != b else mine["fleets"][i]
            old = base["fleets"][i]
            if any(other[k] != old[k] for k in (2, 31, 35)):
                raise Conflict("Another player changed something your last order touched, "
                               "so it was not recorded. You are now seeing the current game.")
    fresh.join_targets()
    return fresh


# ------------------------------------------------------------------ the live game
class Live:
    """A session's working copy of the game in `path`."""

    def __init__(self, path: str, who: str = "", wait: float = WAIT):
        self.path, self.who, self.wait = path, who, wait
        self.g: Game | None = None
        self.base: dict | None = None

    def _lock(self) -> lock.GameLock:
        lk = lock.GameLock(self.path, self.who)
        try:
            lk.acquire(wait=self.wait, poll=POLL)
        except lock.Busy as b:
            raise Busy(b.holder, self.g is not None and self.dirty())
        return lk

    def load(self) -> Game:
        lk = self._lock()
        try:
            self._adopt(Game.load(self.path))
        finally:
            lk.release()
        return self.g

    def dirty(self) -> bool:
        return self.base is not None and snapshot(self.g) != self.base

    def sync(self, fn=None):
        """One locked step (see the module notes). fn(game), if given, runs on
        the merged state under the lock; it must check before it changes
        anything, and raise Changed to refuse (nothing of its own is written)."""
        if self.g is None:
            self.load()
        lk = self._lock()
        try:
            fresh = Game.load(self.path)
            if fresh.year != int.from_bytes(self.base["conquest"][0:2], "little"):
                lost = self.dirty()
                self._adopt(fresh)
                raise NewTurn(fresh.year, lost)
            on_disk = snapshot(fresh)
            if self.dirty():
                try:
                    merged = merge(self.base, self.g, fresh)
                except Conflict:
                    self._adopt(Game.load(self.path))
                    raise
            else:
                merged = fresh
            refused = None
            if fn is not None:
                try:
                    fn(merged)
                except Changed as c:
                    refused = c
            if snapshot(merged) != on_disk:
                merged.save()
            self._adopt(merged)
            if refused is not None:
                raise refused
        finally:
            lk.release()

    def _adopt(self, src: Game):
        """Make the working copy equal src, keeping record objects in place."""
        g = self.g
        if g is None:
            self.g = src
            self.base = snapshot(src)
            return
        for n in SINGLES:
            getattr(g, n).raw[:] = getattr(src, n).raw
        g.ipbm = src.ipbm
        for n in LISTS:
            have, new = getattr(g, n), getattr(src, n)
            keep = min(len(have), len(new), len(self.base[n]))
            out = []
            for i in range(keep):
                if type(have[i]) is type(new[i]):
                    have[i].raw[:] = new[i].raw
                    if n == "fleets":
                        have[i]._join_ext = new[i]._join_ext
                    out.append(have[i])
                else:
                    out.append(new[i])
            out.extend(new[keep:])
            have[:] = out
        self.base = snapshot(g)
