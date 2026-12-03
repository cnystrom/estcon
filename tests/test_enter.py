# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 22] A blank Enter goes up one menu, never quits
the main menu, and still picks a random drop-in empire, in classic and drop-in."""
import re
import unittest

from helpers import fresh, session, JOIN, Game
from estcon import dropin
from estcon.formats import DD


def dropin_game(players=4):
    d = fresh(players=players)
    dropin.set_mode(d, dropin.DROPIN)
    return d


# After first_time join: login pause, name the homeworld, confirm.
DROPIN_JOIN = ["j", "1", "y", "Alpha", "y", "", "Homeworld", "y"]


def dock_destroyer(path):
    """Put one destroyer in empire 1's home stardock so it can be commissioned."""
    g = Game.load(path)
    g.planets[g.player(1).home - 1].set_stardock(DD, 1)
    g.save()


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


class ClassicEnterGoesUp(unittest.TestCase):
    def test_blank_enter_at_planet_menu_goes_to_main(self):
        d = fresh()
        # A blank Enter at PLANET goes to main: B is then the brief report,
        # not the build menu.
        out = session(d, JOIN + ["p", "", "q", "y"])
        cmds = commands(out)
        i = cmds.index("PLANET COMMAND")
        self.assertEqual(cmds[i + 1], "MAIN COMMAND")
        self.assertEqual(out.count("Leave the game?"), 1)
        self.assertNotIn("BUILD ON CURRENT PLANET", out)

    def test_blank_enter_at_general_and_fleet_goes_to_main(self):
        d = fresh()
        out = session(d, JOIN + ["g", "", "f", "", "q", "y"])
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
        d = fresh()
        out = session(d, JOIN + ["p", "b", "", "", "q", "y"])
        cmds = commands(out)
        i = cmds.index("BUILD COMMAND")
        self.assertEqual(cmds[i:i + 3], ["BUILD COMMAND", "PLANET COMMAND", "MAIN COMMAND"])

    def test_main_menu_enter_does_not_quit(self):
        d = fresh()
        out = session(d, JOIN + ["", "", "g", "q", "q", "y"])
        self.assertIn("GENERAL COMMAND", out)
        self.assertEqual(out.count("Leave the game?"), 1)
        cmds = commands(out)
        self.assertEqual(cmds[cmds.index("GENERAL COMMAND") - 1], "MAIN COMMAND")

    def test_blank_fleet_number_cancels_and_records_nothing(self):
        d = fresh()
        before = Game.load(d)
        missions = [(f.number, f.mission, f.tx, f.ty) for f in before.fleets_of(1)]
        out = session(d, JOIN + ["f", "o", "", "q", "q", "y"])
        self.assertIn("Give orders to which fleet", out)
        self.assertNotIn("Orders Received", out)
        self.assertNotIn("NEW ORDERS", out)
        after = Game.load(d)
        # Join writes the handle and names the homeworld; fleet orders must not change.
        self.assertEqual(
            [(f.number, f.mission, f.tx, f.ty) for f in after.fleets_of(1)],
            missions,
        )

    def test_classic_join_blank_enter_cancels_and_takes_nothing(self):
        """Would you like to join the current game? has no default, so Enter cancels."""
        d = fresh()
        out = session(d, ["j", "", "q"])
        self.assertNotIn('Invalid Input - Answer "Y" or "N".', out)
        self.assertIn("FIRST TIME COMMAND", out)
        self.assertTrue(all(pl.active == 0 for pl in Game.load(d).players))


class RoeHelp(unittest.TestCase):
    """? or H at both ROE prompts shows the 0-10 scale and then asks again."""

    def test_question_mark_at_commission_shows_scale_then_sets_roe(self):
        d = fresh()
        dock_destroyer(d)
        out = session(d, JOIN + [
            "p", "c", "f", "1", "1", "0",        # commission the docked destroyer
            "?", "7", "",                        # help, then ROE 7, then pause
            "q", "q", "q", "y",
        ])
        self.assertIn("0-10, ? for help", out)
        self.assertIn("Rules of engagement (0-10):", out)
        self.assertIn("Never fight", out)
        self.assertIn("defenceless", out)
        self.assertIn("4:1", out)
        self.assertIn("outgunned 3:1", out)   # ROE 9 = 1:3
        self.assertIn("Always fight", out)
        self.assertIn("system you own", out)
        self.assertIn("10% strength", out)
        # The scale was shown, then the prompt asked again and 7 was accepted.
        self.assertGreater(out.count("? for help"), 1)
        fleets = Game.load(d).fleets_of(1)
        self.assertEqual(max(fleets, key=lambda f: f.number).roe, 7)

    def test_h_at_change_roe_shows_scale_then_sets_roe(self):
        d = fresh()
        self.assertEqual(Game.load(d).fleet_by_number(1, 1).roe, 6)
        out = session(d, JOIN + ["f", "c", "1", "r", "H", "8", "q", "q", "y"])
        self.assertIn("New ROE (0-10, ? for help)", out)
        self.assertIn("Rules of engagement (0-10):", out)
        self.assertIn("4:1", out)
        self.assertIn("Always fight", out)
        self.assertIn("system you own", out)
        self.assertIn("10% strength", out)
        self.assertEqual(Game.load(d).fleet_by_number(1, 1).roe, 8)

    def test_lowercase_h_also_shows_help(self):
        d = fresh()
        out = session(d, JOIN + ["f", "c", "1", "r", "h", "6", "q", "q", "y"])
        self.assertIn("Rules of engagement (0-10):", out)
        self.assertEqual(Game.load(d).fleet_by_number(1, 1).roe, 6)

    def test_blank_enter_keeps_the_default_at_both_roe_prompts(self):
        """Both prompts show a default in brackets; Enter keeps it."""
        d = fresh()
        dock_destroyer(d)
        # Commission: default 6
        out = session(d, JOIN + [
            "p", "c", "f", "1", "1", "0",
            "", "",             # keep default ROE 6, then pause
            "q", "q", "q", "y",
        ])
        self.assertIn("0-10, ? for help", out)
        self.assertNotIn("Rules of engagement (0-10):", out)  # no help requested
        self.assertEqual(max(Game.load(d).fleets_of(1), key=lambda f: f.number).roe, 6)

        # Change: default is the current ROE (still 6 on fleet 1)
        d = fresh()
        session(d, JOIN + ["f", "c", "1", "r", "", "q", "q", "y"])
        self.assertEqual(Game.load(d).fleet_by_number(1, 1).roe, 6)


class LoginBanner(unittest.TestCase):
    def test_login_banner_says_22_not_20(self):
        d = fresh()
        out = session(d, JOIN + ["q", "y"])
        self.assertIn("Esterian Conquest 1 (EC1 v2.3.1)", out)
        self.assertNotIn("Esterian Conquest 2.0", out)
        self.assertNotIn("Esterian Conquest 2.2", out)
        self.assertNotIn("(version 2.2.0)", out)
        self.assertNotIn("2.0  (version", out)

    def test_login_hides_minutes_when_unset(self):
        # web, telnet, and local play never set t.minutes
        d = fresh()
        out = session(d, JOIN + ["q", "y"])
        self.assertNotIn("minutes left to play", out)

    def test_login_shows_minutes_for_bbs_dropfile(self):
        d = fresh()
        out = session(d, JOIN + ["q", "y"], minutes=45)
        self.assertIn("You have 45 minutes left to play.", out)
