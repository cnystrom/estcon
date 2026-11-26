# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 6] fuller help on each menu and a tutorial."""
import unittest

from helpers import fresh, session, JOIN
from estcon import helptext


class HelpTest(unittest.TestCase):
    def test_every_menu_letter_with_details_exists(self):
        # each detail belongs to a real menu command
        from estcon import game
        import inspect, re
        src = inspect.getsource(game)
        menus = dict(re.findall(r'"([A-Z ]+ COMMAND)", "([A-Z]+)"', src))
        for prompt, items in helptext.DETAILS.items():
            self.assertIn(prompt, menus)
            for k in items:
                self.assertIn(k, menus[prompt], (prompt, k))

    def test_details_and_tutorial_from_a_menu(self):
        d = fresh()
        out = session(d, JOIN + ["p", "h", "b", "?", "", "", "", "", "", "", "", "q", "q", "y"])
        self.assertIn("Details on which command?", out)
        self.assertIn("destroyer 5 (speed 6)", out)
        for i in range(1, 8):
            self.assertIn(f"TUTORIAL {i}/7", out)

    def test_tutorial_from_the_first_time_menu(self):
        d = fresh()
        out = session(d, ["", "t", "", "q", "q"])
        self.assertIn("T>utorial for new players", out)
        self.assertIn("TUTORIAL 1/7: THE GOAL", out)
        self.assertIn("TUTORIAL 2/7", out)
        self.assertNotIn("TUTORIAL 3/7", out)      # Q stops it
