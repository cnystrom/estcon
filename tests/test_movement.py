# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Movement against values the original wrote (m1-m5, e11, e25, e31 in
FORMATS.md). Byte strings are the Real48 values stored in FLEETS.DAT."""
import unittest

from helpers import fresh
from estcon import maint, rules as R
from estcon.real48 import encode
from estcon.state import Game


def rtexts(g, e=1):
    return [" ".join(l.text for l in grp) for grp in g.reports(e)]


def hx(v):
    return encode(v).hex()


def setup():
    d = fresh(seed=11)
    g = Game.load(d)
    for e in range(1, 5):
        g.player(e).active = 1
    g.save()
    return d, g


def place(g, f, x, y, mission, tx, ty, speed, into=0):
    f.x, f.y, f.fx, f.fy, f.tick = x, y, 0.5, 0.5, 1.0
    f.mission, f.tx, f.ty, f.speed, f.flag34 = mission, tx, ty, speed, into


def arena(g, worlds=()):
    """Clear the 9..18 square (the observed runs used sector 13,13 as the
    start, and Real48 rounding depends on the absolute position), then put
    unowned worlds at the given sectors."""
    free = ((x, y) for y in range(1, g.size + 1) for x in range(1, g.size + 1)
            if not (8 <= x <= 19 and 8 <= y <= 19) and g.planet_at(x, y) is None)
    for p in g.planets:
        if 8 <= p.x <= 19 and 8 <= p.y <= 19:
            p.x, p.y = next(free)
    out = []
    for (x, y) in worlds:
        p = next(p for p in g.planets if not p.owner and p not in out)
        p.x, p.y = x, y
        out.append(p)
    return out


def empty_sector(g):
    arena(g)
    return 13, 13


class MovementTest(unittest.TestCase):
    def test_axis_move_arrives_on_the_observed_stardate(self):
        # [OBS e31] speed 6, three sectors east: arrives at stardate 31,
        # fx 7d00a2d8891d; speed 3, two sectors: stardate 44, fx 7c0096d8891d
        d, g = setup()
        x, y = empty_sector(g)
        f3, f1 = g.fleet_by_number(1, 3), g.fleet_by_number(1, 1)
        place(g, f3, x, y, R.MOVE, x + 3, y, 6)
        place(g, f1, x, y, R.MOVE, x + 2, y, 3)
        g.save()
        g = maint.run(d, seed=1)
        f3, f1 = g.fleet_by_number(1, 3), g.fleet_by_number(1, 1)
        self.assertEqual((f3.x, hx(f3.fx), hx(f3.tick), f3.mission, f3.speed),
                         (x + 3, "7d00a2d8891d", "000000000000", R.NONE, 0))
        self.assertEqual((f1.x, hx(f1.fx)), (x + 2, "7c0096d8891d"))
        texts = rtexts(g)
        self.assertTrue(any("Stardate: 31/3000" in t for t in texts))
        self.assertTrue(any("Stardate: 44/3000" in t for t in texts))

    def test_diagonal_position_after_one_year(self):
        # [OBS e31 f2] speed 3 toward (x-3, y-3): x-1, fx = fy = 7d80beccb02f
        d, g = setup()
        x, y = empty_sector(g)
        place(g, g.fleet_by_number(1, 2), x, y, R.MOVE, x - 3, y - 3, 3)
        g.save()
        f = maint.run(d, seed=1).fleet_by_number(1, 2)
        self.assertEqual((f.x, f.y, hx(f.fx), hx(f.fy), f.mission),
                         (x - 1, y - 1, "7d80beccb02f", "7d80beccb02f", R.MOVE))

    def test_speed_one_fleet_spends_the_year_leaving_orbit(self):
        # [OBS m4-t1 f1] depth 1.0 - 52 * (1/52) in Real48 = 5b0000000040
        d, g = setup()
        x, y = empty_sector(g)
        place(g, g.fleet_by_number(1, 1), x, y, R.MOVE, x + 2, y, 1)
        g.save()
        f = maint.run(d, seed=1).fleet_by_number(1, 1)
        self.assertEqual((f.x, hx(f.fx), hx(f.tick)), (x, "800000000000", "5b0000000040"))

    def into_system(self, into):
        d, g = setup()
        p, = arena(g, [(13, 12)])
        place(g, g.fleet_by_number(1, 2), p.x, p.y + 1, R.MOVE, p.x, p.y, 3, into)
        g.save()
        return d, p

    def test_move_into_system(self):
        # [OBS m4] one sector at speed 3: at the centre with depth
        # 80b9ffffff7f after year 1, in orbit (exactly 1.0) at stardate 1 of
        # year 2, with a "located in System" report and view intel
        d, p = self.into_system(1)
        g = maint.run(d, seed=1)
        f = g.fleet_by_number(1, 2)
        self.assertEqual((f.x, f.y, hx(f.fx), hx(f.tick), f.mission), (p.x, p.y, "800000000000", "80b9ffffff7f", R.MOVE))
        p = g.planet_at(13, 12)
        it = g.intel_for(1, g.planet_no(p))
        self.assertEqual((it.potential, it.year), (p.potential, 3000))
        g = maint.run(d, seed=1)
        f = g.fleet_by_number(1, 2)
        self.assertEqual((hx(f.tick), f.mission, f.speed, f.flag34), ("810000000000", R.NONE, 0, 1))
        self.assertTrue(any(f"located in System({p.x},{p.y})" in t and "Stardate: 1/3001" in t
                            for t in rtexts(g)))

    def test_move_to_a_system_sector_but_stay_outside(self):
        # [OBS m5 f2] "n" to the into-system question: stops on entering the
        # sector, out in deep space, reported as "located in Sector"
        d, p = self.into_system(0)
        g = maint.run(d, seed=1)
        f = g.fleet_by_number(1, 2)
        self.assertEqual((f.x, f.y, f.mission, hx(f.tick)), (p.x, p.y, R.NONE, "000000000000"))
        self.assertTrue(any(f"located in Sector({p.x},{p.y})" in r for r in rtexts(g)))

    def test_view_backs_out_of_the_system(self):
        # [OBS e11] view one sector away at speed 6: view report at 26, then
        # a move order to deep space at full speed and a move report 9
        # stardates later (35), depth 0
        d, g = setup()
        p, = arena(g, [(13, 12)])
        f = g.fleet_by_number(1, 3)
        place(g, f, p.x, p.y + 1, R.VIEW, p.x, p.y, 6, 1)
        g.save()
        g = maint.run(d, seed=1)
        f = g.fleet_by_number(1, 3)
        self.assertEqual((f.x, f.y, f.mission, f.flag34, hx(f.tick)), (p.x, p.y, R.NONE, 0, "000000000000"))
        texts = rtexts(g)
        self.assertTrue(any("Viewing" in t and "Stardate: 26/3000" in t for t in texts))
        self.assertTrue(any(f"located in Sector({p.x},{p.y})" in t and "Stardate: 35/3000" in t for t in texts))


if __name__ == "__main__":
    unittest.main()
