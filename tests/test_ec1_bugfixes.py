# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Regression tests for the seven EC1 fixes, in classic and improved games."""
import contextlib
import io
import os
import random
import re
import shutil
import socket
import sys
import unittest
from unittest import mock

from helpers import fresh
from estcon import ai, compat, config, game, live, maint, rules as R, turnlog, web
from estcon.formats import ARMY, BB, DD, ET
from estcon.game import Quit
from estcon.state import Game, JOINS, fill_intel
from estcon.term import Term, Hangup


class BugFixTests(unittest.TestCase):
    def setUp(self):
        self.dirs = []
        self.original = compat.ORIGINAL
        compat.ORIGINAL = False

    def tearDown(self):
        compat.ORIGINAL = self.original
        for d in self.dirs:
            shutil.rmtree(d, ignore_errors=True)

    def modes(self):
        for mode in ("original", "improved"):
            with self.subTest(mode=mode):
                self.d = fresh(seed=1)
                self.dirs.append(self.d)
                config.set_classic_rules(self.d, mode)
                self.g = Game.load(self.d)
                for e in range(1, 5):
                    pl = self.g.player(e)
                    pl.active = 1
                    pl.handle = f"PLAYER{e}"
                self.g.save()
                self.mode = mode
                yield mode

    def fleet(self, n, e=1):
        return self.g.fleet_by_number(e, n)

    def session(self, lines=()):
        self.out = io.StringIO()
        text = "".join(str(x) + "\n" for x in lines)
        return game.Session(self.g, Term(io.StringIO(text), self.out), 1)

    def place(self, f, x, y, tick=1.0):
        f.x, f.y = x, y
        f.fx = f.fy = 0.5
        f.tick = tick

    def target(self):
        return next(p for p in self.g.planets if p.owner == 2)

    def invader(self, mission=R.INVADE):
        p = self.target()
        p.armies, p.batteries = 1, 0
        f = self.fleet(3)
        f.dd, f.tt_loaded = 2, 20
        f.max_speed = 5
        self.place(f, p.x, p.y)
        f.mission, f.tx, f.ty, f.speed, f.flag34 = mission, p.x, p.y, 5, 1
        return f, p

    def guard(self, p, ships=20):
        b = self.fleet(3, 2)
        b.dd = 0
        b.bb = ships
        b.max_speed = 4
        b.roe = 0
        self.place(b, p.x, p.y)
        b.mission, b.tx, b.ty, b.speed, b.flag34 = R.GUARD_WORLD, p.x, p.y, 0, 1
        return b

    # 1. rounding
    def test_whole_numbers_round_down_and_other_precision_remains(self):
        for _ in self.modes():
            p = self.g.owned(1)[0]
            p.production, p.stored = 24.8, 19.9
            s = self.session()
            s.planet_list(True)
            s.planet_detail(p)
            out = self.out.getvalue()
            self.assertIn("Current production : 24.8", out)
            self.assertIn("Stored points      : 19.9", out)
            self.assertIn("(24% efficiency)", out)
            row = next(line for line in out.splitlines() if line.startswith(p.name))
            self.assertRegex(row, r"\)\s+24\s+100\s+19\s")
            self.assertEqual(maint.pround(24.8), 24)
            self.assertEqual(maint.pround(-1.2), -2)
            it = self.g.intel_for(1, self.g.planet_no(p))
            fill_intel(self.g, it, p, full=True)
            self.assertEqual((it.production, it.stored), (24, 19))

            f = self.fleet(3)
            f.tt, f.tt_loaded = 1, 3
            left = f.ships()
            left[5] = 2                 # troop transports
            maint.Turn(self.g, random.Random(1)).apply_losses(f, left)
            self.assertEqual((f.tt_loaded, f.tt), (1, 1))

            self.assertEqual(R.salvage_value({DD: 1, ET: 1}), 13)
            p.stored = 1.23456
            p.production = 20.0
            self.g.player(1).tax = 65
            t = maint.Turn(self.g, random.Random(1))
            with mock.patch.object(R, "growth", return_value=20.123):
                t.economy()
            self.assertAlmostEqual(p.stored, round(1.23456 + R.revenue(20.123, 65), 4), places=6)

            compat.ORIGINAL = True
            try:
                self.assertEqual(maint.pround(24.8), 25)
                self.assertEqual(R.down(24.8), 25)
            finally:
                compat.ORIGINAL = False

    # 2. conquest delay
    def test_conquered_world_waits_two_full_turns(self):
        for _ in self.modes():
            f, p = self.invader()
            for other in self.g.fleets_of(2):
                self.g.delete_fleet(other)
            t = maint.Turn(self.g, random.Random(1))
            t.pins = {"inv_ships": f.ships(), "lost_arm": 0}
            t.run_year()
            self.assertEqual(p.owner, 1)
            self.assertEqual((p.status, p.raw[R.CONQ]), (0, 2))

            for year in (1, 2):
                s = self.session([ARMY, 1, 0])
                s.specify(p)
                self.assertIn("still converting", self.out.getvalue())
                self.assertEqual(p.queued(ARMY), 0)
                p.set_queued(ARMY, 1)       # a stale or injected queue is discarded
                stored, armies = p.stored, p.armies
                t = maint.Turn(self.g, random.Random(year))
                t.run_year()
                self.assertEqual(p.queued(ARMY), 0)
                self.assertEqual(p.armies, armies)
                self.assertEqual(p.stored, stored)
                self.assertEqual(p.raw[R.CONQ], 2 - year)
                self.assertEqual(p.status, 0 if year == 1 else 2)
                self.g.save()
                self.g = Game.load(self.d)
                p = self.g.planet_at(p.x, p.y)

            s = self.session([ARMY, 1, 0])
            s.specify(p)
            self.assertEqual(p.queued(ARMY), 1)
            armies = p.armies
            maint.Turn(self.g, random.Random(3)).run_year()
            self.assertEqual(p.armies, armies + 1)
            self.assertEqual(p.status, 2)

    def test_computer_builds_and_legacy_conquered_worlds(self):
        for _ in self.modes():
            home = self.g.planets[self.g.player(1).home - 1]
            home.status, home.raw[R.CONQ], home.stored = 0, 2, 500
            pl = self.g.player(1)
            pl.autopilot = 1
            t = maint.Turn(self.g, random.Random(1))
            t.autopilot()
            self.assertFalse(any(home.queued(u) for u in range(1, 11)))

            planner = ai.Planner(t, 1, home, "hard", True, None)
            self.assertNotIn(self.g.planet_no(home), planner.builds(False))

            home.raw[R.CONQ] = 0            # conquered before the countdown existed
            s = self.session([ARMY, 1, 0])
            s.specify(home)
            self.assertIn("still converting", self.out.getvalue())
            pl.autopilot = 0
            maint.Turn(self.g, random.Random(1)).run_year()
            self.assertEqual((home.status, home.raw[R.CONQ]), (0, 1))
            maint.Turn(self.g, random.Random(1)).run_year()
            self.assertEqual((home.status, home.raw[R.CONQ]), (2, 0))

    # 3. calculator defaults
    def eta_menu(self, f, answers=("", "", "")):
        # fleet_menu reads its own command first
        s = self.session(["e", f.number, *answers, "q"])
        s.fleet_menu()
        return self.out.getvalue()

    def test_calculator_defaults_only_change_in_improved_mode(self):
        for mode in self.modes():
            f, host = self.fleet(3), self.fleet(1)
            self.place(f, 2, 2, 0)
            f.mission, f.tx, f.ty = R.MOVE, 4, 5
            out = self.eta_menu(f)
            expected = (4, 5) if mode == "improved" else (2, 2)
            self.assertIn(f"Enter X coordinate of the destination or <A>bort: [{expected[0]}]", out)
            self.assertIn(f"Enter Y coordinate of the destination or <A>bort: [{expected[1]}]", out)

            host.number = 999
            self.place(host, 6, 7)
            f.mission, f.tx, f.ty = R.JOIN, 4, 5
            f.join_host = 999
            out = self.eta_menu(f)
            expected = (6, 7) if mode == "improved" else (2, 2)
            self.assertIn(f"Enter X coordinate of the destination or <A>bort: [{expected[0]}]", out)
            self.assertIn(f"Enter Y coordinate of the destination or <A>bort: [{expected[1]}]", out)

            for mission, tx, ty in ((R.NONE, 4, 5), (R.MOVE, 0, 0)):
                f.mission, f.tx, f.ty = mission, tx, ty
                out = self.eta_menu(f)
                self.assertIn("Enter X coordinate of the destination or <A>bort: [2]", out)
                self.assertIn("Enter Y coordinate of the destination or <A>bort: [2]", out)

    # 4. join IDs and resilience
    def test_join_high_host_ids_save_reload_and_resolve(self):
        for _ in self.modes():
            for host_id in (255, 256, 999):
                with self.subTest(host=host_id):
                    self.g = Game.load(self.d)
                    f = self.fleet(3)
                    host = self.fleet(4)
                    if host is None:
                        self.fail("host missing")
                    host.number = host_id
                    self.place(f, 2, 2, 0)
                    self.place(host, 3, 2, 0)
                    host.mission, host.speed = R.NONE, 0
                    f.mission = R.NONE
                    s = self.session([R.JOIN, host_id, "", "y", ""])
                    s.order(f)
                    self.assertIn("Orders Received.", self.out.getvalue())
                    self.g = Game.load(self.d)
                    f, host = self.fleet(3), self.fleet(host_id)
                    self.assertEqual(f.mission, R.JOIN)
                    self.assertEqual(f.join_host, host_id)
                    self.assertEqual(f.raw[35], host_id if host_id <= 255 else 0)
                    self.assertEqual(os.path.exists(os.path.join(self.d, JOINS)), host_id > 255)
                    self.assertEqual(maint.travel_years(self.g, f, R.JOIN, f.tx, f.ty, f.flag34), 1)
                    s = self.session(["a"])
                    s.order(f)
                    self.assertIn(f"Join {game.ordinal(host_id)} Fleet", self.out.getvalue())

                    maint.run(self.d, seed=1, backup=True, log=True)
                    self.g = Game.load(self.d)
                    self.assertIsNone(self.fleet(3))
                    host = self.fleet(host_id)
                    self.assertEqual(host.dd, 2)
                    self.assertFalse(os.path.exists(os.path.join(self.d, JOINS)))
                    ok, bad = turnlog.replay(self.d, self.g.year - 1)
                    self.assertTrue(ok, bad)
                    # restore two destroyers for the next iteration
                    n = self.g.new_fleet(1, 2, 2)
                    self.assertEqual(n.number, 3)
                    n.dd, n.max_speed = 1, 6
                    host.dd = 1
                    host.number = 4
                    self.g.save()

    def test_join_sidecar_clears_on_change_delete_and_merge(self):
        for _ in self.modes():
            path = os.path.join(self.d, JOINS)

            def prepare():
                f = self.fleet(3)
                host = self.fleet(4) or self.fleet(300)
                host.number = 300
                self.place(f, 2, 2, 0)
                self.place(host, 8, 8, 0)
                f.mission = R.JOIN
                f.join_host = 300
                self.g.save()
                self.assertTrue(os.path.exists(path))
                return f, host

            f, host = prepare()
            self.g.compact_fleets()
            self.g.save()
            self.g = Game.load(self.d)
            self.assertEqual(self.fleet(3).join_host, 300)

            s = self.session([R.NONE, "y", ""])
            s.order(self.fleet(3))
            self.assertFalse(os.path.exists(path))

            f, host = prepare()
            self.g.delete_fleet(f, blank=False)
            self.g.save()
            self.assertFalse(os.path.exists(path))
            self.g = Game.load(self.d)

            # create a replacement fleet 3
            n = self.g.new_fleet(1, 2, 2)
            n.dd, n.max_speed = 1, 6
            f, host = prepare()
            self.g.delete_fleet(host)
            maint.Turn(self.g, random.Random(1)).run_year()
            self.g.save()
            self.assertFalse(os.path.exists(path))

    def test_join_live_sessions_merge(self):
        for _ in self.modes():
            host = self.fleet(4)
            host.number = 999
            self.g.save()
            a, b = live.Live(self.d, "a"), live.Live(self.d, "b")
            a.load()
            b.load()
            fa = a.g.fleet_by_number(1, 3)
            fa.mission = R.JOIN
            fa.join_host = 999
            a.sync()
            fb = b.g.fleet_by_number(1, 1)
            fb.roe = 3
            b.sync()
            self.assertEqual(b.g.fleet_by_number(1, 3).join_host, 999)
            self.assertEqual(Game.load(self.d).fleet_by_number(1, 3).join_host, 999)

            a.load()
            b.load()
            a.g.fleet_by_number(1, 3).join_host = 256
            b.g.fleet_by_number(1, 3).join_host = 257
            a.sync()
            with self.assertRaises(live.Conflict):
                b.sync()
            self.assertEqual(b.g.fleet_by_number(1, 3).join_host, 256)

            a.load()
            b.load()
            fa = a.g.fleet_by_number(1, 3)
            fa.mission = R.NONE
            a.sync()
            b.g.fleet_by_number(1, 1).roe = 4
            b.sync()
            self.assertFalse(os.path.exists(os.path.join(self.d, JOINS)))
            self.assertIsNone(b.g.fleet_by_number(1, 3)._join_ext)

    def test_invalid_join_is_rejected_before_confirmation(self):
        for _ in self.modes():
            f, host = self.fleet(3), self.fleet(4)
            self.place(f, 2, 2, 0)
            self.place(host, 3, 2, 0)
            s = self.session([R.JOIN, 4, "", "y", ""])
            s.order(f, group=[f, host])
            self.assertIn("cannot be joined", self.out.getvalue())
            self.assertNotIn("Proceed with orders?", self.out.getvalue())

            host.number = 1000
            s = self.session([R.JOIN, 1000, "", "y", ""])
            s.order(f)
            self.assertIn("cannot be joined", self.out.getvalue())
            self.assertNotIn("Proceed with orders?", self.out.getvalue())
            self.assertNotEqual(f.mission, R.JOIN)

    def test_unexpected_command_error_rolls_back_and_keeps_session(self):
        for _ in self.modes():
            lv = live.Live(self.d, "test")
            lv.load()
            out = io.StringIO()
            t = Term(io.StringIO("f\nq\ny\n"), out)
            t.user = "PLAYER1"
            s = game.Session(lv.g, t, 1, lv)

            def broken():
                lv.g.fleet_by_number(1, 3).dd = 99
                raise ValueError("broken order")

            err = io.StringIO()
            with mock.patch.object(s, "fleet_menu", side_effect=broken), contextlib.redirect_stderr(err):
                with self.assertRaises(Quit):
                    s.main_menu()
            self.assertIn("ValueError: broken order", err.getvalue())
            self.assertIn("Unsaved changes were discarded", out.getvalue())
            self.assertEqual(lv.g.fleet_by_number(1, 3).dd, 1)
            self.assertEqual(Game.load(self.d).fleet_by_number(1, 3).dd, 1)

            with mock.patch.object(s, "main_command", side_effect=Hangup()):
                with self.assertRaises(Hangup):
                    s.main_menu()

    def test_websocket_disconnect_reasons(self):
        a, b = socket.socketpair()
        try:
            io_ = web.WSIO(a, 0.01)
            self.assertIsNone(io_._byte())
            self.assertEqual(io_.close_reason, "idle timeout")
            b.close()
            io_.close_reason = ""
            self.assertIsNone(io_._byte())
            expected = ("connection closed by client", "[Errno 104] Connection reset by peer")
            if sys.platform == "win32":
                expected = ("connection closed by client",
                            "[WinError 10054] An existing connection was forcibly closed by the remote host")
            self.assertIn(io_.close_reason, expected)
        finally:
            a.close()
            b.close()

    # 5. speed
    def test_immediate_join_merge_and_saved_overspeed_fleets(self):
        for _ in self.modes():
            et, dd = self.fleet(1), self.fleet(3)
            dd.mission, dd.speed = R.MOVE, 6
            s = self.session([R.JOIN, 3, "y", ""])
            s.order(et)
            self.assertEqual(dd.et, 1)
            self.assertEqual((dd.max_speed, dd.speed), (3, 3))

            f = self.fleet(2)
            f.max_speed, f.speed = 6, 6
            f.mission, f.tx, f.ty = R.MOVE, 2, 2
            self.g.save()
            self.g = Game.load(self.d)
            f = self.fleet(2)
            s = self.session(["a"])
            s.order(f)
            self.assertEqual((f.max_speed, f.speed), (3, 3))

            f.max_speed, f.speed = 6, 6
            self.g.save()
            self.g = Game.load(self.d)
            t = maint.Turn(self.g, random.Random(1))
            t.run_year()
            f = self.fleet(2)
            self.assertEqual(f.max_speed, 3)
            self.assertLessEqual(f.speed, 3)

    # 6. ETA
    def estimates(self, text):
        return re.findall(r"Destination is (System|Sector) .*?time would be (\d+) year", text, re.S)

    def test_group_custom_speed_and_calculator_eta_agree(self):
        for _ in self.modes():
            p = self.target()
            dd, et = self.fleet(3), self.fleet(1)
            start = p.x - 6 if p.x > 6 else p.x + 6
            for f in (dd, et):
                self.place(f, start, p.y, 0)
                f.mission, f.speed = R.NONE, 0

            s = self.session([R.MOVE, p.x, p.y, "y", 2, "n"])
            s.order(dd, group=[dd, et])
            got = self.estimates(self.out.getvalue())
            initial = max(maint.travel_years(self.g, f, R.MOVE, p.x, p.y, 1, speed=3)
                          for f in (dd, et))
            custom = max(maint.travel_years(self.g, f, R.MOVE, p.x, p.y, 1, speed=2)
                         for f in (dd, et))
            self.assertEqual(got, [("System", str(initial)), ("System", str(custom))])
            self.assertIn("At speed 2, travel", self.out.getvalue())

            for answer, into, kind in (("y", 1, "System"), ("n", 0, "Sector")):
                out = self.eta_menu(dd, [p.x, p.y, answer])
                calc = self.estimates(out)
                s = self.session([R.MOVE, p.x, p.y, answer, "", "n"])
                s.order(dd)
                self.assertEqual(calc, self.estimates(self.out.getvalue()))
                self.assertEqual(calc[0][0], kind)

            # A world mission enters the system, as the calculator does with "yes".
            dd.tt_loaded = 1
            s = self.session([R.INVADE, p.x, p.y, "", "n"])
            s.order(dd)
            ordered = self.estimates(self.out.getvalue())
            dd.max_speed = dd.slowest()
            out = self.eta_menu(dd, [p.x, p.y, "y"])
            self.assertEqual(ordered, self.estimates(out))

    # 7. blockade
    def test_blockade_stops_invade_blitz_and_bombard_even_if_damaged(self):
        for _ in self.modes():
            for mission in (R.INVADE, R.BLITZ, R.BOMBARD):
                with self.subTest(mission=mission):
                    self.g = Game.load(self.d)
                    f, p = self.invader(mission)
                    b = self.guard(p, 20)
                    for other in self.g.fleets_of(2):
                        if other is not b:
                            self.g.delete_fleet(other)
                    t = maint.Turn(self.g, random.Random(1))

                    def damaged(a, c, sa, sb):
                        sa[BB] -= 1
                        return False, False

                    with mock.patch.object(t, "fight", side_effect=damaged) as fight:
                        t.arrive(f)
                    self.assertEqual(fight.call_count, 1)
                    self.assertEqual(b.bb, 19)
                    self.assertEqual(p.owner, 2)
                    self.assertEqual(p.armies, 1)
                    self.assertEqual((f.mission, f.speed), (R.NONE, 0))

    def test_landing_allowed_only_after_all_blockaders_are_cleared(self):
        for _ in self.modes():
            f, p = self.invader(R.INVADE)
            b1 = self.guard(p, 1)
            b2 = self.fleet(4, 2)
            self.place(b2, p.x, p.y)
            b2.mission, b2.tx, b2.ty, b2.speed = R.GUARD_WORLD, p.x, p.y, 0

            t = maint.Turn(self.g, random.Random(1))
            calls = []

            def destroy_guard(a, c, sa, sb):
                calls.append(a.number)
                for u in sa:
                    sa[u] = 0
                return False, False

            t.pins = {"inv_ships": f.ships(), "lost_arm": 0}
            with mock.patch.object(t, "fight", side_effect=destroy_guard):
                t.arrive(f)
            self.assertEqual(sorted(calls), [1, 2, 3, 4])
            self.assertEqual(p.owner, 1)

    def test_destroyed_attacker_does_not_land(self):
        for _ in self.modes():
            f, p = self.invader(R.BLITZ)
            self.guard(p, 20)
            t = maint.Turn(self.g, random.Random(1))

            def destroy_attacker(a, c, sa, sb):
                for u in sb:
                    sb[u] = 0
                return False, False

            with mock.patch.object(t, "fight", side_effect=destroy_attacker):
                t.arrive(f)
            self.assertEqual(p.owner, 2)
            self.assertEqual(f.total_ships(), 0)


if __name__ == "__main__":
    unittest.main()
