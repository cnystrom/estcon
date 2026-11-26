# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Messages to and from the sysop (IMPROVEMENTS 5).

Players' messages to the sysop go to EC2SYSOP.MSG in the game directory, a
plain text file the original ignores. The sysop reads it with
`estcon sysop GAMEDIR` and can write to one empire or all of them; those
messages go into MESSAGES.DAT like any other, with sender 0 ("the Sysop")."""
from __future__ import annotations

import datetime
import os

FILENAME = "EC2SYSOP.MSG"
SYSOP = 0          # sender number of the sysop's messages in MESSAGES.DAT


def write(path: str, emp: int, empire: str, user: str, year: int, lines: list[str]):
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    head = f"--- To the sysop from Empire #{emp} \"{empire}\" ({user}), year {year} A.D., {when}"
    with open(os.path.join(path, FILENAME), "a", encoding="utf-8") as fh:
        fh.write(head + "\n" + "".join(l + "\n" for l in lines) + "\n")


def read(path: str) -> str:
    p = os.path.join(path, FILENAME)
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def send(path: str, to: str, lines: list[str]) -> list[int]:
    """The sysop writes to empire `to` ("all" = every joined empire).
    Returns the empires that got it."""
    from .state import Game
    g = Game.load(path)
    joined = [e for e, pl in enumerate(g.players, 1) if pl.active == 1]
    targets = joined if to == "all" else [int(to)]
    for e in targets:
        if e not in joined:
            raise ValueError(f"empire {e} is not a joined empire")
    for e in targets:
        g.add_message(SYSOP, e, [l[:72] for l in lines])
    g.save()
    return targets
