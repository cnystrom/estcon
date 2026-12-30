# EC 2.0 - public domain (Unlicense). See LICENSE.
import os
import tempfile
import threading
import socket
import time
import unittest

from helpers import fresh, session, JOIN
from estcon.state import Game
from estcon.formats import DD
from estcon import rules as R
from estcon.doors import read_drop


class SessionTest(unittest.TestCase):
    def test_join_names_empire(self):
        d = fresh()
        out = session(d, JOIN + ["q", "y"])
        g = Game.load(d)
        pl = g.player(1)
        self.assertEqual((pl.active, pl.name, pl.tax), (1, "Alpha", 50))
        self.assertEqual(pl.handle, "CHRIS TEST")
        self.assertEqual(g.planets[pl.home - 1].name, "Homeworld")
        self.assertIn("MAIN COMMAND", out)

    def test_plain_mode_has_no_escapes(self):
        d = fresh()
        out = session(d, JOIN + ["d", "", "q", "y"], ansi=False)
        self.assertNotIn("\x1b", out)
        out = session(d, ["", "q", "y"], ansi=True)  # returning player
        self.assertIn("\x1b[", out)

    def test_join_order_when_together_sets_host(self):
        d = fresh()
        session(d, JOIN + ["f", "o", "4", "13", "3", "n", "y", "q", "q", "y"])
        g = Game.load(d)
        f4 = g.fleet_by_number(1, 4)
        self.assertEqual((f4.mission, f4.raw[35], f4.speed), (13, 3, f4.max_speed))

    def test_merge_now_unlinks_but_keeps_record(self):
        d = fresh()
        before = Game.load(d)
        dd3 = before.fleet_by_number(1, 3).dd
        session(d, JOIN + ["f", "o", "4", "13", "3", "y", "", "q", "q", "y"])
        g = Game.load(d)
        self.assertIsNone(g.fleet_by_number(1, 4))
        self.assertEqual(g.fleet_by_number(1, 3).dd, dd3 + 1)
        self.assertEqual(g.player(1).fleet_last, 3)
        self.assertEqual(len(g.fleets), len(before.fleets))

    def test_message_to_unjoined_empire_is_refused(self):
        d = fresh()
        out = session(d, JOIN + ["g", "c", "2", "0", "q", "q", "y"])
        self.assertIn("Invalid response", out)
        self.assertEqual(Game.load(d).player(2).msg_first, 0)

    def test_build_with_typeahead(self):
        d = fresh()
        session(d, JOIN + ["p;b;s;1;2;0", "q", "q", "q", "y"])
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        self.assertEqual(home.queued(DD), 2)

    def test_build_respects_points(self):
        d = fresh()
        session(d, JOIN + ["p", "b", "s", "3", "0", "q", "q", "q", "y"])
        g = Game.load(d)
        home = g.planets[g.player(1).home - 1]
        self.assertEqual(home.queued(3), 0)    # 45 > 35 points

    def test_tax_and_fleet_order(self):
        d = fresh(seed=3)
        g = Game.load(d)
        hp = g.planets[g.player(1).home - 1]
        free = min((p for p in g.planets if not p.owner),
                   key=lambda p: R.distance(hp.x, hp.y, p.x, p.y))
        session(d, JOIN + ["p", "t", "65", "q", "f", "o", "3", "9",
                           str(free.x), str(free.y), "", "y", "q", "q", "y"])
        g = Game.load(d)
        self.assertEqual(g.player(1).tax, 65)
        f = g.fleet_by_number(1, 3)
        self.assertEqual((f.mission, f.tx, f.ty, f.speed), (R.VIEW, free.x, free.y, 6))

    def test_message_round_trip(self):
        d = fresh()
        session(d, JOIN + ["g", "c", "1", "Hello there", "", "s", "y", "q", "q", "q", "y"])
        g = Game.load(d)
        msgs = g.messages_for(1)
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0][0].text, "Hello there")
        self.assertEqual(msgs[0][0].sender, 1)

    def test_second_player_gets_next_empire(self):
        d = fresh()
        session(d, JOIN + ["q", "y"])
        session(d, ["j", "y", "Beta", "y", "", "Home Two", "y", "q", "y"], user="JANE DOE")
        g = Game.load(d)
        self.assertEqual(g.player(2).name, "Beta")
        self.assertEqual(g.player(2).handle, "JANE DOE")

    def test_hangup_saves(self):
        d = fresh()
        session(d, JOIN)          # input ends without quitting
        self.assertEqual(Game.load(d).player(1).name, "Alpha")


class DropFileTest(unittest.TestCase):
    def test_dorinfo(self):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "DORINFO1.DEF"), "w", newline="").write(
            "TEST BBS\r\nSYS\r\nOP\r\nCOM1\r\n2400 BAUD,N,8,1\r\n0\r\nCHRIS\r\nTEST\r\nDENVER, CO\r\n1\r\n100\r\n45\r\n")
        info = read_drop(d)
        self.assertEqual((info.user, info.ansi, info.minutes), ("CHRIS TEST", True, 45))

    def test_doorsys(self):
        d = tempfile.mkdtemp()
        lines = [""] * 52
        lines[0], lines[3], lines[9], lines[18], lines[19], lines[35] = \
            "COM1:", "2", "Chris Nystrom", "30", "NG", "Chris"
        open(os.path.join(d, "DOOR.SYS"), "w", newline="").write("\r\n".join(lines))
        info = read_drop(os.path.join(d, "DOOR.SYS"))
        self.assertEqual((info.user, info.ansi, info.minutes, info.node), ("Chris", False, 30, 2))


class TelnetTest(unittest.TestCase):
    def test_telnet_session(self):
        from estcon.telnet import make_server
        d = fresh()
        srv = make_server(d, "127.0.0.1", 0)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=5)
            # a client option negotiation first, then the answers
            s.sendall(bytes([255, 251, 31]))
            for l in ["Tel Net", "n"] + JOIN + ["q", "y"]:
                s.sendall((l + "\r\n").encode())
            data = b""
            s.settimeout(3)
            try:
                while True:
                    chunk = s.recv(4096)
                    if not chunk:
                        break
                    data += chunk
            except socket.timeout:
                pass
            s.close()
            text = data.decode("cp437")
            self.assertIn("MAIN COMMAND", text)
            self.assertNotIn("\x1b", text)
            time.sleep(0.2)
            self.assertEqual(Game.load(d).player(1).handle, "TEL NET")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_strip_telnet(self):
        from estcon.telnet import strip_telnet
        st = {}
        self.assertEqual(strip_telnet(b"ab\xff\xfb\x01cd", st), b"abcd")
        self.assertEqual(strip_telnet(b"x\xff", st), b"x")
        self.assertEqual(strip_telnet(b"\xfd\x03y", st), b"y")


if __name__ == "__main__":
    unittest.main()
