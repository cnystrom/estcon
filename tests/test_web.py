# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Web play: accounts, notices and one session over a real WebSocket."""
import base64, json, os, socket, struct, tempfile, threading, unittest

from estcon import web
from estcon.state import new_game


class FakeNotifier(web.Notifier):
    def __init__(self, d, env):
        super().__init__(d, env)
        self.sent = []

    def send(self, title, body):
        self.sent.append(title)
        return True


class AccountTests(unittest.TestCase):
    def test_create_check(self):
        with tempfile.TemporaryDirectory() as d:
            a = web.Accounts(d)
            self.assertIsNone(a.create("Test  pilot", "1234", "ip"))
            self.assertIsNotNone(a.create("TEST PILOT", "9999", "ip"))   # taken
            self.assertIsNone(a.check("test pilot", "1234"))
            self.assertIsNotNone(a.create("x", "1234", "ip"))            # too short
            self.assertIsNotNone(a.create("Sysop", "1234", "ip"))        # reserved
            self.assertNotIn("1234", open(os.path.join(d, "ACCOUNTS.JSON")).read())


class NoticeTests(unittest.TestCase):
    def test_once_per_player_per_day_and_exclude(self):
        with tempfile.TemporaryDirectory() as d:
            n = FakeNotifier(d, {"ESTCON_NOTIFY_EXCLUDE": "Chris, cnystrom"})
            self.assertTrue(n.event("Ann", new=True, background=False))
            self.assertFalse(n.event("Ann", new=False, background=False))   # same day
            self.assertTrue(n.event("Bob", new=False, background=False))
            self.assertFalse(n.event("chris", new=True, background=False))  # excluded
            self.assertEqual(len(n.sent), 2)


class SessionTest(unittest.TestCase):
    def test_sign_up_and_first_menu(self):
        with tempfile.TemporaryDirectory() as d:
            game = os.path.join(d, "game")
            new_game(game, 4, 1)
            app = web.App(game, os.path.join(d, "state"))
            os.makedirs(app.state_dir)
            app.notifier = FakeNotifier(app.state_dir, {})
            srv = web.Server(("127.0.0.1", 0), web.make_handler(app))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                s = socket.create_connection(srv.server_address, timeout=10)
                key = base64.b64encode(os.urandom(16)).decode()
                s.sendall(("GET /play/ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
                head = b""
                while b"\r\n\r\n" not in head:
                    head += s.recv(1)
                self.assertIn(web.ws_accept_key(key).encode(), head)

                def send(text):
                    data, mask = text.encode(), os.urandom(4)
                    s.sendall(struct.pack("!BB", 0x81, 0x80 | len(data)) + mask
                              + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

                def recv():
                    b1, b2 = s.recv(2)
                    n = b2 & 127
                    if n == 126:
                        n = struct.unpack("!H", s.recv(2))[0]
                    out = b""
                    while len(out) < n:
                        out += s.recv(n - len(out))
                    return out

                send(json.dumps({"mode": "new", "name": "Ann", "pin": "1234"}))
                self.assertTrue(json.loads(recv())["ok"])
                screen = b""
                while b"FIRST TIME COMMAND" not in screen:
                    screen += recv()
                send("Q\r")
                while b"left the game" not in screen:
                    screen += recv()
                self.assertEqual(app.notifier.sent, ["New Esterian Conquest player: ANN"])
                s.close()
            finally:
                srv.shutdown()
                srv.server_close()


class WSClient:
    """A minimal browser: sign in, then answer prompts on the terminal."""

    def __init__(self, addr):
        import re
        self.re = re
        self.s = socket.create_connection(addr, timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET /play/ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.s.recv(1)
        self.screen = ""

    def send(self, text):
        data, mask = text.encode(), os.urandom(4)
        self.s.sendall(struct.pack("!BB", 0x81, 0x80 | len(data)) + mask
                       + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        def exact(n):
            out = b""
            while len(out) < n:
                b = self.s.recv(n - len(out))
                if not b:
                    raise EOFError
                out += b
            return out
        b1, b2 = exact(2)
        n = b2 & 127
        if n == 126:
            n = struct.unpack("!H", exact(2))[0]
        elif n == 127:
            n = struct.unpack("!Q", exact(8))[0]
        return exact(n)

    def until(self, text):
        while text not in self.screen:
            self.screen += self.re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", self.recv().decode("utf-8", "replace"))
        at = self.screen.index(text) + len(text)
        seen, self.screen = self.screen[:at], self.screen[at:]
        return seen

    def answer(self, pairs, stop):
        """Reply to each prompt in pairs (substring -> reply) until stop shows."""
        while True:
            for k, v in list(pairs.items()) + [(stop, None)]:
                if k in self.screen:
                    at = self.screen.index(k) + len(k)
                    self.screen = self.screen[at:]
                    if v is None:
                        return
                    self.send(v + "\r")
                    break
            else:
                self.screen += self.re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", self.recv().decode("utf-8", "replace"))


class Simultaneous(unittest.TestCase):
    def test_two_browsers_play_at_the_same_time(self):
        # [IMPROVEMENTS 19] two web sessions join a drop-in game and give
        # orders at the same moment; neither is told the game is in use
        with tempfile.TemporaryDirectory() as d:
            game = os.path.join(d, "game")
            new_game(game, 4, 1)
            from estcon import dropin
            from estcon.state import Game
            dropin.set_mode(game, dropin.DROPIN)
            app = web.App(game, os.path.join(d, "state"))
            os.makedirs(app.state_dir)
            app.notifier = FakeNotifier(app.state_dir, {})
            srv = web.Server(("127.0.0.1", 0), web.make_handler(app))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                bar = threading.Barrier(2, timeout=20)
                errs, outs = [], {}

                def player(name, emp, tax):
                    try:
                        c = WSClient(srv.server_address)
                        c.send(json.dumps({"mode": "new", "name": name, "pin": "4321"}))
                        assert json.loads(c.recv())["ok"]
                        c.until("FIRST TIME COMMAND")
                        bar.wait()                       # both in at once
                        c.send("J\r")
                        c.answer({"Which empire will you take over?": str(emp),
                                  f"Take over empire #{emp}?": "y",
                                  "Enter the name of your empire": name + "ia",
                                  "<- Is this correct?": "y",
                                  "(Press Return)": "",
                                  "Name this world": name + "home",
                                  "View them?": "n",
                                  "delete ALL of your reports?": "n"}, "MAIN COMMAND")
                        bar.wait()
                        c.send("P\r")
                        c.until("PLANET COMMAND")
                        bar.wait()                       # same moment
                        c.send("T\r")
                        c.until("New rate")
                        c.send(f"{tax}\r")
                        c.until("PLANET COMMAND")
                        c.send("Q\r")
                        c.until("MAIN COMMAND")
                        c.send("Q\r")
                        c.until("Leave the game?")
                        c.send("y\r")
                        outs[name] = c.until("left the game")
                        c.s.close()
                    except BaseException as e:            # noqa: BLE001
                        errs.append(e)
                        try:
                            bar.abort()
                        except Exception:
                            pass
                ts = [threading.Thread(target=player, args=a) for a in (("Ann", 2, 21), ("Bob", 3, 34))]
                for t in ts:
                    t.start()
                for t in ts:
                    t.join(60)
                self.assertEqual(errs, [])
                g = Game.load(game)
                self.assertEqual((g.player(2).handle.strip(), g.player(2).tax), ("ANN", 21))
                self.assertEqual((g.player(3).handle.strip(), g.player(3).tax), ("BOB", 34))
                for o in outs.values():
                    self.assertNotIn("in use", o)
                    self.assertNotIn("not recorded", o)
                rows = app.scores()["rows"]
                self.assertEqual(sorted(r["id"] for r in rows if r["run_by"] == "player"), [2, 3])
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()


class ScoreboardPage(unittest.TestCase):
    def test_scores_page_lists_computer_empires(self):
        with tempfile.TemporaryDirectory() as d:
            game = os.path.join(d, "game")
            new_game(game, 9, 1)
            from estcon import dropin
            dropin.set_mode(game, dropin.DROPIN)
            app = web.App(game, os.path.join(d, "state"))
            os.makedirs(app.state_dir)
            srv = web.Server(("127.0.0.1", 0), web.make_handler(app))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                host, port = srv.server_address
                def get(path):
                    s = socket.create_connection((host, port), timeout=5)
                    s.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode())
                    chunks = b""
                    while True:
                        b = s.recv(65536)
                        if not b:
                            break
                        chunks += b
                    s.close()
                    return chunks
                raw = get("/play/scores").decode()
                self.assertIn(" 301 ", raw.split("\r\n")[0])
                self.assertIn("scores/", raw)
                page = get("/play/scores/").decode()
                self.assertIn(" 200 ", page.split("\r\n")[0])
                self.assertIn("Game year:", page)
                self.assertIn("3000 A.D.", page)
                self.assertIn("Mode:", page)
                self.assertIn("drop-in", page)
                self.assertIn("classic", page)  # difficulty still classic in this test
                self.assertIn("Next nightly turn:", page)
                self.assertIn("Midnight", page)
                self.assertEqual(page.count('class="run-by">computer</td>'), 9)
                self.assertIn('href="scoreboard.css"', page)
                self.assertNotIn("play.css", page)
                self.assertNotIn("scores.css", page)
                self.assertIn("theme-paperback", page)
                self.assertIn('aria-current="page"', page)

                self.assertEqual(page.count("<tr class="), 9)
                for i in range(1, 10):
                    self.assertIn(f'class="id">{i}</td>', page)
                self.assertNotIn("TEST", page)
                self.assertNotIn("PIN", page)
            finally:
                srv.shutdown()
                srv.server_close()

class VisibleVersionLabels(unittest.TestCase):
    """Player-facing web chrome and the login banner say 2.3, not 2.0."""

    def test_play_page_and_scoreboard_say_22(self):
        with tempfile.TemporaryDirectory() as d:
            game = os.path.join(d, "game")
            new_game(game, 4, 1)
            app = web.App(game, os.path.join(d, "state"))
            os.makedirs(app.state_dir)
            srv = web.Server(("127.0.0.1", 0), web.make_handler(app))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                host, port = srv.server_address
                def get(path):
                    s = socket.create_connection((host, port), timeout=5)
                    s.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode())
                    chunks = b""
                    while True:
                        b = s.recv(65536)
                        if not b:
                            break
                        chunks += b
                    s.close()
                    return chunks.decode()
                play = get("/play/")
                self.assertIn(" 200 ", play.split("\r\n")[0])
                self.assertIn("Play Esterian Conquest 1 (EC1 v2.3.4)", play)
                self.assertIn("&larr; Esterian Conquest 1", play)
                self.assertIn('href="instructions/">Instructions', play)
                self.assertIn('id="term"', play)
                self.assertNotIn("FIRST TIME MENU", play)      # instructions moved to their own page
                self.assertNotIn("mode of EC1 v2.3.4.", play)
                self.assertIn("Esterian Conquest 1 (EC1 v2.3.4) is a public-domain", play)
                self.assertNotIn("Esterian Conquest 2.0", play)
                self.assertNotIn("Esterian Conquest 2.2", play)
                self.assertNotIn("EC 2.0", play)
                self.assertNotIn("EC 2.2", play)
                scores = get("/play/scores/")
                self.assertIn(" 200 ", scores.split("\r\n")[0])
                self.assertIn("Scoreboard — Esterian Conquest 1 (EC1 v2.3.4)", scores)
                self.assertIn("Esterian Conquest 1 · v2.3.4", scores)
                self.assertIn("Esterian Conquest 1<span>v2.3.4</span>", scores)
                self.assertIn("Esterian Conquest 1 (EC1 v2.3.4) is a public-domain", scores)
                self.assertNotIn("Esterian Conquest 2.0", scores)
                self.assertNotIn("Esterian Conquest 2.2", scores)
                self.assertNotIn("Esterian Conquest · 2.0", scores)
                self.assertNotIn("Esterian Conquest · 2.2", scores)
                self.assertNotIn("<span>2.0</span>", scores)
                self.assertNotIn("<span>2.2</span>", scores)
                help_ = get("/play/instructions/")
                self.assertIn(" 200 ", help_.split("\r\n")[0])
                self.assertIn("Instructions &mdash; Esterian Conquest 1 (EC1 v2.3.4)", help_)
                self.assertIn("mode of EC1 v2.3.4.", help_)
                self.assertIn("EC1 v2.3.4 can also play", help_)
                self.assertIn('href="../">&larr; Back to the game', help_)
                redir = get("/play/instructions")
                self.assertIn(" 301 ", redir.split("\r\n")[0])
                self.assertIn("Location: /play/instructions/", redir)
                js = get("/play/play.js")
                self.assertIn("You are signed out. Your empire is saved.", js)
            finally:
                srv.shutdown()
                srv.server_close()


class FakeSock:
    """A socket stand-in: queued incoming bytes, a record of what was sent."""

    def __init__(self, incoming=b""):
        self._in = bytearray(incoming)
        self.out = bytearray()
        self.timeout = None

    def recv(self, n):
        if not self._in:
            return b""
        out = bytes(self._in[:n])
        del self._in[:n]
        return out

    def sendall(self, b):
        self.out += b

    def settimeout(self, t):
        self.timeout = t

    def push(self, b):
        self._in += b


def masked_frame(payload, opcode=1, fin=True):
    data = payload if isinstance(payload, bytes) else payload.encode()
    mask = os.urandom(4)
    n, b1 = len(data), (0x80 if fin else 0) | opcode
    if n < 126:
        head = struct.pack("!BB", b1, 0x80 | n)
    elif n < 65536:
        head = struct.pack("!BBH", b1, 0x80 | 126, n)
    else:
        head = struct.pack("!BBQ", b1, 0x80 | 127, n)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data))


class WSLimits(unittest.TestCase):
    def test_fragmented_message_within_limits_is_assembled(self):
        sock = FakeSock(masked_frame(b"hel", 1, fin=False) + masked_frame(b"lo", 0, fin=True))
        op, data = web.ws_recv(sock, 32)
        self.assertEqual((op, data), (1, b"hello"))

    def test_fragments_over_max_len_are_closed(self):
        # pre-auth uses max_len=4096; post-auth uses the default 65536. Both must cap the total, not just one frame.
        for cap in (4096, 65536):
            with self.subTest(max_len=cap):
                # two frames, each half of cap + 1, so neither frame is over cap but the total is
                a, b = cap // 2 + 1, cap // 2 + 1
                sock = FakeSock(masked_frame(b"x" * a, 1, fin=False) + masked_frame(b"y" * b, 0, fin=True))
                with self.assertRaises(web.WSClosed):
                    web.ws_recv(sock, cap)

    def test_too_many_fragments_are_closed(self):
        # 33 one-byte frames: total is well under max_len, but the fragment cap is 32
        frames = masked_frame(b"A", 1, fin=False)
        frames += b"".join(masked_frame(b"B", 0, fin=False) for _ in range(31))
        frames += masked_frame(b"C", 0, fin=True)
        sock = FakeSock(frames)
        with self.assertRaises(web.WSClosed):
            web.ws_recv(sock, 65536)
        # 32 fragments still assemble
        ok = masked_frame(b"A", 1, fin=False)
        ok += b"".join(masked_frame(b"B", 0, fin=False) for _ in range(30))
        ok += masked_frame(b"C", 0, fin=True)
        op, data = web.ws_recv(FakeSock(ok), 65536)
        self.assertEqual((op, data), (1, b"A" + b"B" * 30 + b"C"))
        self.assertEqual(len(data), 32)

    def test_wsio_buf_overflow_closes_without_growing(self):
        sock = FakeSock()
        io = web.WSIO(sock, idle=5)
        # a complete message just over the input-buffer cap (still under the default frame cap)
        sock.push(masked_frame(b"z" * (web.WSIO_BUF_MAX + 1), 2, fin=True))
        self.assertIsNone(io._byte())
        self.assertLessEqual(len(io.buf), web.WSIO_BUF_MAX)
        self.assertEqual(io.buf, b"")

    def test_wsio_reads_a_normal_keystroke(self):
        sock = FakeSock(masked_frame(b"Q", 2, fin=True))
        io = web.WSIO(sock, idle=5)
        self.assertEqual(io._byte(), ord("Q"))
        self.assertEqual(io.buf, b"")
