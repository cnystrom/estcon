# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 18] Game modes: classic (original) and drop-in."""
import unittest

from helpers import fresh, session, JOIN, Game
from estcon import config, dropin, maint


def dropin_game(players=4):
    d = fresh(players=players)
    dropin.set_mode(d, dropin.DROPIN)
    return d


class ClassicMode(unittest.TestCase):
    def test_default_is_classic_and_open_empires_idle(self):
        d = fresh()
        self.assertEqual(config.load(d)["mode"], "classic")
        maint.run(d, log=False)
        g = Game.load(d)
        self.assertTrue(all(pl.active == 0 for pl in g.players))
        self.assertEqual(len(g.fleets_of(1)), 4)            # nobody merged them

    def test_classic_join_takes_a_free_empire(self):
        d = fresh()
        out = session(d, JOIN + ["q", "y"])
        self.assertIn("Empire #1", out)
        self.assertNotIn("run by the computer", out)

    def test_classic_close_then_nobody_can_join(self):
        d = fresh()
        maint.close(d, log=False)
        out = session(d, ["j", "q"])
        self.assertIn("every empire in this game is taken", out)


class DropInMode(unittest.TestCase):
    def test_open_empires_are_computer_run_and_act(self):
        d = dropin_game()
        g = Game.load(d)
        self.assertTrue(all(pl.active == dropin.ROGUE for pl in g.players))
        maint.run(d, years=2, log=False)
        g = Game.load(d)
        for e in range(1, 5):
            self.assertEqual(g.player(e).tax, 65)
            self.assertEqual(len(g.fleets_of(e)), 1)          # merged to guard home
            self.assertEqual(g.fleets_of(e)[0].roe, 10)
            p = g.owned(e)[0]
            built = p.armies > 10 or p.batteries > 4 or any(p.stardock(u) for u in range(9))
            self.assertTrue(built, e)                          # the computer built something

    def test_takeover_shows_empire_then_clears_rogue_state(self):
        d = dropin_game()
        maint.run(d, years=2, log=False)
        g = Game.load(d)
        g.add_message(2, 3, ["old message to the rogues"])
        g.player(3).set_enemy(2, True)
        g.save()
        before = Game.load(d)
        import random
        maint.Turn(before, random.Random(1)).report(3, 1, "", "dropped: rogues get no reports")
        self.assertFalse(before.reports(3))
        out = session(d, ["j", "3", "y", "Gamma", "y", "", "Gammaworld", "y", "q", "y"], user="ANN")
        self.assertIn("Empire #3 (run by the computer) has:", out)
        self.assertIn("Fleet 1 at X=", out)
        g = Game.load(d)
        pl = g.player(3)
        self.assertEqual((pl.active, pl.handle.strip(), pl.name), (1, "ANN", "Gamma"))
        self.assertEqual(pl.tax, 50)
        self.assertFalse(pl.enemy(2))
        self.assertEqual(pl.msg_first, 0)
        self.assertTrue(all(f.roe == 6 for f in g.fleets_of(3)))
        self.assertEqual(g.owned(3)[0].production, before.owned(3)[0].production)   # kept as it was
        # still computer-run: the others; reports flow to the new owner
        self.assertEqual(g.player(1).active, dropin.ROGUE)
        maint.run(d, log=False)
        g = Game.load(d)
        self.assertEqual(g.player(3).tax, 50)                  # the computer left it alone
        maint.Turn(g, random.Random(1)).report(3, 1, "", "the new owner gets reports")
        self.assertTrue(g.reports(3))
        out = session(d, ["q", "y"], user="ANN")
        self.assertIn('you are "Gamma"', out)

    def test_enter_takes_smallest_and_list_says_computer(self):
        d = dropin_game()
        g = Game.load(d)
        g.owned(2)[0].production = 40
        g.save()
        out = session(d, ["l", "j", "", "y", "Beta", "y", "", "B", "y", "q", "y"], user="BOB")
        self.assertIn("open: join to take it over", out)
        self.assertEqual(Game.load(d).player(2).handle.strip(), "BOB")

    def test_back_out_takes_nothing(self):
        d = dropin_game()
        session(d, ["j", "q", "q"], user="CAL")
        self.assertTrue(all(pl.active == dropin.ROGUE for pl in Game.load(d).players))


if __name__ == "__main__":
    unittest.main()
