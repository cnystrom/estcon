# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Starbase sightings and battles against what the original wrote in the
s-series (FORMATS.md). Timing and outcome are random in the original, so
the tests pin them to the observed runs."""
import random
import unittest

from helpers import fresh
from estcon import maint, rules as R
from estcon.formats import BB, DD
from estcon.state import Game

# [OBS sA-t2]
SB_SPOT = [
    'From Starbase 1, located in System(5,15)                Stardate: 2/3000',
    'We have located and identified an alien fleet in System(5,15). It is ',
    'the 3rd Fleet of "Alpha", (Empire #1). Their fleet contains 10 small ',
    'vessel(s) of unknown type. We are alerting all fleets in the area.',
    '<end of transmission>',
]
# [OBS sA-t2]
SB_FLEET_LOST = [
    'From your Fleet Command Center:                        Stardate: 47/3000',
    'We lost all contact with the 3rd Fleet shortly after it intercepted ',
    'Starbase 1 of "Beta", (Empire #2) in System(5,15). Records show the 3rd ',
    'Fleet was composed of 10 destroyers. The flight recorder had no record ',
    'of alien ships destroyed. ',
    '<end of transmission>',
]
# [OBS sA-t2]
SB_WON = [
    'From Starbase 1, located in System(5,15)               Stardate: 47/3000',
    'We were attacked by the 3rd Fleet of "Alpha", (Empire #1) in ',
    'System(5,15). Alien force contained 10 destroyers. The aliens were ',
    'completely destroyed. Luckily, we suffered no losses. ',
    '<end of transmission>',
]
# [OBS sC-t2]
SB_DESTROYED = [
    'From your Fleet Command Center:                         Stardate: 5/3000',
    'We lost all contact with Starbase 1 shortly after it was attacked by ',
    'the 3rd Fleet of "Alpha", (Empire #1) in System(5,15). According to a ',
    'burnt flight recorder we recovered, the alien force initially contained ',
    '6 battleships. The flight recorder recorded alien ship casualties of 1 ',
    'battleship. ',
    '<end of transmission>',
]
# [OBS sC-t2]
FLEET_WON = [
    'From your 3rd Fleet, located in System(5,15)            Stardate: 5/3000',
    'We successfully intercepted Starbase 1 of "Beta", (Empire #2). We had 6 ',
    'battleships. The aliens were completely destroyed. We lost 1 ',
    'battleship. ',
    '<end of transmission>',
]


def setup(**ships):
    g = Game.load(fresh(seed=11))
    for e, name in ((1, "Alpha"), (2, "Beta")):
        pl = g.player(e)
        pl.active, pl.name = 1, name
        pl.set_enemy(3 - e, True)
    p = g.planets[g.player(2).home - 1]
    p.x, p.y, p.name = 5, 15, "Janeworld"
    base = g.new_base(2, p)
    f = g.fleet_by_number(1, 3)
    for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
        setattr(f, k, ships.get(k, 0))
    f.max_speed = f.slowest()
    f.x, f.y, f.fx, f.fy, f.tick, f.flag34 = 5, 15, 0.5, 0.5, 1.0, 1
    f.mission, f.speed, f.roe = R.NONE, 0, 10
    return g, base, f


def lines(g, e):
    return [l.text for grp in g.reports(e) for l in grp]


class Pinned(maint.Turn):
    left, destroyed = {}, False

    def base_fight(self, ships):
        ships.update(self.left)
        return 0 if self.destroyed else 1


class StarbaseTest(unittest.TestCase):
    def test_base_beats_ten_destroyers(self):
        # [OBS sA-t2] sighting at stardate 2, attack at 47
        g, base, f = setup(dd=10)
        t = Pinned(g, random.Random(1))
        t.left = {DD: 0}
        t.stardate = 2
        t.base_spot(base, f)
        t.stardate = 47
        t.base_battle(f, base)
        self.assertEqual(lines(g, 2), SB_SPOT + SB_WON)
        self.assertEqual(lines(g, 1)[-len(SB_FLEET_LOST):], SB_FLEET_LOST)
        self.assertIsNone(g.fleet_by_number(1, 3))
        self.assertEqual(base.owner, 2)

    def test_battleships_destroy_the_base(self):
        # [OBS sC-t2] 6 BB lose 1 and the base is gone; BASES.DAT is packed
        g, base, f = setup(bb=6)
        t = Pinned(g, random.Random(1))
        t.left, t.destroyed = {BB: 5}, True
        t.stardate = 5
        t.base_battle(f, base)
        self.assertEqual(lines(g, 1)[-len(FLEET_WON):], FLEET_WON)
        self.assertEqual(lines(g, 2), SB_DESTROYED)
        g.compact_bases()
        self.assertEqual((len(g.bases), g.player(2).base_first, g.player(2).base_last), (0, 0, 0))

    def test_unpinned_battles_have_a_winner(self):
        for seed in range(10):
            g, base, f = setup(dd=10)
            t = maint.Turn(g, random.Random(seed))
            t.stardate = 1
            t.base_battle(f, base)
            self.assertTrue(base.owner == 0 or g.fleet_by_number(1, 3) is None)


if __name__ == "__main__":
    unittest.main()
