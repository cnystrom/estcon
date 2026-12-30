# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Optional public summary of a saved yearly turn.

Enabled by ESTCON_PUBLIC_EVENTS=<directory>, with <directory>/public and
<directory>/private. Only the nightly server sets it. Collection only reads
the game; nothing here changes game state or draws random numbers.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
import tempfile

ENV = "ESTCON_PUBLIC_EVENTS"
PUBLIC = "events.json"
PRIVATE = "enemies.json"


def warn(message: str):
    try:
        print("Public events: " + message, file=sys.stderr, flush=True)
    except Exception:
        pass


def _fail_log(what: str, exc: Exception):
    # Never log exception text: it can contain game data.
    warn(f"{what} ({type(exc).__name__}).")


def label(g, e: int) -> str:
    if e == 0:
        return "Unowned"
    if not 1 <= e <= len(g.players):
        raise ValueError("unknown empire")
    return g.player(e).name.strip() or "Unnamed empire"


def snapshot(g) -> dict:
    """Private enemy state, keyed by slot."""
    empires = {}
    for e, pl in enumerate(g.players, 1):
        active = pl.active
        owner = ""
        if active == 1:
            owner = hashlib.sha256(pl.handle.strip().upper().encode("utf-8")).hexdigest()
        empires[str(e)] = {
            "active": active,
            "owner": owner,
            "alive": bool(g.owned(e) or g.fleets_of(e)),
            "enemies": [o for o in range(1, len(g.players) + 1)
                        if o != e and pl.enemy(o)],
        }
    return {"version": 1, "year": g.year, "empires": empires}


def _validate(d) -> dict:
    if not isinstance(d, dict) or d.get("version") != 1 or type(d.get("year")) is not int:
        raise ValueError("invalid baseline")
    em = d.get("empires")
    if not isinstance(em, dict):
        raise ValueError("invalid baseline")
    for k, v in em.items():
        if not isinstance(k, str) or not k.isdigit() or not isinstance(v, dict):
            raise ValueError("invalid baseline")
        if type(v.get("active")) is not int or not isinstance(v.get("owner"), str) \
                or type(v.get("alive")) is not bool or not isinstance(v.get("enemies"), list):
            raise ValueError("invalid baseline")
        if any(type(o) is not int for o in v["enemies"]):
            raise ValueError("invalid baseline")
    return d


def _changed(prev, cur) -> bool:
    """The slot now belongs to a different empire occupant. Renaming an
    empire, or the computer running an idle player's empire, is not a change."""
    if prev is None:
        return True
    if prev["alive"] != cur["alive"] and not prev["alive"]:
        return True
    return prev["active"] != cur["active"] or prev["owner"] != cur["owner"]


def wars(g, previous: dict | None, current: dict) -> list[dict]:
    if previous is None:
        return []
    out = []
    before, after = previous["empires"], current["empires"]
    for k, cur in after.items():
        e = int(k)
        if not cur["active"] or not cur["alive"]:
            continue
        prev = before.get(k)
        fresh_declarer = _changed(prev, cur)
        for o in cur["enemies"]:
            target = after.get(str(o))
            if target is None or not target["alive"]:
                continue
            if not fresh_declarer and o in prev["enemies"]:
                # Already at war. If the target slot was reused, an old flag
                # is not treated as a new declaration.
                continue
            out.append({"type": "war_declared", "empire": label(g, e), "enemy": label(g, o)})
    return out


def atomic_write(directory: str, name: str, data: dict, mode: int, exclusive: bool = False):
    payload = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix="." + name + ".", dir=directory)
    target = os.path.join(directory, name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(payload)
            f.flush()
            if hasattr(os, "fchmod"):
                os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
        if exclusive:
            os.link(tmp, target)
        else:
            os.replace(tmp, target)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        except OSError:
            pass


def _private_dir(root: str) -> str:
    d = os.path.join(root, "private")
    st = os.lstat(d)
    if not stat.S_ISDIR(st.st_mode):
        raise ValueError("private path is not a directory")
    if os.name == "posix" and stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(d, 0o700)
    return d


def initialize(root: str, g) -> None:
    """Set the baseline only if none exists. Does not save the game."""
    atomic_write(_private_dir(root), PRIVATE, snapshot(g), 0o600, exclusive=True)


class Year:
    def __init__(self, turn):
        self.turn = turn
        self.failed = False
        self.conquests = []
        self.bases = []
        self.best = None
        self.start_year = turn.g.year

    def fail(self, exc: Exception):
        self.failed = True
        _fail_log("collection failed", exc)

    def battle(self, a, b, sa0, sb0, sa, sb, fled_a, fled_b, flee_at_once=False):
        try:
            if self.failed or flee_at_once or a.owner == b.owner:
                return
            na, nb = sum(sa0.values()), sum(sb0.values())
            if not na or not nb:
                return
            key = (na + nb, min(na, nb))
            if self.best is not None and key <= self.best[0]:
                return
            left_a, left_b = sum(sa.values()), sum(sb.values())
            winner = None
            if left_a and not left_b:
                winner = a.owner
            elif left_b and not left_a:
                winner = b.owner
            elif left_a and left_b:
                # DD, CA and BB are the only armed ships; use the existing
                # fleet counts after losses.
                a_out = bool(fled_a) or not a.combat()
                b_out = bool(fled_b) or not b.combat()
                if a_out and not b_out:
                    winner = b.owner
                elif b_out and not a_out:
                    winner = a.owner
            self.best = (key, a.owner, b.owner, winner)
        except Exception as exc:
            self.fail(exc)

    def base_destroyed(self, owner: int, attacker: int):
        try:
            if owner:
                self.bases.append((owner, attacker))
        except Exception as exc:
            self.fail(exc)

    def finish(self, g):
        try:
            for new, old, p in self.turn.conquests:
                if new == old:
                    continue
                home = bool(old and 1 <= old <= len(g.players)
                            and g.player(old).home == g.planet_no(p))
                self.conquests.append((old, new, home))
            self.enemies = snapshot(g)
        except Exception as exc:
            self.fail(exc)
        self.turn = None


class Session:
    def __init__(self, root: str):
        self.root = root
        self.years: list[Year] = []
        self.failed = False

    def attach(self, turn):
        try:
            y = Year(turn)
            self.years.append(y)
            turn._public_events = y
        except Exception as exc:
            self.failed = True
            _fail_log("collection failed", exc)

    def finish_year(self, g):
        try:
            if self.years:
                self.years[-1].finish(g)
        except Exception as exc:
            self.failed = True
            _fail_log("collection failed", exc)

    def _read_baseline(self, start_year: int):
        path = os.path.join(self.root, "private", PRIVATE)
        try:
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            fd = os.open(path, flags)
        except FileNotFoundError:
            return None
        try:
            with os.fdopen(fd, "rb") as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                    raise ValueError("invalid baseline")
                raw = f.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ValueError("invalid baseline")
            d = _validate(json.loads(raw.decode("utf-8")))
            if d["year"] > start_year:
                warn("enemy baseline is newer than the game; setting a new baseline.")
                return None
            return d
        except Exception as exc:
            _fail_log("enemy baseline unreadable; setting a new baseline", exc)
            return None

    def _clear_stale(self):
        try:
            os.unlink(os.path.join(self.root, "public", PUBLIC))
        except FileNotFoundError:
            pass
        except Exception as exc:
            _fail_log("could not remove the previous events file", exc)

    def publish(self, g):
        """Call only after the turn has been saved. Never raises."""
        published = False
        try:
            if not self.years and not self.failed:
                return
            if self.failed or any(y.failed for y in self.years):
                self._clear_stale()
                return
            private = _private_dir(self.root)
            previous = self._read_baseline(self.years[0].start_year)
            final = snapshot(g)
            document = None
            for i, y in enumerate(self.years):
                current = final if i == len(self.years) - 1 else y.enemies
                events = []
                for old, new, home in y.conquests:
                    events.append({"type": "world_changed",
                                   "old_owner": label(g, old), "new_owner": label(g, new)})
                    if home:
                        events.append({"type": "homeworld_fell",
                                       "owner": label(g, old), "taken_by": label(g, new)})
                events.extend(wars(g, previous, current))
                if y.best is not None:
                    _, a, b, winner = y.best
                    clash = {"type": "fleet_clash", "empires": [label(g, a), label(g, b)]}
                    if winner is not None:
                        clash["winner"] = label(g, winner)
                    events.append(clash)
                for owner, attacker in y.bases:
                    events.append({"type": "starbase_fell", "owner": label(g, owner),
                                   "destroyed_by": label(g, attacker)})
                document = {"schema_version": 1, "year": current["year"], "events": events}
                previous = current
            atomic_write(os.path.join(self.root, "public"), PUBLIC, document, 0o644)
            published = True
            atomic_write(private, PRIVATE, final, 0o600)
        except Exception as exc:
            _fail_log("could not write events or enemy baseline", exc)
            if not published:
                self._clear_stale()


def start():
    root = os.environ.get(ENV)
    if not root:
        return None
    try:
        return Session(root)
    except Exception as exc:
        _fail_log("collection unavailable", exc)
        return None
