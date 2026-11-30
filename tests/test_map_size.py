"""Optional map_size is independent of empire count; classic games stay unchanged."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from estcon.state import (
    GALAXY_SIZES, Game, GRID, default_galaxy_size, min_galaxy_for,
    new_game, resolve_galaxy_size,
)


class MapSizeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ec-map-")
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_classic_four_empire_game_is_unchanged(self):
        path = self.dir / "classic"
        g = new_game(str(path), players=4, seed=1)
        self.assertEqual(g.size, 18)
        self.assertEqual(g.nplayers, 4)
        self.assertEqual(g.conquest.raw[3], 1)
        self.assertEqual(g.conquest.raw[3:10], bytes([1] * 7))
        again = Game.load(str(path))
        self.assertEqual(again.size, 18)

    def test_four_empires_can_use_a_36_galaxy(self):
        path = self.dir / "wide"
        g = new_game(str(path), players=4, seed=1, size=36)
        self.assertEqual(g.size, 36)
        self.assertEqual(g.nplayers, 4)
        self.assertEqual(g.conquest.raw[3], 36)
        self.assertTrue(any(p.x > 18 or p.y > 18 for p in g.planets))
        self.assertEqual(len(g.players), 4)
        again = Game.load(str(path))
        self.assertEqual(again.size, 36)

    def test_six_empires_on_27_map(self):
        path = self.dir / "six"
        g = new_game(str(path), players=6, seed=2, map_size=27)
        self.assertEqual((g.nplayers, g.size), (6, 27))
        self.assertEqual(len(g.players), 6)
        self.assertEqual(len(g.planets), 5 * 6)
        self.assertEqual(Game.load(str(path)).size, 27)

    def test_defaults_and_validation(self):
        self.assertEqual(min_galaxy_for(25), 17)
        self.assertEqual(default_galaxy_size(4), 18)
        self.assertEqual(default_galaxy_size(6), 27)
        self.assertEqual(resolve_galaxy_size(4, None), 18)
        self.assertEqual(resolve_galaxy_size(4, 36), 36)
        with self.assertRaises(ValueError):
            resolve_galaxy_size(1)
        with self.assertRaises(ValueError):
            resolve_galaxy_size(26)
        with self.assertRaises(ValueError):
            resolve_galaxy_size(4, 20)
        self.assertEqual(set(GALAXY_SIZES), {18, 27, 36, 45})
        self.assertEqual(GRID[9], 27)
