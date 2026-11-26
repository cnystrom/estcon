# EC 2.0 - public domain (Unlicense). See LICENSE.
import unittest

from helpers import fresh
from estcon import maint, rules as R
from estcon.formats import DD, CA, BB, TT, ET, SB, ARMY, GB
from estcon.state import Game


def setup_game():
    d = fresh(seed=11)
    g = Game.load(d)
    for e in range(1, 5):
        pl = g.player(e)
        pl.active, pl.tax = 1, 50
    g.save()
    return d


class TurnTest(unittest.TestCase):
    def test_year_and_revenue(self):
        d = setup_game()
        g = maint.run(d, seed=1)
        self.assertEqual(g.year, 3001)
        home = g.planets[g.player(1).home - 1]
        self.assertAlmostEqual(home.stored, 35 + 50)        # [OBS e08]
        self.assertAlmostEqual(home.production, 100.0)

    def test_build_goes_to_stardock(self):
        d = setup_game()
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        home.set_queued(DD, 1)
        home.set_queued(ARMY, 2)
        home.set_queued(GB, 1)
        g.save()
        g = maint.run(d, seed=1)
        home = g.planets[g.player(1).home - 1]
        self.assertEqual(home.stardock(DD), 1)
        self.assertEqual(home.armies, 12)
        self.assertEqual(home.batteries, 5)
        self.assertAlmostEqual(home.stored, 35 - 5 - 4 - 20 + 50)
        self.assertEqual(home.queued(DD), 0)

    def nearest_free(self, g, emp):
        hp = g.planets[g.player(emp).home - 1]
        free = [p for p in g.planets if not p.owner]
        return min(free, key=lambda p: R.distance(hp.x, hp.y, p.x, p.y))

    def test_colonize(self):
        d = setup_game()
        g = Game.load(d)
        target = self.nearest_free(g, 1)
        f = g.fleets_of(1)[0]
        f.mission, f.tx, f.ty, f.speed = R.COLONIZE, target.x, target.y, 3
        g.save()
        for _ in range(8):
            g = maint.run(d, seed=2)
            if g.planet_at(target.x, target.y).owner == 1:
                break
        p = g.planet_at(target.x, target.y)
        self.assertEqual(p.owner, 1)
        self.assertEqual(p.name, "Not Named Yet")
        self.assertEqual(g.player(1).planets, 2)
        self.assertTrue(g.reports(1))
        f = g.fleets_of(1)[0]
        self.assertEqual(f.et, 1)            # ETACs are reusable [DOC]
        self.assertEqual(f.mission, R.NONE)

    def test_colony_grows_toward_potential(self):
        d = setup_game()
        g = Game.load(d)
        target = self.nearest_free(g, 1)
        target.owner, target.production, target.armies, target.status = 1, 1.0, 1, 2
        g.save()
        last = 1.0
        for _ in range(10):
            g = maint.run(d, seed=3)
            p = g.planet_at(target.x, target.y)
            self.assertGreaterEqual(p.production, last)
            self.assertLessEqual(p.production, p.potential)
            last = p.production
        self.assertGreater(last, 5)

    def test_view_fills_database(self):
        d = setup_game()
        g = Game.load(d)
        target = self.nearest_free(g, 1)
        f = g.fleets_of(1)[2]
        f.mission, f.tx, f.ty, f.speed = R.VIEW, target.x, target.y, 6
        g.save()
        for _ in range(5):
            g = maint.run(d, seed=4)
            it = g.intel_for(1, g.planet_no(g.planet_at(target.x, target.y)))
            if it.owner != 0xFF:
                break
        self.assertEqual(it.owner, 0)
        self.assertEqual(it.potential, target.potential)

    def test_merge_and_join(self):
        d = setup_game()
        g = Game.load(d)
        a, b = g.fleets_of(1)[2], g.fleets_of(1)[3]
        b.mission, b.speed = R.JOIN, 6
        b.raw[35:37] = a.number.to_bytes(2, "little")
        g.save()
        g = maint.run(d, seed=5)
        fl = g.fleets_of(1)
        self.assertEqual(len(fl), 3)
        self.assertEqual(sum(f.dd for f in fl), 2)

    def test_invasion_can_capture(self):
        d = setup_game()
        g = Game.load(d)
        g.player(1).set_enemy(2, True)
        target = g.planets[g.player(2).home - 1]
        target.batteries, target.armies = 0, 1
        for f in g.fleets_of(2):            # send the defenders away
            g.delete_fleet(f)
        f = g.fleets_of(1)[0]
        f.ca, f.et, f.bb, f.tt_loaded = 0, 0, 5, 40
        f.max_speed = 4
        f.x, f.y = target.x, target.y
        f.mission, f.tx, f.ty, f.speed = R.INVADE, target.x, target.y, 4
        f.raw[11], f.raw[12] = target.x, target.y
        f.fx = f.fy = 0.4
        g.save()
        g = maint.run(d, seed=6)
        self.assertEqual(g.planet_at(target.x, target.y).owner, 1)

    def test_no_negative_counts(self):
        d = setup_game()
        g = Game.load(d)
        for e in range(1, 5):
            for o in range(1, 5):
                if o != e:
                    g.player(e).set_enemy(o, True)
        # send everyone's fleets to empire 1's home world
        hp = g.planets[g.player(1).home - 1]
        for f in g.fleets:
            if f.owner != 1:
                f.mission, f.tx, f.ty, f.speed = R.MOVE, hp.x, hp.y, f.max_speed
                f.roe = 10
        g.save()
        for _ in range(6):
            g = maint.run(d, seed=8)
        for f in g.fleets:
            for at in ("dd", "ca", "bb", "tt", "tt_loaded", "et", "sc"):
                self.assertGreaterEqual(getattr(f, at), 0)
        for p in g.planets:
            self.assertGreaterEqual(p.stored, 0)


class RulesTest(unittest.TestCase):
    def test_roe(self):
        self.assertFalse(R.will_engage(0, 100, 1, False))
        self.assertTrue(R.will_engage(1, 1, 5, True))
        self.assertFalse(R.will_engage(1, 100, 5, False))
        self.assertTrue(R.will_engage(2, 40, 10, False))
        self.assertFalse(R.will_engage(2, 39, 10, False))
        self.assertTrue(R.will_engage(6, 10, 10, False))
        self.assertTrue(R.will_engage(10, 1, 1000, False))

    def test_missions(self):
        self.assertFalse(R.mission_allowed(R.COLONIZE, {DD: 1}, 0))
        self.assertTrue(R.mission_allowed(R.COLONIZE, {ET: 1}, 0))
        self.assertFalse(R.mission_allowed(R.INVADE, {CA: 1}, 0))
        self.assertTrue(R.mission_allowed(R.BLITZ, {TT: 3}, 3))

    def test_spend_cap(self):
        self.assertEqual(R.spend_cap(100, 35, False), 35)
        self.assertEqual(R.spend_cap(100, 900, False), 100)
        self.assertEqual(R.spend_cap(100, 900, True), 500)

    def test_salvage(self):
        self.assertEqual(R.salvage_value({CA: 2, DD: 1}), 19)


if __name__ == "__main__":
    unittest.main()


class PackingTest(unittest.TestCase):
    def test_new_fleet_is_packed_next_to_its_empire_after_turn(self):
        d = setup_game()
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        f = g.new_fleet(1, home.x, home.y)
        f.dd = 1
        g.save()
        self.assertEqual(Game.load(d).fleet_by_number(1, 5).index, 17)
        g = maint.run(d, seed=1)
        g = Game.load(d)
        f5 = g.fleet_by_number(1, 5)
        self.assertEqual((f5.index, f5.prev, f5.next), (5, 4, 0))
        self.assertEqual((g.player(1).fleet_first, g.player(1).fleet_last), (1, 5))
        self.assertEqual((g.player(2).fleet_first, g.player(2).fleet_last), (6, 9))
        self.assertEqual(f5.flag34, 1)
        for e in range(1, 5):
            self.assertEqual(len(g.fleets_of(e)), 5 if e == 1 else 4)

    def test_setup_slots_hold_start_of_turn_values(self):
        d = setup_game()
        g = Game.load(d)
        g.player(1).total_prod, g.player(1).planets = 116, 2
        g.save()
        g = maint.run(d, seed=1)
        raw = Game.load(d).setup.raw
        self.assertEqual((int.from_bytes(raw[13:15], "little"), raw[63]), (116, 2))


class ReportDeleteTest(unittest.TestCase):
    def test_delete_relinks_both_ways_and_keeps_lines(self):
        # [OBS rd1] three reports, delete the middle one
        g = Game.load(fresh(seed=3))
        for n in range(3):
            g.add_result(1, 0, [f"head {n}", "body", "<end of transmission>"])
        heads = [1, 4, 7]
        g.delete_report(1, heads[1])
        self.assertEqual(len(g.results), 9)
        self.assertEqual(g.results[heads[0] - 1].next, heads[2])
        self.assertEqual(g.results[heads[2] - 1].flag, heads[0])
        self.assertEqual(g.results[heads[2]].flag, heads[1])  # later lines untouched
        self.assertEqual([r[0].text for r in g.reports(1)], ["head 0", "head 2"])
        g.delete_report(1, heads[2])
        self.assertEqual(g.player(1).res_last, heads[0])
        self.assertEqual(g.results[heads[0] - 1].next, 0)
