# EC 2.0 - public domain (Unlicense). See LICENSE.
"""A small telnet server for playing without a BBS.

One player at a time per game (others are told the game is busy), so the
data files never see two writers.  The client keeps its normal line mode
and local echo; we only strip telnet command sequences from what it sends.
"""
from __future__ import annotations

import socketserver
import threading

from .term import Term, Hangup
from .game import play

IAC, SB, SE = 255, 250, 240
WILL, WONT, DO, DONT = 251, 252, 253, 254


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
    """File-like text wrapper over a socket for Term."""
    echoes = True

    def __init__(self, sock):
        self.sock = sock
        self.state = {}
        self.buf = b""

    def readline(self) -> str:
        while b"\n" not in self.buf and b"\r" not in self.buf:
            data = self.sock.recv(1024)
            if not data:
                return ""
            self.buf += strip_telnet(data, self.state)
        for sep in (b"\r\n", b"\r\x00", b"\n", b"\r"):
            if sep in self.buf:
                line, self.buf = self.buf.split(sep, 1)
                return line.decode("cp437", "replace") + "\n"
        return ""

    def write(self, s: str):
        s = s.replace("\r\n", "\n").replace("\n", "\r\n")
        self.sock.sendall(s.encode("cp437", "replace"))

    def flush(self):
        pass


def make_handler(path: str, lock: threading.Lock):
    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            io = SockIO(self.request)
            t = Term(io, io, ansi=True)
            if not lock.acquire(blocking=False):
                io.write("The game is busy with another player. Please try again later.\n")
                return
            try:
                user = ""
                while not user:
                    t.write("Your name: ")
                    user = t.text("", 25).strip()
                t.ansi = t.yesno("Do you want ANSI colour?", default=True)
                play(path, t, user)
            except (Hangup, ConnectionError, OSError):
                pass
            finally:
                lock.release()
    return Handler


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def make_server(path: str, host: str = "127.0.0.1", port: int = 2323) -> Server:
    return Server((host, port), make_handler(path, threading.Lock()))


def serve(path: str, host: str = "127.0.0.1", port: int = 2323):
    with make_server(path, host, port) as srv:
        print(f"Serving {path} on telnet://{host}:{port}  (Ctrl-C to stop)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
