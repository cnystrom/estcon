# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 17] difficulty levels for computer-run empires."""
import io
import os
import random
import tempfile
import unittest
from contextlib import redirect_stdout

from estcon import config, maint
from estcon.ai import (AI_EMPIRE_NAMES, LEGACY_AI_NAME, is_stock_ai_name,
                       pick_ai_empire_names, rename_legacy_names)
from estcon.state import new_game, Game
from estcon.__main__ import main


def read(path):
    with open(path, "rb") as f:
        return f.read()


def game(level, seed, players=4, strategy="militant"):
    d = tempfile.mkdtemp(prefix="estcon-ai-")
    new_game(d, players, seed)
    if level:
        config.save(d, difficulty=level)
    # Seed the name shuffle so two games closed with the same seed stay
    # byte-identical (PLAYER.DAT stores the computer empire names).
    maint.close(d, write_rankings=False, log=False, rng=random.Random(seed))
    if strategy:
        # pin every computer empire's strategy (test_ai_strategies covers the rest)
        config.save(d, ai_strategies={str(e): strategy for e in range(1, players + 1)},
                    ai_strategy_switch_chance=0.0)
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
        # classic and easy never go to war; hard does (and, with a
        # warlike strategy, normal may)
        self.assertEqual((wars["classic"], wars["easy"]), (0, 0))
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


class AIEmpireNames(unittest.TestCase):
    def test_catalog_fits_the_player_name_field(self):
        self.assertEqual(len(AI_EMPIRE_NAMES), 20)
        self.assertEqual(len(set(AI_EMPIRE_NAMES)), 20)
        self.assertTrue(all(1 <= len(n) <= 20 for n in AI_EMPIRE_NAMES))

    def test_pick_skips_used_names_case_insensitively(self):
        used = ["stellar concord", "IRON SYNDICATE", "Alpha"]
        names = pick_ai_empire_names(5, used_names=used, rng=random.Random(1))
        self.assertEqual(len(names), 5)
        self.assertEqual(len(set(n.casefold() for n in names)), 5)
        self.assertTrue(all(n in AI_EMPIRE_NAMES and len(n) <= 20 for n in names))
        taken = {u.casefold() for u in used}
        self.assertTrue(all(n.casefold() not in taken for n in names))

    def test_twenty_four_names_are_unique_and_fit(self):
        names = pick_ai_empire_names(24, rng=random.Random(2))
        self.assertEqual(len(names), 24)
        self.assertEqual(len(set(n.casefold() for n in names)), 24)
        self.assertTrue(all(len(n) <= 20 for n in names))
        self.assertEqual(sum(n in AI_EMPIRE_NAMES for n in names), 20)
        self.assertEqual(sum(n.endswith(" II") for n in names), 4)
        self.assertTrue(all(is_stock_ai_name(n) for n in names))
        self.assertTrue(is_stock_ai_name(LEGACY_AI_NAME))
        self.assertFalse(is_stock_ai_name("Crayon Empire"))
        self.assertFalse(is_stock_ai_name("Alpha"))

    def test_close_assigns_unique_catalog_names_avoiding_humans(self):
        d = tempfile.mkdtemp(prefix="estcon-ai-")
        new_game(d, 4, 11)
        g = Game.load(d)
        g.player(1).active = 1
        g.player(1).name = "Stellar Concord"   # already uses a catalog name
        g.save()
        g = maint.close(d, write_rankings=False, log=False, rng=random.Random(3))
        names = [g.player(e).name for e in (2, 3, 4)]
        self.assertEqual(len(set(n.casefold() for n in names)), 3)
        self.assertTrue(all(n in AI_EMPIRE_NAMES and len(n) <= 20 for n in names))
        self.assertNotIn("Stellar Concord", names)
        self.assertEqual(g.player(1).name, "Stellar Concord")

    def test_close_25_player_galaxy_assigns_24_unique_names(self):
        d = tempfile.mkdtemp(prefix="estcon-ai-")
        new_game(d, 25, 5)
        g = Game.load(d)
        g.player(1).active = 1
        g.player(1).name = "Crayon Empire"
        g.save()
        g = maint.close(d, write_rankings=False, log=False, rng=random.Random(9))
        names = [g.player(e).name for e in range(2, 26)]
        self.assertEqual(g.player(1).name, "Crayon Empire")
        self.assertEqual(len(names), 24)
        self.assertEqual(len(set(n.casefold() for n in names)), 24)
        self.assertTrue(all(len(n) <= 20 for n in names))
        self.assertTrue(all(is_stock_ai_name(n) for n in names))
        self.assertNotIn("crayon empire", {n.casefold() for n in names})
        self.assertEqual([pl.active for pl in g.players], [1] + [255] * 24)

    def test_rename_legacy_names_only_touches_rogue_seats(self):
        d = tempfile.mkdtemp(prefix="estcon-ai-")
        new_game(d, 9, 1)
        g = Game.load(d)
        g.player(1).active, g.player(1).name = 1, "Crayon Empire"
        g.player(3).active, g.player(3).name = 1, "Graxis"
        g.player(2).active, g.player(2).name = 255, "Rogues"
        g.player(4).active, g.player(4).name = 255, "Stellar Concord"
        g.player(5).active, g.player(5).name = 1, "Rogues"   # a player chose that name
        g.player(6).active, g.player(6).name = 1, "Old Kingdom"
        g.player(6).autopilot = 1                            # lapsed, keep the human name
        for e in (7, 8, 9):
            g.player(e).active, g.player(e).name = 255, "Rogues"
        year, planets, prod = g.year, g.player(1).planets, g.player(1).total_prod
        fleets = [(f.number, f.x, f.y, f.total_ships()) for f in g.fleets]
        n = rename_legacy_names(g, rng=random.Random(11))
        self.assertEqual(n, 4)   # 2, 7, 8, 9
        self.assertEqual(g.player(1).name, "Crayon Empire")
        self.assertEqual(g.player(3).name, "Graxis")
        self.assertEqual(g.player(4).name, "Stellar Concord")
        self.assertEqual(g.player(5).name, "Rogues")
        self.assertEqual(g.player(6).name, "Old Kingdom")
        self.assertEqual(g.player(6).autopilot, 1)
        names = [g.player(e).name for e in (2, 7, 8, 9)]
        self.assertEqual(len(set(n.casefold() for n in names)), 4)
        self.assertTrue(all(n in AI_EMPIRE_NAMES and len(n) <= 20 for n in names))
        taken = {"crayon empire", "graxis", "stellar concord", "rogues", "old kingdom"}
        self.assertTrue(all(n.casefold() not in taken for n in names))
        self.assertEqual(g.year, year)
        self.assertEqual((g.player(1).planets, g.player(1).total_prod), (planets, prod))
        self.assertEqual(
            [(f.number, f.x, f.y, f.total_ships()) for f in g.fleets], fleets)
        self.assertEqual(rename_legacy_names(g, rng=random.Random(12)), 0)

    def test_maint_renames_legacy_rogues_and_is_replayable(self):
        d = tempfile.mkdtemp(prefix="estcon-ai-")
        new_game(d, 4, 1)
        config.save(d, mode="drop-in", difficulty="easy")
        g = Game.load(d)
        g.player(1).active, g.player(1).name = 1, "Crayon Empire"
        for e in (2, 3, 4):
            g.player(e).active, g.player(e).name = 255, "Rogues"
        g.save()
        g = maint.run(d, seed=21, log=False, write_rankings=False)
        self.assertEqual(g.player(1).name, "Crayon Empire")
        names = [g.player(e).name for e in (2, 3, 4)]
        self.assertTrue(all(n in AI_EMPIRE_NAMES for n in names))
        self.assertEqual(len(set(names)), 3)
        # The same seed assigns the same names (turn log replay).
        d2 = tempfile.mkdtemp(prefix="estcon-ai-")
        new_game(d2, 4, 1)
        config.save(d2, mode="drop-in", difficulty="easy")
        g2 = Game.load(d2)
        g2.player(1).active, g2.player(1).name = 1, "Crayon Empire"
        for e in (2, 3, 4):
            g2.player(e).active, g2.player(e).name = 255, "Rogues"
        g2.save()
        g2 = maint.run(d2, seed=21, log=False, write_rankings=False)
        self.assertEqual([g2.player(e).name for e in (2, 3, 4)], names)


if __name__ == "__main__":
    unittest.main()
