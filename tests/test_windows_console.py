# EC 2.0 - public domain (Unlicense). See LICENSE.
import io
import os
import shutil
import sys
import types
import unittest
from contextlib import ExitStack
from unittest import mock

from helpers import fresh, session, JOIN
from estcon import __main__ as cli, live, lock


class WindowsConsoleTest(unittest.TestCase):
    def setUp(self):
        self.d = fresh()
        self.addCleanup(shutil.rmtree, self.d, True)

    def run_cli(self, args=(), os_name="nt", console=True, initial=3,
                get_ok=True, set_ok=True, error=None, modern=False):
        state = types.SimpleNamespace(mode=initial, sets=[], seen=[], encoding="cp1252", errors="strict")

        class Output(io.StringIO):
            _encoding = "cp1252"
            _errors = "strict"

            @property
            def encoding(self):
                return self._encoding

            @property
            def errors(self):
                return self._errors

            def fileno(self):
                return 1

            def reconfigure(self, encoding=None, errors=None):
                if encoding is not None:
                    self._encoding = encoding
                if errors is not None:
                    self._errors = errors

        out = Output()

        def get_mode(handle, mode):
            if not console or not get_ok:
                return 0
            mode._obj.value = state.mode
            return 1

        def set_mode(handle, mode):
            state.sets.append(mode)
            if not set_ok:
                return 0
            state.mode = mode
            return 1

        kernel = types.SimpleNamespace(GetConsoleMode=mock.Mock(side_effect=get_mode),
                                       SetConsoleMode=mock.Mock(side_effect=set_mode))
        msvcrt = types.SimpleNamespace(get_osfhandle=lambda fd: 123)
        windll = mock.Mock(return_value=kernel)

        def play(path, term, user):
            state.seen.append((state.mode, term.ansi, out.encoding))
            if error:
                raise error

        argv = ["play", self.d] + list(args)
        if modern:
            argv.append("--modern-term")
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(cli, "os", types.SimpleNamespace(name=os_name, environ=os.environ)))
            stack.enter_context(mock.patch.dict(sys.modules, {"msvcrt": msvcrt}))
            stack.enter_context(mock.patch("ctypes.WinDLL", windll, create=True))
            stack.enter_context(mock.patch.object(sys, "stdout", out))
            stack.enter_context(mock.patch.object(sys, "stdin", io.StringIO()))
            stack.enter_context(mock.patch("estcon.game.play", side_effect=play))
            if error:
                with self.assertRaises(type(error)):
                    cli.main(argv)
            else:
                self.assertEqual(cli.main(argv), 0)
        state.final = out.encoding
        state.dll = windll
        return state

    def test_enables_colour_before_play_and_restores(self):
        s = self.run_cli()
        self.assertEqual(s.seen, [(7, True, "cp1252")])
        self.assertEqual(s.mode, 3)
        self.assertEqual(s.sets, [7, 3])

    def test_restores_already_enabled_mode(self):
        s = self.run_cli(initial=7)
        self.assertEqual(s.seen, [(7, True, "cp1252")])
        self.assertEqual(s.mode, 7)

    def test_restores_after_error_or_interrupt(self):
        for error in (RuntimeError("failed"), KeyboardInterrupt()):
            with self.subTest(error=type(error).__name__):
                s = self.run_cli(error=error)
                self.assertEqual(s.mode, 3)
                self.assertEqual(s.sets[-1], 3)

    def test_failure_to_enable_starts_without_colour(self):
        s = self.run_cli(set_ok=False)
        self.assertEqual(s.seen, [(3, False, "cp1252")])
        self.assertEqual(s.mode, 3)

    def test_plain_redirected_and_other_systems_unchanged(self):
        s = self.run_cli(args=["--plain"])
        self.assertEqual(s.seen, [(3, False, "cp1252")])
        self.assertEqual(s.sets, [])

        s = self.run_cli(console=False)
        self.assertEqual(s.seen, [(3, True, "cp1252")])
        self.assertEqual(s.sets, [])

        s = self.run_cli(os_name="posix")
        self.assertEqual(s.seen, [(3, True, "cp1252")])
        self.assertEqual(s.sets, [])
        s.dll.assert_not_called()

    def test_modern_redirected_output_uses_utf8_and_restores(self):
        s = self.run_cli(console=False, modern=True)
        self.assertEqual(s.seen, [(3, True, "utf-8")])
        self.assertEqual(s.final, "cp1252")
        self.assertEqual(s.sets, [])

        s = self.run_cli(console=True, modern=True)
        self.assertEqual(s.seen[0][2], "cp1252")

    def test_door_and_telnet_do_not_change_console(self):
        drop = os.path.join(self.d, "DORINFO1.DEF")
        with open(drop, "w", newline="") as f:
            f.write("\r\n".join(["TEST BBS", "SYS", "OP", "COM1", "2400", "0",
                                  "TEST", "USER", "CITY", "1", "100", "45"]) + "\r\n")
        with mock.patch.object(cli, "_local_windows_console") as console, \
             mock.patch("estcon.game.play"), \
             mock.patch("estcon.telnet.serve"), \
             mock.patch("estcon.web.serve"):
            cli.main(["door", self.d, drop])
            cli.main(["telnet", self.d])
            cli.main(["web", self.d, "--state", os.path.join(self.d, "webstate")])
            console.assert_not_called()


class LockHolderTest(unittest.TestCase):
    def setUp(self):
        self.d = fresh()
        self.addCleanup(shutil.rmtree, self.d, True)

    def test_holder_is_reported_and_lock_remains_exclusive(self):
        held = lock.GameLock(self.d, "the turn program")
        held.acquire()
        try:
            self.assertIn("the turn program", held.holder())
            other = lock.GameLock(self.d, "another player")
            with self.assertRaises(lock.Busy):
                other.acquire()
            with self.assertRaises(live.Busy) as cm:
                lv = live.Live(self.d, "another player", wait=0)
                lv.load()
            self.assertIn("nightly turn is being run", cm.exception.msg)
        finally:
            held.release()
        self.assertEqual(held.holder(), "")
        other = lock.GameLock(self.d, "another player")
        self.assertTrue(other.acquire())
        other.release()

    def test_windows_reader_skips_only_locked_first_byte(self):
        held = lock.GameLock(self.d, "the turn program")
        path = os.path.join(self.d, lock.FILENAME)
        with open(path, "wb") as f:
            f.write(b" the turn program since 2026-12-30 (pid 1)\r\n")
        real_open = open

        def windows_open(file, mode="r", *args, **kwargs):
            f = real_open(file, mode, *args, **kwargs)
            if os.fspath(file) != path:
                return f

            class Guard:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    f.close()

                def seek(self, *args):
                    return f.seek(*args)

                def read(self, *args):
                    if f.tell() == 0:
                        raise PermissionError("Windows locked byte 0")
                    return f.read(*args)

            return Guard()

        fake_os = types.SimpleNamespace(**{name: getattr(os, name) for name in dir(os) if not name.startswith("__")})
        fake_os.name = "nt"
        with mock.patch.object(lock, "os", fake_os), mock.patch.object(lock, "open", windows_open, create=True):
            self.assertEqual(held.holder(), "the turn program since 2026-12-30 (pid 1)")


if __name__ == "__main__":
    unittest.main()
