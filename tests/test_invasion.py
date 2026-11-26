# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Invasion against what the original wrote in run oE1-t1-a (FORMATS.md).
Losses, captured goods and the damage to production are random in the
original, so the test pins those draws to the values that run produced."""
import random
import unittest

from helpers import ec2, fresh
from estcon import compat, maint, rules as R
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


# [OBS oH1-t1-a]
GROUND_FAIL = [
    'From your 3rd Fleet, located in System(5,15)           Stardate: 21/3000',
    'Invasion mission report: Our invasion attempt was defeated. We failed ',
    'to take planet "Janeworld" from "Beta", (Empire #2). The target world ',
    'was defended by 40 armies. We managed to destroy 2 armies, 2% of the ',
    'factories and 8% of the stored goods (production points). Our force ',
    'initially contained 2 cruisers and 5 troop transports carrying 5 ',
    'armies. In the raid, we lost 5 armies. We are holding our position and ',
    'are awaiting new orders.',
    '<end of transmission>',
]
# [OBS oH1-t1-a]
GROUND_FAIL_DEF = [
    'From planet "Janeworld" in System(5,15):               Stardate: 21/3000',
    'We have just repelled an invasion attempt by the 3rd Fleet of empire ',
    '"Alpha", (Empire #1). The invading fleet initially contained 2 cruisers ',
    'and 5 troop transports carrying 5 armies. We managed to destroy 5 ',
    'armies. Our defensive force consisted of 40 armies. In the attack, we ',
    'lost 2 armies, 2% of the factories and 8% of the stored goods ',
    '(production points). ',
    '<end of transmission>',
]
# [OBS oI1-t1-a]
BATTERY_FAIL = [
    'From your 3rd Fleet, located in System(5,15)           Stardate: 21/3000',
    'Invasion mission report: Our invasion attempt was defeated. We failed ',
    'to take planet "Janeworld" from "Beta", (Empire #2). The target world ',
    'was defended by 10 ground batteries and 10 armies. We were unable to ',
    'inflict any noticeable damage or casualties. Our force initially ',
    'contained 1 destroyer and 5 troop transports carrying 5 armies. In the ',
    'raid, we lost 1 destroyer. We are holding our position and are awaiting ',
    'new orders.',
    '<end of transmission>',
]
# [OBS oK1-t1-a]
BLITZ_FAIL = [
    'From your Fleet Command Center:                        Stardate: 21/3000',
    'We have lost all contact with the 3rd Fleet shortly after it began its ',
    'blitz attempt against planet "Janeworld" in System(5,15), owned by ',
    '"Beta", (Empire #2). According to the fleet\'s last report, the target ',
    'world was defended by 4 ground batteries and 40 armies. We have been ',
    'unable to confirm any alien casualties. Records show that the 3rd Fleet ',
    'was composed of 5 troop transports carrying 5 armies, with all hands ',
    'presumed lost.',
    '<end of transmission>',
]
# [OBS oK1-t1-a]
BLITZ_FAIL_DEF = [
    'From planet "Janeworld" in System(5,15):               Stardate: 21/3000',
    'We have just repelled a blitz attack by the 3rd Fleet of empire ',
    '"Alpha", (Empire #1). The blitzing fleet initially contained 5 troop ',
    'transports carrying 5 armies. The attackers were totally destroyed. Our ',
    'defensive force consisted of 4 ground batteries and 40 armies. In the ',
    'attack, we lost none of the factories and no stored goods worth ',
    'mentioning. ',
    '<end of transmission>',
]

# EC 2.0 [IMPROVEMENTS 15, done]: the fleet's real fate
BLITZ_FAIL_EC2 = [
    'From your 3rd Fleet, located in System(5,15)           Stardate: 21/3000',
    'Blitz mission report: Our blitz attempt against planet "Janeworld" in ',
    'System(5,15), owned by "Beta", (Empire #2), has failed. The target ',
    'world was defended by 4 ground batteries and 40 armies. We were unable ',
    'to inflict any casualties. Our fleet of 5 troop transports carrying 5 ',
    'armies pulled back without losses, with the armies still aboard. Our ',
    'ROE is now 0.',
    '<end of transmission>',
]
BLITZ_FAIL_DEF_EC2 = [
    'From planet "Janeworld" in System(5,15):               Stardate: 21/3000',
    'We have just repelled a blitz attack by the 3rd Fleet of empire ',
    '"Alpha", (Empire #1). The blitzing fleet contained 5 troop transports ',
    'carrying 5 armies. Our defensive force consisted of 4 ground batteries ',
    'and 40 armies. In the attack, we lost none of the factories and no ',
    'stored goods worth mentioning. ',
    '<end of transmission>',
]
# EC 2.0 [IMPROVEMENTS 13, done]; the damage numbers as in oD1-t2-a
BOMBARD_EC2 = [
    'From your 3rd Fleet, located in System(5,15)           Stardate: 21/3000',
    'Bombardment mission report: We have bombarded planet "Janeworld" in ',
    'System(5,15), owned by "Beta", (Empire #2). The target world was ',
    'defended by 4 ground batteries and 10 armies. We destroyed 1 army, 1% ',
    'of the factories and 15% of the stored goods (production points). Our ',
    'fleet of 5 cruisers suffered no losses.',
    '<end of transmission>',
]
BOMBARD_DEF_EC2 = [
    'From planet "Janeworld" in System(5,15):               Stardate: 21/3000',
    'We have been bombarded by the 3rd Fleet of empire "Alpha", (Empire #1). ',
    'The bombarding fleet contained 5 cruisers. Our defensive force ',
    'consisted of 4 ground batteries and 10 armies. In the attack, we lost 1 ',
    'army, 1% of the factories and 15% of the stored goods (production ',
    'points). ',
    '<end of transmission>',
]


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
        self.assertEqual(lines(g, 2), ec2(DEFENDER))   # original wording, spelling fixed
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

    def run_assault(self, g, p, f, sd=21, **pins):
        t = maint.Turn(g, random.Random(1))
        t.stardate = sd
        t.pins = pins
        t.assault(f, p, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        return t

    def test_invasion_beaten_on_the_ground(self):
        # [OBS oH1-t1-a] 2 CA + 5 TT/5 armies against 40 armies
        g, p, f = setup()
        p.batteries, p.armies, p.stored = 0, 40, 85.0
        f.bb, f.ca, f.tt_loaded = 0, 2, 5
        self.run_assault(g, p, f, inv_ships={CA: 2, TT: 5}, lost_arm=5, def_lost=2,
                         production=97.9, stored_pct=8)
        self.assertEqual(lines(g, 1), GROUND_FAIL)
        self.assertEqual(lines(g, 2), GROUND_FAIL_DEF)
        self.assertEqual((p.owner, p.armies), (2, 38))
        self.assertEqual(round(p.stored, 1), 78.2)
        self.assertEqual((f.ca, f.tt, f.tt_loaded, f.mission, f.roe), (2, 5, 0, R.NONE, 10))

    def test_invasion_stopped_by_the_batteries(self):
        # [OBS oI1-t1-a] 1 DD + 5 TT/5 armies against 10 batteries
        g, p, f = setup()
        p.batteries, p.armies = 10, 10
        f.bb, f.dd, f.tt_loaded = 0, 1, 5
        self.run_assault(g, p, f, inv_ships={TT: 5})
        self.assertEqual(lines(g, 1), BATTERY_FAIL)
        self.assertEqual((p.owner, p.batteries, p.armies), (2, 10, 10))
        self.assertEqual((f.dd, f.tt_loaded, f.mission, f.roe), (0, 5, R.NONE, 0))

    def failed_blitz(self):
        # [OBS oK1-t1-a] 5 TT/5 armies against 4 batteries and 40 armies
        g, p, f = setup()
        p.armies = 40
        f.bb, f.tt_loaded, f.mission = 0, 5, R.BLITZ
        self.run_assault(g, p, f, tt_lost=5, inside=0, lost_arm=5)
        self.assertEqual((f.tt_loaded, f.mission, f.roe), (5, R.BLITZ, 0))
        return g

    def test_failed_blitz_reports_the_fleet_intact(self):
        g = self.failed_blitz()
        self.assertEqual(lines(g, 1), BLITZ_FAIL_EC2)
        self.assertEqual(lines(g, 2), BLITZ_FAIL_DEF_EC2)

    def test_failed_blitz_v15_text_for_the_lab(self):
        # the original reported the fleet lost with all hands (lab only)
        compat.ORIGINAL = True
        try:
            g = self.failed_blitz()
        finally:
            compat.ORIGINAL = False
        self.assertEqual(lines(g, 1), BLITZ_FAIL)
        self.assertEqual(lines(g, 2), BLITZ_FAIL_DEF)

    def test_bombardment_reports_the_fleet_intact(self):
        g, p, f = setup()
        f.bb, f.tt_loaded, f.ca, f.mission = 0, 0, 5, R.BOMBARD
        self.run_assault(g, p, f, production=98.7)
        self.assertEqual(lines(g, 1), BOMBARD_EC2)
        self.assertEqual(lines(g, 2), BOMBARD_DEF_EC2)
        self.assertEqual((f.ca, f.mission, p.armies), (5, R.BOMBARD, 9))
        self.assertNotIn("all hands", " ".join(lines(g, 1)))

    def test_conquest_intel_byte_32(self):
        # [OBS oJ1, oN1] old owner's number in the old owner's record; the
        # conqueror's is 255 unless it wiped out an old-owner fleet there
        for killed, want in ((False, 255), (True, 2)):
            g, p, f = setup()
            p.batteries, p.armies = 0, 2
            f.bb, f.ca, f.tt_loaded = 0, 2, 5
            t = self.run_assault(g, p, f, inv_ships={CA: 2, TT: 5}, lost_arm=0,
                                 got=30.0, production=30.0)
            if killed:
                t.kills.add((1, 2, p.x, p.y))
            for e, old, pl in t.conquests:
                it = g.intel_for(e, g.planet_no(pl))
                it.raw[32] = old if (e, old, pl.x, pl.y) in t.kills else 255
            no = g.planet_no(p)
            self.assertEqual((g.intel_for(1, no).raw[32], g.intel_for(2, no).raw[32]), (want, 2))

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
