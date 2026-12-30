# EC 2.0 - public domain (Unlicense). See LICENSE.
import contextlib
import io
import json
import os
import shutil
import stat
import tempfile
import unittest
from unittest import mock

from helpers import fresh
from estcon import dropin, maint, public_events as pe, rules as R
from estcon.formats import ET
from estcon.state import Game

NAMES = ["Azure Nebula", "Copper Star", "Golden Comet", "Violet Moon"]


def files(path):
    out = {}
    for base, _, names in os.walk(path):
        for n in names:
            full = os.path.join(base, n)
            with open(full, "rb") as f:
                out[os.path.relpath(full, path)] = f.read()
    return out


class PublicEventsTest(unittest.TestCase):
    def setUp(self):
        self.dir = fresh(seed=11)
        self.root = tempfile.mkdtemp(prefix="estcon-events-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.addCleanup(self._clean)
        os.mkdir(os.path.join(self.root, "public"), 0o755)
        os.mkdir(os.path.join(self.root, "private"), 0o700)
        self.out = os.path.join(self.root, "public", pe.PUBLIC)
        self.base = os.path.join(self.root, "private", pe.PRIVATE)
        g = Game.load(self.dir)
        for e, name in enumerate(NAMES, 1):
            pl = g.player(e)
            pl.active = maint.Turn.ROGUE if e == 4 else 1
            pl.name = name
            pl.handle = f"PrivateHandle{e}"
        for i, p in enumerate(g.planets):
            p.name = f"SecretPlanet{i}"
        g.save()

    def _clean(self):
        for base, dirs, _ in os.walk(self.root):
            os.chmod(base, 0o755)
        shutil.rmtree(self.root, True)

    def edit(self, fn):
        g = Game.load(self.dir)
        fn(g)
        g.save()

    def read(self):
        with open(self.out, encoding="utf-8") as f:
            return json.load(f)

    def fleet(self, g, owner, p, count=1, unit="dd"):
        f = g.new_fleet(owner, p.x, p.y)
        for k in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(f, k, 0)
        setattr(f, unit, count)
        f.roe = 10
        f.max_speed = f.speed = 4
        return f

    def turn(self, scenario=None, real=False, years=1):
        class Crafted(maint.Turn):
            def run_turn_scenario(inner):
                if scenario:
                    scenario(inner)

            def run_year(inner):
                if real:
                    super().run_year()
                else:
                    inner.run_turn_scenario()
                    inner.g.conquest.year += 1

        err = io.StringIO()
        with mock.patch.dict(os.environ, {pe.ENV: self.root}), contextlib.redirect_stderr(err):
            g = maint.run(self.dir, years=years, seed=5, turn_cls=Crafted,
                          backup=False, log=False, write_rankings=False)
        self.log = err.getvalue()
        return g

    def battle(self, t, n1=3, n2=2, outcome=1, e1=1, e2=2):
        g = t.g
        p = g.planets[g.player(e1).home - 1]
        a = self.fleet(g, e1, p, n1)
        b = self.fleet(g, e2, p, n2)
        g.player(e1).set_enemy(e2, True)

        def fight(x, y, sx, sy):
            if outcome in (1, 0):
                sy.update({k: 0 for k in sy})
            if outcome in (2, 0):
                sx.update({k: 0 for k in sx})
            return False, outcome == "retreat"

        with mock.patch.object(t, "fight", side_effect=fight):
            t.battle(a, b, forced=True)

    def conquer(self, t, owner, attacker, home=False):
        g = t.g
        if home:
            p = g.planets[g.player(owner).home - 1]
        else:
            p = next(p for p in g.planets if not p.owner)
            p.owner, p.status = owner, 2
        p.armies, p.batteries = 0, 0
        f = self.fleet(g, attacker, p, 20, "bb")
        f.tt_loaded = 30
        f.mission = R.INVADE
        before = len(t.conquests)
        t.assault(f, p, t.fleet_who(f), "")
        self.assertEqual(len(t.conquests), before + 1)
        return p

    def destroy_base(self, t, owner=3, attacker=1):
        g = t.g
        p = g.planets[g.player(owner).home - 1]
        b = g.new_base(owner, p)
        f = self.fleet(g, attacker, p, 30, "bb")
        t.base_battle(f, b)
        self.assertEqual(b.owner, 0)

    def test_all_event_types_and_privacy(self):
        self.edit(lambda g: g.player(3).set_enemy(4, True))
        pe.initialize(self.root, Game.load(self.dir))

        def scenario(t):
            self.conquer(t, 2, 1)
            extra = next(p for p in t.g.planets if not p.owner)
            extra.owner, extra.status = 2, 2
            self.conquer(t, 2, 1, home=True)
            self.battle(t, 3, 2, 1, 1, 2)
            self.battle(t, 100, 90, 2, 3, 1)
            self.battle(t, 4, 4, 1, 4, 2)
            self.destroy_base(t)
            col = next(p for p in t.g.planets if not p.owner)
            f = self.fleet(t.g, 3, col, 1, "et")
            t.colonize(f, col, t.fleet_who(f), "")
            self.assertEqual(col.owner, 3)

        g = self.turn(scenario)
        d = self.read()
        self.assertEqual(d["year"], g.year)
        ev = d["events"]
        self.assertEqual([e for e in ev if e["type"] == "world_changed"], [
            {"type": "world_changed", "old_owner": "Copper Star", "new_owner": "Azure Nebula"},
            {"type": "world_changed", "old_owner": "Copper Star", "new_owner": "Azure Nebula"},
        ])
        self.assertEqual([e for e in ev if e["type"] == "fleet_clash"], [
            {"type": "fleet_clash", "empires": ["Golden Comet", "Azure Nebula"],
             "winner": "Azure Nebula"}])
        self.assertIn({"type": "homeworld_fell", "owner": "Copper Star",
                       "taken_by": "Azure Nebula"}, d["events"])
        self.assertIn({"type": "starbase_fell", "owner": "Golden Comet",
                       "destroyed_by": "Azure Nebula"}, ev)
        self.assertIn({"type": "war_declared", "empire": "Azure Nebula",
                       "enemy": "Copper Star"}, ev)
        self.assertNotIn({"type": "war_declared", "empire": "Golden Comet",
                          "enemy": "Violet Moon"}, ev)
        self.assertEqual(set(d), {"schema_version", "year", "events"})
        allowed = {
            "world_changed": {"type", "old_owner", "new_owner"},
            "war_declared": {"type", "empire", "enemy"},
            "fleet_clash": {"type", "empires", "winner"},
            "homeworld_fell": {"type", "owner", "taken_by"},
            "starbase_fell": {"type", "owner", "destroyed_by"},
        }
        for e in ev:
            self.assertEqual(set(e), allowed[e["type"]])
            for k, v in e.items():
                if k == "type":
                    continue
                for value in (v if isinstance(v, list) else [v]):
                    self.assertIn(value, NAMES + ["Unowned"])
        with open(self.out, encoding="utf-8") as f:
            text = f.read() + self.log
        for secret in ("SecretPlanet", "PrivateHandle", "Sector(", "System(", "owner_id"):
            self.assertNotIn(secret, text)

    def test_first_run_and_no_event_year(self):
        self.edit(lambda g: g.player(1).set_enemy(2, True))
        if os.name == "nt":
            with mock.patch.object(pe, "atomic_write", wraps=pe.atomic_write) as writes:
                g = self.turn()
        else:
            g = self.turn()
        self.assertEqual(self.read(), {"schema_version": 1, "year": g.year, "events": []})
        if os.name == "nt":
            # Windows has no Unix permission bits; check the modes the game requested.
            requested = {(os.path.abspath(c.args[0]), c.args[3] if len(c.args)>3 else c.kwargs.get('mode')) for c in writes.call_args_list}
            self.assertIn((os.path.abspath(os.path.dirname(self.out)), 0o644), requested)
            self.assertIn((os.path.abspath(os.path.dirname(self.base)), 0o600), requested)
            for path in (self.out, self.base):
                self.assertTrue(os.path.isfile(path))
                self.assertTrue(stat.S_IMODE(os.stat(path).st_mode) & stat.S_IWUSR)
            self.assertTrue(os.path.isdir(os.path.dirname(self.base)))
        else:
            self.assertEqual(stat.S_IMODE(os.stat(self.out).st_mode), 0o644)
            self.assertEqual(stat.S_IMODE(os.stat(self.base).st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(self.base)).st_mode), 0o700)
        self.turn()
        self.assertEqual(self.read()["events"], [])

        def peaceful(t):
            g = t.g
            p = next(p for p in g.planets if not p.owner)
            a = self.fleet(g, 3, p)
            b = self.fleet(g, 4, p)
            t.battle(a, b)
        self.turn(peaceful)
        self.assertEqual(self.read()["events"], [])

    def test_war_between_turns_ai_rename_reuse_and_elimination(self):
        self.edit(lambda g: g.player(1).set_enemy(2, True))
        self.turn()

        def between(g):
            g.player(1).name = "Renamed Empire"
            g.player(1).set_enemy(3, True)
            g.player(4).set_enemy(1, True)
        self.edit(between)
        self.turn()
        self.assertEqual(self.read()["events"], [
            {"type": "war_declared", "empire": "Renamed Empire", "enemy": "Golden Comet"},
            {"type": "war_declared", "empire": "Violet Moon", "enemy": "Renamed Empire"},
        ])

        # AI 4 is taken over by a new player, who declares war on the same enemy.
        def takeover(g):
            dropin.claim(g, 4, "NEWPLAYER", "New Player Empire")
            g.player(4).set_enemy(1, True)
            g.player(1).set_enemy(3, False)
        self.edit(takeover)
        self.turn()
        self.assertEqual(self.read()["events"], [
            {"type": "war_declared", "empire": "New Player Empire", "enemy": "Renamed Empire"}])

        def eliminate(g):
            for p in g.planets:
                if p.owner == 2:
                    p.owner = 0
            for f in list(g.fleets_of(2)):
                g.delete_fleet(f)
            g.player(2).set_enemy(3, True)
            g.player(3).set_enemy(2, True)
            g.player(3).set_enemy(4, True)
        self.edit(eliminate)
        self.turn()
        self.assertEqual(self.read()["events"], [
            {"type": "war_declared", "empire": "Golden Comet", "enemy": "New Player Empire"}])

    def test_unclear_winners_and_retreat(self):
        self.turn(lambda t: self.battle(t, 3, 2, 0))
        self.assertNotIn("winner", self.read()["events"][-1])
        # Remove eliminated fleets? Both empires still own their homeworlds.
        self.turn(lambda t: self.battle(t, 3, 2, "none"))
        self.assertEqual(self.read()["events"], [
            {"type": "fleet_clash", "empires": ["Azure Nebula", "Copper Star"]}])
        self.turn(lambda t: self.battle(t, 3, 2, "retreat"))
        self.assertEqual(self.read()["events"], [
            {"type": "fleet_clash", "empires": ["Azure Nebula", "Copper Star"],
             "winner": "Azure Nebula"}])

    def test_corrupt_baseline(self):
        for bad in (b"{not json", b"[]", b'{"version":1,"year":3000,"empires":{"1":3}}', b"\xff"):
            with self.subTest(bad=bad):
                with open(self.base, "wb") as f:
                    f.write(bad)
                self.edit(lambda g: g.player(1).set_enemy(2, True))
                g = self.turn(lambda t: self.conquer(t, 2, 1))
                self.assertEqual([e["type"] for e in self.read()["events"]], ["world_changed"])
                self.assertEqual(self.read()["year"], g.year)
                self.assertIn("enemy baseline unreadable", self.log)
                with open(self.base) as f:
                    self.assertEqual(json.load(f)["year"], g.year)

    def test_unwritable_directory(self):
        self.turn()
        previous = self.read()
        pub = os.path.dirname(self.out)
        os.chmod(pub, 0o555)
        try:
            # Windows directory read-only attributes do not prevent creating files.
            if os.name == "nt" or os.geteuid() == 0:
                with mock.patch.object(pe.tempfile, "mkstemp", side_effect=PermissionError("SecretPlanet")):
                    g = self.turn()
            else:
                g = self.turn()
        finally:
            os.chmod(pub, 0o755)
        self.assertEqual(Game.load(self.dir).year, previous["year"] + 1)
        self.assertEqual(g.year, previous["year"] + 1)
        self.assertIn("could not write", self.log)
        self.assertNotIn("SecretPlanet", self.log)
        if os.path.exists(self.out):
            self.assertNotEqual(self.read()["year"], g.year)
        self.turn()
        self.assertEqual(self.read()["year"], g.year + 1)

    def test_injected_collection_exceptions(self):
        for target, attr in ((pe, "wars"), (pe.Year, "finish")):
            with self.subTest(attr=attr):
                self.turn()
                with mock.patch.object(target, attr, side_effect=RuntimeError("SecretPlanet Azure Nebula")):
                    g = self.turn(lambda t: self.battle(t))
                self.assertFalse(os.path.exists(self.out))
                self.assertIn("RuntimeError", self.log)
                self.assertNotIn("SecretPlanet", self.log)
                self.assertEqual(Game.load(self.dir).year, g.year)

    def test_battle_collection_error_keeps_turn_identical(self):
        other = tempfile.mkdtemp(prefix="estcon-other-")
        self.addCleanup(shutil.rmtree, other, True)
        shutil.copytree(self.dir, other, dirs_exist_ok=True)

        def scenario(t):
            self.battle(t, 3, 2, 1)

        with mock.patch("estcon.public_events.sum", create=True,
                        side_effect=RuntimeError("SecretPlanet")):
            self.turn(scenario)
        self.assertFalse(os.path.exists(self.out))
        self.assertIn("collection failed", self.log)
        self.assertNotIn("SecretPlanet", self.log)

        class Plain(maint.Turn):
            pass

        outer = self

        class Reference(Plain):
            def run_year(inner):
                outer.battle(inner, 3, 2, 1)
                inner.g.conquest.year += 1

        with mock.patch.dict(os.environ, {pe.ENV: ""}):
            maint.run(other, seed=5, turn_cls=Reference, backup=False, log=False,
                      write_rankings=False)
        a, b = files(self.dir), files(other)
        a.pop("EC2.LCK", None)
        b.pop("EC2.LCK", None)
        self.assertEqual(a, b)

    def test_no_publication_when_save_fails(self):
        self.turn()
        with open(self.out, "rb") as f:
            before = f.read()
        with open(self.base, "rb") as f:
            base_before = f.read()
        with mock.patch.object(Game, "save", side_effect=OSError("save failed")):
            with self.assertRaises(OSError):
                self.turn(lambda t: self.battle(t))
        with open(self.out, "rb") as f:
            self.assertEqual(f.read(), before)
        with open(self.base, "rb") as f:
            self.assertEqual(f.read(), base_before)

    def test_failed_atomic_replace_keeps_new_state_or_marks_old(self):
        self.turn()
        real = os.replace

        def replace(src, dst):
            if dst == self.out:
                raise OSError("disk full")
            return real(src, dst)

        with mock.patch.object(pe.os, "replace", side_effect=replace):
            # Game saving also uses os.replace; only the events file fails.
            g = self.turn()
        self.assertEqual(Game.load(self.dir).year, g.year)
        self.assertFalse(os.path.exists(self.out))
        self.assertEqual(os.listdir(os.path.dirname(self.out)), [])

    def test_actual_years_are_identical(self):
        other = tempfile.mkdtemp(prefix="estcon-other-")
        self.addCleanup(shutil.rmtree, other, True)
        shutil.copytree(self.dir, other, dirs_exist_ok=True)
        for _ in range(3):
            self.turn(real=True)
            with mock.patch.dict(os.environ, {pe.ENV: ""}):
                maint.run(other, seed=5, backup=False, log=False, write_rankings=False)
        a, b = files(self.dir), files(other)
        a.pop("EC2.LCK", None)
        b.pop("EC2.LCK", None)
        self.assertEqual(a, b)

    def test_multi_year_and_disabled(self):
        self.turn()
        state = {"n": 0}

        def scenario(t):
            state["n"] += 1
            if state["n"] == 1:
                self.conquer(t, 2, 1)
            else:
                t.g.player(4).set_enemy(3, True)
        g = self.turn(scenario, years=2)
        self.assertEqual(self.read(), {"schema_version": 1, "year": g.year, "events": [
            {"type": "war_declared", "empire": "Violet Moon", "enemy": "Golden Comet"}]})
        before = files(self.root)
        with mock.patch.dict(os.environ, {pe.ENV: ""}):
            maint.run(self.dir, seed=5, backup=False, log=False)
        self.assertEqual(files(self.root), before)


if __name__ == "__main__":
    unittest.main()
