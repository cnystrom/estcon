# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 18] Game modes: classic (original) and drop-in."""
import unittest

import random

from helpers import fresh, session, JOIN, Game
from estcon import config, dropin, maint
from estcon.ai import AI_EMPIRE_NAMES, is_stock_ai_name, rename_legacy_names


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

    def test_enter_picks_random_and_list_shows_computer_empires(self):
        d = dropin_game()
        named = [pl.name for pl in Game.load(d).players]
        self.assertTrue(all(n in AI_EMPIRE_NAMES for n in named))
        out = session(d, ["l", "j", "2", "y", "Beta", "y", "", "B", "y", "q", "y"], user="BOB")
        self.assertIn("open: join to take it over", out)
        self.assertIn("[Enter = a random one]", out)
        self.assertIn("Empire #2 (run by the computer) has:", out)
        # The join list shows the unique catalog names, not a generic "Rogues".
        self.assertTrue(any(n in out for n in named))
        self.assertEqual(Game.load(d).player(2).handle.strip(), "BOB")

    def test_random_pick_is_from_the_list(self):
        d = dropin_game()
        import random
        from estcon.term import Term
        import io
        from estcon.game import play
        # Enter, then N, then Enter, then Y: two random draws, confirm the second
        rng = random.Random(1)
        first = dropin.pick_random(dropin.computer_empires(Game.load(d)), random.Random(1))["e"]
        # join() uses one rng object sequentially; seed 1 will give a deterministic pair
        cands = dropin.computer_empires(Game.load(d))
        r = random.Random(7)
        a, b = dropin.pick_random(cands, random.Random(7))["e"], dropin.pick_random(cands, r)["e"]
        self.assertIn(a, {c["e"] for c in cands})
        self.assertIn(b, {c["e"] for c in cands})

    def test_back_out_takes_nothing(self):
        d = dropin_game()
        session(d, ["j", "q", "q"], user="CAL")
        self.assertTrue(all(pl.active == dropin.ROGUE for pl in Game.load(d).players))



class LapseAndReturn(unittest.TestCase):
    def test_idle_default_is_three_in_dropin_off_in_classic(self):
        d = dropin_game()
        self.assertEqual(dropin.idle_turns(d), 3)
        self.assertEqual(config.load(d)["idle_turns"], 3)
        c = fresh()
        self.assertEqual(dropin.idle_turns(c), 0)

    def test_miss_three_turns_computer_takes_over_then_owner_returns(self):
        d = dropin_game()
        session(d, ["j", "1", "y", "Alpha", "y", "", "Home", "y", "q", "y"], user="ANN")
        maint.run(d, years=2, log=False)
        g = Game.load(d)
        self.assertEqual(g.player(1).active, 1)
        self.assertFalse(g.player(1).autopilot)
        maint.run(d, log=False)
        g = Game.load(d)
        self.assertTrue(g.player(1).autopilot)
        self.assertTrue(dropin.is_lapsed(g, 1))
        self.assertEqual(g.player(1).handle.strip(), "ANN")
        # scoreboard lists it as computer-run, still named Alpha
        rows = dropin.standings(g)["rows"]
        one = next(r for r in rows if r["id"] == 1)
        self.assertEqual(one["run_by"], "computer")
        self.assertEqual(one["name"], "Alpha")
        # the owner signs back in and gets it, with the notice; reports were collected (active stayed 1)
        out = session(d, ["", "", "n", "n", "", "q", "y"], user="ANN")
        self.assertIn("The computer has been running your empire", out)
        self.assertIn("yours again", out)
        g = Game.load(d)
        self.assertFalse(g.player(1).autopilot)
        self.assertEqual(g.player(1).handle.strip(), "ANN")
        self.assertIn('you are "Alpha"', out)

    def test_newcomer_may_take_a_lapsed_empire_and_owner_is_told(self):
        d = dropin_game()
        session(d, ["j", "1", "y", "Alpha", "y", "", "Home", "y", "q", "y"], user="ANN")
        maint.run(d, years=3, log=False)
        self.assertTrue(dropin.is_lapsed(Game.load(d), 1))
        out = session(d, ["j", "1", "y", "Beta", "y", "", "B", "y", "q", "y"], user="BOB")
        self.assertIn("Empire #1 (run by the computer) has:", out)
        g = Game.load(d)
        self.assertEqual(g.player(1).handle.strip(), "BOB")
        self.assertFalse(dropin.is_lapsed(g, 1))
        rec = dropin.taken_record(d, "ANN")
        self.assertEqual(rec["empire"], 1)
        self.assertEqual(rec["name"], "Alpha")
        out = session(d, ["", "q"], user="ANN")
        self.assertIn('Your empire, "Alpha" (Empire #1), was taken over', out)
        self.assertIn("Your name and PIN still work", out)
        # ANN did not take another empire
        self.assertEqual(Game.load(d).player(1).handle.strip(), "BOB")

    def test_classic_does_not_lapse(self):
        d = fresh()
        session(d, ["j", "y", "Alpha", "y", "", "Home", "y", "q", "y"], user="ANN")
        maint.run(d, years=5, log=False)
        g = Game.load(d)
        self.assertEqual(g.player(1).active, 1)
        self.assertFalse(g.player(1).autopilot)


class Standings(unittest.TestCase):
    def test_public_fields_only_and_rank_by_planets(self):
        d = dropin_game()
        g = Game.load(d)
        g.owned(3)[0].production = 40   # still 1 planet; ID breaks ties after prod
        g.save()
        data = dropin.standings(g)
        self.assertEqual(data["mode"], "drop-in")
        self.assertEqual(data["difficulty"], "classic")
        self.assertEqual(len(data["rows"]), 4)
        for r in data["rows"]:
            self.assertEqual(set(r), {"id", "name", "run_by", "planets", "production", "status", "rank", "capital"})
            self.assertEqual(r["run_by"], "computer")
            self.assertNotIn("handle", r)
        self.assertEqual([r["id"] for r in data["rows"]], [1, 2, 4, 3])  # 3 last: lower prod
        text = str(data)
        self.assertNotIn("PIN", text)

    def test_classic_open_empires_are_listed(self):
        d = fresh()
        data = dropin.standings(Game.load(d))
        self.assertEqual(data["mode"], "classic")
        self.assertTrue(all(r["run_by"] == "open" for r in data["rows"]))



class ComputerEmpireNames(unittest.TestCase):
    def test_enable_assigns_unique_catalog_names(self):
        d = fresh(players=4)
        g = Game.load(d)
        g.player(1).active = 1
        g.player(1).name = "Cygnus Collective"
        g.save()
        n = dropin.computerize(g, rng=random.Random(4))
        g.save()
        self.assertEqual(n, 3)
        names = [g.player(e).name for e in (2, 3, 4)]
        self.assertEqual(len(set(names)), 3)
        self.assertTrue(all(n in AI_EMPIRE_NAMES and len(n) <= 20 for n in names))
        self.assertNotIn("Cygnus Collective", names)
        self.assertEqual(g.player(1).name, "Cygnus Collective")
        self.assertTrue(all(g.player(e).active == dropin.ROGUE for e in (2, 3, 4)))

    def test_enable_25_player_galaxy_assigns_24_unique_names(self):
        d = fresh(players=25)
        g = Game.load(d)
        g.player(1).active = 1
        g.player(1).name = "Crayon Empire"
        g.save()
        self.assertEqual(dropin.computerize(g, rng=random.Random(8)), 24)
        g.save()
        names = [g.player(e).name for e in range(2, 26)]
        self.assertEqual(len(names), 24)
        self.assertEqual(len(set(n.casefold() for n in names)), 24)
        self.assertTrue(all(len(n) <= 20 for n in names))
        self.assertTrue(all(is_stock_ai_name(n) for n in names))
        self.assertEqual(g.player(1).name, "Crayon Empire")
        self.assertNotIn("crayon empire", {n.casefold() for n in names})

    def test_legacy_rogues_saves_are_still_takeable(self):
        # Existing PLAYER.DAT rows named "Rogues" stay computer-run seats.
        d = dropin_game()
        g = Game.load(d)
        for pl in g.players:
            pl.name = "Rogues"
        g.save()
        cands = dropin.computer_empires(g)
        self.assertEqual(len(cands), 4)
        self.assertTrue(all(c["name"] == "Rogues" for c in cands))
        rows = dropin.standings(g)["rows"]
        self.assertTrue(all(r["run_by"] == "computer" and r["name"] == "Rogues" for r in rows))
        out = session(d, ["j", "1", "y", "Alpha", "y", "", "Home", "y", "q", "y"], user="ANN")
        self.assertIn("Empire #1 (run by the computer) has:", out)
        self.assertIn("Rogues", out)
        g = Game.load(d)
        self.assertEqual((g.player(1).active, g.player(1).name), (1, "Alpha"))
        self.assertTrue(all(g.player(e).active == dropin.ROGUE and g.player(e).name == "Rogues"
                            for e in (2, 3, 4)))

    def test_legacy_rogues_stay_takeable_after_rename(self):
        d = dropin_game()
        g = Game.load(d)
        for pl in g.players:
            pl.name = "Rogues"
        n = rename_legacy_names(g, rng=random.Random(5))
        g.save()
        self.assertEqual(n, 4)
        cands = dropin.computer_empires(g)
        self.assertEqual(len(cands), 4)
        names = [c["name"] for c in cands]
        self.assertEqual(len(set(names)), 4)
        self.assertTrue(all(n in AI_EMPIRE_NAMES for n in names))
        self.assertNotIn("Rogues", names)
        out = session(d, ["j", "1", "y", "Alpha", "y", "", "Home", "y", "q", "y"], user="ANN")
        self.assertIn("Empire #1 (run by the computer) has:", out)
        self.assertIn(g.player(1).name, out)
        g = Game.load(d)
        self.assertEqual((g.player(1).active, g.player(1).name), (1, "Alpha"))
        self.assertTrue(all(g.player(e).active == dropin.ROGUE and g.player(e).name in AI_EMPIRE_NAMES
                            for e in (2, 3, 4)))


if __name__ == "__main__":
    unittest.main()
