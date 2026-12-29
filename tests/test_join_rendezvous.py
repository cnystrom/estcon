# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Join and Rendezvous fleets merge in the turn they reach each other."""
import random
import shutil
import unittest

from helpers import fresh
from estcon import compat, config, maint, rules as R
from estcon.state import Game


class JoinRendezvousTests(unittest.TestCase):
    def setUp(self):
        self.dirs = []
        self.original = compat.ORIGINAL
        compat.ORIGINAL = False

    def tearDown(self):
        compat.ORIGINAL = self.original
        for d in self.dirs:
            shutil.rmtree(d, ignore_errors=True)

    def modes(self, repeat=1):
        for mode in ("original", "improved"):
          for k in range(repeat):
            with self.subTest(mode=mode, case=k):
                self.d = fresh(seed=1)
                self.dirs.append(self.d)
                config.set_classic_rules(self.d, mode)
                self.g = Game.load(self.d)
                for e in range(1, 5):
                    self.g.player(e).active = 1
                self.g.fleet_by_number(1, 2).mission = R.GUARD_WORLD
                yield mode

    def fleet(self, n):
        return self.g.fleet_by_number(1, n)

    def place(self, f, x, y, fx=0.2, fy=0.2):
        f.x, f.y, f.fx, f.fy, f.tick = x, y, fx, fy, 0.0

    def turn(self):
        self.g.save()
        g = Game.load(self.d)
        maint.Turn(g, random.Random(1)).run_year()
        g.save()
        self.g = Game.load(self.d)
        return self.g

    def join(self, f, host_id, flag34):
        f.mission, f.tx, f.ty, f.speed, f.flag34 = R.JOIN, f.x, f.y, f.max_speed, flag34
        f.join_host = host_id

    def rendezvous(self, f, x, y, speed, flag34=0):
        f.mission, f.tx, f.ty, f.speed, f.flag34 = R.RENDEZVOUS, x, y, speed, flag34

    def test_join_stationary_host(self):
        for host_id in (1, 300):
            for _ in self.modes():
                    host, j = self.fleet(1), self.fleet(3)
                    host.number = host_id
                    self.place(host, 13, 13)
                    host.mission, host.speed = R.NONE, 0
                    self.place(j, 10, 13)
                    self.join(j, host_id, 0)
                    self.turn()
                    self.assertIsNone(self.fleet(3))
                    self.assertEqual(self.fleet(host_id).dd, 1)

    def test_join_merges_on_entering_the_hosts_sector(self):
        # byte 34 = 1 (left from an earlier order): the joiner used to keep
        # going to the centre and into orbit, and could end the year in the
        # host's sector without merging
        for host_id in (1, 300):
            for _ in self.modes():
                    host, j = self.fleet(1), self.fleet(3)
                    host.number = host_id
                    self.place(host, 13, 13)
                    host.mission, host.speed = R.NONE, 0
                    self.place(j, 4, 13)
                    self.join(j, host_id, 1)
                    j.speed = 2
                    reached = None
                    for yr in range(1, 8):
                        self.turn()
                        j = self.fleet(3)
                        if j is None:
                            reached = yr
                            break
                        self.assertNotEqual((j.x, j.y), (13, 13),
                                            f"turn {yr}: in host sector, not merged")
                    self.assertIsNotNone(reached)
                    self.assertEqual(self.fleet(host_id).dd, 1)

    def test_join_moving_host(self):
        for _ in self.modes():
            host, j = self.fleet(1), self.fleet(3)
            self.place(host, 13, 13)
            host.mission, host.tx, host.ty, host.speed, host.flag34 = R.MOVE, 13, 17, 2, 0
            self.place(j, 10, 13)
            self.join(j, 1, 0)
            self.turn()
            self.assertIsNone(self.fleet(3))
            self.assertEqual(self.fleet(1).dd, 1)

    def test_join_already_together(self):
        for flag in (0, 1):
            for _ in self.modes():
                host, j = self.fleet(1), self.fleet(3)
                self.place(host, 13, 13)
                host.mission, host.speed = R.NONE, 0
                self.place(j, 13, 13, fx=0.8)
                self.join(j, 1, flag)
                self.turn()
                self.assertIsNone(self.fleet(3))
                self.assertEqual(self.fleet(1).dd, 1)

    def test_rendezvous_same_turn(self):
        for sb in (6, 3):
            for _ in self.modes():
                a, b = self.fleet(1), self.fleet(3)
                a.dd = 1
                self.place(a, 16, 13)
                self.place(b, 10, 13)
                self.rendezvous(a, 13, 13, sb)
                self.rendezvous(b, 13, 13, 6)
                self.turn()
                left = [f for f in (self.fleet(1), self.fleet(3)) if f]
                self.assertEqual(len(left), 1)
                self.assertEqual(left[0].dd, 2)
                self.assertEqual((left[0].x, left[0].y), (13, 13))

    def test_rendezvous_later_arrivals_merge_with_waiting_fleet(self):
        for _ in self.modes():
            a, b, c = self.fleet(1), self.fleet(3), self.fleet(4)
            a.dd = 1
            self.place(a, 12, 13)
            self.place(c, 13, 8)
            self.place(b, 13, 3)
            self.rendezvous(a, 13, 13, 6)
            self.rendezvous(c, 13, 13, 3, flag34=1)
            self.rendezvous(b, 13, 13, 2)
            self.turn()
            self.assertIsNotNone(self.fleet(3))
            self.assertEqual(self.fleet(1).dd, 1)
            self.turn()
            self.assertIsNone(self.fleet(4))
            self.assertEqual(self.fleet(1).dd, 2)
            for _ in range(3):
                self.turn()
            self.assertIsNone(self.fleet(3))
            self.assertEqual(self.fleet(1).dd, 3)

    def test_rendezvous_into_system_merges_on_entering_sector(self):
        for _ in self.modes():
            a, b = self.fleet(1), self.fleet(3)
            a.dd = 1
            self.place(a, 13, 13)
            self.rendezvous(a, 13, 13, 6)
            self.place(b, 13, 9)
            self.rendezvous(b, 13, 13, 1, flag34=1)
            for yr in range(1, 7):
                self.turn()
                b = self.fleet(3)
                if b is None:
                    break
                self.assertNotEqual((b.x, b.y), (13, 13),
                                    f"turn {yr}: at rendezvous point, not merged")
            self.assertIsNone(self.fleet(3))
            self.assertEqual(self.fleet(1).dd, 2)

    def test_lab_original_keeps_old_rendezvous(self):
        list(self.modes())
        compat.ORIGINAL = True
        a, b = self.fleet(1), self.fleet(3)
        a.dd = 1
        self.place(a, 16, 13)
        self.place(b, 10, 13)
        self.rendezvous(a, 13, 13, 6)
        self.rendezvous(b, 13, 13, 6)
        self.turn()
        self.assertIsNotNone(self.fleet(1))
        self.assertIsNotNone(self.fleet(3))


if __name__ == "__main__":
    unittest.main()
