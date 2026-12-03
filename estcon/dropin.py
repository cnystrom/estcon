# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 18] Drop-in play: a game mode for open, always-on games.

Two modes, set per game in EC2.CFG ("mode"):

* classic (default): the original BBS rules.  Unclaimed empires sit idle
  (civil disorder) until the sysop closes the game (maint --close, ECMAINT
  /C); then they become computer-run (unique names from the AI empire
  catalog) and nobody can join after that.
* drop-in: every unclaimed empire is computer-run from the start (the same
  rogue/autopilot code the turn program uses after /C, at the game's
  difficulty), and a newcomer who joins takes over one of them mid-game:
  its worlds, fleets, bases and points in store, as they are.

Taking over: the newcomer sees the computer empires (worlds, production,
ships) and chooses one; Enter picks a random one.  They always see its
worlds and fleets and must confirm; no sends them back to choose again
(another random pick, or a number from the list).

A player who misses idle_turns nightly turns in a row (default 3 in
drop-in, off in classic; EC2.CFG) has their empire run by the computer
at the game's difficulty.  It stays tied to their name and PIN.  Signing
in again returns it as it stands, with the reports collected in the
meantime.  Newcomers may take a lapsed empire (so the galaxy stays
alive); the previous owner is told, and can take over a different
computer-run empire.  Their name and PIN still work.

The chosen empire's stale computer state is cleared on a newcomer's
takeover: the computer-assigned empire name, the rogues' ROE 10 on its
fleets (back to 6, the starting ROE), its enemy declarations, and any
old reports and messages; its intelligence on its own worlds is
refreshed to this year. From then on it is a normal player empire and
gets reports at every turn."""
from __future__ import annotations

import json
import os
import random

from . import config, planets
from .ai import assign_strategies, forget_strategy, pick_ai_empire_names

CLASSIC, DROPIN = "classic", "drop-in"
MODES = (CLASSIC, DROPIN)
ROGUE = 255                 # maint.Turn.ROGUE
START_ROE = 6               # state.new_game's fleets
STATE = "EC2DROPIN.JSON"    # taken-empire notes; the original ignores it


def mode(path: str) -> str:
    m = str(config.load(path).get("mode", CLASSIC)).lower()
    return m if m in MODES else CLASSIC


def idle_turns(path: str) -> int:
    """How many missed nightly turns before a player's empire lapses.
    0 means off. Default 3 in drop-in, 0 in classic, unless the file sets it."""
    p = os.path.join(path, config.FILENAME)
    raw = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            raw = json.load(fh)
    if "idle_turns" in raw:
        try:
            return max(0, int(raw["idle_turns"]))
        except (TypeError, ValueError):
            return 0
    return 3 if mode(path) == DROPIN else 0


def computerize(g, rng=None) -> int:
    """Make every unclaimed empire computer-run, as ECMAINT /C does, but
    the game stays open. Each newly computer-run empire gets a unique
    name from the AI catalog and a hidden strategy. Computer-run seats
    already named "Rogues" in an older save are renamed on the next
    nightly turn (ai.rename_legacy_names). Returns how many changed.
    Caller saves."""
    from .state import fill_intel
    used = [pl.name for pl in g.players if pl.active]
    targets = [(e, pl) for e, pl in enumerate(g.players, 1) if not pl.active]
    names = pick_ai_empire_names(len(targets), used_names=used, rng=rng)
    for (e, pl), name in zip(targets, names):
        pl.active = ROGUE
        pl.name = name
        for pno, p in enumerate(g.planets, 1):
            if p.owner == e:
                fill_intel(g, g.intel_for(e, pno), p, full=True, year=g.year - 1)
    if targets:
        # each gets a hidden strategy (EC2.CFG, ai.py)
        assign_strategies(g.path, [e for e, _ in targets], rng=rng, year=g.year)
        if config.planet_names(g.path):
            planets.name_computer_planets(g, rng=rng)       # their homeworlds
    return len(targets)


def set_mode(path: str, new: str) -> dict:
    """Store the mode; switching to drop-in computerizes the open empires now
    and, if idle_turns is not already set, stores the drop-in default of 3."""
    changes = {"mode": new}
    if new == DROPIN:
        p = os.path.join(path, config.FILENAME)
        raw = {}
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                raw = json.load(fh)
        if "idle_turns" not in raw:
            changes["idle_turns"] = 3
    cfg = config.save(path, **changes)
    if new == DROPIN:
        from .state import Game
        from . import lock
        with lock.GameLock(path, "the sysop").acquire(wait=0):
            g = Game.load(path)
            if computerize(g):
                g.save()
    return cfg


def _state(path: str) -> dict:
    p = os.path.join(path, STATE)
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}


def _save_state(path: str, d: dict):
    p = os.path.join(path, STATE)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, p)


def taken_record(path: str, user: str) -> dict | None:
    return _state(path).get("taken", {}).get(user.upper().strip())


def clear_taken(path: str, user: str):
    d = _state(path)
    taken = d.get("taken", {})
    if taken.pop(user.upper().strip(), None) is not None:
        d["taken"] = taken
        _save_state(path, d)


def note_taken(path: str, user: str, e: int, name: str, year: int):
    d = _state(path)
    d.setdefault("taken", {})[user.upper().strip()] = {
        "empire": e, "name": name, "year": year,
    }
    _save_state(path, d)


def is_lapsed(g, e: int) -> bool:
    """A player empire the computer is running because of missed turns."""
    n = idle_turns(g.path)
    if mode(g.path) != DROPIN or n <= 0:
        return False
    pl = g.player(e)
    return pl.active == 1 and bool(pl.autopilot) and (g.year - pl.last_year) >= n


def takeable(g, e: int) -> bool:
    """A newcomer may take this empire over."""
    pl = g.player(e)
    return pl.active == ROGUE or is_lapsed(g, e)


def lapse_idle(g) -> int:
    """After a turn: computer-run any player empire that missed idle_turns.
    Caller saves. Returns how many newly set to autopilot."""
    n = idle_turns(g.path)
    if mode(g.path) != DROPIN or n <= 0:
        return 0
    count = 0
    for e, pl in enumerate(g.players, 1):
        if pl.active == 1 and (g.year - pl.last_year) >= n and not pl.autopilot:
            pl.autopilot = 1
            count += 1
    return count


def restore(g, e: int):
    """Hand a lapsed empire back to its owner. Leaves reports and name. Caller saves."""
    pl = g.player(e)
    pl.autopilot = 0
    if pl.active == ROGUE:
        pl.active = 1
    for f in g.fleets_of(e):
        if f.roe == 10:
            f.roe = START_ROE


def announce_return(g, t, e: int):
    pl = g.player(e)
    away = max(0, g.year - pl.last_year)
    t.cls()
    t.line("The computer has been running your empire since you were last here "
           f"(year {pl.last_year} A.D.).")
    t.line(f"{away} nightly turn{'s' if away != 1 else ''} passed with no sign-in, so the "
           "computer took over")
    t.line(f"at this game's {config.difficulty(g.path)} setting. Your empire is yours again, "
           "as it stands now.")
    t.line("The reports it collected while you were away are waiting on the next screen.")
    t.nl()
    t.pause()


def announce_taken(t, rec: dict):
    name = rec.get("name") or "your empire"
    e = rec.get("empire", "?")
    year = rec.get("year", "?")
    t.nl()
    t.line(f'Your empire, "{name}" (Empire #{e}), was taken over by another player')
    t.line(f"in {year}, after the computer had been running it (you missed "
           "enough nightly turns).")
    t.line("Your name and PIN still work. You can join again by taking over a")
    t.line("computer-run empire: press Enter for a random one, or pick a number from the list.")
    t.nl()
    t.pause()


def computer_empires(g) -> list[dict]:
    out = []
    for e, pl in enumerate(g.players, 1):
        if not takeable(g, e):
            continue
        own = g.owned(e)
        fleets = [f for f in g.fleets_of(e) if f.total_ships()]
        out.append({"e": e, "name": pl.name.strip() or "(unnamed)",
                    "worlds": len(own), "prod": int(sum(p.production for p in own)),
                    "stored": int(sum(p.stored for p in own)),
                    "ships": sum(f.total_ships() for f in fleets), "fleets": len(fleets),
                    "lapsed": is_lapsed(g, e)})
    return [c for c in out if c["worlds"]]


def pick_random(cands: list[dict], rng=None) -> dict:
    return (rng or random.Random()).choice(cands)


def claim(g, e: int, user: str, name: str):
    """Hand a computer (or lapsed) empire e to a player. Caller saves."""
    from .state import fill_intel
    pl = g.player(e)
    prev = pl.handle.strip()
    if prev and pl.active == 1 and prev.upper() != user.upper().strip():
        note_taken(g.path, prev, e, pl.name.strip(), g.year)
    clear_taken(g.path, user)
    pl.active = 1
    pl.handle = user.upper()
    pl.name = name
    pl.last_year = g.year
    pl.tax = 50
    pl.autopilot = 0
    forget_strategy(g.path, e)
    for o in range(1, len(g.players) + 1):
        pl.set_enemy(o, False)
    g.clear_mail(e)
    for f in g.fleets_of(e):
        if f.roe == 10:
            f.roe = START_ROE
    for pno, p in enumerate(g.planets, 1):
        if p.owner == e:
            fill_intel(g, g.intel_for(e, pno), p, full=True)


def describe(g, t, e: int):
    """What the newcomer would take over: worlds and fleets."""
    t.line(f"Empire #{e} (run by the computer) has:")
    for p in g.owned(e):
        t.line(f"  World {p.name.strip() or '(unnamed)':<20} at X={p.x}, Y={p.y}: production "
               f"{int(p.production)} of {p.potential}, {int(p.stored)} points in store, "
               f"{p.armies} armies, {p.batteries} ground batteries")
    fl = [f for f in g.fleets_of(e) if f.total_ships()]
    for f in fl:
        t.line(f"  Fleet {f.number} at X={f.x}, Y={f.y}: {f.total_ships()} ships")
    if not fl:
        t.line("  No fleets.")


def join(g, t, user: str, rng=None, lv=None) -> int | None:
    """The J command in a drop-in game. Returns the empire taken, or None.
    [IMPROVEMENTS 19] With lv (live.Live over g), the list is re-read before
    each choice and the takeover checks and claims in one locked step, so if
    two newcomers pick the same empire at once exactly one gets it; the other
    is told and picks again."""
    while True:
        e = _join(g, t, user, rng, lv)
        if e != "again":
            return e


def _join(g, t, user, rng, lv):
    if lv is not None:
        from . import live
        try:
            lv.sync()
        except live.Changed as c:
            t.line(c.msg)
    cands = computer_empires(g)
    if not cands:
        t.line("Sorry, every empire in this game is taken by a player.")
        return None
    t.nl()
    t.line("In this game every empire nobody plays is run by the computer. Joining")
    t.line("means taking one over as it is now: its worlds, fleets and points.")
    t.line("Press Enter to be given a random one; you will see it and can say no.")
    t.nl()
    t.line("Empire  Name                    Worlds  Production  Points  Fleets  Ships")
    for c in cands:
        # List by empire number and the seat's actual name (catalog name,
        # a human name on a lapsed empire, or the legacy "Rogues").
        # Computer-run seats are those in computer_empires(), not a name check.
        t.line(f"{c['e']:>6}  {c['name'][:22]:<22}  {c['worlds']:>6}  {c['prod']:>10}  "
               f"{c['stored']:>6}  {c['fleets']:>6}  {c['ships']:>5}")
    t.nl()
    ids = {c["e"]: c for c in cands}
    while True:
        s = t.token("Which empire will you take over? [Enter = a random one] or Q to go back -> ").upper()
        if s == "Q":
            return None
        if s == "":
            e = pick_random(cands, rng)["e"]
            t.line(f"(Randomly picked empire #{e}.)")
        elif s.isdigit() and int(s) in ids:
            e = int(s)
        else:
            t.line("Type one of the empire numbers in the list, Enter, or Q.")
            continue
        t.nl()
        describe(g, t, e)
        if t.yesno(f"Take over empire #{e}?", default=None):
            break
        t.nl()
        t.line("Then pick again: a number from the list, Enter for another random one, or Q.")
    while True:
        name = t.text("Enter the name of your empire (up to 20 characters) --> ", 20).strip()
        if name and t.yesno(f'"{name}" <- Is this correct?', default=True):
            break
    if lv is None:
        claim(g, e, user, name)
        g.save()
        return e
    from . import live

    def take(G):
        if not takeable(G, e) or not any(c["e"] == e for c in computer_empires(G)):
            raise live.Changed(f"Sorry, another player took over empire #{e} a moment ago.")
        claim(G, e, user, name)
    try:
        lv.sync(take)
    except live.Changed as c:
        t.nl()
        t.line(c.msg)
        t.line("Pick another one.")
        return "again"
    return e


def standings(g) -> dict:
    """Public scoreboard rows: no handles, locations, fleets or PINs.
    Ranked by planets, then production, then empire ID — the same figures
    the original RANKINGS.TXT lists under Planets Owned and Current Production."""
    rows = []
    for e, pl in enumerate(g.players, 1):
        own = g.owned(e)
        nplanets = len(own)
        prod = int(sum(p.production for p in own)) or int(pl.total_prod)
        if pl.active == 0:
            run = "open"
        elif pl.active == ROGUE or is_lapsed(g, e) or pl.autopilot:
            run = "computer"
        else:
            run = "player"
        status = "Alive" if nplanets or g.fleets_of(e) else "Dead"
        name = pl.name.strip() or ("(open)" if not pl.active else "(unnamed)")
        cap = g.planets[pl.capital - 1] if 1 <= pl.capital <= len(g.planets) else None
        capital = cap.name.strip() if cap is not None and cap.owner == e else ""
        rows.append({"id": e, "name": name, "run_by": run, "planets": nplanets,
                     "production": prod, "status": status, "capital": capital})
    rows.sort(key=lambda r: (-r["planets"], -r["production"], r["id"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return {"year": g.year, "mode": mode(g.path), "planet_names": config.planet_names(g.path),
            "classic": config.classic_rules(g.path),
            "difficulty": config.difficulty(g.path),
            "idle_turns": idle_turns(g.path), "rows": rows}
