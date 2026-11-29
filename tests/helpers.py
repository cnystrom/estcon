# EC 2.0 - public domain (Unlicense). See LICENSE.
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from estcon.state import new_game, Game  # noqa: E402
from estcon.term import Term  # noqa: E402
from estcon.game import play  # noqa: E402


def fresh(seed=7, players=4):
    d = tempfile.mkdtemp(prefix="estcon-test-")
    new_game(d, players, seed)
    return d


def session(path, lines, user="CHRIS TEST", ansi=False, wait=None, minutes=None):
    """Play a scripted session; returns the screen text.

    minutes is the BBS dropfile time-left value. Leave it unset for web,
    telnet, and local play, which never set t.minutes.
    """
    inp = io.StringIO("".join(l + "\n" for l in lines))
    out = io.StringIO()
    t = Term(inp, out, ansi=ansi)
    if minutes is not None:
        t.minutes = minutes
    play(path, t, user, wait=wait)
    return out.getvalue()


JOIN = ["j", "y", "Alpha", "y", "", "Homeworld", "y"]


def ec2(report):
    """An original report (header, wrapped body, end line) in EC 2.0's
    spelling, re-wrapped: the known typos are fixed (estcon/spelling.py)."""
    from estcon import maint, spelling
    head, body, end = report[0], report[1:-1], report[-1]
    return [head] + maint.wrap(spelling.fix_text("".join(body))) + [end]
