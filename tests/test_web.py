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
