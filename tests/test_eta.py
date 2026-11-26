# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 4, done] the order screen's ETA follows the turn's own
movement rules, so it names the year the fleet really arrives."""
import math
import unittest

from helpers import fresh, session, JOIN
from estcon import compat, maint, rules as R
from estcon.state import Game


def joined():
    d = fresh(seed=11)
    session(d, JOIN + ["q", "y"])
    return d


class EtaTest(unittest.TestCase):
    def target(self, g, f):
        """An empty sector in the fleet's row where the straight-line
        estimate is too short (leaving the home system takes time)."""
        for tx in range(1, g.size + 1):
            if tx == f.x or g.planet_at(tx, f.y) is not None:
                continue
            line = max(1, math.ceil(R.distance(f.x, f.y, tx, f.y) / f.max_speed - 1e-9))
            real = maint.travel_years(g, f, R.MOVE, tx, f.y, 0)
            if real != line:
                return tx, line, real
        self.fail("no such sector")

    def test_eta_is_the_real_arrival_year(self):
        d = joined()
        g = Game.load(d)
        f = g.fleet_by_number(1, 1)
        tx, line, real = self.target(g, f)
        out = session(d, ["", "f", "o", "1", "1", str(tx), str(f.y), "", "y", "", "q", "q", "y"])
        word = "year" if real == 1 else "years"
        self.assertIn(f"time would be {real} {word}. ETA would be year {g.year + real} A.D.", out)
        for year in range(1, real + 1):
            f2 = Game.load(d).fleet_by_number(1, 1)
            self.assertNotEqual((f2.x, f2.y), (tx, f.y), f"arrived early, turn {year}")
            maint.run(d, seed=1)
        f2 = Game.load(d).fleet_by_number(1, 1)
        self.assertEqual((f2.x, f2.y), (tx, f.y))

    def test_lab_switch_gives_the_straight_line_estimate(self):
        d = joined()
        g = Game.load(d)
        f = g.fleet_by_number(1, 1)
        tx, line, real = self.target(g, f)
        compat.ORIGINAL = True
        try:
            out = session(d, ["", "f", "e", "1", str(tx), str(f.y), "", "q", "q", "y"])
        finally:
            compat.ORIGINAL = False
        word = "year" if line == 1 else "years"
        self.assertIn(f"time would be {line} {word}.", out)
