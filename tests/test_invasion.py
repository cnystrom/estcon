# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Invasion against what the original wrote in run oE1-t1-a (FORMATS.md).
Losses, captured goods and the damage to production are random in the
original, so the test pins those draws to the values that run produced."""
import random
import unittest

from helpers import fresh
from estcon import maint, rules as R
from estcon.formats import BB, CA, TT
from estcon.state import Game

# [OBS oE1-t1-a] the original's RESULTS.DAT lines for this invasion
ATTACKER = [
    'From your 3rd Fleet, located in System(5,15)           Stardate: 27/3000',
    'Invasion mission report: We have successfully invaded and taken planet ',
    '"Janeworld" from "Beta", (Empire #2). The target world was defended by ',
    '4 ground batteries and 10 armies. In the attack, we managed to capture ',
    '29 production point(s) worth of goods. Our force initially contained 6 ',
    'battleships and 15 troop transports carrying 15 armies. In the raid, we ',
    'lost 3 battleships and 5 armies. After the smoke cleared, we had 10 ',
    'armies enforcing control on the planet. We are holding our position and ',
    'are awaiting new orders.',
    '<end of transmission>']
DEFENDER = [
    'From planet "Janeworld" in System(5,15):               Stardate: 27/3000',
    'We have been invaded and conquored by the 3rd Fleet of empire "Alpha", ',
    '(Empire #1). The invading fleet initially contained 6 battleships and ',
    '15 troop transports carrying 15 armies. Before surrendering, we managed ',
    'to destroy 3 battleships and 5 armies. Our defensive force consisted of ',
    '4 ground batteries and 10 armies. When we realized that the battle was ',
    'lost, we tried to destroy anything we thought the aliens could use. We ',
    'estimate that the production of the world is down to 23 point(s) out of ',
    'a possible 100. Unfortunately, the aliens managed to capture 29 ',
    'production point(s) worth of goods. ',
    '<end of transmission>']

# [OBS oG1-t1-a]
NO_LOSS = [
    'From your 3rd Fleet, located in System(5,15)           Stardate: 21/3000',
    'Invasion mission report: We have successfully invaded and taken planet ',
    '"Janeworld" from "Beta", (Empire #2). The target world was defended by ',
    '2 armies. In the attack, we managed to capture 33 production point(s) ',
    'worth of goods. Our force initially contained 1 cruiser and 5 troop ',
    'transports carrying 5 armies. We suffered no losses. After the smoke ',
    'cleared, we had 5 armies enforcing control on the planet. We are ',
    'holding our position and are awaiting new orders.',
    '<end of transmission>']


def setup():
    g = Game.load(fresh(seed=11))
    for e, name in ((1, "Alpha"), (2, "Beta")):
        pl = g.player(e)
        pl.active, pl.name = 1, name
    p = g.planets[g.player(2).home - 1]
    p.x, p.y, p.name = 5, 15, "Janeworld"
    p.owner, p.batteries, p.armies, p.stored = 2, 4, 10, 35.0
    p.production, p.potential = 100.0, 100
    f = g.fleet_by_number(1, 3)
    for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
        setattr(f, k, 0)
    f.bb, f.tt_loaded = 6, 15
    f.x, f.y, f.tx, f.ty, f.tick, f.flag34 = 5, 15, 5, 15, 1.0, 1
    f.mission, f.speed, f.roe = R.INVADE, 4, 10
    return g, p, f


def lines(g, e):
    return [l.text for grp in g.reports(e) for l in grp]


class InvasionTest(unittest.TestCase):
    def test_reports_and_planet_match_the_original(self):
        g, p, f = setup()
        t = maint.Turn(g, random.Random(1))
        t.stardate = 27
        t.pins = dict(inv_ships={BB: 3, TT: 15}, lost_arm=5, got=29.2, production=23.3)
        t.assault(f, p, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        self.assertEqual(lines(g, 1), ATTACKER)
        self.assertEqual(lines(g, 2), DEFENDER)
        # [OBS oE1-t1-a] planet and fleet after the conquest
        self.assertEqual((p.owner, p.armies, p.batteries, p.status), (1, 10, 0, 0))
        self.assertEqual((f.bb, f.tt, f.tt_loaded, f.mission, f.speed), (3, 15, 0, R.NONE, 0))

    def test_invasion_without_losses_uses_the_original_wording(self):
        # [OBS oG1-t1-a] 1 CA + 5 TT / 5 armies against 2 armies, nothing lost
        g, p, f = setup()
        p.batteries, p.armies = 0, 2
        f.bb, f.ca, f.tt_loaded = 0, 1, 5
        t = maint.Turn(g, random.Random(1))
        t.stardate = 21
        t.pins = dict(inv_ships={CA: 1, TT: 5}, lost_arm=0, got=33.0, production=24.0)
        t.assault(f, p, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        self.assertEqual(lines(g, 1), NO_LOSS)
        self.assertIn("We failed to inflict any alien casualties. Our defensive force "
                      "consisted of 2 armies.", " ".join(l.strip() for l in lines(g, 2)))

    def test_invasion_without_pins_takes_or_fails_cleanly(self):
        for seed in range(1, 20):
            g, p, f = setup()
            t = maint.Turn(g, random.Random(seed))
            t.stardate = 27
            t.assault(f, p, t.fleet_who(f), t.where(f.x, f.y, f.tick))
            self.assertIn(p.owner, (1, 2), seed)
            if p.owner == 1:
                self.assertEqual(p.batteries, 0)
                self.assertGreater(p.armies, 0)


if __name__ == "__main__":
    unittest.main()
