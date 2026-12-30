# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Game lock for multi-node BBSes (IMPROVEMENTS 9).

A player session and the turn program each hold an exclusive operating
system lock on EC2.LCK in the game directory (fcntl on Unix, msvcrt on
Windows), so two nodes can never write the data files at the same time. The
lock file also says who holds it, for the "game in use" message. The lock is
released by the operating system if a node crashes or hangs up."""
from __future__ import annotations

import datetime
import os
import time

FILENAME = "EC2.LCK"

try:
    import fcntl

    def _try_lock(fd) -> bool:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def _unlock(fd):
        fcntl.flock(fd, fcntl.LOCK_UN)
except ImportError:                                   # Windows
    import msvcrt

    def _try_lock(fd) -> bool:
        try:
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False

    def _unlock(fd):
        os.lseek(fd, 0, 0)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)


class Busy(Exception):
    """Another node holds the game."""

    def __init__(self, holder: str):
        super().__init__(holder)
        self.holder = holder


class GameLock:
    def __init__(self, path: str, who: str = ""):
        self.file = os.path.join(path, FILENAME)
        self.who = who
        self.fd = None

    def holder(self) -> str:
        try:
            if os.name == "nt":
                # Windows makes the locked first byte unreadable; the text starts after it.
                with open(self.file, "rb") as fh:
                    fh.seek(1)
                    return fh.read().decode("utf-8", errors="replace").strip()
            with open(self.file, encoding="utf-8", errors="replace") as fh:
                return fh.read().strip()
        except OSError:
            return ""

    def acquire(self, wait: float = 0.0, poll: float = 0.5) -> "GameLock":
        """Take the lock, waiting up to `wait` seconds; raises Busy."""
        fd = os.open(self.file, os.O_RDWR | os.O_CREAT, 0o666)
        end = time.monotonic() + wait
        while not _try_lock(fd):
            if time.monotonic() >= end:
                os.close(fd)
                raise Busy(self.holder())
            time.sleep(poll)
        # the holder text starts at byte 1 so Windows' one-byte lock at 0 and
        # the reader do not collide
        os.ftruncate(fd, 0)
        os.lseek(fd, 0, 0)
        when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        os.write(fd, f" {self.who} since {when} (pid {os.getpid()})\n".encode("utf-8"))
        self.fd = fd
        return self

    def release(self):
        if self.fd is not None:
            try:
                os.ftruncate(self.fd, 0)
                _unlock(self.fd)
            finally:
                os.close(self.fd)
                self.fd = None

    def __enter__(self):
        return self if self.fd is not None else self.acquire()

    def __exit__(self, *exc):
        self.release()
