# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Command line: estcon new | play | maint | door | telnet"""
from __future__ import annotations

import argparse
import os
import sys

from . import PRODUCT, __version__


def main(argv=None):
    ap = argparse.ArgumentParser(prog="estcon", description=f"{PRODUCT} {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new", help="create a new game in a directory")
    a.add_argument("dir")
    a.add_argument("--players", type=int, default=4, choices=(4, 9, 16, 25))
    a.add_argument("--seed", type=int)
    a = sub.add_parser("play", help="play locally in this console")
    a.add_argument("dir")
    a.add_argument("--user", default=os.environ.get("USER", "SYSOP").upper())
    a.add_argument("--plain", action="store_true", help="no ANSI colour")
    a = sub.add_parser("maint", help="run the yearly turn")
    a.add_argument("dir")
    a.add_argument("--years", type=int, default=1)
    a.add_argument("--seed", type=int)
    a.add_argument("--no-backup", action="store_true")
    a.add_argument("--close", action="store_true",
                   help="close the game: unclaimed empires become computer-run rogues (ECMAINT /C)")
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
    a.add_argument("dropfile", help="DOOR.SYS or DORINFOx.DEF (or a directory holding one)")
    a = sub.add_parser("telnet", help="serve the game over telnet")
    a.add_argument("dir")
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--port", type=int, default=2323)
    args = ap.parse_args(argv)

    if args.cmd == "new":
        from .state import new_game
        new_game(args.dir, args.players, args.seed)
        print(f"New {args.players}-player game created in {args.dir}")
    elif args.cmd == "play":
        from .term import Term
        from .game import play
        t = Term(sys.stdin, sys.stdout, ansi=not args.plain)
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
        g = maint.run(args.dir, years=args.years, seed=args.seed, backup=not args.no_backup)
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
                  f"{e['time']}  EC 2.0 {e['version']}")
    elif args.cmd == "door":
        from .doors import read_drop
        from .term import Term
        from .game import play
        info = read_drop(args.dropfile)
        t = Term(sys.stdin, sys.stdout, ansi=info.ansi)
        t.minutes = info.minutes
        t.crlf = True
        play(args.dir, t, info.user)
    elif args.cmd == "telnet":
        from .telnet import serve
        serve(args.dir, args.host, args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
