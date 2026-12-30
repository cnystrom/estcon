# EC 2.0 - public domain (Unlicense). See LICENSE.
import io
import random
import shutil
import tempfile
import unittest
from unittest import mock

from helpers import fresh
from estcon import config, maint
from estcon.formats import BB, DD, Player
from estcon.game import Session
from estcon.state import Game
from estcon.term import Term


class FleetListTest(unittest.TestCase):
    def setUp(self):
        self.d = fresh(seed=7)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.g = Game.load(self.d)

    def chain(self, g, kind="fleet", e=1):
        pl = g.player(e)
        recs = g.fleets if kind == "fleet" else g.bases
        i = getattr(pl, kind + "_first")
        out, prev = [], 0
        while i:
            self.assertNotIn(i, [r.index for r in out])
            r = recs[i - 1]
            self.assertEqual(r.owner, e)
            self.assertEqual(r.index, i)
            self.assertEqual(r.prev, prev)
            out.append(r)
            prev, i = i, r.next
        self.assertEqual(getattr(pl, kind + "_last"), prev)
        return out

    def add(self, g=None, e=1, n=2):
        g = g or self.g
        p = g.planets[g.player(e).home - 1]
        f = g.new_fleet(e, p.x, p.y)
        f.dd = n
        f.max_speed = f.slowest()
        return f

    def clear(self, g=None, e=1):
        g = g or self.g
        while g.player(e).fleet_first:
            g.delete_fleet(g.fleets[g.player(e).fleet_first - 1])

    def ui(self, lines):
        self.g.save()
        term = Term(io.StringIO("".join(str(x) + "\n" for x in lines)), io.StringIO(), ansi=False)
        return Session(self.g, term, 1)

    def test_create_in_empty_and_nonempty_lists_both_modes(self):
        for mode in ("original", "improved"):
            config.set_classic_rules(self.d, mode)
            for empty in (False, True):
                with self.subTest(mode=mode, empty=empty):
                    g = self.g = Game.load(self.d)
                    if empty:
                        self.clear(g)
                        self.assertEqual((g.player(1).fleet_first, g.player(1).fleet_last), (0, 0))
                    for _ in range(2):
                        f = self.add(g)
                        self.assertIs(self.chain(g)[-1], f)
                    g.save()
                    with open(g.f("PLAYER.DAT"), "rb") as fh:
                        self.assertEqual(len(fh.read()), len(g.players) * Player.SIZE)
                    loaded = Game.load(self.d)
                    self.assertEqual([f.index for f in self.chain(loaded)],
                                     [f.index for f in self.chain(g)])
                    self.chain(loaded, e=2)

    def test_commission_and_reuse_freed_record(self):
        g = self.g
        removed = self.chain(g)[1]
        slot = removed.index
        g.delete_fleet(removed)
        p = g.planets[g.player(1).home - 1]
        p.set_stardock(DD, 3)
        ui = self.ui([])
        f = ui.commission_fleet(p, take={DD: 3}, quiet=True)
        self.assertEqual(f.index, slot)
        self.assertEqual(Game.load(self.d).player(1).fleet_last, f.index)
        self.chain(Game.load(self.d))

    def test_delete_head_middle_tail(self):
        for blank in (True, False):
            for pos in (0, 1, -1):
                with self.subTest(blank=blank, pos=pos):
                    self.clear()
                    self.chain(self.g)
                    for _ in range(3):
                        self.add()
                    fl = self.chain(self.g)
                    self.g.delete_fleet(fl[pos], blank=blank)
                    self.chain(self.g)

    def test_player_detach_merge_transfer(self):
        g = self.g
        host = self.chain(g)[2]
        host.dd = max(host.dd, 2)

        ui = self.ui([host.number])
        with mock.patch.object(ui, "split_ships", return_value={"dd": 1}):
            ui.detach()
        tail = self.chain(g)[-1]
        self.assertIsNot(tail, host)

        ui = self.ui([tail.number, host.number])
        ui.merge()
        self.chain(g)

        a = self.add(g, n=1)
        ui = self.ui([a.number, host.number])
        with mock.patch.object(ui, "split_ships", return_value={"dd": 1}):
            ui.transfer()
        self.assertFalse(any(f is a for f in self.chain(g)))

        b = self.add(g, n=1)
        ui = self.ui([])
        ui.merge_into(b, host)
        self.chain(g)

    def test_turn_merge_salvage_and_destruction(self):
        g = self.g
        t = maint.Turn(g, random.Random(1))
        fl = self.chain(g)
        host = fl[0]
        a = self.add(g)
        t.merge(host, a)
        self.chain(g)

        b = self.add(g)
        t.salvage(b, g.planets[g.player(1).home - 1], "", "")
        self.chain(g)

        p = g.planets[g.player(1).home - 1]
        c = self.add(g)
        enemy = g.new_fleet(2, p.x, p.y)
        enemy.bb = 2
        self.chain(g, e=2)

        def destroy(x, y, sx, sy):
            sx.update({k: 0 for k in sx})
            return False, False

        with mock.patch.object(t, "fight", side_effect=destroy):
            t.battle(c, enemy, forced=True)
        self.assertFalse(c.owner)
        self.chain(g)

    def test_ai_creates_fleets_during_turn_both_modes(self):
        from estcon import ai
        for mode in ("original", "improved"):
            with self.subTest(mode=mode):
                config.set_classic_rules(self.d, mode)
                g = Game.load(self.d)
                pl = g.player(1)
                pl.active = maint.Turn.ROGUE
                home = g.planets[pl.home - 1]
                for f in list(g.fleets_of(1)):
                    g.delete_fleet(f)
                t = maint.Turn(g, random.Random(1))
                counts = []
                original = g.new_fleet

                def track(*args, **kwargs):
                    f = original(*args, **kwargs)
                    counts.append(g.player(1).fleet_last == f.index)
                    return f

                with mock.patch.object(g, "new_fleet", side_effect=track):
                    home.set_stardock(DD, 2)
                    planner = ai.Planner(t, 1, home, "normal", True)
                    planner.commission(home, {DD: 2})
                self.assertEqual(counts, [True])
                self.chain(g)

    def test_starbases(self):
        g = self.g
        p = g.planets[g.player(1).home - 1]
        for pos in (0, 1, -1, 0, 0):
            a, b, c = [g.new_base(1, p) for _ in range(3)]
            self.assertIs(self.chain(g, "base")[-1], c)
            lst = self.chain(g, "base")
            g.delete_base(lst[pos])
            self.chain(g, "base")

        # Destroyed starbases are removed by end-of-turn packing.
        lst = self.chain(g, "base")
        target = lst[-1]
        f = g.new_fleet(2, target.x, target.y)
        f.bb = 10
        t = maint.Turn(g, random.Random(1))
        with mock.patch.object(t, "base_fight", return_value=0):
            t.base_battle(f, target)
        self.assertEqual(target.owner, 0)
        g.compact_bases()
        self.chain(g, "base")

    def test_existing_save_with_stale_tail_loads_and_repairs(self):
        initial_count = len(self.g.fleets_of(1))
        initial = tempfile.mkdtemp(prefix="estcon-initial-")
        self.addCleanup(shutil.rmtree, initial, True)
        self.g.save()
        shutil.copytree(self.d, initial, dirs_exist_ok=True)

        def restore_initial():
            restored = Game.load(initial)
            restored.path = self.d
            return restored
        # Simulate a save written by the old code.
        for bad in (1, 0):
            with self.subTest(bad=bad):
                g = restore_initial()
                g.save()
                new = self.add(g)
                g.player(1).fleet_last = bad
                g.save()

                loaded = Game.load(self.d)
                self.assertEqual(len(loaded.fleets_of(1)), initial_count + 1)
                tail = loaded.fleets[new.index - 1]
                loaded.delete_fleet(tail)
                self.chain(loaded)

                loaded = Game.load(self.d)
                self.add(loaded)
                self.chain(loaded)

                loaded = Game.load(self.d)
                loaded.delete_fleet(loaded.fleets[loaded.player(1).fleet_first - 1])
                self.chain(loaded)

        g = Game.load(self.d)
        g.player(1).fleet_last = 0
        g.save()
        maint.run(self.d, seed=3, backup=False, log=False)
        self.chain(Game.load(self.d))


if __name__ == "__main__":
    unittest.main()
