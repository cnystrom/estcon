# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Fleet combat against what the original wrote in the c-series (FORMATS.md).
Contact time, attacker and losses are random in the original, so the exact
report test pins those draws to the values of run cC-t1."""
import unittest

from helpers import fresh
from estcon import maint, rules as R
from estcon.formats import CA, DD
from estcon.state import Game

# [OBS cC-t1] the original's RESULTS.DAT lines for this outcome
ATTACKER_LOST = [
    'From your 3rd Fleet, located in System(9,13)           Stardate: 10/3000',
    'Sensor contact shows an alien fleet in System(9,13) traveling at ',
    'sublight speed. Closing to check it out...',
    '<end of transmission>',
    'From your 3rd Fleet, located in System(9,13)           Stardate: 10/3000',
    'We have located and identified the alien fleet in System(9,13). It is ',
    'the 3rd Fleet of "Alpha", (Empire #1). Their fleet contains 3 medium ',
    'vessel(s) of unknown type. Accelerating to engage the enemy...',
    '<end of transmission>',
    'From your Fleet Command Center:                        Stardate: 10/3000',
    'We lost all contact with the 3rd Fleet shortly after it intercepted the ',
    '3rd Fleet of "Alpha", (Empire #1) in System(9,13). Records show the 3rd ',
    'Fleet was composed of 9 destroyers. According to a burnt flight ',
    'recorder we recovered, the alien force initially contained 3 cruisers. ',
    'The flight recorder recorded alien ship casualties of 2 cruisers. ',
    '<end of transmission>']
DEFENDER_WON = [
    'From your 3rd Fleet, located in System(9,13)           Stardate: 10/3000',
    'We were attacked by the 3rd Fleet of "Beta", (Empire #2) in ',
    'System(9,13). Our force contained 3 cruisers. Alien force contained 9 ',
    'destroyers. The aliens were completely destroyed. We lost 2 cruisers. ',
    '<end of transmission>']


def two_fleets(enemies=True, contact=None):
    d = fresh(seed=11)
    g = Game.load(d)
    for e, name in ((1, "Alpha"), (2, "Beta")):
        pl = g.player(e)
        pl.active, pl.name = 1, name
    if enemies:
        g.player(1).set_enemy(2, True)
        g.player(2).set_enemy(1, True)
    for e, ships in ((1, dict(ca=3)), (2, dict(dd=9))):
        f = g.fleet_by_number(e, 3)
        for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(f, k, ships.get(k, 0))
        f.max_speed = f.slowest()
        f.x, f.y, f.fx, f.fy, f.tick = 9, 13, 0.5, 0.5, 1.0
        f.mission, f.speed, f.roe, f.flag34 = R.NONE, 0, 10, 0
    g.save()
    return d


def lines(g, e):
    return [l.text for grp in g.reports(e) for l in grp]


class CombatTest(unittest.TestCase):
    def test_reports_match_the_original_byte_for_byte(self):
        class Pinned(maint.Turn):
            def encounters(self):
                if self.stardate == 10:
                    self.battle(self.g.fleet_by_number(2, 3), self.g.fleet_by_number(1, 3))

            def fight(self, a, b, sa, sb):
                sa[DD], sb[CA] = 0, 1

        d = two_fleets()
        g = maint.run(d, seed=1, turn_cls=Pinned)
        self.assertEqual(lines(g, 2), ATTACKER_LOST)
        self.assertEqual(lines(g, 1), DEFENDER_WON)
        # [OBS c-series] byte 0 of every line is the report's line count
        self.assertEqual([r.kind for r in g.results], [4] * 4 + [5] * 5 + [7] * 7 + [5] * 5)
        self.assertIsNone(g.fleet_by_number(2, 3))
        f = g.fleet_by_number(1, 3)
        self.assertEqual((f.ca, f.flag34), (1, 1))   # [OBS cC-t1] idle at depth 1.0

    def test_no_combat_without_a_declared_enemy(self):
        # [OBS cI] not enemies: no fight; [OBS tA] when they meet, each side
        # reports the other once a year and ignores it
        class Always(maint.Turn):
            P_CONTACT = 1.0
        g = maint.run(two_fleets(enemies=False), seed=1, turn_cls=Always)
        self.assertEqual((g.fleet_by_number(1, 3).ca, g.fleet_by_number(2, 3).dd), (3, 9))
        for e in (1, 2):
            text = " ".join(lines(g, e))
            self.assertEqual(text.count("Closing to check it out..."), 1)
            self.assertIn("Ignoring alien fleet...", text)
            self.assertNotIn("Accelerating", text)

    def test_enemies_fight_to_the_end_at_roe_10(self):
        # [OBS cA, cC] at ROE 10 one side is always wiped out
        for seed in range(1, 15):
            class Always(maint.Turn):
                P_CONTACT = 1.0
            g = maint.run(two_fleets(), seed=seed, turn_cls=Always)
            a, b = g.fleet_by_number(1, 3), g.fleet_by_number(2, 3)
            self.assertTrue((a is None) != (b is None), seed)
            texts = [l for e in (1, 2) for l in lines(g, e)]
            self.assertTrue(any("Stardate: 1/3000" in t for t in texts))

    def test_guard_fleet_without_warships_or_worlds_aborts(self):
        # [OBS oG1-t2-a] the found guard fleet lost its cruiser, kept its
        # ETAC, and its empire had no world left to run to
        d = two_fleets()
        g = Game.load(d)
        for p in g.owned(2):
            p.owner = 0
        b = g.fleet_by_number(2, 3)
        b.dd, b.ca, b.et, b.mission, b.roe = 0, 1, 1, R.GUARD_WORLD, 6
        b.max_speed = b.slowest()
        b.tx, b.ty = b.x, b.y
        g.save()

        class Pinned(maint.Turn):
            def encounters(self):
                if self.stardate == 30:
                    self.battle(self.g.fleet_by_number(1, 3), self.g.fleet_by_number(2, 3))

            def fight(self, a, b, sa, sb):
                sa[CA], sb[CA] = 1, 0

        g = maint.run(d, seed=1, turn_cls=Pinned)
        f = g.fleet_by_number(2, 3)
        self.assertEqual((f.ca, f.et, f.mission, f.roe), (0, 1, R.NONE, 0))
        text = " ".join(l.strip() for l in lines(g, 2))
        self.assertIn("we were forced to scatter. However, we were able to destroy 2 cruisers.", text)
        self.assertIn("Since we have lost all of our warships in combat, we must abort our "
                      "mission of guarding/blockading the world in Sector(9,13).", text)


if __name__ == "__main__":
    unittest.main()
