# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 24] planet names: computer empires name their worlds from a
theme that fits their empire name, never repeating a name; players can
rename their own worlds; a plain classic game plays as the original did."""
import io
import os
import random
import tempfile
import unittest
from contextlib import redirect_stdout

from helpers import fresh, session, JOIN

from estcon import ai, compat, config, dropin, maint, planets, web
from estcon import rules as R
from estcon.__main__ import main
from estcon.formats import BB, TT
from estcon.state import Game, new_game

NN = planets.NOT_NAMED


def computer_game(level="easy", seed=5, players=4):
    """Empire 1 is a player, empires 2-4 are computer-run with catalog names."""
    d = tempfile.mkdtemp(prefix="estcon-pn-")
    new_game(d, players, seed)
    config.save(d, difficulty=level)
    g = Game.load(d)
    g.player(1).active, g.player(1).name = 1, "Crayon Empire"
    for e, name in zip(range(2, players + 1), ("Lyra Star Empire", "Vega Freeholds", "Iron Syndicate")):
        g.player(e).active, g.player(e).name = 255, name
    g.save()
    return d


def free_worlds(g, n):
    return [p for p in g.planets if not p.owner][:n]


def settle(p, owner, name=NN):
    p.owner, p.name, p.production, p.armies, p.status = owner, name, 1.0, 1, 2


class Catalog(unittest.TestCase):
    def test_every_catalog_empire_has_a_theme_of_distinct_short_names(self):
        self.assertEqual(set(planets.EMPIRE_THEMES), set(ai.AI_EMPIRE_NAMES))
        seen = {}
        for empire, names in planets.EMPIRE_THEMES.items():
            self.assertGreaterEqual(len(names), 12, empire)
            for n in names:
                self.assertLessEqual(len(n), planets.MAX_LEN, n)
                self.assertEqual(planets.clean_name(n), n)
                self.assertNotIn(n.casefold(), seen, f"{n} is on two lists")
                seen[n.casefold()] = empire

    def test_theme_follows_the_empire_name_and_its_numbered_variants(self):
        self.assertEqual(planets.theme_for("Lyra Star Empire"), "Lyra Star Empire")
        self.assertEqual(planets.theme_for("  iron   syndicate "), "Iron Syndicate")
        self.assertEqual(planets.theme_for(ai._ai_name_variant("Valkyrie Directorate", 2)),
                         "Valkyrie Directorate")
        self.assertEqual(planets.theme_for(ai._ai_name_variant("Orion Dominion", 4)),
                         "Orion Dominion")
        self.assertIsNone(planets.theme_for("Crayon Empire"))
        self.assertIsNone(planets.theme_for(""))

    def test_pick_name_never_repeats_and_always_fits(self):
        rng = random.Random(3)
        used = set()
        got = []
        for empire in ("Lyra Star Empire", "Crayon Empire", "Rogues", "A") * 60:
            got.append(planets.pick_name(empire, used, rng))
        self.assertEqual(len({n.casefold() for n in got}), len(got))
        self.assertTrue(all(1 <= len(n) <= planets.MAX_LEN for n in got))
        # a themed empire uses its own theme first
        used = set()
        first = [planets.pick_name("Lyra Star Empire", used, rng) for _ in range(14)]
        self.assertEqual(set(first), set(planets.EMPIRE_THEMES["Lyra Star Empire"]))
        self.assertNotIn(planets.pick_name("Lyra Star Empire", used, rng),
                         planets.EMPIRE_THEMES["Lyra Star Empire"])

    def test_names_a_player_may_give(self):
        self.assertEqual(planets.clean_name("  New   Hope "), "New Hope")
        for bad in ("", "   ", "x" * 21, "Unowned", "not named yet", "UNKNOWN", "bell\x07"):
            self.assertIsNone(planets.clean_name(bad), bad)


class Switch(unittest.TestCase):
    def test_default_follows_the_difficulty(self):
        d = fresh()
        self.assertFalse(config.planet_names(d))              # plain classic
        for level in ("easy", "normal", "hard"):
            config.save(d, difficulty=level)
            self.assertTrue(config.planet_names(d), level)

    def test_explicit_setting_wins_and_original_mode_turns_it_off(self):
        d = fresh()
        config.save(d, planet_names=True)
        self.assertTrue(config.planet_names(d))
        config.save(d, difficulty="hard", planet_names=False)
        self.assertFalse(config.planet_names(d))
        config.save(d, planet_names=True)
        compat.ORIGINAL = True
        try:
            self.assertFalse(config.planet_names(d))
        finally:
            compat.ORIGINAL = False

    def test_sysop_command(self):
        d = fresh()
        with redirect_stdout(io.StringIO()) as out:
            main(["config", d, "--planet-names", "on"])
        self.assertIn("planet_names: True", out.getvalue())
        self.assertTrue(config.planet_names(d))
        with redirect_stdout(io.StringIO()):
            main(["config", d, "--planet-names", "auto"])
        self.assertNotIn("planet_names", config.load(d))
        self.assertFalse(config.planet_names(d))
        d2 = tempfile.mkdtemp(prefix="estcon-pn-")
        with redirect_stdout(io.StringIO()):
            main(["new", d2, "--planet-names", "on"])
        self.assertTrue(config.planet_names(d2))

    def test_classic_flag_original_and_improved(self):
        d = fresh()
        self.assertEqual(config.classic_rules(d), "original")
        with redirect_stdout(io.StringIO()) as out:
            main(["config", d])
        self.assertIn("classic: original", out.getvalue())
        with redirect_stdout(io.StringIO()) as out:
            main(["config", d, "--classic", "improved"])
        self.assertIn("classic: improved", out.getvalue())
        self.assertTrue(config.planet_names(d))
        self.assertEqual(config.classic_rules(d), "improved")
        with redirect_stdout(io.StringIO()) as out:
            main(["config", d, "--classic", "original"])
        self.assertIn("classic: original", out.getvalue())
        self.assertFalse(config.planet_names(d))
        self.assertNotIn("planet_names", config.load(d))   # back to the default
        d2 = tempfile.mkdtemp(prefix="estcon-pn-")
        with redirect_stdout(io.StringIO()):
            main(["new", d2, "--classic", "improved"])
        self.assertTrue(config.planet_names(d2))
        self.assertEqual(config.difficulty(d2), "classic")
        d3 = tempfile.mkdtemp(prefix="estcon-pn-")
        with redirect_stdout(io.StringIO()):
            main(["new", d3])            # a new classic game stays original
        self.assertEqual(config.classic_rules(d3), "original")
        self.assertFalse(config.planet_names(d3))

    def test_classic_original_is_refused_when_difficulty_is_not_classic(self):
        d = fresh()
        config.save(d, difficulty="easy")
        with self.assertRaises(SystemExit) as cm:
            main(["config", d, "--classic", "original"])
        self.assertIn("only at --difficulty classic", str(cm.exception))
        self.assertTrue(config.planet_names(d))


class ComputerEmpires(unittest.TestCase):
    def test_nightly_turn_names_colonies_and_homeworlds_from_the_empire_theme(self):
        d = computer_game()
        g = Game.load(d)
        a, b = free_worlds(g, 2)
        settle(a, 2)                       # a new colony of Lyra Star Empire
        settle(b, 3)                       # and one of Vega Freeholds
        mine = free_worlds(g, 3)[2]
        settle(mine, 1)                    # the player's colony waits for the player
        mine_no = g.planet_no(mine)
        g.save()
        g = maint.run(d, seed=11, log=False, write_rankings=False)
        self.assertNotIn(NN, [p.name for p in g.planets if p.owner in (2, 3, 4)])
        self.assertEqual(g.planets[mine_no - 1].name, NN)   # player's world untouched
        for p in g.planets:
            if p.owner in (2, 3, 4):
                theme = planets.theme_for(g.player(p.owner).name)
                self.assertIn(p.name, planets.EMPIRE_THEMES[theme], (p.owner, p.name))
                # the owner's own database knows the name
                pno = g.planet_no(p)
                self.assertEqual(g.intel_for(p.owner, pno).name, p.name)
        owned = [p.name.casefold() for p in g.planets if p.owner in (2, 3, 4)]
        self.assertEqual(len(owned), len(set(owned)))

    def test_skips_names_any_world_already_has(self):
        d = computer_game()
        g = Game.load(d)
        taken = [free_worlds(g, 1)[0]]
        taken[0].name = "Sheliak"          # a player's name for some world
        settle(free_worlds(g, 2)[1], 2)
        g.save()
        for seed in range(1, 12):
            g2 = Game.load(d)
            planets.name_computer_planets(g2, rng=random.Random(seed))
            names = [p.name for p in g2.planets if p.owner == 2]
            self.assertNotIn("Sheliak", names)
            self.assertEqual(names.count("Sheliak"), 0)

    def test_old_saves_get_names_lazily_on_the_next_turn(self):
        # a save made before this feature: computer empires hold "Not Named Yet"
        d = computer_game()
        g = Game.load(d)
        self.assertTrue(all(p.name == NN for p in g.planets if p.owner in (2, 3, 4)))
        g = maint.run(d, seed=2, log=False, write_rankings=False)
        homes = [g.planets[g.player(e).home - 1].name for e in (2, 3, 4)]
        self.assertTrue(all(n != NN for n in homes), homes)
        # a second turn changes nothing: a named world is never renamed
        g2 = maint.run(d, seed=3, log=False, write_rankings=False)
        self.assertEqual(homes, [g2.planets[g2.player(e).home - 1].name for e in (2, 3, 4)])

    def test_same_seed_gives_the_same_names(self):
        out = []
        for _ in range(2):
            d = computer_game()
            g = maint.run(d, seed=9, log=False, write_rankings=False)
            out.append([p.name for p in g.planets])
        self.assertEqual(out[0], out[1])

    def test_closing_a_game_names_the_new_computer_empires_homeworlds(self):
        d = tempfile.mkdtemp(prefix="estcon-pn-")
        new_game(d, 4, 6)
        config.save(d, difficulty="normal")
        g = Game.load(d)
        g.player(1).active, g.player(1).name = 1, "Crayon Empire"
        g.save()
        g = maint.close(d, write_rankings=False, log=False, rng=random.Random(1))
        for e in (2, 3, 4):
            home = g.planets[g.player(e).home - 1]
            self.assertIn(home.name, planets.EMPIRE_THEMES[planets.theme_for(g.player(e).name)])
        self.assertEqual(g.planets[g.player(1).home - 1].name, NN)

    def test_taking_over_a_computer_empire_keeps_its_names(self):
        d = tempfile.mkdtemp(prefix="estcon-pn-")
        new_game(d, 4, 6)
        config.save(d, difficulty="easy")
        dropin.set_mode(d, dropin.DROPIN)
        g = Game.load(d)
        home = g.planets[g.player(2).home - 1].name
        self.assertIn(home, planets.EMPIRE_THEMES[planets.theme_for(g.player(2).name)])
        self.assertTrue(config.planet_names(d))


class Capture(unittest.TestCase):
    def conquest(self, attacker_is_computer):
        g = Game.load(fresh(seed=11))
        for e, name in ((1, "Hyperion Ascendancy"), (2, "Beta")):
            pl = g.player(e)
            pl.active, pl.name = (255 if (e == 1 and attacker_is_computer) else 1), name
        p = g.planets[g.player(2).home - 1]
        p.x, p.y, p.name = 5, 15, "Janeworld"
        p.owner, p.batteries, p.armies, p.stored = 2, 0, 2, 35.0
        p.production, p.potential = 100.0, 100
        f = g.fleet_by_number(1, 3)
        for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(f, k, 0)
        f.bb, f.tt_loaded = 6, 15
        f.x, f.y, f.tx, f.ty, f.tick, f.flag34 = 5, 15, 5, 15, 1.0, 1
        f.mission, f.speed, f.roe = R.INVADE, 4, 10
        t = maint.Turn(g, random.Random(1))
        t.stardate = 21
        t.pins = dict(inv_ships={BB: 3, TT: 15}, lost_arm=0, got=29.2, production=23.3)
        t.assault(f, p, t.fleet_who(f), t.where(f.x, f.y, f.tick))
        self.assertEqual(p.owner, 1)
        return g, p, t

    def test_a_computer_empire_renames_a_world_it_conquers(self):
        g, p, t = self.conquest(True)
        pno = g.planet_no(p)
        self.assertIn(pno, t.conquered)
        done = planets.name_computer_planets(g, rng=random.Random(2), captured=t.conquered)
        self.assertIn((pno, "Janeworld"), [(n, old) for n, old, _ in done])
        self.assertIn(p.name, planets.EMPIRE_THEMES["Hyperion Ascendancy"])
        self.assertEqual(g.intel_for(1, pno).name, p.name)

    def test_a_world_not_conquered_keeps_its_name(self):
        g, p, t = self.conquest(True)
        done = planets.name_computer_planets(g, rng=random.Random(2))
        self.assertNotIn(g.planet_no(p), [n for n, _, _ in done])
        self.assertEqual(p.name, "Janeworld")

    def test_a_player_who_conquers_keeps_the_name_and_may_rename_it(self):
        g, p, t = self.conquest(False)
        self.assertEqual(planets.name_computer_planets(g, captured=t.conquered), [])   # no computer empire here
        self.assertEqual(p.name, "Janeworld")
        self.assertEqual(planets.rename(g, 1, g.planet_no(p), "Hard Won"), "Hard Won")
        self.assertEqual(g.intel_for(1, g.planet_no(p)).name, "Hard Won")
        self.assertIsNone(planets.rename(g, 2, g.planet_no(p), "Not Mine"))   # no longer theirs

    def test_the_nightly_run_renames_conquered_worlds_of_computer_empires(self):
        d = computer_game(level="hard")
        g = Game.load(d)
        w = free_worlds(g, 1)[0]
        settle(w, 3, "Old Name")
        g.save()
        # a turn class that hands the world to empire 2, as a conquest would
        taken = {}

        class TakeOne(maint.Turn):
            def run_year(self):
                super().run_year()
                p = self.g.planets[next(i for i, q in enumerate(self.g.planets)
                                        if q.name == "Old Name")]
                p.owner = 2
                self.conquered.add(self.g.planet_no(p))
                taken["pno"] = self.g.planet_no(p)

        g = maint.run(d, seed=4, log=False, write_rankings=False, turn_cls=TakeOne)
        p = g.planets[taken["pno"] - 1]
        self.assertEqual(p.owner, 2)
        self.assertIn(p.name, planets.EMPIRE_THEMES["Lyra Star Empire"])


class PlainClassicGame(unittest.TestCase):
    def test_original_play_is_unchanged(self):
        d = computer_game(level="classic")
        g = Game.load(d)
        settle(free_worlds(g, 1)[0], 2)
        g.save()
        g = maint.run(d, seed=11, log=False, write_rankings=False)
        self.assertTrue(all(p.name == NN for p in g.planets if p.owner in (2, 3, 4)))
        g = maint.close(d, write_rankings=False, log=False, rng=random.Random(1))
        self.assertTrue(all(p.name == NN for p in g.planets if p.owner in (2, 3, 4)))

    def test_no_name_command_and_the_menu_is_the_original(self):
        d = fresh()
        out = session(d, JOIN + ["p", "n", "q", "q", "y"])
        self.assertIn('"n" is not an option', out)
        self.assertNotIn("N>ame a Planet", out)

    def test_classic_improved_names_worlds_and_shows_the_rename_command(self):
        d = computer_game(level="classic")
        config.set_classic_rules(d, "improved")
        self.assertTrue(config.planet_names(d))
        g = maint.run(d, seed=11, log=False, write_rankings=False)
        homes = [g.planets[g.player(e).home - 1].name for e in (2, 3, 4)]
        self.assertTrue(all(n != NN for n in homes), homes)
        d2 = fresh()
        config.set_classic_rules(d2, "improved")
        out = session(d2, JOIN + ["p", "q", "q", "y"])
        self.assertIn("N>ame a Planet", out)
        self.assertNotIn('"n" is not an option', out)

    def test_original_rules_switch_turns_naming_off_even_when_asked_for(self):
        d = computer_game(level="hard")
        config.save(d, planet_names=True)
        compat.ORIGINAL = True
        try:
            g = maint.run(d, seed=3, log=False, write_rankings=False)
        finally:
            compat.ORIGINAL = False
        self.assertTrue(all(p.name == NN for p in g.planets if p.owner in (2, 3, 4)))


class PlayerNaming(unittest.TestCase):
    def game(self):
        d = fresh()
        config.save(d, difficulty="easy")
        return d

    def test_rename_from_the_planet_menu(self):
        d = self.game()
        out = session(d, JOIN + ["p", "n", "Second Light", "y", "q", "q", "y"])
        self.assertIn("N>ame a Planet", out)
        self.assertIn('The planet is now called "Second Light".', out)
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        self.assertEqual(home.name, "Second Light")
        self.assertEqual(g.intel_for(1, g.planet_no(home)).name, "Second Light")

    def test_enter_keeps_the_name_and_a_bad_name_is_refused(self):
        d = self.game()
        out = session(d, JOIN + ["p", "n", "", "n", "Unowned", "", "q", "q", "y"])
        self.assertIn("That name cannot be used.", out)
        g = Game.load(d)
        self.assertEqual(g.planets[g.player(1).home - 1].name, "Homeworld")

    def test_declining_the_confirmation_changes_nothing(self):
        d = self.game()
        session(d, JOIN + ["p", "n", "Maybe", "n", "", "q", "q", "y"])
        g = Game.load(d)
        self.assertEqual(g.planets[g.player(1).home - 1].name, "Homeworld")

    def test_the_new_name_shows_in_the_planet_lists_and_database(self):
        d = self.game()
        out = session(d, JOIN + ["p", "n", "Bastion", "y", "p", "d", "q", "t", "q", "y"])
        # brief list, detail list and the planet database all use the new name
        self.assertGreaterEqual(out.count("Bastion"), 4)

    def test_rename_asks_which_planet_when_there_are_several(self):
        d = self.game()
        g = Game.load(d)
        w = free_worlds(g, 1)[0]
        settle(w, 1, "Colony One")
        g.save()
        out = session(d, JOIN + ["p", "n", "2", "Colony Two", "y", "q", "q", "y"])
        self.assertIn("Colony One", out)           # the list of worlds to pick from
        self.assertIn("Homeworld", out)
        names = sorted(p.name for p in Game.load(d).owned(1))
        self.assertIn("Colony Two", names)
        self.assertEqual(len(names), 2)

    def test_new_colony_prompt_still_comes_first_at_login(self):
        d = self.game()
        session(d, JOIN + ["q", "y"])
        g = Game.load(d)
        w = free_worlds(g, 1)[0]
        settle(w, 1)
        wno = g.planet_no(w)
        g.save()
        out = session(d, ["", "Fresh Start", "y", "q", "y"])
        self.assertIn("Name this world (20 characters or less) ->", out)
        self.assertEqual(Game.load(d).planets[wno - 1].name, "Fresh Start")


class Scoreboard(unittest.TestCase):
    def test_capital_column_when_naming_is_on(self):
        d = computer_game()
        g = maint.run(d, seed=11, log=False, write_rankings=False)
        data = dropin.standings(g)
        self.assertTrue(data["planet_names"])
        caps = {r["id"]: r["capital"] for r in data["rows"]}
        self.assertIn(caps[2], planets.EMPIRE_THEMES["Lyra Star Empire"])
        data.update(next_turn="Midnight", updated="now")
        page = web.render_scores(data, "/play").decode()
        self.assertIn('<th class="capital"', page)
        self.assertIn(f'<td class="capital">{caps[2]}</td>'.replace("'", "&#x27;"), page)

    def test_no_capital_column_in_a_plain_classic_game(self):
        d = computer_game(level="classic")
        g = Game.load(d)
        data = dropin.standings(g)
        self.assertFalse(data["planet_names"])
        self.assertEqual(data["classic"], "original")
        data.update(next_turn="Midnight", updated="now")
        page = web.render_scores(data, "/play").decode()
        self.assertNotIn("capital", page)
        self.assertIn("Classic rules:", page)
        self.assertIn("original", page)

    def test_capital_column_on_classic_improved(self):
        d = computer_game(level="classic")
        config.set_classic_rules(d, "improved")
        g = maint.run(d, seed=11, log=False, write_rankings=False)
        data = dropin.standings(g)
        self.assertEqual(data["classic"], "improved")
        self.assertTrue(data["planet_names"])
        data.update(next_turn="Midnight", updated="now")
        page = web.render_scores(data, "/play").decode()
        self.assertIn('<th class="capital"', page)
        self.assertIn("Classic rules:", page)
        self.assertIn("improved", page)


if __name__ == "__main__":
    unittest.main()
