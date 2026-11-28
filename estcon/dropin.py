# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 18] Drop-in play: a game mode for open, always-on games.

Two modes, set per game in EC2.CFG ("mode"):

* classic (default): the original BBS rules.  Unclaimed empires sit idle
  (civil disorder) until the sysop closes the game (maint --close, ECMAINT
  /C); then they become computer-run "Rogues" and nobody can join after that.
* drop-in: every unclaimed empire is computer-run from the start (the same
  rogue/autopilot code the turn program uses after /C, at the game's
  difficulty), and a newcomer who joins takes over one of them mid-game:
  its worlds, fleets, bases and points in store, as they are.

Taking over: the newcomer sees the computer empires (worlds, production,
ships) and chooses one; Enter takes the smallest, the fairest place to start
in a running game.  The chosen empire's stale computer state is cleared:
the "Rogues" name, the rogues' ROE 10 on its fleets (back to 6, the starting
ROE), its enemy declarations, and any old reports and messages; its
intelligence on its own worlds is refreshed to this year.  From then on it
is a normal player empire and gets reports at every turn."""
from __future__ import annotations

from . import config

CLASSIC, DROPIN = "classic", "drop-in"
MODES = (CLASSIC, DROPIN)
ROGUE = 255                 # maint.Turn.ROGUE
START_ROE = 6               # state.new_game's fleets


def mode(path: str) -> str:
    m = str(config.load(path).get("mode", CLASSIC)).lower()
    return m if m in MODES else CLASSIC


def computerize(g) -> int:
    """Make every unclaimed empire computer-run, as ECMAINT /C does, but
    the game stays open. Returns how many changed. Caller saves."""
    from .state import fill_intel
    n = 0
    for e, pl in enumerate(g.players, 1):
        if not pl.active:
            pl.active = ROGUE
            pl.name = "Rogues"
            n += 1
            for pno, p in enumerate(g.planets, 1):
                if p.owner == e:
                    fill_intel(g, g.intel_for(e, pno), p, full=True, year=g.year - 1)
    return n


def set_mode(path: str, new: str) -> dict:
    """Store the mode; switching to drop-in computerizes the open empires now."""
    cfg = config.save(path, mode=new)
    if new == DROPIN:
        from .state import Game
        from . import lock
        with lock.GameLock(path, "the sysop").acquire(wait=0):
            g = Game.load(path)
            if computerize(g):
                g.save()
    return cfg


def computer_empires(g) -> list[dict]:
    out = []
    for e, pl in enumerate(g.players, 1):
        if pl.active != ROGUE:
            continue
        own = g.owned(e)
        fleets = [f for f in g.fleets_of(e) if f.total_ships()]
        out.append({"e": e, "worlds": len(own), "prod": int(sum(p.production for p in own)),
                    "stored": int(sum(p.stored for p in own)),
                    "ships": sum(f.total_ships() for f in fleets), "fleets": len(fleets)})
    return [c for c in out if c["worlds"]]


def smallest(cands: list[dict]) -> dict:
    return min(cands, key=lambda c: (c["prod"], c["worlds"], c["ships"], c["e"]))


def claim(g, e: int, user: str, name: str):
    """Hand computer empire e to a player. Caller saves."""
    from .state import fill_intel
    pl = g.player(e)
    pl.active = 1
    pl.handle = user.upper()
    pl.name = name
    pl.last_year = g.year
    pl.tax = 50
    pl.autopilot = 0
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


def join(g, t, user: str) -> int | None:
    """The J command in a drop-in game. Returns the empire taken, or None."""
    cands = computer_empires(g)
    if not cands:
        t.line("Sorry, every empire in this game is taken by a player.")
        return None
    t.nl()
    t.line("In this game every empire nobody plays is run by the computer. Joining")
    t.line("means taking one over as it is now: its worlds, fleets and points.")
    t.line("Smaller empires are easier to start with; Enter takes the smallest.")
    t.nl()
    t.line("Empire  Worlds  Production  Points  Fleets  Ships")
    for c in cands:
        t.line(f"{c['e']:>6}  {c['worlds']:>6}  {c['prod']:>10}  {c['stored']:>6}  {c['fleets']:>6}  {c['ships']:>5}")
    t.nl()
    ids = {c["e"]: c for c in cands}
    while True:
        s = t.token(f"Which empire will you take over? [{smallest(cands)['e']}] or Q to go back -> ").upper()
        if s == "Q":
            return None
        if s == "":
            e = smallest(cands)["e"]
        elif s.isdigit() and int(s) in ids:
            e = int(s)
        else:
            t.line("Type one of the empire numbers in the list, Enter, or Q.")
            continue
        t.nl()
        describe(g, t, e)
        if t.yesno(f"Take over empire #{e}?", default=None):
            break
    while True:
        name = t.text("Enter the name of your empire (up to 20 characters) --> ", 20).strip()
        if name and t.yesno(f'"{name}" <- Is this correct?', default=True):
            break
    claim(g, e, user, name)
    g.save()
    return e
