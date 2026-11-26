# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 17] difficulty levels for computer-run empires."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from estcon import config, maint
from estcon.state import new_game, Game
from estcon.__main__ import main


def read(path):
    with open(path, "rb") as f:
        return f.read()


def game(level, seed, players=4):
    d = tempfile.mkdtemp(prefix="estcon-ai-")
    new_game(d, players, seed)
    if level:
        config.save(d, difficulty=level)
    maint.close(d, write_rankings=False, log=False)     # every empire is a rogue
    return d


def play_years(d, seed, years):
    conquests, prev = 0, None
    for y in range(years):
        maint.run(d, seed=seed * 100 + y, write_rankings=False, log=False)
        cur = [p.owner for p in Game.load(d).planets]
        if prev:
            conquests += sum(1 for a, b in zip(prev, cur) if a and b and a != b)
        prev = cur
    g = Game.load(d)
    return sum(1 for o in cur if o), sum(p.production for p in g.planets if p.owner), conquests, g


class DifficultyTest(unittest.TestCase):
    def test_default_is_classic_and_byte_identical(self):
        a, b = game(None, 3), game("classic", 3)
        self.assertEqual(config.difficulty(a), "classic")
        for d in (a, b):
            play_years(d, 3, 3)
        for n in sorted(os.listdir(a)):
            if n.endswith(".DAT"):
                self.assertEqual(read(os.path.join(a, n)), read(os.path.join(b, n)), n)

    def test_levels_get_stronger(self):
        worlds, prod, wars = {}, {}, {}
        for level in ("classic", "easy", "normal", "hard"):
            w = p = c = 0
            for seed in (1, 2):
                a, b, k, g = play_years(game(level, seed), seed, 14)
                w, p, c = w + a, p + b, c + k
                for x in g.planets:
                    self.assertGreaterEqual(min(x.armies, x.batteries), 0)
                for f in g.fleets:
                    self.assertTrue(f.tt_loaded <= f.tt + f.tt_loaded and f.total_ships() >= 0)
            worlds[level], prod[level], wars[level] = w, p, c
        # classic only defends home; easy settles a little; normal expands
        self.assertEqual(worlds["classic"], 8)
        self.assertGreater(worlds["easy"], worlds["classic"])
        self.assertGreater(prod["normal"], prod["easy"])
        # only hard goes to war
        self.assertEqual((wars["classic"], wars["easy"], wars["normal"]), (0, 0, 0))
        self.assertGreater(wars["hard"], 0)

    def test_autopilot_attacks_only_declared_enemies(self):
        d = game("hard", 2)
        g = Game.load(d)
        pl = g.player(1)
        pl.active, pl.autopilot, pl.name = 1, 1, "Alpha"
        g.save()
        play_years(d, 2, 3)
        g = Game.load(d)
        self.assertFalse(any(g.player(1).enemy(o) for o in (2, 3, 4)))   # autopilot declares nothing
        self.assertTrue(all(g.player(2).enemy(o) for o in (1, 3, 4)))     # hard rogues do

    def test_command_line(self):
        d = tempfile.mkdtemp()
        out = io.StringIO()
        with redirect_stdout(out):
            main(["new", d, "--difficulty", "normal"])
            main(["config", d])
            main(["config", d, "--difficulty", "hard"])
        self.assertIn("difficulty: normal", out.getvalue())
        self.assertEqual(config.difficulty(d), "hard")
        config.save(d, difficulty="impossible")          # hand-edited nonsense
        self.assertEqual(config.difficulty(d), "classic")
