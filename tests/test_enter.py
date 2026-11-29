# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 22] A blank Enter goes up one menu in drop-in, never quits
the main menu, and still picks a random drop-in empire. Classic is unchanged."""
import re
import unittest

from helpers import fresh, session, JOIN, Game
from estcon import dropin


def dropin_game(players=4):
    d = fresh(players=players)
    dropin.set_mode(d, dropin.DROPIN)
    return d


# After first_time join: login pause, name the homeworld, confirm.
DROPIN_JOIN = ["j", "1", "y", "Alpha", "y", "", "Homeworld", "y"]


def commands(out: str) -> list[str]:
    """Menu prompt names in the order they were printed.

    A blank Enter at a classic menu writes the next prompt on the same line,
    so one printed line can hold more than one prompt.
    """
    return re.findall(
        r"(?:MAIN|PLANET|FLEET|GENERAL|BUILD|COMMISSION|MESSAGE|STARBASE|FIRST TIME) COMMAND(?= <-)",
        out,
    )


class DropInEnterGoesUp(unittest.TestCase):
    def test_blank_enter_at_planet_menu_goes_to_main(self):
        d = dropin_game()
        out = session(d, DROPIN_JOIN + ["p", "", "q", "y"], user="ANN")
        cmds = commands(out)
        self.assertIn("PLANET COMMAND", cmds)
        i = cmds.index("PLANET COMMAND")
        self.assertEqual(cmds[i + 1], "MAIN COMMAND")
        self.assertEqual(out.count("Leave the game?"), 1)

    def test_blank_enter_at_general_and_fleet_goes_to_main(self):
        d = dropin_game()
        out = session(d, DROPIN_JOIN + ["g", "", "f", "", "q", "y"], user="ANN")
        cmds = commands(out)
        self.assertEqual(
            cmds[cmds.index("GENERAL COMMAND"):cmds.index("GENERAL COMMAND") + 2],
            ["GENERAL COMMAND", "MAIN COMMAND"],
        )
        self.assertEqual(
            cmds[cmds.index("FLEET COMMAND"):cmds.index("FLEET COMMAND") + 2],
            ["FLEET COMMAND", "MAIN COMMAND"],
        )

    def test_blank_enter_at_build_goes_up_one_level(self):
        d = dropin_game()
        out = session(d, DROPIN_JOIN + ["p", "b", "", "", "q", "y"], user="ANN")
        cmds = commands(out)
        i = cmds.index("BUILD COMMAND")
        self.assertEqual(cmds[i:i + 3], ["BUILD COMMAND", "PLANET COMMAND", "MAIN COMMAND"])

    def test_main_menu_enter_does_not_quit(self):
        d = dropin_game()
        out = session(d, DROPIN_JOIN + ["", "", "g", "q", "q", "y"], user="ANN")
        self.assertIn("GENERAL COMMAND", out)
        self.assertEqual(out.count("Leave the game?"), 1)
        cmds = commands(out)
        self.assertIn("MAIN COMMAND", cmds)
        self.assertEqual(cmds[cmds.index("GENERAL COMMAND") - 1], "MAIN COMMAND")

    def test_empire_pick_enter_still_picks_a_random_one(self):
        d = dropin_game()
        out = session(d, ["j", "", "y", "Beta", "y", "", "Home", "y", "q", "y"], user="BOB")
        self.assertIn("Randomly picked empire #", out)
        g = Game.load(d)
        taken = [pl for pl in g.players if pl.handle.strip() == "BOB"]
        self.assertEqual(len(taken), 1)
        self.assertEqual(taken[0].name, "Beta")

    def test_blank_fleet_number_cancels_and_records_nothing(self):
        d = dropin_game()
        before = Game.load(d)
        missions = [(f.number, f.mission, f.tx, f.ty) for f in before.fleets_of(1)]
        out = session(d, DROPIN_JOIN + ["f", "o", "", "q", "q", "y"], user="ANN")
        self.assertIn("Give orders to which fleet", out)
        self.assertNotIn("Orders Received", out)
        self.assertNotIn("NEW ORDERS", out)
        cmds = commands(out)
        i = cmds.index("FLEET COMMAND")
        self.assertEqual(cmds[i + 1], "FLEET COMMAND")
        self.assertEqual(cmds[i + 2], "MAIN COMMAND")
        after = Game.load(d)
        self.assertEqual(
            [(f.number, f.mission, f.tx, f.ty) for f in after.fleets_of(1)],
            missions,
        )

    def test_documented_defaults_are_kept(self):
        """Bracketed defaults still mean those defaults, including in drop-in."""
        d = dropin_game()
        # Build: [0] = done. Rankings: [I] = by ID. Map: Enter at X/Y uses the
        # home default and opens the map; [Enter]=quit leaves it.
        out = session(d, DROPIN_JOIN + [
            "p", "b", "s", "",
            "q", "q",
            "g", "o", "",
            "q",
            "v", "", "", "",
            "q", "y",
        ], user="ANN")
        self.assertIn("BUILD ON CURRENT PLANET", out)
        self.assertIn("NOTE: Previous Year's Information is Parenthesized.", out)
        self.assertIn("Map Center at Sector", out)
        self.assertIn("[Enter]=quit", out)
        self.assertNotIn("is not a response", out)


class ClassicEnterUnchanged(unittest.TestCase):
    def test_blank_enter_at_planet_menu_reprompts_and_does_not_go_up(self):
        d = fresh()
        # A blank Enter at PLANET stays there: B still opens the build menu.
        # If Enter had gone to main, B would be the brief empire report.
        out = session(d, JOIN + ["p", "", "b", "q", "q", "q", "y"])
        cmds = commands(out)
        i = cmds.index("PLANET COMMAND")
        self.assertEqual(cmds[i + 1], "PLANET COMMAND")  # re-prompted
        self.assertIn("BUILD COMMAND", cmds)
        self.assertIn("BUILD ON CURRENT PLANET", out)
        self.assertEqual(out.count("Leave the game?"), 1)

    def test_main_menu_enter_does_not_quit(self):
        d = fresh()
        out = session(d, JOIN + ["", "q", "y"])
        self.assertEqual(out.count("Leave the game?"), 1)
        self.assertIn("MAIN COMMAND", out)

    def test_classic_join_yesno_still_requires_an_answer(self):
        """Would you like to join the current game? has no default in classic."""
        d = fresh()
        out = session(d, ["j", "", "n", "q"])
        self.assertIn('Invalid Input - Answer "Y" or "N".', out)
        self.assertTrue(all(pl.active == 0 for pl in Game.load(d).players))
