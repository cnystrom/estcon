# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Scouting, salvage, peaceful contacts, autopilot and rogue empires against
what the original wrote in the t- and u-series (FORMATS.md)."""
import random
import unittest

from helpers import fresh, ec2
from estcon import maint, rules as R
from estcon.formats import DD, CA, SC, ARMY
from estcon.state import Game

# [OBS tA-t1]
SCOUT_OWNED = [
    'From your 1st Fleet, located in Sector(5,15)            Stardate: 5/3000',
    'Scouting mission report: We are in extended orbit around planet ',
    '"Janeworld" and have compiled the following data:',
    '  Owned by: "Beta", (Empire #2)',
    '  Potential production: 100 points',
    '  Estimated present production: 100 points',
    '  Estimated amount of stored goods: 85 points',
    '  Number of armies: 10',
    '  Number of ground batteries: 4',
    "Scanning the planet's stardock, we detected 3 destroyers, 2 cruisers ",
    'and 1 scout. ',
    '<end of transmission>',
]
# [OBS tA-t1]
SCOUT_UNOWNED = [
    'From your 2nd Fleet, located in Sector(13,12)           Stardate: 5/3000',
    'Scouting mission report: We are in extended orbit around the world in ',
    'System(13,12). The world is unowned but has a potential value of 71 ',
    'points.',
    '<end of transmission>',
]
# [OBS tA-t1]
SCOUT_SECTOR = [
    'From your 3rd Fleet, located in Sector(9,13)            Stardate: 5/3000',
    'Scouting mission report: We have arrived at our destination and are ',
    'beginning to scout this sector.',
    '<end of transmission>',
]
# [OBS tA-t1]
PEACE_IDENT = [
    'From your 4th Fleet, located in Sector(9,13)           Stardate: 48/3000',
    'We have located and identified the alien fleet in Sector(9,13). It is ',
    'the 3rd Fleet of "Alpha", (Empire #1). Their fleet contains 1 small ',
    'vessel(s) of unknown type. Ignoring alien fleet...',
    '<end of transmission>',
]
# [OBS tB-t2]
ROE_AVOID = [
    'From your 3rd Fleet, located in Sector(9,13)            Stardate: 8/3001',
    'Scouting mission report: We have located and identified the alien fleet ',
    'in Sector(9,13). It is the 4th Fleet of "Beta", (Empire #2). Their ',
    'fleet contains 1 small vessel(s) of unknown type. In accordance to our ',
    'ROE, we are avoiding this enemy fleet...',
    '<end of transmission>',
]
# [OBS uS1-t1]
SALVAGE_ARMIES = [
    'From your 2nd Fleet, located in System(13,13)          Stardate: 27/3000',
    'Salvage mission report: We have arrived at planet "Homeworld" in ',
    'System(13,13) and have begun salvaging our fleet.  We estimate that our ',
    'fleet will yield 29 production point(s). In addition, we have ',
    "transfered the 2 armies we were transporting to the planet's surface.",
    '<end of transmission>',
]
# [OBS tC-t1]
SALVAGE_ABORT = [
    'From your 4th Fleet, located in Sector(12,12)           Stardate: 1/3000',
    'Salvage mission report: Since we no longer own the world in ',
    'System(13,12), we are aborting our salvage mission. Until ordered ',
    'otherwise, we are going to seek to safety of a friendly controlled ',
    'world. Our new destination is planet "Homeworld" in System(13,13).',
    '<end of transmission>',
]
# [OBS uT1-t1]
BASE_NOTE = [
    'From your 1st Fleet, located in System(5,15)           Stardate: 38/3000',
    'Scouting mission report: We have located and identified the alien ',
    'starbase in System(5,15). It is Starbase 1 of "Beta", (Empire #2). ',
    'Ignoring alien base.',
    '<end of transmission>',
]

# [OBS uU1-t1]
EMPTY_DOCK_TAIL = [
    '  Number of ground batteries: 4',
    "  The planet's stardock appears to be empty.",
    '<end of transmission>',
]
# [OBS uU1-t1]
BASE_AVOID = [
    'From your 1st Fleet, located in System(5,15)           Stardate: 16/3000',
    'Scouting mission report: We have located and identified the alien ',
    'starbase in System(5,15). It is Starbase 1 of "Beta", (Empire #2). ',
    'Avoiding enemy base.',
    '<end of transmission>',
]


def setup(enemies=False):
    g = Game.load(fresh(seed=11))
    for e, name in ((1, "Alpha"), (2, "Beta")):
        pl = g.player(e)
        pl.active, pl.name = 1, name
        pl.set_enemy(3 - e, enemies)
    h1 = g.planets[g.player(1).home - 1]
    h1.x, h1.y, h1.name = 13, 13, "Homeworld"
    h2 = g.planets[g.player(2).home - 1]
    h2.x, h2.y, h2.name = 5, 15, "Janeworld"
    raw = next(p for p in g.planets if not p.owner)
    raw.x, raw.y, raw.potential = 13, 12, 71
    for p in (h1, h2):
        p.production, p.stored, p.armies, p.batteries = 100.0, 85.0, 10, 4
    return g, h1, h2, raw


def fleet(g, e, n, x, y, tick=0.0, mission=R.NONE, tx=None, ty=None, roe=6, **ships):
    f = g.fleet_by_number(e, n)
    for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
        setattr(f, k, ships.get(k, 0))
    f.max_speed = f.slowest()
    f.x, f.y, f.fx, f.fy, f.tick = x, y, 0.5, 0.5, tick
    f.mission, f.roe, f.speed = mission, roe, 0
    f.tx, f.ty = (x if tx is None else tx), (y if ty is None else ty)
    return f


def lines(g, e):
    return [l.text for grp in g.reports(e) for l in grp]


def turn(g, sd):
    t = maint.Turn(g, random.Random(1))
    t.stardate = sd
    return t


class ScoutTest(unittest.TestCase):
    def test_scouting_an_owned_world(self):
        g, h1, h2, raw = setup()
        for u, n in ((DD, 3), (CA, 2), (SC, 1)):
            h2.set_stardock(u, n)
        f = fleet(g, 1, 1, 5, 15, mission=R.SCOUT_SYSTEM, sc=1)
        t = turn(g, 5)
        t.scout(f, h2, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        self.assertEqual(lines(g, 1), SCOUT_OWNED)
        it = g.intel_for(1, g.planet_no(h2))
        self.assertEqual((it.owner, it.armies, it.batteries, it.stored), (2, 10, 4, 85))
        self.assertEqual(it.raw[33:35], bytes(2))      # no view stamp
        self.assertEqual((f.mission, f.speed), (R.SCOUT_SYSTEM, 0))

    def test_scouting_an_unowned_world_and_a_sector(self):
        g, h1, h2, raw = setup()
        f = fleet(g, 1, 2, 13, 12, mission=R.SCOUT_SYSTEM, sc=1)
        t = turn(g, 5)
        t.scout(f, raw, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        self.assertEqual(lines(g, 1), SCOUT_UNOWNED)
        f3 = fleet(g, 1, 3, 9, 13, mission=R.SCOUT_SECTOR, sc=1)
        t.arrive(f3)
        self.assertEqual(lines(g, 1)[len(SCOUT_UNOWNED):], SCOUT_SECTOR)

    def test_peaceful_contact_is_ignored(self):
        g, h1, h2, raw = setup()
        a = fleet(g, 2, 4, 9, 13, dd=1)
        b = fleet(g, 1, 3, 9, 13, mission=R.SCOUT_SECTOR, sc=1)
        turn(g, 48).battle(a, b)
        self.assertEqual(lines(g, 2)[-len(PEACE_IDENT):], PEACE_IDENT)
        self.assertEqual((a.dd, b.sc), (1, 1))

    def test_roe_avoidance_at_war(self):
        g, h1, h2, raw = setup(enemies=True)
        g.conquest.year = 3001
        a = fleet(g, 1, 3, 9, 13, mission=R.SCOUT_SECTOR, roe=0, sc=1)
        b = fleet(g, 2, 4, 9, 13, dd=1)
        turn(g, 8).battle(a, b)
        self.assertEqual(lines(g, 1)[-len(ROE_AVOID):], ec2(ROE_AVOID))
        self.assertEqual((a.sc, b.dd), (1, 1))

    def test_starbase_of_a_neutral_is_ignored(self):
        g, h1, h2, raw = setup()
        b = g.new_base(2, h2)
        f = fleet(g, 1, 1, 5, 15, tick=1.0, mission=R.SCOUT_SYSTEM, sc=1)
        turn(g, 38).base_note(f, b)
        self.assertEqual(lines(g, 1), BASE_NOTE)

    def test_empty_stardock_is_one_more_data_line(self):
        g, h1, h2, raw = setup(enemies=True)
        f = fleet(g, 1, 1, 5, 15, tick=1.0, mission=R.SCOUT_SYSTEM, sc=1)
        t = turn(g, 18)
        t.scout(f, h2, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        self.assertEqual(lines(g, 1)[-3:], EMPTY_DOCK_TAIL)

    def test_enemy_starbase_is_avoided_by_an_unarmed_fleet(self):
        g, h1, h2, raw = setup(enemies=True)
        b = g.new_base(2, h2)
        f = fleet(g, 1, 1, 5, 15, tick=1.0, mission=R.SCOUT_SYSTEM, roe=0, sc=1)
        turn(g, 16).base_note(f, b)
        self.assertEqual(lines(g, 1), BASE_AVOID)


class SalvageTest(unittest.TestCase):
    def test_salvage_pays_half_of_each_ship_and_lands_the_armies(self):
        g, h1, h2, raw = setup()
        f = fleet(g, 1, 2, 13, 13, tick=1.0, mission=R.SALVAGE, bb=1, tt_loaded=2)
        t = turn(g, 27)
        t.salvage(f, h1, t.fleet_who(f), t.where(13, 13))
        self.assertEqual(lines(g, 1), ec2(SALVAGE_ARMIES))
        self.assertEqual((h1.stored, h1.armies), (85.0 + 29, 12))
        self.assertIsNone(g.fleet_by_number(1, 2))
        self.assertEqual(R.salvage_value({DD: 1, CA: 1, SC: 1, R.ET: 1, R.TT: 1}), 32)

    def test_salvage_at_a_world_we_do_not_own_turns_back(self):
        g, h1, h2, raw = setup()
        f = fleet(g, 1, 4, 12, 12, mission=R.SALVAGE, tx=13, ty=12, dd=1)
        f.speed = 6
        self.assertTrue(turn(g, 1).salvage_abort(f))
        self.assertEqual(lines(g, 1), ec2(SALVAGE_ABORT))
        self.assertEqual((f.mission, f.tx, f.ty), (R.SALVAGE, 13, 13))


class ComputerPlayTest(unittest.TestCase):
    def test_autopilot_taxes_merges_and_builds(self):
        # [OBS tE-t1] tax 65, the guarding fleets merge, the one with orders keeps them
        g, h1, h2, raw = setup()
        g.player(1).autopilot = 1
        for n in (1, 2, 4):
            fleet(g, 1, n, 13, 13, tick=1.0, mission=R.GUARD_WORLD, ca=1)
        mover = fleet(g, 1, 3, 13, 13, tick=1.0, mission=R.MOVE, tx=16, ty=13, dd=1)
        mover.speed = 6
        t = turn(g, 0)
        t.pins = {"auto": {1: {ARMY: 17}}}
        t.autopilot()
        f1 = g.fleet_by_number(1, 1)
        self.assertEqual((g.player(1).tax, f1.ca, f1.mission, f1.roe), (65, 3, R.GUARD_WORLD, 6))
        self.assertIsNone(g.fleet_by_number(1, 2))
        self.assertEqual(mover.mission, R.MOVE)
        self.assertEqual(h1.queued(ARMY), 17)

    def test_rogue_commissions_its_starbase_and_guards_it_at_roe_10(self):
        # [OBS tF-t4] the docked starbase is commissioned, the fleet guards it
        g, h1, h2, raw = setup()
        g.player(1).active = maint.Turn.ROGUE
        h1.set_stardock(R.SB, 1)
        f1 = fleet(g, 1, 1, 13, 13, tick=1.0, mission=R.GUARD_WORLD, dd=2)
        t = turn(g, 0)
        t.pins = {"auto": {1: {}}}
        t.autopilot()
        b = g.base_at(13, 13, 1)
        self.assertIsNotNone(b)
        self.assertEqual((b.raw[0], f1.mission, f1.raw[35], f1.roe), (1, R.GUARD_SB, b.number, 10))

    def test_unpinned_builds_stay_within_the_store(self):
        g, h1, h2, raw = setup()
        for seed in range(20):
            t = maint.Turn(g, random.Random(seed))
            want = t.auto_builds(h1, False)
            self.assertLessEqual(sum(R.UNIT_COST[u] * n for u, n in want.items()), 85)
            self.assertEqual(want.get(R.SB), 1)

    def test_close_makes_unclaimed_empires_rogues(self):
        # [OBS tF-t1] ECMAINT /C
        d = fresh(seed=11)
        g0 = Game.load(d)
        g0.player(1).active = 1
        g0.save()
        g = maint.close(d, write_rankings=False)
        self.assertEqual([pl.active for pl in g.players], [1, 255, 255, 255])
        from estcon.ai import AI_EMPIRE_NAMES
        names = [g.player(e).name for e in (2, 3, 4)]
        self.assertEqual(len(set(names)), 3)
        self.assertTrue(all(n in AI_EMPIRE_NAMES and len(n) <= 20 for n in names))
        self.assertNotIn(g.player(1).name, names)
        p = g.planets[g.player(2).home - 1]
        self.assertEqual(g.intel_for(2, g.planet_no(p)).year, g.year - 1)


if __name__ == "__main__":
    unittest.main()


class OrderScreenTest(unittest.TestCase):
    """[OBS uS1 screens] the salvage order asks no coordinates."""

    def test_salvage_order_goes_to_the_nearest_own_world(self):
        from helpers import session, JOIN
        d = fresh(seed=11)
        session(d, JOIN + ["q", "y"])
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        f = g.fleet_by_number(1, 4)
        f.x, f.y = home.x + 1, home.y
        for k in ("bb", "ca", "dd", "tt", "et"):
            setattr(f, k, 0)
        f.sc, f.roe = 1, 6
        g.save()
        out = session(d, ["", "f", "o", "4", "15", "99", "", "y", "", "q", "q", "y"])
        self.assertIn(f"NEW ORDERS:  SALVAGE Fleet at System ({home.x},{home.y})", out)
        self.assertIn('Invalid Input - "99" is not a response.', out)
        self.assertNotIn("Enter destination", out.split("corresponding to the mission")[-1].split("NEW ORDERS")[0])
        f = Game.load(d).fleet_by_number(1, 4)
        # [OBS uT1] an unarmed fleet given orders is set to ROE 0
        self.assertEqual((f.mission, f.tx, f.ty, f.roe), (R.SALVAGE, home.x, home.y, 0))
