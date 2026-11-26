# EC 2.0 - public domain (Unlicense). See LICENSE.
import os
import unittest

from helpers import fresh
from estcon import real48
from estcon.formats import Planet, Player, Fleet, Intel, read_records
from estcon.state import Game, galaxy_map


class Real48Test(unittest.TestCase):
    def test_known_values(self):
        # [OBS] 100.0 and 35.0 as the original writes them
        self.assertEqual(real48.encode(100.0).hex(), "870000000048")
        self.assertEqual(real48.decode(bytes.fromhex("86000000000c")), 35.0)
        self.assertEqual(real48.encode(0.5).hex(), "800000000000")
        self.assertEqual(real48.encode(0.0), bytes(6))

    def test_round_trip(self):
        for x in (1.0, 4.052, 9.715, 1234.5, -2.25, 0.001, 65535.0):
            self.assertAlmostEqual(real48.decode(real48.encode(x)), x, places=9)


class NewGameTest(unittest.TestCase):
    def setUp(self):
        self.d = fresh()
        self.g = Game.load(self.d)

    def test_file_sizes(self):
        sizes = {"PLANETS.DAT": 97 * 20, "PLAYER.DAT": 110 * 4, "FLEETS.DAT": 54 * 16,
                 "DATABASE.DAT": 100 * 80, "SETUP.DAT": 522, "CONQUEST.DAT": 10,
                 "MESSAGES.DAT": 0, "RESULTS.DAT": 0, "BASES.DAT": 0, "IPBM.DAT": 0}
        for f, n in sizes.items():
            self.assertEqual(os.path.getsize(os.path.join(self.d, f)), n, f)

    def test_start_position(self):
        g = self.g
        self.assertEqual(g.year, 3000)
        homes = [p for p in g.planets if p.owner]
        self.assertEqual(len(homes), 4)
        for p in homes:
            self.assertEqual((p.potential, p.production, p.stored), (100, 100.0, 35.0))
            self.assertEqual((p.armies, p.batteries), (10, 4))
        # planets are stored sorted by row then column
        keys = [(p.y, p.x) for p in g.planets]
        self.assertEqual(keys, sorted(keys))
        for e in range(1, 5):
            fl = g.fleets_of(e)
            self.assertEqual(len(fl), 4)
            self.assertEqual([(f.ca, f.et, f.dd) for f in fl], [(1, 1, 0), (1, 1, 0), (0, 0, 1), (0, 0, 1)])
            self.assertTrue(all(f.roe == 6 and f.mission == 5 for f in fl))

    def test_round_trip_is_byte_exact(self):
        before = {f: open(os.path.join(self.d, f), "rb").read() for f in os.listdir(self.d)}
        self.g.save()
        for f, b in before.items():
            self.assertEqual(open(os.path.join(self.d, f), "rb").read(), b, f)

    def test_galaxy_map(self):
        m = galaxy_map(self.g).split("\r\n")
        self.assertEqual(m[0], " -|" + "---|" * 18)
        self.assertTrue(m[1].startswith("18|"))
        stars = sum(r.count("*") for r in m)
        self.assertEqual(stars, 20)

    def test_unknown_bytes_survive(self):
        p = self.g.planets[0]
        p.raw[95] = 0x5A
        self.g.save()
        g2 = Game.load(self.d)
        self.assertEqual(g2.planets[0].raw[95], 0x5A)


if __name__ == "__main__":
    unittest.main()
