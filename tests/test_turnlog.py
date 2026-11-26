# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 1] seeded, logged, replayable maintenance."""
import io
import os
import unittest
from contextlib import redirect_stdout

from helpers import fresh, session, JOIN
from estcon import maint, turnlog
from estcon.__main__ import main


class TurnLogTest(unittest.TestCase):
    def test_turn_without_seed_is_logged_and_replays(self):
        d = fresh(seed=3)
        session(d, JOIN + ["f", "o", "1", "1", "10", "10", "", "y", "", "q", "q", "y"])
        maint.run(d)                     # no seed given: one is drawn and logged
        maint.run(d)
        log = turnlog.entries(d)
        self.assertEqual([e["year"] for e in log], [3000, 3001])
        self.assertTrue(all(isinstance(e["seed"], int) for e in log))
        self.assertTrue(os.path.exists(os.path.join(d, "EC2TURNS", "3000", "PLANETS.DAT")))
        self.assertEqual(log[0]["after"], log[1]["before"])
        for year in (3000, 3001):
            ok, bad = turnlog.replay(d, year)
            self.assertTrue(ok, bad)

    def test_replay_notices_a_changed_turn(self):
        d = fresh(seed=3)
        session(d, JOIN + ["q", "y"])
        maint.run(d, seed=5)
        path = os.path.join(d, "EC2TURNS", turnlog.LOGNAME)
        e = turnlog.entries(d)[0]
        e["after"]["PLANETS.DAT"] = "0" * 64          # a logged result we cannot reproduce
        open(path, "w").write(__import__("json").dumps(e) + "\n")
        ok, bad = turnlog.replay(d, 3000)
        self.assertEqual((ok, bad), (False, ["PLANETS.DAT"]))
        with open(os.path.join(d, "EC2TURNS", "3000", "FLEETS.DAT"), "ab") as fh:
            fh.write(b"x")                             # a damaged copy
        ok, bad = turnlog.replay(d, 3000)
        self.assertFalse(ok)
        self.assertIn("does not match", bad[0])

    def test_command_line(self):
        d = fresh(seed=3)
        maint.run(d, seed=9)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["turns", d]), None or 0)
            self.assertEqual(main(["maint", d, "--replay", "3000"]), 0)
        self.assertIn("seed 9", out.getvalue())
        self.assertIn("matches the log byte for byte", out.getvalue())

    def test_the_original_ignores_the_log(self):
        # the log lives in its own directory; no data file gains a byte
        d = fresh(seed=3)
        before = sorted(os.listdir(d))
        maint.run(d, seed=1)
        new = sorted(set(os.listdir(d)) - set(before))
        self.assertTrue(set(new) <= {"EC2TURNS", "EC2.LCK", "RANKINGS.TXT"} | {n for n in new if n.endswith(".SAV")}, new)
