# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 17] hidden per-empire strategies for computer empires."""
import io
import json
import os
import random
import tempfile
import unittest
from contextlib import redirect_stdout

from helpers import session

from estcon import ai, config, dropin, maint
from estcon import rules as R
from estcon.formats import BB, CA, DD, SC, ET, GB, ARMY, SB
from estcon.state import new_game, Game, fill_intel
from estcon.__main__ import main


def read(path):
    with open(path, "rb") as f:
        return f.read()


def closed(seed=4, players=4, level="normal", **cfg):
    d = tempfile.mkdtemp(prefix="estcon-strat-")
    new_game(d, players, seed)
    config.save(d, difficulty=level, **cfg)
    maint.close(d, write_rankings=False, log=False, rng=random.Random(seed))
    return d


def planner(d, e, strategy, level="normal", rogue=True):
    g = Game.load(d)
    t = maint.Turn(g, random.Random(1))
    home = g.planets[g.player(e).home - 1]
    return ai.Planner(t, e, home, level, rogue, strategy), g, home


def know_everything(g, e):
    for pno, p in enumerate(g.planets, 1):
        fill_intel(g, g.intel_for(e, pno), p, full=True, year=g.year)


def warships(want):
    return {u: want.get(u, 0) for u in (DD, CA, BB, SC)}


class Catalog(unittest.TestCase):
    def test_ten_strategies(self):
        self.assertEqual(len(ai.AI_STRATEGIES), 10)
        self.assertEqual(set(ai.AI_STRATEGIES), set(ai.STRATEGIES))
        self.assertEqual(set(ai.AI_STRATEGIES), {
            "peaceful", "isolationist", "expansionist", "militant", "dreadnought",
            "swarm", "fortress", "combined_arms", "raider", "opportunist"})
        # each strategy differs from plain play somewhere
        for k, s in ai.STRATEGIES.items():
            self.assertEqual(s.name, k)
            self.assertNotEqual(s, ai.Strategy(name=k), k)

    def test_deal_is_a_deck(self):
        dealt = ai.deal_strategies(range(1, 11), random.Random(3))
        self.assertEqual(sorted(dealt.values()), sorted(ai.AI_STRATEGIES))
        self.assertEqual(ai.deal_strategies(range(1, 11), random.Random(3)), dealt)
        self.assertNotEqual(ai.deal_strategies(range(1, 11), random.Random(4)), dealt)


class Assignment(unittest.TestCase):
    def test_close_deals_and_stores_in_cfg(self):
        d = tempfile.mkdtemp(prefix="estcon-strat-")
        new_game(d, 9, 2)
        g = Game.load(d)
        g.player(1).active, g.player(1).name = 1, "Crayon Empire"
        g.save()
        maint.close(d, write_rankings=False, log=False, rng=random.Random(2))
        with open(os.path.join(d, config.FILENAME), encoding="utf-8") as fh:
            raw = json.load(fh)
        self.assertEqual(sorted(raw["ai_strategies"]), [str(e) for e in range(2, 10)])
        self.assertEqual(raw["ai_strategy_switch_chance"], 0.02)
        st = ai.strategies(d)
        self.assertEqual(sorted(st), list(range(2, 10)))
        self.assertEqual(len(set(st.values())), 8)          # a deck: no repeats
        self.assertTrue(all(k in ai.AI_STRATEGIES for k in st.values()))
        # round trip through config.save keeps them
        config.save(d, difficulty="hard")
        self.assertEqual(ai.strategies(d), st)
        # same seed, same deal
        d2 = tempfile.mkdtemp(prefix="estcon-strat-")
        new_game(d2, 9, 2)
        g = Game.load(d2)
        g.player(1).active, g.player(1).name = 1, "Crayon Empire"
        g.save()
        maint.close(d2, write_rankings=False, log=False, rng=random.Random(2))
        self.assertEqual(ai.strategies(d2), st)

    def test_switch_chance_kept_if_set(self):
        d = closed(ai_strategy_switch_chance=0.0)
        self.assertEqual(ai.switch_chance(d), 0.0)

    def test_dropin_computerize_and_claim(self):
        d = tempfile.mkdtemp(prefix="estcon-strat-")
        new_game(d, 4, 5)
        dropin.set_mode(d, dropin.DROPIN)
        self.assertEqual(sorted(ai.strategies(d)), [1, 2, 3, 4])
        g = Game.load(d)
        dropin.claim(g, 3, "NEWBIE", "Newcomers")
        g.save()
        self.assertEqual(sorted(ai.strategies(d)), [1, 2, 4])

    def test_older_game_gets_strategies_lazily(self):
        d = closed(seed=6)
        raw = config.load(d)
        for k in ("ai_strategies", "ai_strategy_since", "ai_strategy_switch_chance"):
            raw.pop(k)
        with open(os.path.join(d, config.FILENAME), "w", encoding="utf-8") as fh:
            json.dump(raw, fh)
        dats = {n: read(os.path.join(d, n)) for n in os.listdir(d) if n.endswith(".DAT")}
        self.assertEqual(ai.strategies(d), {})
        maint.run(d, seed=1, write_rankings=False, log=False)
        st = ai.strategies(d)
        self.assertEqual(sorted(st), [1, 2, 3, 4])
        self.assertEqual(ai.switch_chance(d), 0.02)
        self.assertTrue(dats)   # .DAT files keep their format: Game still loads
        Game.load(d)
        # and keeps them on the next turn
        maint.run(d, seed=2, write_rankings=False, log=False)
        self.assertEqual(ai.strategies(d), st)

    def test_turnlog_snapshot_keeps_cfg_so_replay_matches(self):
        from estcon import turnlog
        d = closed(seed=8, ai_strategy_switch_chance=1.0)
        for y in range(7):
            maint.run(d, seed=40 + y, write_rankings=False)
        year = Game.load(d).year - 1
        ok, bad = turnlog.replay(d, year)
        self.assertTrue(ok, bad)


class Pivot(unittest.TestCase):
    def cfg(self, chance):
        d = tempfile.mkdtemp(prefix="estcon-strat-")
        ai.assign_strategies(d, [2, 3, 4], fixed={2: "peaceful", 3: "militant", 4: "swarm"},
                             year=3000)
        config.save(d, ai_strategy_switch_chance=chance)
        return d

    def test_never_with_zero_chance(self):
        d = self.cfg(0.0)
        rng = random.Random(1)
        for y in range(3000, 3060):
            st = ai.turn_strategies(d, [2, 3, 4], y, rng)
        self.assertEqual(st, {2: "peaceful", 3: "militant", 4: "swarm"})

    def test_always_with_full_chance_after_grace(self):
        d = self.cfg(1.0)
        rng = random.Random(1)
        for y in range(3000, 3000 + ai.SWITCH_GRACE):
            self.assertEqual(ai.turn_strategies(d, [2, 3, 4], y, rng),
                             {2: "peaceful", 3: "militant", 4: "swarm"})
        y = 3000 + ai.SWITCH_GRACE
        st = ai.turn_strategies(d, [2, 3, 4], y, rng)
        self.assertNotEqual(st[2], "peaceful")
        self.assertNotEqual(st[3], "militant")
        self.assertNotEqual(st[4], "swarm")
        self.assertEqual(ai.strategies(d), st)               # persisted
        self.assertEqual(config.load(d)["ai_strategy_since"], {"2": y, "3": y, "4": y})
        # a fresh grace after a switch
        self.assertEqual(ai.turn_strategies(d, [2, 3, 4], y + 1, rng), st)

    def test_default_rate_is_small(self):
        d = tempfile.mkdtemp(prefix="estcon-strat-")
        ai.assign_strategies(d, range(1, 26), random.Random(1), year=3000)
        rng = random.Random(2)
        switches, prev = 0, ai.strategies(d)
        for y in range(3005, 3105):
            cur = ai.turn_strategies(d, list(range(1, 26)), y, rng)
            switches += sum(cur[e] != prev[e] for e in cur)
            prev = cur
        self.assertGreater(switches, 10)
        self.assertLess(switches, 100)        # 2% of 2500 empire-years is about 45

    def test_full_game_switch_reaches_cfg(self):
        d = closed(seed=9, ai_strategy_switch_chance=1.0)
        before = ai.strategies(d)
        for y in range(ai.SWITCH_GRACE + 1):
            maint.run(d, seed=y, write_rankings=False, log=False)
        after = ai.strategies(d)
        self.assertTrue(all(after[e] != before[e] for e in before))


class Classic(unittest.TestCase):
    def test_classic_ignores_strategies(self):
        a, b = closed(3, level="classic"), closed(3, level="classic")
        ai.assign_strategies(b, [1, 2, 3, 4], fixed={1: "militant", 2: "militant",
                                                     3: "swarm", 4: "expansionist"})
        for d in (a, b):
            for y in range(3):
                maint.run(d, seed=30 + y, write_rankings=False, log=False)
        for n in sorted(os.listdir(a)):
            if n.endswith(".DAT"):
                self.assertEqual(read(os.path.join(a, n)), read(os.path.join(b, n)), n)
        self.assertEqual(Game.load(b).player(2).tax, 65)


class Behaviour(unittest.TestCase):
    def setUp(self):
        self.d = closed(seed=4)

    def test_tax(self):
        taxes = {k: planner(self.d, 2, k)[0].tax() for k in ai.AI_STRATEGIES}
        self.assertEqual(taxes["peaceful"], 45)
        self.assertGreaterEqual(taxes["militant"], 60)
        self.assertLessEqual(taxes["militant"], 65)
        self.assertEqual(taxes["militant"], max(taxes.values()))
        ai.assign_strategies(self.d, [2], fixed={2: "militant"})
        maint.run(self.d, seed=1, write_rankings=False, log=False)
        self.assertEqual(Game.load(self.d).player(2).tax, ai.STRATEGIES["militant"].tax)

    def declared(self, strategy, level="normal", hostile=()):
        p, g, _ = planner(self.d, 2, strategy, level)
        know_everything(g, 2)
        for o in hostile:
            g.player(o).set_enemy(2, True)
        return p.enemies()

    def test_peaceful_isolationist_fortress_never_strike_first(self):
        for k in ("peaceful", "isolationist", "fortress"):
            for level in ("normal", "hard"):
                self.assertEqual(self.declared(k, level), [], (k, level))
            self.assertEqual(self.declared(k, hostile=(3,)), [3], k)   # they retaliate

    def test_militant_declares_neighbours(self):
        self.assertEqual(len(self.declared("militant")), 3)
        self.assertEqual(self.declared("militant", "hard"), [1, 3, 4])
        self.assertEqual(len(self.declared("dreadnought")), 2)

    def test_easy_never_declares(self):
        self.assertEqual(self.declared("militant", "easy"), [])

    def test_opportunist_picks_the_weakest(self):
        p, g, _ = planner(self.d, 2, "opportunist")
        know_everything(g, 2)
        # empire 3 looks weakest: hide most of what it owns
        for pno, q in enumerate(g.planets, 1):
            if q.owner == 4:
                g.intel_for(2, pno).owner = 0xFF
        weakest = min((1, 3), key=lambda o: (p.strength(o, p.known_empires()[o]), o))
        self.assertEqual(p.enemies(), [weakest])
        # it drops that war when someone else becomes the weakest
        for pno, q in enumerate(g.planets, 1):
            if q.owner == 4:
                fill_intel(g, g.intel_for(2, pno), q, full=True, year=g.year)
                g.intel_for(2, pno).potential = 1
        self.assertEqual(p.enemies(), [4])

    def builds_at_home(self, strategy, stored=3000):
        p, g, home = planner(self.d, 2, strategy)
        home.stored = stored
        return p.builds(True)[g.planet_no(home)], p, home

    def test_ship_mixes(self):
        w = {k: warships(self.builds_at_home(k)[0]) for k in ai.AI_STRATEGIES}
        self.assertGreater(w["dreadnought"][BB], 0)
        self.assertEqual(w["dreadnought"][DD], 0)
        self.assertGreater(w["swarm"][DD], 0)
        self.assertEqual((w["swarm"][BB], w["swarm"][CA]), (0, 0))
        self.assertGreater(w["swarm"][SC], 0)
        self.assertTrue(all(w["combined_arms"][u] > 0 for u in (DD, CA, BB)))
        self.assertEqual(w["raider"][BB], 0)
        self.assertTrue(w["raider"][CA] > 0 and w["raider"][DD] >= 0)
        self.assertEqual(w["peaceful"][DD], 0)                # plain: BBs first

    def test_fortress_defends_harder(self):
        fort, _, home = self.builds_at_home("fortress")
        plain, _, _ = self.builds_at_home("dreadnought")
        self.assertGreater(fort.get(GB, 0), plain.get(GB, 0))
        self.assertGreater(fort.get(ARMY, 0) + home.armies, plain.get(ARMY, 0))
        # starbases on its best colonies too
        p, g, home = planner(self.d, 2, "fortress")
        colony = next(q for q in g.planets if q.owner == 0 and q.potential >= 50)
        colony.owner, colony.stored, colony.status = 2, 500, 2
        out = p.builds(True)
        self.assertEqual(out[g.planet_no(colony)].get(SB), 1)
        p2, g2, _ = planner(self.d, 2, "peaceful")
        colony2 = g2.planets[g.planet_no(colony) - 1]
        colony2.owner, colony2.stored, colony2.status = 2, 500, 2
        self.assertNotIn(SB, p2.builds(True).get(g2.planet_no(colony2), {}))

    def test_colonisation(self):
        exp, _, _ = self.builds_at_home("expansionist")
        mil, _, _ = self.builds_at_home("militant")
        self.assertEqual(exp.get(ET), 2)        # aims for 4, two a year
        self.assertLess(mil.get(ET, 0), exp.get(ET))
        self.assertEqual(planner(self.d, 2, "isolationist")[0].reach(), 5)
        self.assertEqual(planner(self.d, 2, "expansionist")[0].reach(), float("inf"))
        self.assertEqual(planner(self.d, 2, "peaceful")[0].reach(), 10)
        # an isolationist's colony ships never go further than 5 sectors
        p, g, home = planner(self.d, 2, "isolationist")
        for _ in range(4):
            f = p.commission(home, {})
            f.et = 1
        p.settle()
        for f in p.mine:
            if f.mission == R.COLONIZE:
                self.assertLessEqual(R.distance(home.x, home.y, f.tx, f.ty), 5)

    def strike(self, strategy, ca, dd, batteries=1, armies=10):
        p, g, home = planner(self.d, 2, strategy)
        g.player(2).set_enemy(3, True)
        g.player(3).set_enemy(2, True)
        target = g.planets[g.player(3).home - 1]
        target.batteries, target.armies = batteries, armies
        for pl in (1, 4):
            for q in g.owned(pl):
                q.owner = 0
        fill_intel(g, g.intel_for(2, g.planet_no(target)), target, full=True, year=g.year)
        guard = g.new_fleet(2, home.x, home.y)
        guard.ca, guard.dd, guard.tt = ca, dd, 40
        guard.mission, guard.speed = R.GUARD_WORLD, 0
        home.armies = 100
        p.mine.insert(0, guard)             # the merged home guard
        p.attack()
        return [f.mission for f in p.mine if f is not guard and f.owner == 2
                and f.mission in (R.INVADE, R.BLITZ, R.BOMBARD)]

    def test_attack_odds(self):
        # need 19 firepower against one battery; 25 is 1.3x
        self.assertEqual(self.strike("militant", 8, 1), [R.INVADE])
        self.assertEqual(self.strike("dreadnought", 8, 1), [])
        self.assertEqual(self.strike("fortress", 10, 0), [])     # 1.6x < 2.0x
        self.assertEqual(self.strike("fortress", 13, 0), [R.INVADE])

    def test_raider_bombards_first(self):
        self.assertEqual(self.strike("raider", 10, 0), [R.BOMBARD])

    def test_militant_blitzes_open_worlds(self):
        self.assertEqual(self.strike("militant", 2, 0, batteries=0), [R.BLITZ])

    def test_strategies_play_whole_games(self):
        d = closed(seed=12, level="hard")
        ai.assign_strategies(d, [1, 2, 3, 4], fixed={1: "raider", 2: "militant",
                                                     3: "combined_arms", 4: "opportunist"})
        for y in range(12):
            maint.run(d, seed=y, write_rankings=False, log=False)
        g = Game.load(d)
        for x in g.planets:
            self.assertGreaterEqual(min(x.armies, x.batteries), 0)


class Hidden(unittest.TestCase):
    def test_no_strategy_in_player_or_sysop_output(self):
        d = closed(seed=5)
        st = ai.strategies(d)
        maint.run(d, seed=1, log=False)
        out = io.StringIO()
        with redirect_stdout(out):
            main(["config", d])
        g = Game.load(d)
        texts = [out.getvalue(), maint.rankings(g), json.dumps(dropin.standings(g)),
                 json.dumps(dropin.computer_empires(g))]
        for text in texts:
            self.assertNotIn("ai_strategies", text)
            for k in st.values():
                self.assertNotIn(k, text.lower())
        self.assertIn("difficulty: normal", out.getvalue())

    def test_no_strategy_on_the_players_screens(self):
        d = tempfile.mkdtemp(prefix="estcon-strat-")
        new_game(d, 4, 3)
        config.save(d, difficulty="normal")
        dropin.set_mode(d, dropin.DROPIN)
        maint.run(d, seed=3, log=False)
        screen = session(d, ["j", "y", "", "y", "Alpha", "y", "", "Homeworld", "y",
                             "r", "", "", "q", "q", "y"] + [""] * 10)
        for k in ai.AI_STRATEGIES:
            self.assertNotIn(k, screen.lower())


if __name__ == "__main__":
    unittest.main()
