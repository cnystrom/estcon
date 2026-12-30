# EC 2.0 - public domain (Unlicense). See LICENSE.
"""[IMPROVEMENTS 19] Simultaneous play: several players at once, per-command
locking, merges, takeover races and the nightly turn."""
import io
import multiprocessing
import sys
import threading
import time
import unittest

from helpers import fresh, session, JOIN, Game
from estcon import dropin, live, lock, maint
from estcon.game import play
from estcon.term import Term


class Script:
    """Input for a Term: strings are lines; callables run when reached
    (a barrier, or the nightly turn) and are not lines themselves."""
    echoes = True

    def __init__(self, items):
        self.items = list(items)

    def readline(self):
        while self.items:
            x = self.items.pop(0)
            if callable(x):
                x()
                continue
            return x + "\n"
        return ""


def run_script(path, user, items, out=None):
    out = out if out is not None else io.StringIO()
    t = Term(Script(items), out, ansi=False)
    play(path, t, user)
    return out.getvalue()


def four_players():
    """A classic game with ALICE, BOB, CAROL and DAVE joined (empires 1-4)."""
    d = fresh()
    for name, emp in (("ALICE", "A"), ("BOB", "B"), ("CAROL", "C"), ("DAVE", "D")):
        session(d, ["j", "y", emp + "land", "y", "", emp + "home", "y", "q", "y"], user=name)
    g = Game.load(d)
    assert [g.player(e).handle.strip() for e in range(1, 5)] == ["ALICE", "BOB", "CAROL", "DAVE"]
    return d


def threads(*fns):
    errs = []

    def wrap(fn):
        def go():
            try:
                fn()
            except BaseException as e:        # noqa: BLE001 - reported below
                errs.append(e)
        return go
    ts = [threading.Thread(target=wrap(f)) for f in fns]
    for t in ts:
        t.start()
    for t in ts:
        t.join(60)
    return errs


# ---------------------------------------------------------------- processes
def _proc_messages(d, user, emp, n, barrier):
    items = [""]
    for i in range(n):
        items += ["g", "c", "4", f"from {user} number {i}", "", "s", barrier.wait, "y", "q", "q"]
    items += ["q", "y"]
    run_script(d, user, items)


def _proc_counter(d, emp, n, barrier):
    lv = live.Live(d, f"counter {emp}")
    lv.load()
    barrier.wait()
    for i in range(n):
        lv.sync()
        p = lv.g.planets[lv.g.player(emp).home - 1]
        p.stored = p.stored + 1
        lv.sync(lambda G, i=i: G.add_message(emp, 1, [f"tick {emp} {i}"]))


class TwoPlayersAtOnce(unittest.TestCase):
    def test_two_players_play_at_the_same_moment_threads(self):
        d = four_players()
        bar = threading.Barrier(2, timeout=20)
        rounds = {"ALICE": [11, 22, 33, 44, 55], "BOB": [66, 77, 88, 99, 7]}
        outs = {}

        def player(user):
            items = [""]
            for v in rounds[user]:
                items += ["p", "t", bar.wait, str(v), "q"]
            items += ["q", "y"]
            outs[user] = run_script(d, user, items)
        errs = threads(lambda: player("ALICE"), lambda: player("BOB"))
        self.assertEqual(errs, [])           # a one-at-a-time game breaks the barrier
        g = Game.load(d)
        self.assertEqual((g.player(1).tax, g.player(2).tax), (55, 7))
        for o in outs.values():
            self.assertNotIn("not recorded", o)
            self.assertNotIn("in use", o)

    def test_messages_from_several_processes_all_arrive(self):
        d = four_players()
        ctx = multiprocessing.get_context("spawn" if sys.platform == "win32" else "fork")
        bar = ctx.Barrier(3, timeout=30)
        ps = [ctx.Process(target=_proc_messages, args=(d, u, e, 4, bar))
              for u, e in (("ALICE", 1), ("BOB", 2), ("CAROL", 3))]
        for p in ps:
            p.start()
        for p in ps:
            p.join(90)
            self.assertEqual(p.exitcode, 0)
        g = Game.load(d)
        got = sorted(m[0].text for m in g.messages_for(4))
        want = sorted(f"from {u} number {i}" for u in ("ALICE", "BOB", "CAROL") for i in range(4))
        self.assertEqual(got, want)

    def test_no_lost_updates_from_racing_processes(self):
        d = four_players()
        before = Game.load(d)
        start = {e: before.planets[before.player(e).home - 1].stored for e in range(1, 5)}
        ctx = multiprocessing.get_context("spawn" if sys.platform == "win32" else "fork")
        bar = ctx.Barrier(4, timeout=30)
        n = 25
        ps = [ctx.Process(target=_proc_counter, args=(d, e, n, bar)) for e in range(1, 5)]
        for p in ps:
            p.start()
        for p in ps:
            p.join(120)
            self.assertEqual(p.exitcode, 0)
        g = Game.load(d)
        for e in range(1, 5):
            self.assertAlmostEqual(g.planets[g.player(e).home - 1].stored, start[e] + n, places=3)
        ticks = [m[0].text for m in g.messages_for(1) if m[0].text.startswith("tick")]
        self.assertEqual(sorted(ticks), sorted(f"tick {e} {i}" for e in range(1, 5) for i in range(n)))
        self.assertEqual(lock.GameLock(d).holder(), "")


class Merging(unittest.TestCase):
    def test_new_fleets_from_two_players_are_renumbered(self):
        d = four_players()
        a, b = live.Live(d, "a"), live.Live(d, "b")
        a.load(), b.load()
        fa = a.g.new_fleet(1, 3, 3)
        fa.dd = 2
        fb = b.g.new_fleet(2, 4, 4)
        fb.ca = 3
        a.sync()
        b.sync()
        g = Game.load(d)
        for emp, attr, n in ((1, "dd", 2), (2, "ca", 3)):
            fl = g.fleets_of(emp)
            self.assertEqual(len(fl), 5)
            new = [f for f in fl if getattr(f, attr) == n and f.total_ships() == n]
            self.assertEqual(len(new), 1)
            self.assertEqual(g.fleets[new[0].index - 1].raw, new[0].raw)
        # b's object kept its identity and now has its new record number
        self.assertIs(b.g.fleets[fb.index - 1], fb)
        self.assertEqual(g.fleets[fb.index - 1].ca, 3)

    def test_same_field_changed_by_two_is_refused_for_the_second(self):
        d = four_players()
        a, b = live.Live(d, "a"), live.Live(d, "b")
        a.load(), b.load()
        a.g.player(1).name = "First"
        b.g.player(1).name = "Second"
        b.g.player(2).tax = 20               # the whole order is refused, not half of it
        a.sync()
        with self.assertRaises(live.Conflict):
            b.sync()
        g = Game.load(d)
        self.assertEqual(g.player(1).name, "First")
        self.assertEqual(g.player(2).tax, 50)
        self.assertEqual(b.g.player(1).name, "First")
        self.assertFalse(b.dirty())

    def test_different_fields_of_one_record_merge(self):
        d = four_players()
        a, b = live.Live(d, "a"), live.Live(d, "b")
        a.load(), b.load()
        a.g.player(1).tax = 31
        b.g.player(1).autopilot = 1
        a.sync()
        b.sync()
        g = Game.load(d)
        self.assertEqual((g.player(1).tax, g.player(1).autopilot), (31, 1))

    def test_every_menu_key_sees_other_players_changes(self):
        d = four_players()
        seen = {}

        def bob_changes():
            lv = live.Live(d, "bob")
            lv.load()
            lv.g.player(2).name = "Renamed"
            lv.sync()
        out = run_script(d, "ALICE", ["", "g", bob_changes, "o", "", "q", "q", "y"])
        self.assertIn("Renamed", out)


class TakeoverRace(unittest.TestCase):
    def test_two_newcomers_claim_the_same_empire_exactly_one_wins(self):
        d = fresh()
        dropin.set_mode(d, dropin.DROPIN)
        bar = threading.Barrier(2, timeout=20)
        res, outs = {}, {}

        def newcomer(user):
            lv = live.Live(d, user)
            lv.load()
            out = io.StringIO()
            t = Term(Script(["2", bar.wait, "y", user.title() + "ia", "y", "q"]), out, ansi=False)
            t.user = user
            res[user] = dropin.join(lv.g, t, user, lv=lv)
            outs[user] = out.getvalue()
        self.assertEqual(threads(lambda: newcomer("ANN"), lambda: newcomer("BOB")), [])
        self.assertEqual(sorted(res.values(), key=str), [2, None])
        winner = next(u for u, e in res.items() if e == 2)
        loser = next(u for u, e in res.items() if e is None)
        g = Game.load(d)
        self.assertEqual(g.player(2).handle.strip(), winner)
        self.assertIn("another player took over empire #2", outs[loser])
        self.assertIn("Pick another one.", outs[loser])
        self.assertEqual(sum(1 for pl in g.players if pl.active == 1), 1)

    def test_loser_of_a_race_gets_another_empire_in_play(self):
        d = fresh()
        dropin.set_mode(d, dropin.DROPIN)

        def ann_takes_2():
            lv = live.Live(d, "ANN")
            lv.load()
            dropin.claim(lv.g, 2, "ANN", "Annia")
            lv.sync()
        out = run_script(d, "BOB", ["j", "2", "y", ann_takes_2, "Bobia", "y",
                                    "3", "y", "Bobia", "y", "", "q", "y"])
        self.assertIn("another player took over empire #2", out)
        g = Game.load(d)
        self.assertEqual((g.player(2).handle.strip(), g.player(3).handle.strip()), ("ANN", "BOB"))


class NightlyTurn(unittest.TestCase):
    def test_command_during_the_turn_waits_then_sees_the_new_year(self):
        d = four_players()
        lv = live.Live(d, "ALICE on node 1", wait=0.2)
        lv.load()
        lv.g.player(1).tax = 12
        real = maint.Turn.run_year
        started = threading.Event()

        def slow(self):
            started.set()
            time.sleep(0.8)
            real(self)
        maint.Turn.run_year = slow
        try:
            th = threading.Thread(target=lambda: maint.run(d, seed=1, log=False))
            th.start()
            started.wait(5)
            with self.assertRaises(live.Busy) as cm:
                lv.sync()
            self.assertIn("nightly turn is being run", cm.exception.msg)
            self.assertTrue(lv.dirty())           # kept, not written
            th.join(30)
        finally:
            maint.Turn.run_year = real
        with self.assertRaises(live.NewTurn) as cm:
            lv.sync()
        self.assertTrue(cm.exception.lost)
        self.assertEqual(lv.g.year, 3001)
        self.assertEqual(Game.load(d).player(1).tax, 50)  # the old year's order was dropped

    def test_session_open_across_midnight_reloads(self):
        d = four_players()
        out = run_script(d, "ALICE", ["", lambda: maint.run(d, seed=1, log=False), "b",
                                      "b", "q", "y"])
        self.assertIn("The nightly turn has been run: it is now the year 3001 A.D.", out)
        self.assertIn("General menu (R>eview messages/results)", out)
        self.assertEqual(Game.load(d).player(1).last_year, 3001)

    def test_game_lock_is_free_while_a_player_is_in(self):
        d = four_players()
        inside, done = threading.Event(), threading.Event()
        errs = threads(lambda: run_script(d, "ALICE", ["", lambda: (inside.set(), done.wait(10)), "q", "y"]),
                       lambda: (inside.wait(10), lock.GameLock(d, "the scoreboard").acquire(wait=0).release(),
                                done.set()))
        self.assertEqual(errs, [])

    def test_scoreboard_does_not_wait_for_players(self):
        from estcon.web import App
        import tempfile
        d = four_players()
        app = App(d, tempfile.mkdtemp())
        inside, done = threading.Event(), threading.Event()
        took = []

        def board():
            inside.wait(10)
            t0 = time.monotonic()
            took.append((app.scores()["year"], time.monotonic() - t0))
            done.set()
        self.assertEqual(threads(lambda: run_script(d, "BOB", ["", lambda: (inside.set(), done.wait(10)),
                                                              "q", "y"]), board), [])
        self.assertEqual(took[0][0], 3000)
        self.assertLess(took[0][1], 1.5)


class Wording(unittest.TestCase):
    def test_menus_use_generic_quit_wording(self):
        d = fresh()
        out = session(d, JOIN + ["q", "y"])
        self.assertIn("Q>uit the game", out)
        self.assertIn("Leave the game?", out)
        self.assertNotIn("BBS", out)


class Starmap(unittest.TestCase):
    def test_col_row_readout_follows_the_crosshair(self):
        # [OBS ui2] Col/Row is the crosshair. Map Center is the sector the
        # player set (same place), and updates on every move even at the edge
        # of an 18 x 18 galaxy, where the 17 x 17 window cannot scroll.
        d = fresh()
        out = session(d, JOIN + ["v", "16", "6", "6", "8", "4", "", "q", "y"])
        lines = [l for l in out.splitlines() if "Map Center at Sector" in l]
        self.assertEqual(len(lines), 4)
        self.assertIn("Map Center at Sector (16,6)", lines[0])
        self.assertTrue(lines[0].rstrip().endswith("Col: 16, Row: 6"), lines[0])
        self.assertIn("Map Center at Sector (17,6)", lines[1])
        self.assertTrue(lines[1].rstrip().endswith("Col: 17, Row: 6"), lines[1])
        self.assertIn("Map Center at Sector (17,7)", lines[2])
        self.assertTrue(lines[2].rstrip().endswith("Col: 17, Row: 7"), lines[2])
        self.assertIn("Map Center at Sector (16,7)", lines[3])
        self.assertTrue(lines[3].rstrip().endswith("Col: 16, Row: 7"), lines[3])

    def test_map_center_moves_when_the_window_can_scroll(self):
        d = fresh(players=9)                      # 27 x 27: room to scroll
        out = session(d, JOIN + ["v", "12", "12", "6", "6", "", "q", "y"])
        lines = [l for l in out.splitlines() if "Map Center at Sector" in l]
        self.assertIn("Map Center at Sector (12,12)", lines[0])
        self.assertIn("Map Center at Sector (13,12)", lines[1])
        self.assertIn("Map Center at Sector (14,12)", lines[2])
        self.assertTrue(lines[2].rstrip().endswith("Col: 14, Row: 12"))

    def test_header_uses_the_requested_center_at_the_edge_of_a_27_map(self):
        # Chris entered 22, 25 in the live 9-empire (27 x 27) game. The
        # 17 x 17 window is centred exactly on that sector (rows 17-33,
        # columns 14-30); cells past 27 are "~".
        d = fresh(players=9)
        out = session(d, JOIN + ["v", "22", "25", "6", "8", "2", "", "q", "y"])
        lines = [l for l in out.splitlines() if "Map Center at Sector" in l]
        self.assertEqual(len(lines), 4, lines)
        self.assertIn("Map Center at Sector (22,25)", lines[0])
        self.assertNotIn("(19,19)", lines[0])
        self.assertTrue(lines[0].rstrip().endswith("Col: 22, Row: 25"), lines[0])
        self.assertIn("Map Center at Sector (23,25)", lines[1])
        self.assertIn("Map Center at Sector (23,26)", lines[2])
        self.assertIn("Map Center at Sector (23,25)", lines[3])
        first = out.split("Map Center at Sector (22,25)")[1].split("Map Command:")[0]
        labels = []
        for l in first.splitlines():
            if " -|" in l:
                labels.append(int(l.split("-|")[0].strip().split()[-1]))
        self.assertEqual(labels[0], 33)
        self.assertEqual(labels[-1], 17)
        self.assertIn("~", first)
        self.assertIn('"~"= Unknown Space', first)

    def test_window_is_centred_on_a_corner(self):
        d = fresh(players=9)
        out = session(d, JOIN + ["v", "1", "1", "", "q", "y"])
        lines = [l for l in out.splitlines() if "Map Center at Sector" in l]
        self.assertEqual(len(lines), 1)
        self.assertIn("Map Center at Sector (1,1)", lines[0])
        self.assertTrue(lines[0].rstrip().endswith("Col: 1, Row: 1"), lines[0])
        first = out.split("Map Center at Sector (1,1)")[1].split("Map Command:")[0]
        self.assertIn("~", first)
        labels = []
        for l in first.splitlines():
            if " -|" in l:
                labels.append(int(l.split("-|")[0].strip().split()[-1]))
        self.assertEqual(labels[0], 9)
        self.assertEqual(labels[-1], -7)

    def test_off_board_center_is_rejected_and_the_player_is_asked_again(self):
        d = fresh(players=9)
        out = session(d, JOIN + ["v", "22", "30", "22", "25", "", "q", "y"])
        self.assertIn("Sector 22,30 is off the map. The galaxy runs 1 to 27.", out)
        lines = [l for l in out.splitlines() if "Map Center at Sector" in l]
        self.assertEqual(len(lines), 1)
        self.assertIn("Map Center at Sector (22,25)", lines[0])

    def test_keypad_move_off_the_board_is_refused(self):
        d = fresh(players=9)
        out = session(d, JOIN + ["v", "27", "27", "6", "8", "4", "", "q", "y"])
        self.assertGreaterEqual(out.count("That would move the center off the map."), 2)
        lines = [l for l in out.splitlines() if "Map Center at Sector" in l]
        self.assertIn("Map Center at Sector (27,27)", lines[0])
        self.assertIn("Map Center at Sector (27,27)", lines[1])  # 6 refused
        self.assertIn("Map Center at Sector (27,27)", lines[2])  # 8 refused
        self.assertIn("Map Center at Sector (26,27)", lines[3])  # 4 west

    def test_unknown_space_cells_are_drawn_at_22_25(self):
        d = fresh(players=9)
        out = session(d, JOIN + ["v", "22", "25", "", "q", "y"])
        first = out.split("Map Center at Sector (22,25)")[1].split("Map Command:")[0]
        self.assertIn('"~"= Unknown Space', first)
        # a row past the galaxy (e.g. 28) should be all ~ in the grid
        row28 = [l for l in first.splitlines() if l.lstrip().startswith("28 -|")]
        self.assertEqual(len(row28), 1, first)
        self.assertIn("~", row28[0])
        self.assertNotIn(".", row28[0].split("-|", 1)[1].rsplit("|", 1)[0].replace("-", ""))


if __name__ == "__main__":
    unittest.main()
