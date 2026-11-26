# EC 2.0 - public domain (Unlicense). See LICENSE.
"""A whole local game: join, orders, four turns, load/save round trips."""
import filecmp
import os
import shutil
import tempfile
import unittest

from helpers import fresh, session, JOIN
from estcon import maint, rules as R
from estcon.formats import DD
from estcon.state import Game


def roundtrip_ok(d):
    c = tempfile.mkdtemp(prefix="estcon-rt-")
    shutil.rmtree(c)
    shutil.copytree(d, c)
    Game.load(c).save()
    return all(filecmp.cmp(os.path.join(d, f), os.path.join(c, f), shallow=False)
               for f in os.listdir(d) if f.endswith(".DAT"))


class FullGameTest(unittest.TestCase):
    def test_four_turns(self):
        d = fresh(seed=11)
        session(d, JOIN + ["q", "y"])
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        near = sorted(((R.distance(home.x, home.y, p.x, p.y), i) for i, p in
                       enumerate(g.planets) if not p.owner))
        tgt = g.planets[near[0][1]]
        session(d, ["", "p;b;s;1;2;0", "q", "q",
                    "f", "o", "1", "12", str(tgt.x), str(tgt.y), "", "y", "", "q", "q", "y"])
        self.assertTrue(roundtrip_ok(d))
        maint.run(d, seed=1)
        session(d, ["n", "n", "", "Colony", "y", "", "p", "c", "f", "1", "2", "0", "", "",
                    "q", "q", "q", "y"] + ["q", "y"] * 3)
        for s in (2, 3, 4):
            maint.run(d, seed=s)
            self.assertTrue(roundtrip_ok(d))
        g = Game.load(d)
        self.assertEqual(g.year, 3004)
        self.assertEqual(g.player(1).planets, 2)
        self.assertEqual(tgt.x, [p for p in g.owned(1) if p.name == "Colony"][0].x)
        self.assertEqual(g.fleet_by_number(1, 5).dd, 2)
        self.assertGreater(g.player(1).total_prod, 100)
        self.assertTrue(os.path.exists(os.path.join(d, "RANKINGS.TXT")))
