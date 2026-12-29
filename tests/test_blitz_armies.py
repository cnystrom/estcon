# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Blitz against a world defended only by armies, in classic and improved games.

The original v1.5 maintenance program was rerun on these positions (lab runs
bzA, bzB, bzD, bzE, bzH): with no ground batteries every escort and troop
transport survives a blitz, won or lost, and only the landed armies fight.
A failed blitz there kills all the landed armies and leaves the transports
empty. EC 2.0 used to apply the battery-fire losses of oF1 (4 batteries) to
every blitz, so all escorts and 55-70% of the transports died."""
import random
import shutil
import unittest

from helpers import fresh
from estcon import compat, config, maint, rules as R
from estcon.state import Game


def lines(g, e):
    return [l.text for grp in g.reports(e) for l in grp]


class BlitzArmiesOnlyTest(unittest.TestCase):
    def setUp(self):
        self.dirs = []
        self.original = compat.ORIGINAL
        compat.ORIGINAL = False

    def tearDown(self):
        compat.ORIGINAL = self.original
        for d in self.dirs:
            shutil.rmtree(d, ignore_errors=True)

    def modes(self):
        for mode in ("original", "improved"):
            with self.subTest(mode=mode):
                d = fresh(seed=11)
                self.dirs.append(d)
                config.set_classic_rules(d, mode)
                yield mode, d

    def setup(self, d, armies, bat, bb=0, ca=0, dd=0, tt=0):
        g = Game.load(d)
        for e, name in ((1, "Alpha"), (2, "Beta")):
            pl = g.player(e)
            pl.active, pl.name = 1, name
        p = g.planets[g.player(2).home - 1]
        p.x, p.y, p.name = 5, 15, "Janeworld"
        p.owner, p.batteries, p.armies, p.stored = 2, bat, armies, 35.0
        p.production, p.potential = 100.0, 100
        f = g.fleet_by_number(1, 3)
        for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(f, k, 0)
        f.bb, f.ca, f.dd, f.tt_loaded = bb, ca, dd, tt
        f.x, f.y, f.tx, f.ty, f.tick, f.flag34 = 5, 15, 5, 15, 1.0, 1
        f.mission, f.roe = R.BLITZ, 6
        f.max_speed = f.slowest()
        f.speed = f.max_speed
        for o in list(g.fleets):
            if o is not f and (o.x, o.y) == (5, 15):
                g.delete_fleet(o)
        for b in g.bases:
            if (b.x, b.y) == (5, 15):
                b.owner = 0
        return g, p, f

    def assault(self, g, p, f, seed=1, **pins):
        t = maint.Turn(g, random.Random(seed))
        t.stardate = 27
        t.pins = pins
        t.assault(f, p, t.fleet_who(f), t.where(f.x, f.y, f.tick))

    def test_successful_blitz_keeps_every_ship(self):
        # [OBS bzA] 10 BB, 8 CA, 6 DD, 57 loaded TT against 35 armies, 0 batteries:
        # the original lost no ships in any run; won runs lost 26-37 armies
        for mode, d in self.modes():
            for seed in range(8):
                g, p, f = self.setup(d, 35, 0, bb=10, ca=8, dd=6, tt=57)
                self.assault(g, p, f, seed=seed)
                self.assertEqual(p.owner, 1)
                self.assertEqual((f.bb, f.ca, f.dd, f.tt, f.tt_loaded), (10, 8, 6, 57, 0))
                self.assertTrue(15 <= p.armies <= 45, p.armies)
                text = " ".join(lines(g, 1))
                self.assertIn("successfully blitzed", text)
                self.assertNotIn("inside their transport", text)
                raid = " ".join(text.split()).split("In the raid, we lost ")[1]
                self.assertTrue(raid.split(" After")[0].endswith("armies."), raid)
                self.assertNotIn("transport", raid.split(" After")[0])
                self.assertNotIn("0 ground batteries", text)

    def test_smaller_blitz_keeps_escorts_and_transports(self):
        # [OBS bzB] 2 CA + 30 TT against 10 armies: original lost 3-7 armies, no ships
        for mode, d in self.modes():
            for seed in range(6):
                g, p, f = self.setup(d, 10, 0, ca=2, tt=30)
                self.assault(g, p, f, seed=seed)
                self.assertEqual(p.owner, 1)
                self.assertEqual((f.ca, f.tt), (2, 30))
                self.assertTrue(18 <= p.armies <= 27, p.armies)

    def test_failed_blitz_loses_the_landed_armies_not_the_ships(self):
        # [OBS bzD] 2 BB + 20 TT against 40 armies: failed every time, all 20
        # armies lost, ships intact, transports empty, ROE 0
        for mode, d in self.modes():
            g, p, f = self.setup(d, 40, 0, bb=2, tt=20)
            self.assault(g, p, f, seed=3, def_lost=3)
            self.assertEqual((p.owner, p.armies), (2, 37))
            self.assertEqual((f.bb, f.tt, f.tt_loaded, f.mission, f.roe), (2, 20, 0, R.NONE, 0))
            att = " ".join(l.strip() for l in lines(g, 1))
            self.assertIn("Our blitz attempt was defeated. We failed to take planet", att)
            self.assertIn("In the raid, we lost 20 armies.", att)
            self.assertIn("3 armies, 1% of the factories and 2% of the stored goods", att)
            dfn = " ".join(l.strip() for l in lines(g, 2))
            self.assertIn("We managed to destroy 20 armies.", dfn)

    def test_blitz_against_batteries_is_unchanged(self):
        # [OBS oF1] 2 CA + 30 TT against 4 batteries and 10 armies: escorts lost
        for mode, d in self.modes():
            g, p, f = self.setup(d, 10, 4, ca=2, tt=30)
            self.assault(g, p, f, seed=2)
            self.assertEqual(f.ca, 0)
            self.assertLess(f.tt, 30)
            self.assertIn("ground batter", " ".join(lines(g, 1)))


if __name__ == "__main__":
    unittest.main()
