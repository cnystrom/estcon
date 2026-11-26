#!/usr/bin/env python3
# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Play a scripted session and return the exact screen text (ANSI off),
with each typed line echoed as a terminal would show it."""
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from estcon.term import Term, Hangup
from estcon.game import play


class Script:
    """Typed lines, in order. `auto` answers prompts that may or may not
    appear (naming a new colony, say): {prompt text: [answers...]}."""
    def __init__(self, lines, out, auto=None):
        self.lines, self.out = list(lines), out
        self.auto = {k: list(v) for k, v in (auto or {}).items()}

    def readline(self):
        last = self.out.getvalue().rsplit("\n", 1)[-1]
        for k, v in self.auto.items():
            if k in last and v:
                return v.pop(0) + "\n"
        return self.lines.pop(0) + "\n" if self.lines else ""


def session(path, user, keys, modern=False, auto=None):
    out = io.StringIO()
    t = Term(Script(keys, out, auto), out, ansi=False)
    t.modern = modern
    orig = t._readline
    def rl():
        s = orig()
        t.out.write(s + "\n")
        return s
    t._readline = rl
    try:
        play(path, t, user)
    except Hangup:
        pass
    return out.getvalue()
