# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 9] DOOR32.SYS, CHAIN.TXT and the multi-node game lock."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from helpers import fresh, session, JOIN
from estcon import lock, maint
from estcon.doors import read_drop
from estcon.__main__ import main

DOOR32 = "2\n7\n38400\nMystic BBS 1.12\n12\nChris Nystrom\nCHRIS TEST\n100\n45\n1\n3\n"
CHAIN = ("12\nCHRIS TEST\nChris Nystrom\n\n42\nM\n0\n11/26/26\n80\n25\n100\n0\n1\n0\n1\n"
         "1800.00\nC:\\WWIV\\GFILES\\\nC:\\WWIV\\DATA\\\nC:\\WWIV\\LOG\\\n38400\n1\nMy BBS\nSysop\n")


def drop(name, text):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, name), "w", newline="\r\n") as fh:
        fh.write(text)
    return d


class DropFileTest(unittest.TestCase):
    def test_door32(self):
        info = read_drop(drop("DOOR32.SYS", DOOR32))
        self.assertEqual((info.user, info.ansi, info.minutes, info.node, info.comm_type, info.handle),
                         ("CHRIS TEST", True, 45, 3, 2, 7))

    def test_chain_txt(self):
        info = read_drop(drop("CHAIN.TXT", CHAIN))
        self.assertEqual((info.user, info.ansi, info.minutes), ("CHRIS TEST", False, 30))

    def test_door32_is_preferred_in_a_directory(self):
        d = drop("DOOR32.SYS", DOOR32)
        with open(os.path.join(d, "DORINFO1.DEF"), "w") as fh:
            fh.write("x\n" * 12)
        self.assertTrue(read_drop(d).source.endswith("DOOR32.SYS"))


class LockTest(unittest.TestCase):
    def test_second_node_is_told_who_is_in(self):
        d = fresh()
        session(d, JOIN + ["q", "y"])
        held = lock.GameLock(d, "CHRIS TEST on node 1").acquire()
        try:
            out = session(d, ["n"], user="JANE DOE")
            self.assertIn("The game is in use right now: CHRIS TEST on node 1 since", out)
            with self.assertRaises(lock.Busy):
                maint.run(d, seed=1)
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["maint", d, "--seed", "1"]), 3)
            self.assertIn("turn not run", buf.getvalue())
        finally:
            held.release()
        maint.run(d, seed=1)                     # free again
        self.assertEqual(lock.GameLock(d).holder(), "")

    def test_waiting_player_gets_in_when_free(self):
        d = fresh()
        held = lock.GameLock(d, "the turn program").acquire()
        import threading
        threading.Timer(0.3, held.release).start()
        out = session(d, ["", "y", "q"], user="JANE DOE")
        self.assertIn("Waiting...", out)
        self.assertIn("FIRST TIME", out)

    def test_session_holds_the_lock_while_playing(self):
        d = fresh()
        seen = []
        from estcon import game
        real = game._play

        def spy(path, t, user):
            try:
                lock.GameLock(path).acquire()
                seen.append("free")
            except lock.Busy as b:
                seen.append(b.holder)
            real(path, t, user)
        game._play = spy
        try:
            session(d, ["q"])
        finally:
            game._play = real
        self.assertTrue(seen[0].startswith("CHRIS TEST on node 1"), seen)
