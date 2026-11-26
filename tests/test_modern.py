# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 10] --modern-term: UTF-8 box drawing and telnet line
editing, off by default."""
import io
import socket
import unittest

from helpers import fresh, JOIN
from estcon.term import Term
from estcon.game import play
from estcon.telnet import SockIO, IAC, WILL, ECHO, SGA


def run(d, keys, modern):
    out = io.StringIO()
    t = Term(io.StringIO("".join(k + "\n" for k in keys)), out, ansi=False)
    t.modern = modern
    play(d, t, "CHRIS TEST")
    return out.getvalue()


class BoxTest(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(Term().modern)
        d = fresh()
        out = run(d, JOIN + ["v", "", "", "q", "y"], modern=False)
        self.assertNotIn("\u2500", out)
        self.assertIn("    +---", out)
        out.encode("cp437")                      # still plain CP437 text

    def test_starmap_and_rules_in_box_drawing(self):
        d = fresh()
        out = run(d, JOIN + ["v", "", "", "", "f", "o", "1", "a", "q", "q", "y"], modern=True)
        self.assertIn("    \u250c\u2500\u2500", out)
        self.assertIn("\u2518", out)
        self.assertIn("\u2502", out)
        self.assertIn("\u2500" * 79, out)        # the mission list's rule


class LineEditTest(unittest.TestCase):
    def pair(self, modern):
        a, b = socket.socketpair()
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        return SockIO(a, modern=modern), b

    def test_negotiates_and_edits(self):
        sio, client = self.pair(True)
        self.assertEqual(client.recv(9), bytes([IAC, WILL, ECHO, IAC, WILL, SGA, IAC, 253, SGA]))
        # type "fleet", Left x2, "X", Backspace, Delete, End, "!" -> "flet!"
        client.sendall(b"fleet\x1b[D\x1b[DX\x7f\x1b[3~\x1b[F!\r\n")
        self.assertEqual(sio.readline(), "flet!\n")
        # Ctrl-U clears; Up brings back the last line
        client.sendall(b"junk\x15ok\r\n")
        self.assertEqual(sio.readline(), "ok\n")
        client.sendall(b"\x1b[A\x1b[A\r\n")
        self.assertEqual(sio.readline(), "flet!\n")
        client.sendall("\u00e9t\u00e9\r\n".encode("utf-8"))
        self.assertEqual(sio.readline(), "\u00e9t\u00e9\n")

    def test_default_keeps_client_line_mode_and_cp437(self):
        sio, client = self.pair(False)
        client.sendall(b"abc\x7f\r\n")            # no editing: the client does that
        self.assertEqual(sio.readline(), "abc\x7f\n")
        sio.write("\u2591")
        self.assertEqual(client.recv(10), "\u2591".encode("cp437"))
