# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 5] messages to the sysop and to every empire at once."""
import io
import unittest
from contextlib import redirect_stdout

from helpers import fresh, session, JOIN
from estcon import sysop
from estcon.state import Game
from estcon.__main__ import main

JOIN2 = ["j", "y", "Beta", "y", "", "Betaworld", "y"]


def two_players():
    d = fresh(seed=4)
    session(d, JOIN + ["q", "y"])
    session(d, JOIN2 + ["q", "y"], user="JANE DOE")
    return d


def bodies(g, e):
    return [[m.text for m in msg] for msg in g.messages_for(e) if msg]


class SysopTest(unittest.TestCase):
    def test_message_to_every_empire(self):
        d = two_players()
        session(d, JOIN2[:0] + ["", "g", "c", "*", "Hello all", "", "s", "y", "q", "q", "q", "y"],
                user="JANE DOE")
        g = Game.load(d)
        self.assertEqual(bodies(g, 1), [["Hello all"]])
        self.assertEqual(bodies(g, 2), [])          # not to yourself
        self.assertEqual(g.messages_for(1)[0][0].sender, 2)

    def test_message_to_the_sysop(self):
        d = two_players()
        session(d, ["", "g", "c", "s", "The map is great", "", "s", "y", "q", "q", "q", "y"])
        text = sysop.read(d)
        self.assertIn('from Empire #1 "Alpha" (CHRIS TEST), year 3000 A.D.', text)
        self.assertIn("The map is great", text)
        g = Game.load(d)
        self.assertEqual(bodies(g, 1) + bodies(g, 2), [])   # MESSAGES.DAT untouched

    def test_sysop_writes_to_all_and_players_see_it(self):
        d = two_players()
        out = io.StringIO()
        with redirect_stdout(out):
            main(["sysop", d, "--to", "all", "--message", "Maintenance at 2 AM", "--message", "-- Sysop"])
            main(["sysop", d])
        self.assertIn("Message sent to empire(s) 1, 2.", out.getvalue())
        self.assertIn("No messages to the sysop.", out.getvalue())
        g = Game.load(d)
        self.assertEqual(bodies(g, 2), [["Maintenance at 2 AM", "-- Sysop"]])
        screen = session(d, ["", "g", "r", "", "q", "q", "y"], user="JANE DOE")
        self.assertIn("Message from the Sysop, year 3000:", screen)
