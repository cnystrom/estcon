# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Line-oriented terminal for the game screens.

The game reads whole lines, like the original door: the player types an
option letter and presses Enter.  Several answers can be typed on one line
separated by spaces, semicolons or commas ("P;B") and are used by the
following prompts in turn.  The same class drives a local console, a BBS
door on stdin/stdout, or a telnet socket, because it only needs a text
input stream and a text output stream.
"""
from __future__ import annotations

import re
import sys

# colour numbers (IBM PC order)
BLACK, BLUE, GREEN, CYAN, RED, MAGENTA, BROWN, LGRAY = range(8)
DGRAY, LBLUE, LGREEN, LCYAN, LRED, LMAGENTA, YELLOW, WHITE = range(8, 16)
_ANSI_FG = [30, 34, 32, 36, 31, 35, 33, 37]


class Hangup(Exception):
    """The player's connection closed."""


class Term:
    def __init__(self, inp=None, out=None, ansi: bool = True, user: str = ""):
        self.inp = inp or sys.stdin
        self.out = out or sys.stdout
        self.ansi = ansi
        self.user = user
        self.queue: list[str] = []
        self.expert = False
        self.transcript: list[str] = []

    # [IMPROVEMENTS 10] --modern-term: UTF-8 box drawing (and, over telnet,
    # line editing). Off by default: plain CP437/ASCII as the original.
    modern = False
    _BOX = str.maketrans({"|": "\u2502", "-": "\u2500", "+": "\u253c"})

    def rule(self, width: int = 79) -> str:
        return ("\u2500" if self.modern else "-") * width

    def boxed(self, s: str, top: bool | None = None) -> str:
        """A map line in box-drawing characters when modern (unchanged otherwise)."""
        if not self.modern:
            return s
        if top is None:
            return s.translate(self._BOX)
        a, b = ("\u250c", "\u2510") if top else ("\u2514", "\u2518")
        inner = s.strip()[1:-1]
        return s[: len(s) - len(s.lstrip())] + a + "\u2500" * len(inner) + b

    # ------------------------------------------------------------ output
    def write(self, s: str = ""):
        self.out.write(s)
        self.transcript.append(s)

    def flush(self):
        try:
            self.out.flush()
        except Exception:
            pass

    def nl(self, n: int = 1):
        self.write("\r\n" * n if self.crlf else "\n" * n)

    crlf = False

    def line(self, s: str = ""):
        self.write(s)
        self.nl()

    def color(self, fg: int, bg: int | None = None) -> str:
        if not self.ansi:
            return ""
        parts = ["0", "1" if fg >= 8 else "22", str(_ANSI_FG[fg % 8])]
        if bg is not None:
            parts.append(str(40 + _ANSI_FG[bg % 8] - 30))
        return "\x1b[" + ";".join(parts) + "m"

    def reset(self) -> str:
        return "\x1b[0m" if self.ansi else ""

    def c(self, fg: int, text: str, bg: int | None = None) -> str:
        if not self.ansi:
            return text
        return self.color(fg, bg) + text + self.reset()

    def cls(self):
        if self.ansi:
            self.write("\x1b[2J\x1b[H")
        else:
            self.nl()

    def bar(self, text: str, width: int = 0):
        """A highlighted title bar (reverse video in plain mode: just text)."""
        if self.ansi:
            t = text.ljust(width) if width else text
            self.write(self.color(BLACK, LGRAY) + t + self.reset())
        else:
            self.write(text)
        self.nl()

    def bar_text(self, text: str) -> str:
        return self.color(BLACK, LGRAY) + text + self.reset() if self.ansi else text

    def hotkey(self, label: str) -> str:
        """Render 'X>rest' with the letter highlighted."""
        if ">" not in label:
            return self.c(WHITE, label)
        k, rest = label.split(">", 1)
        return self.c(YELLOW, k + ">") + self.c(WHITE, rest)

    # ------------------------------------------------------------ input
    def _readline(self) -> str:
        self.flush()
        s = self.inp.readline()
        if s == "":
            raise Hangup()
        s = s.rstrip("\r\n")
        self.transcript.append(s + "\n")
        if not getattr(self.inp, "echoes", True):
            self.nl()
        return s

    def token(self, prompt: str = "") -> str:
        """One answer: the next queued token or a fresh line."""
        if prompt:
            self.write(prompt)
        if self.queue:
            t = self.queue.pop(0)
            self.write(t)
            self.nl()
            return t
        s = self._readline()
        parts = [p for p in re.split(r"[ ;,]+", s.strip()) if p != ""]
        if not parts:
            return ""
        self.queue = parts[1:]
        return parts[0]

    def text(self, prompt: str = "", maxlen: int = 72) -> str:
        """A free-text answer: the rest of the queued line or a new line."""
        if prompt:
            self.write(prompt)
        if self.queue:
            t = " ".join(self.queue)
            self.queue = []
            self.write(t)
            self.nl()
            return t[:maxlen]
        return self._readline()[:maxlen]

    def yesno(self, prompt: str, default: bool | None = None) -> bool:
        hint = " Y/[N] -> " if default is False else (" [Y]/N -> " if default else " Y/N -> ")
        while True:
            t = self.token(prompt + hint).lower()
            if t == "" and default is not None:
                return default
            # drop-in: a blank Enter with no documented default cancels (No)
            if t == "" and default is None and getattr(self, "cancel_on_blank", False):
                return False
            if t[:1] == "y":
                return True
            if t[:1] == "n":
                return False
            self.line('Invalid Input - Answer "Y" or "N".')   # [OBS]

    def number(self, prompt: str, lo: int, hi: int, default: int | None = None,
               allow_abort: bool = True) -> int | None:
        while True:
            d = f" [{default}]" if default is not None else ""
            t = self.token(f"{prompt}{d} -> ")
            if t == "" and default is not None:
                return default
            # drop-in: a blank Enter with no documented default cancels the order
            if t == "" and allow_abort and getattr(self, "cancel_on_blank", False):
                return None
            if allow_abort and t.lower() in ("a", "q"):
                return None
            try:
                v = int(t)
            except ValueError:
                self.line(f'Invalid Input - "{t}" is not a response.')   # [OBS ui1]
                self.nl()
                continue
            if lo <= v <= hi:
                return v
            # [OBS uS1 screens] out of range reads the same as a non-number
            self.line(f'Invalid Input - "{t}" is not a response.')
            self.nl()

    def pause(self):
        """[OBS e30] the original's "(Press Return)" accepts any key and
        leaves a non-Return key for the next prompt (type-ahead survives)."""
        self.write("(Press Return)")
        if self.queue:
            self.write(self.queue[0])
            self.nl()
            return
        s = self._readline()
        self.queue = [p for p in re.split(r"[ ;,]+", s.strip()) if p != ""]

    def more(self, lines: list[str], page: int = 20):
        """Show lines a page at a time with a More? prompt."""
        nonstop = False
        for i, l in enumerate(lines, 1):
            self.line(l)
            if not nonstop and i % page == 0 and i < len(lines):
                t = self.token("More? [Y]es, (N)o, (NS) non-stop -> ").lower()
                if t.startswith("n") and t != "ns":
                    return
                if t == "ns":
                    nonstop = True
