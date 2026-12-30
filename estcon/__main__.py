# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Command line: estcon new | play | maint | door | telnet | web"""
from __future__ import annotations

import argparse
import os
import sys
from contextlib import contextmanager

from . import PRODUCT, SHORT, __version__


@contextmanager
def _local_windows_console(t, modern=False):
    """Enable colour output for local Windows console play and restore it."""
    import ctypes
    import msvcrt

    out = t.out
    restore_console = None
    restore_encoding = None
    try:
        # GetConsoleMode succeeds only for a real console, not a pipe or file.
        kernel = None
        console = False
        mode = ctypes.c_uint32()
        try:
            handle = msvcrt.get_osfhandle(out.fileno())
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
            kernel.GetConsoleMode.restype = ctypes.c_int
            kernel.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            kernel.SetConsoleMode.restype = ctypes.c_int
            console = bool(kernel.GetConsoleMode(handle, ctypes.byref(mode)))
        except (AttributeError, OSError, ValueError):
            kernel = None

        if console and t.ansi:
            original = mode.value
            if original & 0x0004 or kernel.SetConsoleMode(handle, original | 0x0004):
                restore_console = (kernel, handle, original)
            else:
                t.ansi = False
        elif not console and kernel is not None and modern and hasattr(out, "reconfigure"):
            encoding = (out.encoding, out.errors)
            out.reconfigure(encoding="utf-8")
            restore_encoding = encoding
        yield
    finally:
        if restore_console is not None or restore_encoding is not None:
            try:
                out.flush()
            except (AttributeError, OSError, ValueError):
                pass
        if restore_console is not None:
            kernel, handle, original = restore_console
            kernel.SetConsoleMode(handle, original)
        if restore_encoding is not None and restore_encoding[0]:
            try:
                out.reconfigure(encoding=restore_encoding[0], errors=restore_encoding[1])
            except (AttributeError, OSError, ValueError, LookupError):
                pass


def main(argv=None):
    ap = argparse.ArgumentParser(prog="estcon", description=f"{PRODUCT} ({__version__})")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new", help="create a new game in a directory")
    a.add_argument("dir")
    a.add_argument("--players", type=int, default=4, choices=(4, 9, 16, 25))
    a.add_argument("--seed", type=int)
    a.add_argument("--difficulty", choices=("classic", "easy", "normal", "hard"), default="classic",
                   help="computer-run (autopilot/rogue) empires: classic = v1.5 (default)")
    a.add_argument("--mode", choices=("classic", "drop-in"), default="classic",
                   help="classic = the original rules (open empires idle until the game is closed); "
                        "drop-in = open empires are computer-run and newcomers take one over")
    a.add_argument("--idle-turns", type=int, metavar="N",
                   help="drop-in: computer takes over a player's empire after N nightly turns "
                        "with no sign-in (0 = off; default 3 in drop-in)")
    a.add_argument("--planet-names", choices=("on", "off", "auto"),
                   help="computer empires name their worlds and players can rename theirs "
                        "(auto = on unless difficulty is classic)")
    a.add_argument("--classic", choices=("original", "improved"),
                   help="classic difficulty: original = the BBS original (default); "
                        "improved = computer empires name their worlds, as at easy and up")
    a = sub.add_parser("config", help="show or change a game's sysop options (EC2.CFG)")
    a.add_argument("dir")
    a.add_argument("--difficulty", choices=("classic", "easy", "normal", "hard"),
                   help="computer-run (autopilot/rogue) empires: classic = v1.5")
    a.add_argument("--mode", choices=("classic", "drop-in"), 
                   help="classic = the original rules (open empires idle until the game is closed); "
                        "drop-in = open empires are computer-run and newcomers take one over")
    a.add_argument("--idle-turns", type=int, metavar="N",
                   help="drop-in: computer takes over a player's empire after N nightly turns "
                        "with no sign-in (0 = off; default 3 in drop-in)")
    a.add_argument("--planet-names", choices=("on", "off", "auto"),
                   help="computer empires name their worlds and players can rename theirs "
                        "(auto = on unless difficulty is classic)")
    a.add_argument("--classic", choices=("original", "improved"),
                   help="classic difficulty: original = the BBS original (default); "
                        "improved = computer empires name their worlds, as at easy and up")
    a = sub.add_parser("play", help="play locally in this console")
    a.add_argument("dir")
    a.add_argument("--user", default=os.environ.get("USER", "SYSOP").upper())
    a.add_argument("--plain", action="store_true", help="no ANSI colour")
    a.add_argument("--modern-term", action="store_true",
                   help="UTF-8 box drawing (and line editing over telnet); default off: CP437 as the original")
    a = sub.add_parser("maint", help="run the yearly turn")
    a.add_argument("dir")
    a.add_argument("--years", type=int, default=1)
    a.add_argument("--seed", type=int)
    a.add_argument("--no-backup", action="store_true")
    a.add_argument("--close", action="store_true",
                   help="close the game: unclaimed empires become computer-run rogues (ECMAINT /C)")
    a.add_argument("--wait", type=float, default=0.0, metavar="SECONDS",
                   help="wait this long for players to leave the game (default: do not wait)")
    a.add_argument("--replay", type=int, metavar="YEAR",
                   help="rerun the logged turn that started in YEAR and check it matches")
    a.add_argument("--out", help="with --replay: directory for the replayed files")
    a = sub.add_parser("sysop", help="read players' messages to the sysop, or write to empires")
    a.add_argument("dir")
    a.add_argument("--to", metavar="EMPIRE|all", help="write a message to one empire or all")
    a.add_argument("--message", action="append", metavar="LINE",
                   help="a line of the message (repeat for more lines)")
    a = sub.add_parser("turns", help="list the logged maintenance runs (seed, time, files)")
    a.add_argument("dir")
    a = sub.add_parser("door", help="run as a BBS door on stdin/stdout")
    a.add_argument("dir")
    a.add_argument("--modern-term", action="store_true",
                   help="UTF-8 box drawing (and line editing over telnet); default off: CP437 as the original")
    a.add_argument("dropfile", help="DOOR32.SYS, DOOR.SYS, CHAIN.TXT or DORINFOx.DEF "
                                    "(or a directory holding one)")
    a = sub.add_parser("telnet", help="serve the game over telnet")
    a.add_argument("dir")
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--port", type=int, default=2323)
    a.add_argument("--modern-term", action="store_true",
                   help="UTF-8 box drawing (and line editing over telnet); default off: CP437 as the original")
    a = sub.add_parser("web", help="serve the game to web browsers (WebSocket terminal)")
    a.add_argument("dir")
    a.add_argument("--state", required=True, help="directory for web accounts and notice state")
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--port", type=int, default=18090)
    a.add_argument("--prefix", default="/play", help="URL path the page is served under")
    a.add_argument("--idle", type=int, default=600, help="sign out after this many idle seconds")
    a.add_argument("--vendor", default="", help="directory holding xterm.js (served as PREFIX/vendor/)")
    a = sub.add_parser("webadmin", help="web accounts: delete a player's sign-in, or send a test notice")
    a.add_argument("--state", required=True)
    a.add_argument("--delete", metavar="NAME", help="delete this web account (not the empire)")
    a.add_argument("--list", action="store_true", help="list web account names")
    a.add_argument("--test-notice", action="store_true", help="send one test notice on the set channels")
    args = ap.parse_args(argv)

    if args.cmd == "new":
        from .state import new_game
        new_game(args.dir, args.players, args.seed)
        if args.difficulty != "classic":
            from . import config
            config.save(args.dir, difficulty=args.difficulty)
        if args.planet_names in ("on", "off"):
            from . import config
            config.save(args.dir, planet_names=args.planet_names == "on")
        if args.classic:
            from . import config
            if args.classic == "original" and args.difficulty != "classic":
                raise SystemExit("estcon new: --classic original applies only at --difficulty classic "
                                 "(easy, normal and hard are already the improved game)")
            if args.planet_names and (
                (args.classic == "improved" and args.planet_names == "off") or
                (args.classic == "original" and args.planet_names == "on")
            ):
                raise SystemExit("estcon new: --classic and --planet-names disagree")
            config.set_classic_rules(args.dir, args.classic)
        if args.mode != "classic":
            from . import dropin
            dropin.set_mode(args.dir, args.mode)
        if args.idle_turns is not None:
            from . import config as _cfg
            _cfg.save(args.dir, idle_turns=max(0, args.idle_turns))
        print(f"New {args.players}-player game created in {args.dir}"
              + (" (drop-in: open empires are computer-run)" if args.mode != "classic" else ""))
    elif args.cmd == "config":
        from . import config
        cfg = config.save(args.dir, difficulty=args.difficulty) if args.difficulty else config.load(args.dir)
        if args.mode:
            from . import dropin
            cfg = dropin.set_mode(args.dir, args.mode)
        if args.idle_turns is not None:
            cfg = config.save(args.dir, idle_turns=max(0, args.idle_turns))
        if args.planet_names == "auto":
            cfg = config.unset(args.dir, "planet_names")
        elif args.planet_names:
            cfg = config.save(args.dir, planet_names=args.planet_names == "on")
        if args.classic:
            if args.classic == "original" and config.difficulty(args.dir) != "classic":
                raise SystemExit("estcon config: --classic original applies only at --difficulty classic "
                                 "(easy, normal and hard are already the improved game)")
            if args.planet_names and (
                (args.classic == "improved" and args.planet_names == "off") or
                (args.classic == "original" and args.planet_names == "on")
            ):
                raise SystemExit("estcon config: --classic and --planet-names disagree")
            cfg = config.set_classic_rules(args.dir, args.classic)
        for k, v in sorted(cfg.items()):
            if k in ("ai_strategies", "ai_strategy_since"):
                continue            # hidden: players work strategies out in play
            print(f"{k}: {v}")
        if config.difficulty(args.dir) == "classic":
            print(f"classic: {config.classic_rules(args.dir)}")
    elif args.cmd == "play":
        from .term import Term
        from .game import play
        t = Term(sys.stdin, sys.stdout, ansi=not args.plain)
        t.modern = args.modern_term
        if os.name == "nt":
            with _local_windows_console(t, modern=args.modern_term):
                play(args.dir, t, args.user)
        else:
            play(args.dir, t, args.user)
    elif args.cmd == "maint":
        from . import maint
        if args.replay is not None:
            from . import turnlog
            ok, bad = turnlog.replay(args.dir, args.replay, args.out)
            if ok:
                print(f"Replay of the {args.replay} turn matches the log byte for byte.")
                return 0
            print(f"Replay of the {args.replay} turn differs: {', '.join(bad)}")
            return 1
        if args.close:
            maint.close(args.dir, backup=not args.no_backup)
            print("Game closed. Unclaimed empires are now run by the computer.")
            return 0
        from .lock import Busy
        try:
            g = maint.run(args.dir, years=args.years, seed=args.seed,
                          backup=not args.no_backup, wait=args.wait)
        except Busy as b:
            print(f"The game is in use ({b.holder or 'another node'}); turn not run. "
                  f"Try again later or use --wait.")
            return 3
        print(f"Turn complete. The year is now {g.year} A.D.")
    elif args.cmd == "sysop":
        from . import sysop
        if args.to:
            if not args.message:
                print("Give the message with --message LINE (repeat for more lines).")
                return 2
            sent = sysop.send(args.dir, args.to, args.message)
            print(f"Message sent to empire(s) {', '.join(map(str, sent))}.")
        else:
            print(sysop.read(args.dir) or "No messages to the sysop.")
    elif args.cmd == "turns":
        from . import turnlog
        for e in turnlog.entries(args.dir):
            print(f"{e['year']} A.D.  {e['kind']:<5}  years {e['years']}  seed {e['seed']:<10}  "
                  f"{e['time']}  {SHORT} {e['version']}")
    elif args.cmd == "door":
        from .doors import read_drop
        from .term import Term
        from .game import play
        info = read_drop(args.dropfile)
        if info.comm_type == 2 and info.handle > 0 and os.name == "posix":
            # DOOR32.SYS telnet: talk on the socket the BBS handed over
            import socket
            from .telnet import SockIO
            io = SockIO(socket.socket(fileno=info.handle), modern=args.modern_term)
            t = Term(io, io, ansi=info.ansi)
        else:
            if args.modern_term and hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8")
            t = Term(sys.stdin, sys.stdout, ansi=info.ansi)
            t.crlf = True
        t.modern = args.modern_term
        t.minutes = info.minutes
        play(args.dir, t, info.user, node=info.node)
    elif args.cmd == "telnet":
        from .telnet import serve
        serve(args.dir, args.host, args.port, modern=args.modern_term)
    elif args.cmd == "web":
        from .web import serve as web_serve
        web_serve(args.dir, args.state, args.host, args.port, args.prefix, args.idle, args.vendor)
    elif args.cmd == "webadmin":
        from .web import Accounts, Notifier
        if args.list:
            for n in sorted(Accounts(args.state)._load()):
                print(n)
        if args.delete:
            print("deleted" if Accounts(args.state).delete(args.delete) else "no such account")
        if args.test_notice:
            n = Notifier(args.state)
            ok = n.send("TEST: Esterian Conquest web game notices",
                        "TEST only. This is how you will hear when someone plays Esterian Conquest "
                        "on the web, so you can play too." + (f"\n{n.url}" if n.url else ""))
            print("test notice sent" if ok else "test notice NOT sent (see messages above)")
            return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
