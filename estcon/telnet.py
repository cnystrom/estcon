# EC 2.0 - public domain (Unlicense). See LICENSE.
"""A small telnet server for playing without a BBS.

Any number of players can be in a game at once; each command holds the game
lock (lock.py) only for a moment (live.py, IMPROVEMENTS 19), and BBS door
nodes share the same lock.  The client keeps its normal line mode
and local echo; we only strip telnet command sequences from what it sends.
"""
from __future__ import annotations

import socketserver
import itertools

from .term import Term, Hangup
from .game import play

IAC, SB, SE = 255, 250, 240
WILL, WONT, DO, DONT = 251, 252, 253, 254
ECHO, SGA = 1, 3


def strip_telnet(data: bytes, state: dict) -> bytes:
    """Remove IAC sequences. `state` carries a partial sequence between reads."""
    out = bytearray()
    buf = state.get("pending", b"") + data
    i = 0
    while i < len(buf):
        b = buf[i]
        if b != IAC:
            if b != 0:
                out.append(b)
            i += 1
            continue
        if i + 1 >= len(buf):
            break
        c = buf[i + 1]
        if c == IAC:
            out.append(IAC)
            i += 2
        elif c in (WILL, WONT, DO, DONT):
            if i + 2 >= len(buf):
                break
            i += 3
        elif c == SB:
            j = buf.find(bytes([IAC, SE]), i + 2)
            if j < 0:
                break
            i = j + 2
        else:
            i += 2
    state["pending"] = bytes(buf[i:])
    return bytes(out)


class SockIO:
    """File-like text wrapper over a socket for Term.

    Default: the client's own line mode and echo, CP437 text, as a BBS.
    modern=True [IMPROVEMENTS 10]: UTF-8 text, and the server echoes and
    edits the line itself (character mode): Backspace/Delete, Left/Right,
    Home/End (or Ctrl-A/Ctrl-E), Ctrl-U to clear, Up/Down for earlier lines."""
    echoes = True

    def __init__(self, sock, modern: bool = False):
        self.sock = sock
        self.state = {}
        self.buf = b""
        self.modern = modern
        self.encoding = "utf-8" if modern else "cp437"
        self.history: list[str] = []
        if modern:
            sock.sendall(bytes([IAC, WILL, ECHO, IAC, WILL, SGA, IAC, DO, SGA]))

    def _byte(self) -> int | None:
        while not self.buf:
            data = self.sock.recv(1024)
            if not data:
                return None
            self.buf += strip_telnet(data, self.state)
        b, self.buf = self.buf[0], self.buf[1:]
        return b

    def _send(self, s: str):
        self.sock.sendall(s.encode(self.encoding, "replace"))

    def edit_line(self) -> str:
        """Read one line with server-side echo and editing."""
        line: list[str] = []
        pos = 0
        hist = len(self.history)
        pending = b""

        def redraw(old_pos, tail_clear=0):
            # move to the start of the edit, rewrite, clear leftovers, place cursor
            out = "\b" * old_pos + "".join(line) + " " * tail_clear + "\b" * tail_clear
            out += "\b" * (len(line) - pos)
            self._send(out)

        while True:
            b = self._byte()
            if b is None:
                return ""
            if b in (13, 10):
                if b == 13 and self.buf[:1] in (b"\n", b"\x00"):
                    self.buf = self.buf[1:]
                self._send("\r\n")
                text = "".join(line)
                if text.strip():
                    self.history.append(text)
                return text + "\n"
            if b == 27:                                   # ESC [ x or ESC O x
                seq = bytes([self._byte() or 0, self._byte() or 0])
                if seq[1:2] == b"3" and seq[:1] == b"[":
                    self._byte()                          # ESC [ 3 ~ = Delete
                    if pos < len(line):
                        old = pos
                        del line[pos]
                        redraw(old, 1)
                    continue
                key = seq[1:2]
                old = pos
                if key == b"D" and pos > 0:
                    pos -= 1
                    self._send("\b")
                elif key == b"C" and pos < len(line):
                    self._send(line[pos])
                    pos += 1
                elif key == b"H":
                    pos = 0
                    self._send("\b" * old)
                elif key == b"F":
                    self._send("".join(line[pos:]))
                    pos = len(line)
                elif key in (b"A", b"B") and self.history:
                    hist = max(0, hist - 1) if key == b"A" else min(len(self.history), hist + 1)
                    clear = len(line)
                    line = list(self.history[hist]) if hist < len(self.history) else []
                    pos = len(line)
                    self._send("\b" * old + " " * clear + "\b" * clear)
                    redraw(0, 0)
                continue
            if b in (8, 127):
                if pos > 0:
                    old = pos
                    pos -= 1
                    del line[pos]
                    redraw(old, 1)
                continue
            if b == 1:                                    # Ctrl-A
                self._send("\b" * pos)
                pos = 0
                continue
            if b == 5:                                    # Ctrl-E
                self._send("".join(line[pos:]))
                pos = len(line)
                continue
            if b == 21:                                   # Ctrl-U
                clear = len(line)
                self._send("\b" * pos + " " * clear + "\b" * clear)
                line, pos = [], 0
                continue
            if b < 32:
                continue
            pending += bytes([b])
            try:
                ch = pending.decode("utf-8")
            except UnicodeDecodeError:
                if len(pending) < 4:
                    continue
                ch = pending.decode("cp437", "replace")
            pending = b""
            old = pos
            line.insert(pos, ch)
            pos += 1
            redraw(old)

    def readline(self) -> str:
        if self.modern:
            return self.edit_line()
        while b"\n" not in self.buf and b"\r" not in self.buf:
            data = self.sock.recv(1024)
            if not data:
                return ""
            self.buf += strip_telnet(data, self.state)
        for sep in (b"\r\n", b"\r\x00", b"\n", b"\r"):
            if sep in self.buf:
                line, self.buf = self.buf.split(sep, 1)
                return line.decode(self.encoding, "replace") + "\n"
        return ""

    def write(self, s: str):
        s = s.replace("\r\n", "\n").replace("\n", "\r\n")
        self.sock.sendall(s.encode(self.encoding, "replace"))

    def flush(self):
        pass


def make_handler(path: str, wait: float | None = None, modern: bool = False):
    nodes = itertools.count(1)

    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            io = SockIO(self.request, modern=modern)
            t = Term(io, io, ansi=True)
            t.modern = modern
            try:
                user = ""
                while not user:
                    t.write("Your name: ")
                    user = t.text("", 25).strip()
                t.ansi = t.yesno("Do you want ANSI colour?", default=True)
                play(path, t, user, node=next(nodes), wait=wait)
            except (Hangup, ConnectionError, OSError):
                pass
    return Handler


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def make_server(path: str, host: str = "127.0.0.1", port: int = 2323,
                wait: float | None = None, modern: bool = False) -> Server:
    return Server((host, port), make_handler(path, wait, modern))


def serve(path: str, host: str = "127.0.0.1", port: int = 2323, modern: bool = False):
    with make_server(path, host, port, modern=modern) as srv:
        print(f"Serving {path} on telnet://{host}:{port}  (Ctrl-C to stop)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
