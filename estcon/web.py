# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Play Esterian Conquest 1 (EC1 v2.3.6) in a web browser.

A small HTTP server (standard library only) that serves one page with a
terminal (xterm.js) and a WebSocket that runs the normal game session,
game.play(), exactly as the telnet server does.  The rules, screens and data
files are the same; only the wire is different.

What the web adds, because a web page has no BBS in front of it:

* Accounts.  A BBS knows who is calling; a web page does not.  Players pick a
  player name and a PIN.  The name becomes the BBS user name the game uses to
  find the player's empire, so no one else can take that empire.  PINs are
  stored as salted PBKDF2 hashes in ACCOUNTS.JSON in the state directory.
* Notices.  When a player joins, or a player starts their first session of the
  day, the sysop gets one notice (ntfy push and/or e-mail), so the sysop can
  come and play too.  Names on the exclude list (the sysop's own) never send
  notices.
* An idle timeout, so a session left open in a tab is closed.  Any number
  of players can be in the game at once (IMPROVEMENTS 19, live.py).

Settings come from the command line and these environment variables (keep
secrets in a root-only EnvironmentFile, never in the repository):

  ESTCON_NOTIFY_NTFY_URL   e.g. https://ntfy.sh/CHANGEME (the topic is the secret)
  ESTCON_NOTIFY_SMTP_HOST, _PORT, _USER, _PASS, _FROM, _TO   (optional e-mail)
  ESTCON_NOTIFY_EXCLUDE    comma-separated player names that never notify
  ESTCON_NOTIFY_TZ         time zone for "one notice per player per day"
  ESTCON_PUBLIC_URL        link put in notices (https://example.org/play/)
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import html
import hmac
import http.server
import json
import mimetypes
import os
import re
import secrets
import smtplib
import socket
import socketserver
import struct
import sys
import threading
import time
import urllib.request
from email.message import EmailMessage

from .term import Term, Hangup
from .telnet import SockIO
from .game import play
from . import dropin, lock
from .state import Game

WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
STATIC = os.path.join(os.path.dirname(__file__), "webstatic")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._'-]{1,24}$")
RESERVED = {"SYSOP", "THE SYSOP", "ROGUE", "AUTOPILOT"}


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, file=sys.stderr, flush=True)


def norm_name(name: str) -> str:
    return " ".join(name.split()).upper()


# ------------------------------------------------------------------ websocket
class WSClosed(Exception):
    pass


def ws_accept_key(key: str) -> str:
    return base64.b64encode(hashlib.sha1((key + WS_GUID).encode()).digest()).decode()


def _recv_exact(sock, n: int) -> bytes:
    out = b""
    while len(out) < n:
        chunk = sock.recv(n - len(out))
        if not chunk:
            raise WSClosed("connection closed by client")
        out += chunk
    return out


def ws_send(sock, payload: bytes, opcode: int = 0x2, lock: threading.Lock | None = None):
    n = len(payload)
    if n < 126:
        head = struct.pack("!BB", 0x80 | opcode, n)
    elif n < 65536:
        head = struct.pack("!BBH", 0x80 | opcode, 126, n)
    else:
        head = struct.pack("!BBQ", 0x80 | opcode, 127, n)
    if lock:
        with lock:
            sock.sendall(head + payload)
    else:
        sock.sendall(head + payload)


# A message may be split across frames, but the assembled size must still fit
# in max_len, and a flood of tiny continuations is still a closed connection.
MAX_WS_FRAGMENTS = 32
WSIO_BUF_MAX = 8192  # one typed line (or a generous paste); plenty for the terminal


def ws_recv(sock, max_len: int = 65536) -> tuple[int, bytes]:
    """One complete message (text 1 / binary 2); answers pings; raises WSClosed."""
    parts, first_op, total, nfrag = [], None, 0, 0
    while True:
        b1, b2 = _recv_exact(sock, 2)
        fin, op = b1 & 0x80, b1 & 0x0F
        masked, n = b2 & 0x80, b2 & 0x7F
        if n == 126:
            n = struct.unpack("!H", _recv_exact(sock, 2))[0]
        elif n == 127:
            n = struct.unpack("!Q", _recv_exact(sock, 8))[0]
        if n > max_len or not masked:
            raise WSClosed("oversized or unmasked WebSocket frame")
        assembling = op not in (0x8, 0x9, 0xA)
        if assembling and (total + n > max_len or nfrag >= MAX_WS_FRAGMENTS):
            raise WSClosed("WebSocket message limit exceeded")
        mask = _recv_exact(sock, 4)
        data = bytearray(_recv_exact(sock, n))
        for i in range(n):
            data[i] ^= mask[i % 4]
        if op == 0x8:
            try:
                ws_send(sock, b"", 0x8)
            except OSError:
                pass
            raise WSClosed("client closed WebSocket")
        if op == 0x9:
            ws_send(sock, bytes(data), 0xA)
            continue
        if op == 0xA:
            continue
        if op in (1, 2):
            first_op = op
        parts.append(bytes(data))
        total += n
        nfrag += 1
        if fin:
            return first_op or 2, b"".join(parts)


class WSIO(SockIO):
    """SockIO (modern: UTF-8, server-side echo and line editing) over a WebSocket."""

    def __init__(self, sock, idle: float):
        self.sock = sock
        self.state = {}
        self.buf = b""
        self.modern = True
        self.encoding = "utf-8"
        self.history = []
        self.idle = idle
        self.wlock = threading.Lock()
        self.close_reason = ""
        sock.settimeout(idle)

    def _byte(self) -> int | None:
        while not self.buf:
            try:
                op, data = ws_recv(self.sock)
            except socket.timeout:
                self.close_reason = "idle timeout"
                try:
                    self._send("\r\n\r\nNo keys pressed for %d minutes, so you have been signed out "
                               "(your empire is saved).\r\n" % max(1, round(self.idle / 60)))
                except OSError:
                    pass
                return None
            except (WSClosed, OSError) as e:
                self.close_reason = str(e) or type(e).__name__
                return None
            data = data.replace(b"\x00", b"")
            if len(self.buf) + len(data) > WSIO_BUF_MAX:
                self.close_reason = "input buffer limit exceeded"
                return None  # close: do not grow the input buffer past the cap
            self.buf += data
        b, self.buf = self.buf[0], self.buf[1:]
        return b

    def _send(self, s: str):
        ws_send(self.sock, s.encode("utf-8", "replace"), 0x2, self.wlock)

    def write(self, s: str):
        self._send(s.replace("\r\n", "\n").replace("\n", "\r\n"))


# ------------------------------------------------------------------ accounts
class Accounts:
    """ACCOUNTS.JSON: {NAME: {"salt", "hash", "iter", "created"}}."""
    ITER = 200_000

    def __init__(self, state_dir: str):
        self.file = os.path.join(state_dir, "ACCOUNTS.JSON")
        self.lock = threading.Lock()
        self.fails: dict[str, list[float]] = {}
        self.signups: dict[str, list[float]] = {}

    def _load(self) -> dict:
        try:
            with open(self.file, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def _save(self, d: dict):
        tmp = self.file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, sort_keys=True)
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.file)

    @classmethod
    def _hash(cls, pin: str, salt: bytes, it: int) -> str:
        return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, it).hex()

    def exists(self, name: str) -> bool:
        with self.lock:
            return norm_name(name) in self._load()

    def create(self, name: str, pin: str, ip: str) -> str | None:
        """None if made, else the reason."""
        n = norm_name(name)
        if not NAME_RE.match(n) or n in RESERVED:
            return "Player names are 2 to 25 letters, digits or spaces."
        if not (4 <= len(pin) <= 64):
            return "The PIN must be 4 to 64 characters."
        now = time.time()
        with self.lock:
            recent = [t for t in self.signups.get(ip, []) if now - t < 86400]
            if len(recent) >= 5:
                return "Too many new players from this address today. Please try tomorrow."
            d = self._load()
            if n in d:
                return "That player name is taken. Choose another, or sign in if it is yours."
            salt = secrets.token_bytes(16)
            d[n] = {"salt": salt.hex(), "hash": self._hash(pin, salt, self.ITER), "iter": self.ITER,
                    "created": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
            self._save(d)
            self.signups[ip] = recent + [now]
        return None

    def check(self, name: str, pin: str) -> str | None:
        n = norm_name(name)
        now = time.time()
        with self.lock:
            fl = [t for t in self.fails.get(n, []) if now - t < 900]
            if len(fl) >= 5:
                return "Too many wrong PINs. Please wait 15 minutes."
            a = self._load().get(n)
        if a and hmac.compare_digest(self._hash(pin, bytes.fromhex(a["salt"]), a["iter"]), a["hash"]):
            with self.lock:
                self.fails.pop(n, None)
            return None
        time.sleep(1)
        with self.lock:
            self.fails[n] = fl + [now]
        return "That name and PIN do not match. New here? Choose \u201cNew player\u201d."

    def delete(self, name: str) -> bool:
        with self.lock:
            d = self._load()
            if d.pop(norm_name(name), None) is None:
                return False
            self._save(d)
            return True


# ------------------------------------------------------------------ notices
class Notifier:
    """One notice per new player, and at most one per player per day."""

    def __init__(self, state_dir: str, env=os.environ):
        self.file = os.path.join(state_dir, "NOTIFY.JSON")
        self.lock = threading.Lock()
        self.ntfy = env.get("ESTCON_NOTIFY_NTFY_URL", "").strip()
        self.smtp = {k: env.get("ESTCON_NOTIFY_SMTP_" + k, "").strip()
                     for k in ("HOST", "PORT", "USER", "PASS", "FROM", "TO")}
        self.exclude = {norm_name(x) for x in env.get("ESTCON_NOTIFY_EXCLUDE", "").split(",") if x.strip()}
        self.url = env.get("ESTCON_PUBLIC_URL", "").strip()
        tzname = env.get("ESTCON_NOTIFY_TZ", "America/Denver")
        try:
            from zoneinfo import ZoneInfo
            self.tz = ZoneInfo(tzname)
        except Exception:
            self.tz = None

    def today(self) -> str:
        return datetime.datetime.now(self.tz).date().isoformat()

    def _load(self) -> dict:
        try:
            with open(self.file, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def _save(self, d: dict):
        tmp = self.file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, sort_keys=True)
        os.replace(tmp, self.file)

    def event(self, name: str, new: bool, background: bool = True) -> bool:
        """Record a join or session start; send a notice if one is due. True if sent."""
        n = norm_name(name)
        if n in self.exclude:
            return False
        day = self.today()
        with self.lock:
            d = self._load()
            seen = d.setdefault("last_notice", {})
            if not new and seen.get(n) == day:
                return False
            seen[n] = day
            self._save(d)
        if new:
            title = f"New Esterian Conquest player: {n}"
            body = f"{n} just signed up to play Esterian Conquest. Come play too!"
        else:
            title = f"{n} is playing Esterian Conquest"
            body = f"{n} started playing Esterian Conquest (first visit today). Come play too!"
        if self.url:
            body += f"\n{self.url}"
        if background:
            threading.Thread(target=self.send, args=(title, body), daemon=True).start()
        else:
            return self.send(title, body)
        return True

    def send(self, title: str, body: str) -> bool:
        ok = False
        if self.ntfy:
            try:
                req = urllib.request.Request(self.ntfy, data=body.encode("utf-8"), method="POST")
                req.add_header("Title", title.encode("ascii", "replace").decode())
                req.add_header("Tags", "rocket")
                if self.url:
                    req.add_header("Click", self.url)
                with urllib.request.urlopen(req, timeout=20) as r:
                    ok = 200 <= r.status < 300 or ok
                log("notice sent (ntfy):", title)
            except Exception as e:
                log("notice FAILED (ntfy):", title, repr(e))
        if self.smtp["HOST"] and self.smtp["TO"]:
            try:
                m = EmailMessage()
                m["Subject"], m["From"], m["To"] = title, self.smtp["FROM"] or self.smtp["USER"], self.smtp["TO"]
                m.set_content(body)
                with smtplib.SMTP(self.smtp["HOST"], int(self.smtp["PORT"] or 587), timeout=30) as s:
                    s.starttls()
                    if self.smtp["USER"]:
                        s.login(self.smtp["USER"], self.smtp["PASS"])
                    s.send_message(m)
                ok = True
                log("notice sent (email):", title)
            except Exception as e:
                log("notice FAILED (email):", title, repr(e))
        if not self.ntfy and not self.smtp["HOST"]:
            log("notice (no channel set):", title)
        return ok



# ------------------------------------------------------------------ scoreboard
CACHE_SEC = 30


def next_turn_text(tzname: str = "America/Denver") -> str:
    """The next midnight in the given zone, in plain words."""
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(tzname)
    except Exception:
        tz = datetime.timezone(datetime.timedelta(hours=-7), "MT")
    now = datetime.datetime.now(tz)
    today_mid = now.replace(hour=0, minute=0, second=0, microsecond=0)
    nxt = today_mid if now <= today_mid else today_mid + datetime.timedelta(days=1)
    day = nxt.strftime("%d %B %Y").lstrip("0")
    return f"Midnight, {day}, Mountain Time (America/Denver)"



def render_scores(data: dict, prefix: str) -> bytes:
    tmpl_path = os.path.join(STATIC, "scores.html")
    with open(tmpl_path, encoding="utf-8") as fh:
        tmpl = fh.read()
    rows = []
    # the Capital column needs a template that has its header slot
    names = bool(data.get("planet_names")) and "{{CAPITAL_HEAD}}" in tmpl
    cap_cell = "<td class=\"capital\">{capital}</td>" if names else ""
    row_html = ("<tr class=\"run-{run}\">"
                "<td class=\"rank\">{rank}</td>"
                "<td class=\"empire\">{name}</td>"
                "<td class=\"id\">{id}</td>"
                "<td class=\"run-by\">{run}</td>"
                + cap_cell +
                "<td class=\"planets\">{planets}</td>"
                "<td class=\"production\">{prod}</td>"
                "<td class=\"status\">{status}</td>"
                "</tr>")
    for r in data["rows"]:
        rows.append(row_html.format(
            run=html.escape(r["run_by"]),
            rank=r["rank"],
            name=html.escape(r["name"]),
            capital=html.escape(r.get("capital") or ""),
            id=r["id"],
            planets=r["planets"],
            prod=r["production"],
            status=html.escape(r["status"]),
        ))
    idle = data["idle_turns"]
    idle_note = (f"A player's empire is run by the computer after {idle} missed nightly turn"
                 f"{'s' if idle != 1 else ''}." if data["mode"] == dropin.DROPIN and idle else
                 "Idle empires are not taken over automatically.")
    page = (tmpl
            .replace("{{PREFIX}}", html.escape(prefix))
            .replace("{{YEAR}}", str(data["year"]))
            .replace("{{NEXT_TURN}}", html.escape(data["next_turn"]))
            .replace("{{MODE}}", html.escape(data["mode"]))
            .replace("{{DIFFICULTY}}", html.escape(data["difficulty"]))
            .replace("{{CLASSIC_NOTE}}",
                     (" Classic rules: <strong>" + html.escape(data.get("classic") or "original")
                      + "</strong>."
                      if data.get("difficulty") == "classic" else ""))
            .replace("{{IDLE_NOTE}}", html.escape(idle_note))
            .replace("{{CAPITAL_HEAD}}",
                     '<th class="capital" scope="col">Capital</th>' if names else "")
            .replace("{{ROWS}}", "\n".join(rows))
            .replace("{{UPDATED}}", html.escape(data["updated"])))
    return page.encode("utf-8")


# ------------------------------------------------------------------ server
class App:
    def __init__(self, game_dir: str, state_dir: str, prefix: str = "/play", idle: float = 600,
                 vendor_dir: str = "", max_sessions: int = 30):
        self.game_dir = game_dir
        self.state_dir = state_dir
        self.prefix = prefix.rstrip("/")
        self.idle = idle
        self.vendor_dir = vendor_dir
        self.accounts = Accounts(state_dir)
        self.notifier = Notifier(state_dir)
        self.sessions = threading.BoundedSemaphore(max_sessions)
        self.nodes = 0
        self.nlock = threading.Lock()
        self._scores = {"at": 0.0, "data": None}

    def next_node(self) -> int:
        with self.nlock:
            self.nodes += 1
            return self.nodes

    def scores(self) -> dict:
        now = time.time()
        with self.nlock:
            if self._scores["data"] and now - self._scores["at"] < CACHE_SEC:
                return self._scores["data"]
        data = None
        try:
            # [IMPROVEMENTS 19] players hold the lock only for a moment, so
            # a short wait gets in; only the nightly turn keeps it longer
            with lock.GameLock(self.game_dir, "the scoreboard").acquire(wait=2, poll=0.02):
                data = dropin.standings(Game.load(self.game_dir))
        except lock.Busy:
            with self.nlock:
                if self._scores["data"]:
                    return self._scores["data"]
            data = dropin.standings(Game.load(self.game_dir))
        try:
            from zoneinfo import ZoneInfo
            stamp = datetime.datetime.now(ZoneInfo("America/Denver"))
        except Exception:
            stamp = datetime.datetime.now()
        hour = stamp.strftime("%I:%M %p").lstrip("0")
        data["next_turn"] = next_turn_text()
        data["updated"] = f"{stamp.strftime('%d %B %Y').lstrip('0')}, {hour} Mountain Time"
        with self.nlock:
            self._scores = {"at": now, "data": data}
        return data


def make_handler(app: App):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "estcon-web"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            log(self.client_ip(), fmt % args)

        def client_ip(self) -> str:
            fwd = self.headers.get("X-Forwarded-For", "") if self.headers else ""
            return (fwd.split(",")[0].strip() or self.client_address[0])

        def send_body(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            extra = dict(extra or {})
            self.send_header("Cache-Control", extra.pop("Cache-Control", "no-cache"))
            for k, v in extra.items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            p = self.path.split("?", 1)[0]
            pre = app.prefix
            if p == pre:
                return self.send_body(301, b"", "text/plain", {"Location": pre + "/"})
            if not p.startswith(pre + "/"):
                return self.send_body(404, b"Not found\n", "text/plain")
            rest = p[len(pre) + 1:]
            if rest == "":
                rest = "index.html"
            if rest == "healthz":
                return self.send_body(200, json.dumps({"ok": True}).encode(), "application/json")
            if rest == "ws":
                return self.websocket()
            if rest in ("scores", "scoreboard"):
                return self.send_body(301, b"", "text/plain", {"Location": pre + "/" + rest + "/"})
            if rest == "instructions":
                return self.send_body(301, b"", "text/plain", {"Location": pre + "/instructions/"})
            if rest == "instructions/":
                rest = "instructions.html"
            if rest in ("scores/", "scoreboard/"):
                body = render_scores(app.scores(), pre)
                return self.send_body(200, body, "text/html; charset=utf-8",
                                      {"Cache-Control": f"public, max-age={CACHE_SEC}"})
            if rest in ("scores/scoreboard.css", "scoreboard/scoreboard.css"):
                rest = "scoreboard.css"
            if rest.startswith("vendor/") and app.vendor_dir:
                base, rel = app.vendor_dir, rest[len("vendor/"):]
            else:
                base, rel = STATIC, rest
            full = os.path.realpath(os.path.join(base, rel))
            if not full.startswith(os.path.realpath(base) + os.sep) or not os.path.isfile(full):
                return self.send_body(404, b"Not found\n", "text/plain")
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith("javascript"):
                ctype += "; charset=utf-8"
            with open(full, "rb") as f:
                self.send_body(200, f.read(), ctype)

        # -------------------------------------------------------- websocket
        def websocket(self):
            key = self.headers.get("Sec-WebSocket-Key")
            if self.headers.get("Upgrade", "").lower() != "websocket" or not key:
                return self.send_body(400, b"WebSocket only\n", "text/plain")
            self.send_response(101)
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept", ws_accept_key(key))
            self.end_headers()
            self.close_connection = True
            sock = self.connection
            if not app.sessions.acquire(blocking=False):
                ws_send(sock, json.dumps({"ok": False, "error": "The server is full. Try again soon."}).encode(), 1)
                return
            try:
                self.session(sock)
            except (WSClosed, OSError, Hangup) as e:
                log(self.client_ip(), f"websocket closed: {str(e) or type(e).__name__}")
            finally:
                app.sessions.release()
                try:
                    ws_send(sock, b"", 0x8)
                except OSError:
                    pass

        def session(self, sock):
            ip = self.client_ip()
            sock.settimeout(120)
            # sign-in: JSON {"mode": "new"|"login", "name", "pin"} until accepted
            for _ in range(10):
                op, data = ws_recv(sock, 4096)
                try:
                    msg = json.loads(data.decode("utf-8"))
                    mode, name, pin = msg["mode"], str(msg["name"]), str(msg["pin"])
                except Exception:
                    raise WSClosed()
                name = norm_name(name)
                if mode == "new":
                    err = app.accounts.create(name, pin, ip)
                else:
                    err = app.accounts.check(name, pin)
                if err:
                    ws_send(sock, json.dumps({"ok": False, "error": err}).encode(), 1)
                    continue
                break
            else:
                raise WSClosed()
            ws_send(sock, json.dumps({"ok": True, "name": name}).encode(), 1)
            log(ip, f"session start {name} ({mode})")
            app.notifier.event(name, new=(mode == "new"))
            io = WSIO(sock, app.idle)
            t = Term(io, io, ansi=True)
            t.modern = True
            reason = "game session ended"
            try:
                play(app.game_dir, t, name, node=app.next_node())
                reason = io.close_reason or reason
                io.write("\nYou have left the game. Your empire is saved. Reload the page to play again.\n")
            except Exception as e:
                reason = io.close_reason or str(e) or type(e).__name__
                if not isinstance(e, (WSClosed, OSError, Hangup)):
                    reason = f"unexpected {type(e).__name__}"
                raise
            finally:
                log(ip, f"session end {name}: {reason}")

    return Handler


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(game_dir: str, state_dir: str, host: str = "127.0.0.1", port: int = 18090,
          prefix: str = "/play", idle: float = 600, vendor_dir: str = ""):
    os.makedirs(state_dir, exist_ok=True)
    app = App(game_dir, state_dir, prefix, idle, vendor_dir)
    srv = Server((host, port), make_handler(app))
    log(f"EC1 v2.3.6 web: game {game_dir}, http://{host}:{port}{app.prefix}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
