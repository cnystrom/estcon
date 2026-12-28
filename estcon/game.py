# EC 2.0 - public domain (Unlicense). See LICENSE.
"""The player program: login, menus and order entry."""
from __future__ import annotations

import math
import sys
import textwrap
import traceback

from . import rules as R
from . import compat, config, dropin, helptext, live, maint, planets, sysop
from . import PRODUCT
from .formats import (DD, CA, BB, SC, TT, ET, SB, ARMY, GB, UNIT_NAMES, UNIT_PLURALS,
                      UNIT_COST, SHIP_SPEED, Fleet, Planet, display_ship_types,
                      ships_listed)
from .state import Game, ordinal, fill_intel, MAX_FLEETS
from .term import (Term, Hangup, BLACK, BLUE, CYAN, LGRAY, WHITE, YELLOW,
                   LCYAN, LGREEN, LRED, GREEN)

COMMON = ["H>elp with commands", "Q>uit to previous menu", "X>pert mode ON/OFF",
          "V>iew Partial Starmap", "I>nfo about a Planet"]

SHIP_ATTR = {DD: "dd", CA: "ca", BB: "bb", SC: "sc", ET: "et"}
SHORTN = {DD: "DD", CA: "CA", BB: "BB", SC: "SC", TT: "TT", ET: "ET", SB: "SB"}


class Quit(Exception):
    pass


class LostEmpire(Exception):
    pass


class Session:
    def __init__(self, g: Game, t: Term, emp: int, lv: "live.Live | None" = None):
        self.g, self.t, self.emp = g, t, emp
        self.live = lv              # [IMPROVEMENTS 19] None = save straight to disk

    # ------------------------------------------------------------ basics
    @property
    def me(self):
        return self.g.player(self.emp)

    def improved(self) -> bool:
        """Improved-game screens (classic=improved, or easy/normal/hard)."""
        return config.classic_rules(self.g.path) == config.IMPROVED

    def save(self):
        self.me.last_year = self.g.year
        self.sync()

    def sync(self, fn=None):
        """[IMPROVEMENTS 19] write pending orders and re-read the game (one
        short locked step); live.Changed if an order could not be recorded."""
        if self.live is None:
            if fn is not None:
                fn(self.g)
            self.g.save()
            return
        self.live.sync(fn)
        pl = self.me
        if not pl.active or pl.handle.strip().upper() != (self.t.user or "").upper().strip():
            raise LostEmpire()

    def refresh(self):
        """Re-read the game before a command acts. A busy lock (the nightly
        turn) is only reported; a new turn or a conflict goes back to the
        main menu (live.Changed)."""
        if self.live is None:
            return
        try:
            self.sync()
        except live.Busy as b:
            self.t.line(b.msg)

    def menu(self, title: str, options: list[str], prompt: str, letters: str,
             help_text: dict[str, str], rows: list[list[str]] | None = None,
             cols: list[int] | None = None) -> str:
        t = self.t
        if not t.expert and rows:
            # [OBS ui1] explicit screen layout copied from the original's
            # menu: each cell starts at a fixed screen column
            starts = cols or [0, 24, 51]
            t.nl()
            for r in rows:
                line, width = "", 0
                for i, cell in enumerate(r):
                    if not cell:
                        continue
                    pad = max(0 if width == 0 else 1, starts[i] - width)
                    line += " " * pad
                    width += pad + len(cell)
                    if i == 0 and cell == title:
                        line += t.bar_text(cell) if hasattr(t, "bar_text") else cell
                    elif cell.startswith("  "):
                        line += "  " + t.hotkey(cell[2:])
                    else:
                        line += t.hotkey(cell)
                t.line(line.rstrip())
        elif not t.expert:
            t.nl()
            t.bar(title)
            opts = COMMON[:3] + options + COMMON[3:]
            cols = 3
            rows = math.ceil(len(opts) / cols)
            for r in range(rows):
                cells = []
                for c in range(cols):
                    i = c * rows + r
                    if i < len(opts):
                        cells.append(t.hotkey(opts[i]) + " " * max(1, 26 - len(opts[i])))
                t.line("".join(cells).rstrip())
        t.nl()
        keys = ",".join(letters)
        while True:
            k = t.token(t.c(BLACK, prompt, LGRAY) + " " + t.c(YELLOW, f"<-{keys}->") + " ").upper()[:1]
            if k == "":
                # A blank Enter goes up one level, except at the main menu,
                # where Enter must never quit (it just re-prompts).
                if prompt != "MAIN COMMAND" and getattr(t, "cancel_on_blank", False):
                    return "Q"
                continue
            if k not in letters:
                t.nl(); t.line(f"\"{k.lower()}\" is not an option")
                continue
            if k == "H":
                t.nl()
                for kk in letters:
                    if kk in help_text:
                        t.line(f"{kk} - {help_text[kk]}")
                self.more_help(prompt)
                continue
            if k == "X":
                t.expert = not t.expert
                t.line(f"Expert mode is {'ON' if t.expert else 'OFF'}.")
                return "X"
            self.refresh()          # [IMPROVEMENTS 19] act on current data
            return k

    def more_help(self, prompt: str):
        """[IMPROVEMENTS 6] details on one command, or the tutorial."""
        t = self.t
        while True:
            t.nl()
            v = t.token("Details on which command? (letter, ? = tutorial, Enter = done) -> ").upper()[:1]
            if not v:
                return
            text = helptext.details(prompt, v)
            if v == "N" and prompt == "PLANET COMMAND" and not config.planet_names(self.g.path):
                text = None                     # no such command in a plain classic game
            if v == "?":
                helptext.tutorial(t)
            elif text:
                t.nl()
                for para in text:
                    for l in textwrap.wrap(para, 76):
                        t.line(l)
            else:
                t.line("No details for that command.")

    COMMON_HELP = {"H": "show this help", "Q": "go back to the previous menu",
                   "X": "turn the option list off or on",
                   "V": "show a 17 x 17 part of the galaxy map",
                   "I": "show what you know about a planet"}

    def common(self, k: str) -> bool:
        if k == "V":
            self.starmap()
            return True
        if k == "I":
            self.planet_info()
            return True
        return k == "X"

    # ------------------------------------------------------------ login
    def login(self):
        t, g = self.t, self.g
        t.cls()
        t.line(t.c(LCYAN, PRODUCT))
        t.line("A clean-room re-creation, compatible with Esterian Conquest 1.5 game files.")
        t.line("Public domain (Unlicense).")
        t.nl()
        pl = self.me
        t.line(f"{t.user.split()[0] if t.user else 'Player'}, you are \"{pl.name}\", (Empire #{self.emp})")
        t.nl()
        t.line(f"The year is: {g.year} A.D.")
        t.nl()
        t.line(f"Last year on: {str(pl.last_year) + ' A.D.' if self.returning else 'NEVER'}")
        t.nl()
        if getattr(t, "minutes", None) is not None:
            t.line(f"You have {t.minutes} minutes left to play.")
            t.nl()
        t.line(f"Autopilot is {'on' if pl.autopilot else 'off'}.")
        t.nl()
        t.pause()
        if g.player(self.emp).res_first or g.player(self.emp).msg_first:
            t.nl()
            # [OBS f1] report prompt and closing questions at login
            while True:
                v = t.token("You have undeleted reports. View them? [Y]es, <N>o, <NS> (non-stop) -> ").lower()
                if v in ("", "y", "n", "ns"):
                    break
                t.line("Invalid Response")
            if v != "n":
                if self.login_reports(nonstop=(v == "ns")):
                    t.nl()
                    t.line("All reports seen.")   # [OBS rd1] not after "n"
            t.nl()
            if t.yesno("Would you like to delete ALL of your reports?", default=False):
                g.clear_mail(self.emp)
                self.save()
            t.nl()
            t.write("(Press Return)")
            t.token()            # [OBS f1] this pause takes the key
        for p in g.owned(self.emp):
            if p.name == "Not Named Yet":
                t.nl()
                t.line(f"You have a world in the solar system at X={p.x}, Y={p.y}. Its current production")
                eff = 100.0 * p.production / max(1, p.potential)
                t.line(f"is {R.down(p.production)} of a possible {p.potential} points ({R.down(eff) if not compat.ORIGINAL else format(eff, '.0f')}% efficiency).")
                t.nl()
                while True:
                    name = t.text("Name this world (20 characters or less) -> ", 20).strip()
                    if name and t.yesno(f'"{name}" <- Is this correct?', default=False):
                        break
                p.name = name
                it = g.intel_for(self.emp, g.planet_no(p))
                it.name = name
                self.save()

    returning = True

    # ------------------------------------------------------------ main
    def run(self):
        try:
            try:
                self.login()
            except live.Changed as c:
                self.t.nl()
                self.t.line(c.msg)
            self.main_menu()
        except Quit:
            pass
        except LostEmpire:
            self.t.nl()
            self.t.line("Your empire is no longer yours in this game (it was taken over).")
            return
        try:
            self.save()
        except live.Changed as c:
            self.t.nl()
            self.t.line(c.msg)
        except LostEmpire:
            pass

    def changed(self, c: "live.Changed"):
        """[IMPROVEMENTS 19] an order was not recorded or a turn was run."""
        t = self.t
        t.nl()
        t.line(c.msg)
        if isinstance(c, live.NewTurn):
            t.line("Your new reports are in the General menu (R>eview messages/results).")

    def main_menu(self):
        help_ = dict(self.COMMON_HELP, A="ANSI colour on or off", T="list your planet database",
                     G="general command menu", P="planet command menu", F="fleet command menu",
                     B="brief empire report", D="detailed empire report", Q="leave the game")
        while True:
            before = live.snapshot(self.g) if self.live is None else None
            try:
                self.main_command(help_)
            except live.Changed as c:
                self.changed(c)
            except (Quit, LostEmpire, Hangup, ConnectionError):
                raise
            except Exception as e:
                traceback.print_exc(file=sys.stderr)
                snap = self.live.base if self.live is not None else before
                if snap is not None:
                    live.restore(self.g, snap)
                self.t.queue.clear()
                self.t.nl()
                self.t.line("An error occurred while carrying out that command. "
                            "Unsaved changes were discarded; returning to the main menu.")

    def main_command(self, help_):
        k = self.menu("MAIN MENU:", ["A>nsi color ON/OFF", "G>ENERAL COMMAND MENU...",
                                     "P>LANET COMMAND MENU...", "F>LEET COMMAND MENU...",
                                     "T>otal Planet Database", "B>rief Empire Report",
                                     "D>etailed Empire Report"],
                      "MAIN COMMAND", "HQXVAGPFTIBD", help_, rows=[
                          ["MAIN MENU:"],
                          ["  H>elp with commands", "A>nsi color ON/OFF", "T>otal Planet Database"],
                          ["  Q>uit the game", "G>ENERAL COMMAND MENU...", "I>nfo about a Planet"],
                          ["  X>pert mode ON/OFF", "P>LANET COMMAND MENU...", "B>rief Empire Report"],
                          ["  V>iew Partial Map", "F>LEET COMMAND MENU...", "D>etailed Empire Report"]])
        if self.common(k):
            return
        if k == "Q":
            if self.t.yesno("Leave the game?", default=True):
                raise Quit()
        elif k == "A":
            self.t.ansi = not self.t.ansi
            self.t.line(f"ANSI colour is {'ON' if self.t.ansi else 'OFF'}.")
        elif k == "G":
            self.general_menu()
        elif k == "P":
            self.planet_menu()
        elif k == "F":
            self.fleet_menu()
        elif k == "T":
            self.total_db()
        elif k == "B":
            self.brief_report()
        elif k == "D":
            self.detail_report()

    # ------------------------------------------------------------ reports
    def empire_numbers(self):
        g, e = self.g, self.emp
        own = g.owned(e)
        active = {u: 0 for u in (DD, CA, BB, SC, TT, ET, SB)}
        dock = dict(active)
        for f in g.fleets_of(e):
            for u, n in f.ships().items():
                active[u] += n
        active[SB] = len(g.bases_of(e))
        for p in own:
            for u in dock:
                dock[u] += p.stardock(u)
        return own, active, dock

    def detail_report(self, confirm=True):
        t, g, pl = self.t, self.g, self.me
        if confirm:
            t.nl()
            t.line("This function displays your empire information in detailed format")
            t.line("to allow you to capture it to a text file.")
            if not t.yesno("Confirm: Display report?", default=True):
                return
        own, active, dock = self.empire_numbers()
        cur = sum(p.production for p in own)
        pot = sum(p.potential for p in own)
        pts = sum(p.stored for p in own)
        t.nl()
        t.bar(f"Empire Name: {pl.name}".center(78))
        t.nl()
        rank_p = 1 + sum(1 for o in g.players if o.active and o.planets > pl.planets)
        rank_c = 1 + sum(1 for o in g.players if o.active and o.total_prod > pl.total_prod)
        rows = [("Number of Planets", len(own), "Rank by Number of Planets", ordinal(rank_p)),
                ("Present Production", R.down(cur), "Rank by Present Production", ordinal(rank_c)),
                ("Potential Production", pot, "Tax Rate of Empire", f"{pl.tax:.1f}%"),
                ("Total Available Points", R.down(pts), "Maximum # of Fleets & Bases", MAX_FLEETS),
                ("Efficiency of Empire", f"{100 * cur / max(1, pot):.1f}%",
                 "Current # of Fleets & Bases", g.live_fleet_count(self.emp))]
        for a, b, c, d in rows:
            t.line(f"{a:<22}: {b!s:<14}{c:<29}: {d}")
        t.nl()
        t.line(t.c(YELLOW, f"{'SHIPS & OTHER UNITS IN ACTIVE DUTY':<40}SHIPS & OTHER UNITS IN STARDOCK"))
        names = {DD: "Destroyers", CA: "Cruisers", BB: "Battleships", SC: "Scouts",
                 TT: "Transports", ET: "ETACs", SB: "StarBases"}
        for u in display_ship_types(self.improved()) + (SB,):
            n = names[u]
            t.line(f"{n:<15}: {active[u]:<22}{n:<15}: {dock[u]}")
        t.line(f"{'Armies':<15}: {sum(p.armies for p in own)}")
        t.line(f"{'Ground Batteries':<15}: {sum(p.batteries for p in own)}")
        t.nl()
        t.line(f"Autopilot is {'ON' if pl.autopilot else 'OFF'}.".center(78))
        t.pause()

    def brief_report(self):
        self.planet_list(brief=True)
        self.fleet_list(brief=True)

    # ------------------------------------------------------------ database / map
    def ask_xy(self, what: str, dx: int | None = None, dy: int | None = None):
        n = self.g.size
        x = self.t.number(f"Enter X coordinate {what}or <A>bort:", 1, n, dx)
        if x is None:
            return None
        self.t.nl()
        y = self.t.number(f"Enter Y coordinate {what}or <A>bort:", 1, n, dy)
        if y is None:
            return None
        return x, y

    def intel_line(self, pno: int) -> str:
        g, p = self.g, self.g.planets[pno - 1]
        it = g.intel_for(self.emp, pno)
        if it.owner == 0xFF:
            return f"({p.x:>2},{p.y:>2})  unexplored"
        owner = "unowned" if it.owner == 0 else f"empire #{it.owner}"
        if it.owner == self.emp:
            owner = "yours"
        pot = "?" if it.potential == 0xFF else it.potential
        return f"({p.x:>2},{p.y:>2})  {it.name:<20} {owner:<12} potential {pot:>3}  seen {it.year or '-'}"

    def planet_info(self):
        t, g = self.t, self.g
        hp = g.planets[self.me.home - 1]
        xy = self.ask_xy("of the planet ", hp.x, hp.y)
        if not xy:
            return
        p = g.planet_at(*xy)
        if p is None:
            t.line(f"There is no solar system at ({xy[0]},{xy[1]}).")
            return
        pno = g.planet_no(p)
        it = g.intel_for(self.emp, pno)
        t.nl()
        t.bar(f"Database entry for System ({p.x},{p.y})")
        if it.owner == 0xFF:
            t.line("Your fleets have not explored this system yet.")
            return
        t.line(f"Name           : {it.name}")
        t.line(f"Owner          : {'none' if it.owner == 0 else self.empire_name(it.owner)}")
        t.line(f"Potential      : {it.potential if it.potential != 0xFF else 'unknown'}")
        if it.raw[29] != 0xFF and (it.owner == self.emp or it.year3):
            t.line(f"Production     : {it.production}")
            t.line(f"Armies         : {it.armies}")
            t.line(f"Batteries      : {it.batteries}")
        t.line(f"Last report    : {it.year} A.D.")

    def empire_name(self, e: int) -> str:
        if e == sysop.SYSOP:
            return "the Sysop"            # [IMPROVEMENTS 5] sysop messages
        if e > len(self.g.players):
            return "none"
        return f"{self.g.player(e).name} (#{e})"

    def total_db(self):
        t, g = self.t, self.g
        k = t.token("Show A>ll, E>nemy, N>eutral, S>pecific empire, U>nowned, or X> unexplored worlds? [A] -> ").upper()[:1] or "A"
        emp = None
        if k == "S":
            emp = t.number("Which empire", 1, len(g.players))
            if emp is None:
                return
        rows = []
        for pno, p in enumerate(g.planets, 1):
            it = g.intel_for(self.emp, pno)
            o = it.owner
            keep = {"A": True, "E": o not in (0, 0xFF, self.emp) and self.me.enemy(o),
                    "N": o not in (0, 0xFF, self.emp) and not self.me.enemy(o),
                    "S": o == emp, "U": o == 0, "X": o == 0xFF}.get(k, True)
            if keep:
                rows.append((pno, p, it))
        s = t.token("Sort by L>ocation, R>ange, E>mpire or M>aximum production? [L] -> ").upper()[:1] or "L"
        if s == "R":
            hp = g.planets[self.me.home - 1]
            xy = self.ask_xy("to measure from ", hp.x, hp.y) or (hp.x, hp.y)
            rows.sort(key=lambda r: R.distance(r[1].x, r[1].y, *xy))
        elif s == "E":
            rows.sort(key=lambda r: r[2].owner)
        elif s == "M":
            rows.sort(key=lambda r: -(r[2].potential if r[2].potential != 0xFF else -1))
        t.nl()
        t.more([self.intel_line(pno) for pno, p, it in rows] or ["No planets match."])

    def starmap(self):
        """Partial map: a 17 x 17 window centred exactly on the sector the
        player asks for. Cells outside the galaxy are "~" (Unknown Space).
        The number keys move the centre one sector and stop at the edge of
        the board. The header shows that centre, with Col/Row as the original
        does ([OBS ui2])."""
        t, g = self.t, self.g
        hp = g.planets[self.me.home - 1]
        x = y = None
        while True:
            t.nl()
            x = t.number("Enter X coordinate for center of partial map or <A>bort:",
                         -10**9, 10**9, hp.x)
            if x is None:
                return
            t.nl()
            y = t.number("Enter Y coordinate for center of partial map or <A>bort:",
                         -10**9, 10**9, hp.y)
            if y is None:
                return
            if 1 <= x <= g.size and 1 <= y <= g.size:
                break
            t.line(f"Sector {x},{y} is off the map. The galaxy runs 1 to {g.size}.")
        show_pot = False
        legend = ['"."= Empty Sector', '"*"= Unowned Planet', '"#"= Owned by Emp #',
                  '"O"= Planet You Own', '"?"= Unexplored', '"~"= Unknown Space',
                  "", "  STARMAP MENU",
                  "   7 8 9  Enter", "   4   6  number to", "   1 2 3  move map.",
                  "  5=show max prod."]
        w = 17
        while True:
            x0, y0 = x - (w - 1) // 2, y - (w - 1) // 2
            t.nl()
            t.line(f"{' Map Center at Sector (' + str(x) + ',' + str(y) + ')':<44}Col: {x}, Row: {y}")
            border = "    +" + "-" * (3 * w + 1) + "+"
            # [IMPROVEMENTS 10] box drawing with --modern-term
            t.line(t.boxed(border, top=True))
            for i, yy in enumerate(range(y0 + w - 1, y0 - 1, -1)):
                row = f"{yy:>2} -|"
                for xx in range(x0, x0 + w):
                    p = g.planet_at(xx, yy) if 1 <= xx <= g.size and 1 <= yy <= g.size else None
                    sym = None
                    if not (1 <= xx <= g.size and 1 <= yy <= g.size):
                        sym = "~"
                    elif p is not None:
                        it = g.intel_for(self.emp, g.planet_no(p))
                        if show_pot:
                            sym = "?" if it.potential == 0xFF else str(it.potential)
                        elif it.owner == 0xFF:
                            sym = "?"
                        elif it.owner == 0:
                            sym = "*"
                        elif it.owner == self.emp:
                            sym = "O"
                        else:
                            sym = str(it.owner)
                    if sym is None:
                        if yy == y and xx == x:
                            sym = "+"
                        elif yy == y:
                            sym = "-"
                        elif xx == x:
                            sym = "|"
                        else:
                            sym = "."
                    fill = "-" if yy == y else " "
                    row += (fill + sym.rjust(2, fill)) if len(sym) < 3 else sym[:3]
                row += " |" if y != yy else "-|"
                row = t.boxed(row)
                if i < len(legend):
                    row += " " + legend[i]
                t.line(row)
            t.line(t.boxed(border, top=False))
            t.nl()
            t.line("     " + "".join(f"{xx:>3}" for xx in range(x0, x0 + w)))
            t.nl()
            k = t.token("Map Command:(1 2 3 4 5 6 7 8 9) [Enter]=quit -> ")
            if k in ("", "0") or k.upper() == "Q":
                return
            dx = {"1": -1, "4": -1, "7": -1, "3": 1, "6": 1, "9": 1}.get(k, 0)
            dy = {"1": -1, "2": -1, "3": -1, "7": 1, "8": 1, "9": 1}.get(k, 0)
            if k == "5":
                show_pot = not show_pot
                continue
            if dx or dy:
                nx, ny = x + dx, y + dy
                if not (1 <= nx <= g.size and 1 <= ny <= g.size):
                    t.line("That would move the center off the map.")
                    continue
                x, y = nx, ny

    # ------------------------------------------------------------ general
    def general_menu(self):
        help_ = dict(self.COMMON_HELP, A="turn autopilot on or off", R="review reports and messages",
                     S="status of your empire", D="delete all reports and messages",
                     P="profile of your empire", O="list the other empires",
                     M="show the whole galaxy map", E="declare empires enemy or neutral",
                     C="send a message to other empires")
        while True:
            k = self.menu("GENERAL COMMAND CENTER:", ["A>utopilot ON/OFF", "S>tatus, your empire",
                          "P>rofile of your empire", "M>ap of the galaxy", "R>eview messages/results",
                          "D>elete ALL messages/results", "O>ther empires (rankings)",
                          "E>nemies, declare or list", "C>ommunicate (send message)"],
                          "GENERAL COMMAND", "HQXVIASPMCRDOE", help_, rows=[
                              ["GENERAL COMMAND CENTER:", "I>nfo about a Planet", "C>ommunicate (send message)"],
                              ["  H>elp with commands", "A>utopilot ON/OFF", "R>eview messages/results"],
                              ["  Q>uit to main menu", "S>tatus, your", "D>elete ALL messages/results"],
                              ["  X>pert mode ON/OFF", "P>rofile of your empire", "O>ther empires (rankings)"],
                              ["  V>iew Partial Starmap", "M>ap of the galaxy", "E>nemies, declare or list"]],
                          cols=[0, 26, 51])
            if self.common(k):
                continue
            t, g = self.t, self.g
            if k == "Q":
                return
            if k == "A":
                pl = self.me
                if t.yesno(f"Autopilot is {'ON' if pl.autopilot else 'OFF'}. Change it?", default=False):
                    pl.autopilot = 0 if pl.autopilot else 1
                    self.save()
                t.line(f"Autopilot is {'ON' if self.me.autopilot else 'OFF'}.")
            elif k in "SP":
                self.detail_report()
            elif k == "M":
                from .state import galaxy_map
                t.more(galaxy_map(g).replace("\f", "").split("\r\n"))
            elif k == "R":
                self.review()
            elif k == "D":
                if t.yesno("Delete ALL your reports and messages?", default=False):
                    g.clear_mail(self.emp)
                    self.save()
            elif k == "O":
                t.nl()
                v = t.token("Rank empires by <I>D, <P>roduction, <N>umber of planets or <A>bort? [I] -> ")
                v = (v or "I").upper()[:1]
                if v in "IPN":
                    self.empire_table(v)
            elif k == "E":
                self.enemies()
            elif k == "C":
                self.compose()

    def empire_table(self, by: str = "I"):
        """[OBS] the in-game empire list (joined empires only)."""
        t, g = self.t, self.g
        rows = [(e, g.player(e)) for e in range(1, len(g.players) + 1) if g.player(e).active]
        key = {"I": lambda r: r[0], "P": lambda r: -r[1].total_prod,
               "N": lambda r: -r[1].planets}[by]
        t.nl()
        t.line("NOTE: Previous Year's Information is Parenthesized.")
        t.line(t.rule(79))
        t.line("Empire Name                  ID     Planets Owned     Current Production    Status")
        t.line(t.rule(79))
        for e, pl in sorted(rows, key=key):
            mark = "*" if e == self.emp else ""   # [OURS] meaning of '*' not yet observed
            t.line(f"{pl.name[:24]:<26}{e:>5}{pl.planets:>12}  ({pl.planets:>3})"
                   f"{pl.total_prod:>14}  ({pl.total_prod:>5})      {mark:>5}")
        t.line(t.rule(79))
        t.nl()

    TO_SYSOP, TO_ALL = -1, -2

    def ask_empire(self) -> int:
        """[OBS e29] addressee prompt: only joined empires are valid; L lists them.
        [IMPROVEMENTS 5] "S" writes to the sysop, "*" to every other empire."""
        t, g = self.t, self.g
        t.nl()
        t.line('Enter an Empire\'s ID Number to send it a message, or type "L" to')
        t.line('see a list of empires, or "0" to abort.')
        t.line('Type "S" to write to the sysop, or "*" to write to every empire.')
        while True:
            t.nl()
            v = t.token("Empire ID, <L>, <S> or <*>? [0] -> ").strip()
            if v.upper() == "L":
                self.empire_table("I")
                continue
            if v.upper() == "S":
                return self.TO_SYSOP
            if v == "*":
                return self.TO_ALL
            if v in ("", "0") or v.upper() in ("A", "Q"):
                return 0
            if v.isdigit() and 1 <= int(v) <= len(g.players) and g.player(int(v)).active:
                return int(v)
            t.line("Invalid response")

    def enemies(self):
        t, g = self.t, self.g
        t.nl()
        for e, pl in enumerate(g.players, 1):
            if e != self.emp:
                t.line(f"{e:>3}  {pl.name:<22} {'ENEMY' if self.me.enemy(e) else 'neutral'}")
        while True:
            e = t.number("Change which empire (0 = done)", 0, len(g.players), 0)
            if not e:
                break
            if e == self.emp:
                t.line("That is you.")
                continue
            self.me.set_enemy(e, not self.me.enemy(e))
            t.line(f"Empire #{e} is now {'an ENEMY' if self.me.enemy(e) else 'neutral'}.")
        self.save()

    def login_reports(self, nonstop: bool = False):
        """[OBS combat screenshots] the login report reader: a year line,
        each report with " -> " in front of its lines, a delete question
        after each and a continue question between them."""
        t, g = self.t, self.g
        t.nl()
        t.nl()
        t.line(f"Reports: Current game year is {g.year} A.D.")
        t.nl()
        t.nl()
        heads = []
        i = g.player(self.emp).res_first
        groups = g.reports(self.emp)
        for grp in groups:
            heads.append(i)
            i = grp[0].next
        for k, (head, grp) in enumerate(zip(heads, groups)):
            if k and not nonstop:
                t.nl()
                while True:
                    v = t.token("There are more reports. Continue? [Y]es, <N>o, <NS> (non-stop) -> ").lower()
                    if v in ("", "y", "n", "ns"):
                        break
                if v == "n":
                    return False
                nonstop = v == "ns"
            for r in grp:
                t.line(" -> " + r.text)
            t.nl()
            if not nonstop and t.yesno("Delete this report", default=False):
                g.delete_report(self.emp, head)
                self.save()
                t.nl()
                t.line("Report deleted.")      # [OBS rd1]
        msgs = [m for m in g.messages_for(self.emp) if m]
        for msg in msgs:
            t.nl()
            t.line(f" -> Message from {self.empire_name(msg[0].sender)}, year {msg[0].year}:")
            for m in msg:
                t.line(" -> " + m.text)
        return True

    def review(self, nonstop: bool = False):
        t, g = self.t, self.g
        lines = []
        for grp in g.reports(self.emp):
            lines += ["-> " + r.text for r in grp] + ["", ""]
        for msg in g.messages_for(self.emp):
            if not msg:
                continue
            lines.append(f"-> Message from {self.empire_name(msg[0].sender)}, year {msg[0].year}:")
            lines += ["-> " + m.text for m in msg] + ["", ""]
        t.nl()
        if nonstop:
            for l in lines:
                t.line(l)
        else:
            t.more(lines or ["You have no reports or messages."])

    def recipients(self, to: set) -> list[int]:
        """Empire numbers for an addressee set ("*" = every other joined empire)."""
        g = self.g
        if self.TO_ALL in to:
            return [e for e, pl in enumerate(g.players, 1) if pl.active and e != self.emp]
        return sorted(e for e in to if e > 0)

    def addressees(self, to: set) -> str:
        parts = ["every empire"] if self.TO_ALL in to else [str(e) for e in sorted(to) if e > 0]
        if self.TO_SYSOP in to:
            parts.append("the Sysop")
        return ", ".join(parts)

    def compose(self):
        t, g = self.t, self.g
        to = set()
        body: list[str] = []
        e = self.ask_empire()
        if not e:
            return
        to.add(e)
        t.line("Enter your message. A blank line ends it.")
        while len(body) < 50:
            s = t.text(f"{len(body) + 1:>2}: ", 70)
            if not s.strip():
                break
            body.append(s)
        help_ = dict(self.COMMON_HELP, L="list the message", C="continue (add lines)",
                     S="send the message", N="choose who gets the message",
                     I="insert a line", D="delete a line", M="move a line",
                     E="edit a line", R="throw the message away")
        while True:
            k = self.menu("MESSAGE COMMAND CENTER:", ["N>ew addressee for message",
                          "C>ontinue message", "L>ist message", "S>end (transmit) message",
                          "E>dit a line", "D>elete a line", "M>ove a line", "R>emove message from memory"],
                          "MESSAGE COMMAND", "HQXNCLSIEDMR", help_)
            if k == "X":
                continue
            if k == "Q":
                return
            if k == "N":
                e = self.ask_empire()
                if e:
                    to.add(e)
                    t.line(f"Addressed to: {self.addressees(to)}")
                    if not body:
                        k = "C"
            if k == "C":
                t.line("Enter your message. A blank line ends it.")
                while len(body) < 50:
                    s = t.text(f"{len(body) + 1:>2}: ", 70)
                    if not s.strip():
                        break
                    body.append(s)
            elif k == "L":
                for i, s in enumerate(body, 1):
                    t.line(f"{i:>2}: {s}")
            elif k in "IED" and body:
                n = t.number("Which line", 1, len(body))
                if n:
                    if k == "D":
                        body.pop(n - 1)
                    elif k == "E":
                        body[n - 1] = t.text(f"{n:>2}: ", 70)
                    else:
                        body.insert(n - 1, t.text(f"{n:>2}: ", 70))
            elif k == "M" and body:
                a = t.number("Move which line", 1, len(body))
                b = t.number("To position", 1, len(body)) if a else None
                if a and b:
                    body.insert(b - 1, body.pop(a - 1))
            elif k == "R":
                body, to = [], set()
            elif k == "S":
                if not to:
                    e = t.number("Send to which empire", 1, len(g.players))
                    if e:
                        to.add(e)
                if not body or not to:
                    t.line("Nothing to send.")
                    continue
                if t.yesno("Send the message now?", default=True):
                    lines = list(body)

                    def send(G):            # [IMPROVEMENTS 19] on current data, under the lock
                        G.player(self.emp).last_year = G.year
                        for e in self.recipients(to):
                            G.add_message(self.emp, e, lines)
                        if self.TO_SYSOP in to:
                            sysop.write(G.path, self.emp, G.player(self.emp).name, t.user or "", G.year, lines)
                    self.sync(send)
                    t.line("Message sent.")
                    body, to = [], set()

    # ------------------------------------------------------------ planets
    def planet_list(self, brief=True):
        t, g = self.t, self.g
        own = g.owned(self.emp)
        t.nl()
        if brief:
            t.line(f"{'Planet':<21}{'Loc':>8} {'Cur':>5} {'Max':>5} {'Points':>7} {'Arm':>5} {'GB':>4}")
            for p in own:
                t.line(f"{p.name:<21}{'(' + str(p.x) + ',' + str(p.y) + ')':>8} {R.down(p.production):>5} "
                       f"{p.potential:>5} {R.down(p.stored):>7} {p.armies:>5} {p.batteries:>4}")
        else:
            for p in own:
                self.planet_detail(p)

    def planet_detail(self, p: Planet):
        t = self.t
        t.bar(f'Planet "{p.name}" in System ({p.x},{p.y})')
        eff = 100 * p.production / max(1, p.potential)
        t.line(f"Current production : {p.production:.1f} of {p.potential} ({R.down(eff) if not compat.ORIGINAL else format(eff, '.0f')}% efficiency)")
        t.line(f"Stored points      : {p.stored:.1f}")
        t.line(f"Armies             : {p.armies}")
        t.line(f"Ground batteries   : {p.batteries}")
        dock = [f"{p.stardock(u)} {UNIT_NAMES[u]}" for u in (DD, CA, BB, SC, TT, ET, SB) if p.stardock(u)]
        t.line(f"Stardock           : {', '.join(dock) or 'empty'}")
        q = [f"{p.queued(u)} {UNIT_NAMES[u]}" for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB) if p.queued(u)]
        t.line(f"Building           : {', '.join(q) or 'nothing'}")
        t.nl()

    def planet_menu(self):
        names = config.planet_names(self.g.path)       # [IMPROVEMENTS 24]
        help_ = dict(self.COMMON_HELP, C="commission ships from a stardock",
                     T="set the empire tax rate", A="commission all new ships from all planets",
                     S="scorch a planet's surface", B="build menu",
                     L="load armies onto troop transports", D="detailed planet list",
                     U="unload armies from transports", P="brief planet list")
        options = ["C>OMMISSION MENU", "A>UTO-COMMISSION",
                   "B>UILD MENU...", "D>etail Planet List", "P>lanet: Brief List",
                   "T>ax rate: Empire", "S>corch planets", "L>oad TTs w/Armies",
                   "U>nload TT Armies"]
        rows = [["PLANET COMMANDS:", "V>iew Partial Map", "", "T>ax rate: Empire"],
                ["  H>elp on Options", "C>OMMISSION MENU", "D>etail Planet List", "S>corch planets"],
                ["  Q>uit: Main Menu", "A>UTO-COMMISSION", "P>lanet: Brief List", "L>oad TTs w/Armies"],
                ["  X>pert mode", "B>UILD MENU...", "I>nfo about Planet", "U>nload TT Armies"]]
        if names:
            # the empty cell of the original's layout; plain classic keeps it empty
            help_["N"] = "name or rename one of your planets"
            options.append("N>ame a Planet")
            rows[0][2] = "N>ame a Planet"
        while True:
            k = self.menu("PLANET COMMANDS:", options,
                          "PLANET COMMAND", "HQXVCABIDPTSLUN" if names else "HQXVCABIDPTSLU", help_,
                          rows=rows, cols=[0, 20, 39, 60])
            if self.common(k):
                continue
            t, g = self.t, self.g
            if k == "Q":
                return
            if k == "P":
                self.planet_list(True)
            elif k == "D":
                self.planet_list(False)
            elif k == "T":
                v = t.number(f"The tax rate is {self.me.tax}%. New rate (0-100)", 0, 100, self.me.tax)
                if v is not None:
                    self.me.tax = v
                    self.save()
            elif k == "B":
                self.build_menu()
            elif k == "C":
                self.commission_menu()
            elif k == "A":
                self.auto_commission()
            elif k == "S":
                self.scorch()
            elif k == "L":
                self.load_unload(load=True)
            elif k == "U":
                self.load_unload(load=False)
            elif k == "N":
                self.rename_planet()

    def rename_planet(self):
        """[IMPROVEMENTS 24] name or rename one of your own worlds."""
        t, g = self.t, self.g
        p = self.pick_planet("Name which planet")
        if not p:
            return
        t.nl()
        t.line(f'Planet "{p.name}" in System ({p.x},{p.y}).')
        while True:
            text = t.text("New name (20 characters or less, Enter = keep) -> ", 20).strip()
            if not text:
                return
            if planets.clean_name(text) is None:
                t.line("That name cannot be used.")
                continue
            if t.yesno(f'"{text}" <- Is this correct?', default=False):
                break
        if planets.rename(g, self.emp, g.planet_no(p), text):
            self.save()
            t.line(f'The planet is now called "{p.name}".')

    def pick_planet(self, prompt="Which planet") -> Planet | None:
        own = self.g.owned(self.emp)
        if not own:
            self.t.line("You own no planets.")
            return None
        if len(own) == 1:
            return own[0]
        for i, p in enumerate(own, 1):
            self.t.line(f"{i:>3}  {p.name:<20} ({p.x},{p.y})")
        n = self.t.number(f"{prompt} (1-{len(own)}) or (A)bort", 1, len(own))
        return own[n - 1] if n else None

    def scorch(self):
        t = self.t
        p = self.pick_planet("Scorch which planet")
        if not p:
            return
        if t.yesno(f"Really destroy the factories and stored points on {p.name}?", default=False):
            # [DOC] scorched earth wrecks factories and stored points [OURS amounts]
            p.production = 1.0
            p.stored = 0.0
            self.save()
            t.line("The factories have been destroyed.")

    def spend_info(self, p: Planet):
        cap = R.spend_cap(p.production, p.stored, p.stardock(SB) > 0 or self.base_here(p))
        spent = sum(UNIT_COST[u] * p.queued(u) for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB))
        return cap, spent

    def base_here(self, p: Planet) -> bool:
        return self.g.base_at(p.x, p.y, self.emp) is not None

    def build_menu(self):
        t, g = self.t, self.g
        own = g.owned(self.emp)
        if not own:
            t.line("You own no planets.")
            return
        idx = 0
        help_ = dict(self.COMMON_HELP, P="list your planets", S="choose what to build",
                     R="review this planet", A="cancel this planet's builds",
                     C="pick another planet", L="list builds on all planets",
                     N="next planet with points to spend")
        while True:
            p = own[idx]
            cap, spent = self.spend_info(p)
            t.nl()
            t.line(f"You have spent {spent} out of {int(cap)} points.  You have {int(cap - spent)} points left to spend.")
            k = self.menu(f'BUILD ON CURRENT PLANET: "{p.name}" IN SYSTEM ({p.x},{p.y}):',
                          ["P>lanets, List your", "R>eview current planet", "C>hange current planet",
                           "N>ext planet", "S>pecify Build Orders", "A>bort planet's builds",
                           "L>ist builds"], "BUILD COMMAND", "HQXVPRCNSALI", help_)
            if self.common(k):
                continue
            if k == "Q":
                return
            if k == "P":
                self.planet_list(True)
            elif k == "R":
                self.planet_detail(p)
            elif k == "C":
                q = self.pick_planet()
                if q:
                    idx = own.index(q)
            elif k == "N":
                for j in range(1, len(own) + 1):
                    q = own[(idx + j) % len(own)]
                    c2, s2 = self.spend_info(q)
                    if c2 - s2 >= 2:
                        idx = own.index(q)
                        break
            elif k == "A":
                for u in (DD, CA, BB, SC, TT, ET, SB, ARMY, GB):
                    p.set_queued(u, 0)
                self.save()
            elif k == "L":
                for q in own:
                    b = [f"{q.queued(u)} {SHORTN.get(u, UNIT_NAMES[u])}" for u in
                         (DD, CA, BB, SC, TT, ET, SB, ARMY, GB) if q.queued(u)]
                    t.line(f"{q.name:<20} ({q.x},{q.y})  {', '.join(b) or '-'}")
            elif k == "S":
                self.specify(p)

    def specify(self, p: Planet):
        t = self.t
        if R.converting(p):
            left = p.raw[R.CONQ] or R.CONQUEST_DELAY
            t.nl()
            t.line(f"This world is still converting its factories to your control "
                   f"({left} turn{'s' if left != 1 else ''} left). It cannot build yet.")
            return
        while True:
            cap, spent = self.spend_info(p)
            left = int(cap - spent)
            t.nl()
            t.line(f"You have spent {spent} out of {int(cap)} points.  You have {left} points left to spend.")
            t.nl()
            left_col = [(0, "DONE"), (DD, "Destroyers"), (CA, "Cruisers"), (BB, "Battleships"), (SC, "Scouts")]
            right_col = [(TT, "Troop transports"), (ET, "ETACs"), (SB, "Starbases"),
                         (ARMY, "Armies"), (GB, "Ground batteries")]
            t.line(f"{'NO. UNIT TYPE':<22}{'COST':>5}  {'QTY.':<9}{'NO. UNIT TYPE':<24}{'COST':>5}  QTY.")
            for (a, an), (b, bn) in zip(left_col, right_col):
                ls = f"<{a}> {an}"
                lc = "" if a == 0 else f"{UNIT_COST[a]:>5}  ({p.queued(a)})"
                rs = f"<{b}> {bn}"
                t.line(f"{ls:<22}{lc:<16}{rs:<24}{UNIT_COST[b]:>5}  ({p.queued(b)})")
            t.nl()
            u = t.number("Enter the unit's number or \"0\" if done (0 - 10):", 0, 10, 0)
            if not u:
                break
            if u == 8:
                t.line("There is no unit 8.")
                continue
            most = left // UNIT_COST[u]
            if u == GB:
                most = min(most, max(0, 100 - p.batteries - p.queued(GB)))   # [OBS] cap 100
            if u == ARMY:
                most = min(most, max(0, 1000 - p.armies - p.queued(ARMY)))   # [OBS] cap 1000
            n = t.number(f"How many {UNIT_PLURALS[u]} (0 - {most})", 0, most, 0)
            if n:
                p.set_queued(u, p.queued(u) + n)
                self.save()

    def commission_menu(self):
        t, g = self.t, self.g
        own = [p for p in g.owned(self.emp)]
        if not own:
            return
        idx = 0
        for i, p in enumerate(own):
            if any(p.stardock(u) for u in (DD, CA, BB, SC, TT, ET, SB)):
                idx = i
                break
        help_ = dict(self.COMMON_HELP, P="list your planets", B="commission starbases",
                     R="review this planet", F="commission ships into a fleet",
                     C="pick another planet", L="list the stardock", N="next planet with ships")
        while True:
            p = own[idx]
            k = self.menu(f'COMMISSION FROM PLANET: "{p.name}" IN SYSTEM ({p.x},{p.y}):',
                          ["P>lanets, List your", "R>eview current planet", "C>hange current planet",
                           "N>ext planet", "B>ases, commission", "F>leet, commission",
                           "L>ist stardock contents"], "COMMISSION COMMAND", "HQXVPRCNBFL", help_)
            if self.common(k):
                continue
            if k == "Q":
                return
            if k == "P":
                self.planet_list(True)
            elif k == "R":
                self.planet_detail(p)
            elif k == "C":
                q = self.pick_planet()
                if q:
                    idx = own.index(q)
            elif k == "N":
                for j in range(1, len(own) + 1):
                    q = own[(idx + j) % len(own)]
                    if any(q.stardock(u) for u in (DD, CA, BB, SC, TT, ET, SB)):
                        idx = own.index(q)
                        break
            elif k == "L":
                self.planet_detail(p)
            elif k == "F":
                self.commission_fleet(p)
            elif k == "B":
                have = p.stardock(SB)
                if not have:
                    t.line("There are no starbases in this stardock.")
                    continue
                n = t.number(f"Enter the number of starbases you wish to commission (0 - {have}):", 0, have, have)
                for _ in range(n or 0):
                    if g.live_fleet_count(self.emp) >= MAX_FLEETS:
                        t.line("You already have the maximum number of fleets and bases.")
                        break
                    b = g.new_base(self.emp, p)
                    p.set_stardock(SB, p.stardock(SB) - 1)
                    t.line(f"Commissioning Starbase {b.number}...")
                self.save()

    def ask_roe(self, prompt: str, default: int) -> int | None:
        """A 0-10 rules-of-engagement value. ? or H (any case) shows the
        scale and asks again. A blank Enter keeps the default shown in
        brackets; A or Q aborts."""
        t = self.t
        while True:
            v = t.token(f"{prompt} [{default}] -> ")
            if v == "":
                return default
            if v.lower() in ("?", "h"):
                t.nl()
                for line in helptext.ROE_SCALE:
                    t.line(line)
                t.nl()
                continue
            if v.lower() in ("a", "q"):
                return None
            try:
                n = int(v)
            except ValueError:
                t.line(f'Invalid Input - "{v}" is not a response.')
                t.nl()
                continue
            if 0 <= n <= 10:
                return n
            t.line(f'Invalid Input - "{v}" is not a response.')
            t.nl()

    def commission_fleet(self, p: Planet, take: dict | None = None, quiet=False) -> Fleet | None:
        """Pick ships from the stardock by unit number, like the build table
        [OBS e15: P C F, unit, quantity, 0 = done, then ROE]."""
        t, g = self.t, self.g
        if g.live_fleet_count(self.emp) >= MAX_FLEETS:
            t.line("You already have the maximum number of fleets and bases.")
            return None
        if take is None:
            take = {}
            while True:
                t.nl()
                t.line(f"{'NO. UNIT TYPE':<22}{'IN DOCK':>8}  {'CHOSEN':>6}")
                t.line("<0> DONE")
                for u in (DD, CA, BB, SC, TT, ET):
                    t.line(f"{'<' + str(u) + '> ' + UNIT_PLURALS[u]:<22}{p.stardock(u):>8}  {take.get(u, 0):>6}")
                u = t.number("Enter the unit's number or \"0\" if done (0 - 6):", 0, 6, 0)
                if not u:
                    break
                have = p.stardock(u) - take.get(u, 0)
                if have <= 0:
                    t.line(f"There are no {UNIT_PLURALS[u]} left in this stardock.")
                    continue
                n = t.number(f"How many {UNIT_PLURALS[u]} (0 - {have})", 0, have, have)
                if n:
                    take[u] = take.get(u, 0) + n
        if not sum(take.values()):
            return None
        f = g.new_fleet(self.emp, p.x, p.y)
        for u, n in take.items():
            attr = SHIP_ATTR.get(u, "tt")
            setattr(f, attr, getattr(f, attr) + n)
            p.set_stardock(u, p.stardock(u) - n)
        f.max_speed = f.slowest()
        f.flag34 = 0
        f.roe = 6 if f.combat() else 0
        f.mission = R.NONE
        if f.combat() and not quiet:
            v = self.ask_roe("Rules of engagement for this fleet (0-10, ? for help)", 6)
            if v is not None:
                f.roe = v
        self.save()
        if not quiet:
            t.line(f"The {ordinal(f.number)} Fleet has been commissioned.")
            t.pause()
        return f

    def auto_commission(self):
        n = 0
        for p in self.g.owned(self.emp):
            take = {u: p.stardock(u) for u in (DD, CA, BB, SC, TT, ET) if p.stardock(u)}
            if take and self.commission_fleet(p, take, quiet=True):
                n += 1
        self.t.line(f"{n} fleet(s) commissioned.")

    def load_unload(self, load: bool):
        t, g = self.t, self.g
        f = self.pick_fleet("Which fleet")
        if not f:
            return
        p = g.planet_at(f.x, f.y)
        if p is None or p.owner != self.emp:
            t.line("The fleet must be at one of your planets.")
            return
        if load:
            most = min(f.tt, max(0, p.armies - 0))
            n = t.number(f"Load how many armies (0-{most})", 0, most, most)
            if n:
                f.tt -= n
                f.tt_loaded += n
                p.armies -= n
        else:
            most = f.tt_loaded
            n = t.number(f"Unload how many armies (0-{most})", 0, most, most)
            if n:
                f.tt_loaded -= n
                f.tt += n
                p.armies += n
        self.save()

    # ------------------------------------------------------------ fleets
    def pick_fleet(self, prompt: str) -> Fleet | None:
        fl = self.g.fleets_of(self.emp)
        if not fl:
            self.t.line("You have no fleets.")
            return None
        hi = max(f.number for f in fl)
        while True:
            n = self.t.number(f"{prompt} (1 - {hi}) or [A]bort? ", 1, hi)
            if n is None:
                return None
            f = self.g.fleet_by_number(self.emp, n)
            if f:
                return f
            self.t.line(f"You have no fleet number {n}.")

    def fleet_list(self, brief=True):
        t, g = self.t, self.g
        t.nl()
        t.line(f"{'Fleet':>5} {'Loc':>8} {'Dest':>8}  {'Mission':<22}{'Spd':>3}/{'Max':<3}{'ROE':>4}  Ships")
        for f in g.fleets_of(self.emp):
            ships = " ".join(f"{n}{SHORTN[u]}" for u, n in ships_listed(f.ships(), self.improved()))
            if f.tt_loaded:
                ships += f" ({f.tt_loaded} loaded)"
            t.line(f"{f.number:>5} {'(' + str(f.x) + ',' + str(f.y) + ')':>8} "
                   f"{'(' + str(f.tx) + ',' + str(f.ty) + ')':>8}  {R.MISSION_NAMES[f.mission][:21]:<22}"
                   f"{f.speed:>3}/{f.max_speed:<3}{f.roe:>4}  {ships}")

    def fleet_menu(self):
        help_ = dict(self.COMMON_HELP, S="starbase menu", B="brief fleet list", F="full fleet list",
                     R="review one fleet", O="give a fleet a mission", G="give several fleets one mission",
                     E="estimate travel time", M="merge two fleets", C="change ROE, ID or speed",
                     D="detach ships into a new fleet", T="move ships between fleets",
                     L="load armies", U="unload armies")
        while True:
            k = self.menu("FLEET COMMAND CENTER:", ["S>TARBASE MENU...", "B>rief Fleet List",
                          "F>ull Fleet List", "R>eview a Fleet", "O>rder a Fleet",
                          "G>ROUP FLEET ORDER", "E>TA Calculation", "C>hange ROE,ID,Speed",
                          "M>erge a Fleet", "D>etach Ships", "T>ransfer Ships",
                          "L>oad TTs w/Armies", "U>nload TT Armies"],
                          "FLEET COMMAND", "HQXVSBFRECIDTOGMLU", help_, rows=[
                              ["FLEET COMMAND CENTER:", "", "E>TA Calculation", "O>rder a Fleet"],
                              ["  H>elp on Options", "S>TARBASE MENU...", "C>hg ROE,ID,Speed", "G>ROUP FLEET ORDER"],
                              ["  Q>uit: Main Menu", "B>rief Fleet List", "I>nfo about Planet", "M>erge a Fleet"],
                              ["  X>pert Mode", "F>ull Fleet List", "D>etach Ships", "L>oad TTs w/Armies"],
                              ["  V>iew Partial Map", "R>eview a Fleet", "T>ransfer Ships", "U>nload TT Armies"]],
                          cols=[0, 21, 41, 61])
            if self.common(k):
                continue
            t, g = self.t, self.g
            if k == "Q":
                return
            if k in "BF":
                self.fleet_list(k == "B")
            elif k == "R":
                f = self.pick_fleet("Review which fleet")
                if f:
                    self.fleet_detail(f)
            elif k == "O":
                f = self.pick_fleet("Give orders to which fleet")
                if f:
                    self.order(f)
            elif k == "G":
                self.group_order()
            elif k == "E":
                f = self.pick_fleet("ETA for which fleet")
                if f:
                    dx, dy = f.x, f.y
                    if self.improved() and f.mission != R.NONE:
                        tx, ty = f.tx, f.ty
                        if f.mission == R.JOIN:
                            host = g.fleet_by_number(f.owner, f.join_host)
                            if host is not None:
                                tx, ty = host.x, host.y
                        if 1 <= tx <= g.size and 1 <= ty <= g.size:
                            dx, dy = tx, ty
                    xy = self.ask_xy("of the destination ", dx, dy)
                    if xy:
                        if compat.ORIGINAL:
                            self.show_eta(f, *xy)
                        else:
                            f.clamp_speed()
                            into = 0
                            if g.planet_at(*xy) is not None:
                                t.nl()
                                t.line(f"There's a solar system at ({xy[0]},{xy[1]}).")
                                into = 1 if t.yesno("Order Fleet into the system?", default=False) else 0
                            self.show_eta(f, *xy, into)
            elif k == "C":
                self.change_fleet()
            elif k == "M":
                self.merge()
            elif k == "D":
                self.detach()
            elif k == "T":
                self.transfer()
            elif k == "L":
                self.load_unload(True)
            elif k == "U":
                self.load_unload(False)
            elif k == "S":
                self.starbase_menu()

    def fleet_detail(self, f: Fleet):
        t = self.t
        t.nl()
        t.bar(f"The {ordinal(f.number)} Fleet")
        t.line(f"Location     : ({f.x},{f.y})")
        t.line(f"Mission      : {R.MISSION_NAMES[f.mission]}  target ({f.tx},{f.ty})")
        t.line(f"Speed        : {f.speed} (maximum {f.max_speed})")
        t.line(f"ROE          : {f.roe}")
        for u, n in ships_listed(f.ships(), self.improved()):
            t.line(f"{UNIT_PLURALS[u]:<13}: {n}")
        if f.tt_loaded:
            t.line(f"Armies aboard: {f.tt_loaded}")

    def show_eta(self, f: Fleet, x: int, y: int, into: int | None = None,
                 mission: int = R.MOVE, speed: int | None = None,
                 group: list[Fleet] | None = None, join_host: int | None = None):
        def estimate(fl: Fleet) -> int:
            d = R.distance(fl.x, fl.y, x, y)
            actual = fl.max_speed if speed is None else min(speed, fl.max_speed)
            sp = max(1, actual)
            yrs = max(1, math.ceil(d / sp - 1e-9)) if d > 0 else 0   # v1.5: straight line
            if not compat.ORIGINAL:
                # [IMPROVEMENTS 4, done] the turn's own movement rules, so the
                # ETA is the year the fleet really arrives
                if mission == R.MOVE:
                    flag = into or 0
                elif mission in (R.VIEW, R.COLONIZE, R.BOMBARD, R.INVADE, R.BLITZ,
                                 R.SCOUT_SYSTEM, R.GUARD_WORLD, R.SALVAGE):
                    flag = 1
                else:
                    flag = fl.flag34
                real = maint.travel_years(self.g, fl, mission, x, y, flag,
                                          speed=actual, join_host=join_host)
                if real is not None:
                    yrs = real
            return yrs

        yrs = max(estimate(fl) for fl in (group or [f]))
        p = self.g.planet_at(x, y)
        kind = "System" if p and into != 0 else "Sector"   # [OBS ui1]
        if not compat.ORIGINAL and p:
            if mission == R.MOVE:
                enters = bool(into)
            elif mission in (R.VIEW, R.COLONIZE, R.BOMBARD, R.INVADE, R.BLITZ,
                             R.SCOUT_SYSTEM, R.GUARD_WORLD, R.SALVAGE, R.SEEK_HOME):
                enters = True
            else:
                enters = bool(f.flag34)
            kind = "System" if enters else "Sector"
        at = "maximum speed"
        if speed is not None and any(speed < fl.max_speed for fl in (group or [f])):
            at = f"speed {speed}"
        self.t.nl()
        self.t.line(f"Destination is {kind} ({x},{y}). At {at}, travel")
        self.t.line(f"time would be {yrs} year{'s' if yrs != 1 else ''}. ETA would be year {self.g.year + yrs} A.D.")

    def missions_for(self, f: Fleet) -> list[int]:
        return [m for m in range(16) if R.mission_allowed(m, f.ships(), f.tt_loaded)]

    def order(self, f: Fleet, group: list[Fleet] | None = None):
        t, g = self.t, self.g
        if not compat.ORIGINAL:
            for fl in (group or [f]):
                fl.clamp_speed()
        ms = self.missions_for(f) if not group else \
            [m for m in range(16) if all(m in self.missions_for(x) for x in group)]
        if not g.bases_of(self.emp):
            ms = [m for m in ms if m != R.GUARD_SB]   # [OBS] hidden without a starbase
        # [OBS] header lines and dashed frame of the mission list
        t.nl()
        t.nl()
        t.line("Note: All missions also include movement (if required).")
        cur = "No standing orders" if f.mission == 0 else \
            self.order_text(f.mission, f.tx, f.ty, f.join_host, f.flag34)   # [OBS uS1 screens]
        t.line(f"{ordinal(f.number)} Fleet's current mission : {cur}")
        t.line(f"{ordinal(f.number)} Fleet's current location: "
               f"{'Solar System at' if g.planet_at(f.x, f.y) else 'Sector'} ({f.x},{f.y})")
        t.nl()
        t.line(f"Possible missions for the {ordinal(f.number)} Fleet:")
        t.line(t.rule(79))
        half = math.ceil(len(ms) / 2)
        for i in range(half):
            a = ms[i]
            l = f"<{a}> {R.MISSION_NAMES[a]}"
            r = ""
            if i + half < len(ms):
                b = ms[i + half]
                r = f"{'<%d>' % b:>4} {R.MISSION_NAMES[b]}"
            # [OBS ui1, uS1 screens] right column numbers right-aligned at col 41
            t.line(f"      {l:<35}{r}".rstrip())
        t.line(t.rule(79))
        t.nl()
        while True:
            v = t.token("Enter the number corresponding to the mission or [A]bort. -> ")
            if v.lower() in ("a", "q", ""):
                return
            if v.isdigit() and int(v) in ms:
                m = int(v)
                break
            t.line("That mission is not available for this fleet.")
        tx, ty = f.x, f.y
        join_to = 0
        if m == R.JOIN:
            hi = max(x.number for x in g.fleets_of(self.emp))
            t.nl()
            n = t.number(f"Enter the ID number of the host fleet: (1 - {hi}) or <A>bort?",
                         1, hi, 1)
            host = g.fleet_by_number(self.emp, n) if n else None
            if not host or host is f:
                return
            if not compat.ORIGINAL and not self.valid_join(n, group or [f]):
                t.line("That fleet cannot be joined. No orders were changed.")
                return
            if (host.x, host.y) == (f.x, f.y) and not group:
                # [OBS e28/e28b] fleets already together: offer to merge now
                t.nl()
                t.line("These two fleets are already together.")
                if t.yesno("Do you wish to merge them now?", default=True):
                    t.nl()
                    t.line(f"Deleting the {ordinal(f.number)} Fleet...")
                    self.merge_into(f, host)
                    self.save()
                    t.pause()
                    return
                t.nl()
                t.line(f"The {ordinal(f.number)} Fleet will accomplish its mission this year.")
                t.nl()
                t.line(f"NEW ORDERS:  Join {ordinal(host.number)} Fleet now in System ({host.x},{host.y})")
                if not compat.ORIGINAL and not self.valid_join(host.number, [f]):
                    t.line("That fleet cannot be joined. No orders were changed.")
                    return
                host_id = host.number
                if not t.yesno("Proceed with orders?", default=True):
                    return
                if not compat.ORIGINAL and not self.valid_join(host_id, [f]):
                    t.line("That fleet cannot be joined. No orders were changed.")
                    return
                f.mission, f.speed = m, f.max_speed
                f.join_host = host_id
                self.save()
                return
            join_to = host.number
            tx, ty = host.x, host.y
        elif m == R.SEEK_HOME:
            pass
        elif m == R.SALVAGE:
            # [OBS uS1 screens] no coordinates are asked: the fleet salvages
            # at the nearest world we own [OURS: ties to the lower number]
            own = g.owned(self.emp)
            if not own:
                return
            near = min(own, key=lambda p: R.distance(f.x, f.y, p.x, p.y))
            tx, ty = near.x, near.y
            t.nl()
        elif m == R.MOVE:
            # [OBS ui1, m4, m5] destination prompt, then the into-system
            # question when the sector holds a solar system
            t.nl()
            x = t.number("Enter destination: X coordinate or <A>bort:", 1, g.size, f.x)
            if x is None:
                return
            t.nl()
            y = t.number("Enter destination: Y coordinate or <A>bort:", 1, g.size, f.y)
            if y is None:
                return
            tx, ty = x, y
            into = 0
            if g.planet_at(tx, ty) is not None:
                t.nl()
                t.line(f"There's a solar system at ({tx},{ty}).")
                into = 1 if t.yesno("Order Fleet into the system?", default=False) else 0
            t.nl()
        elif m != R.NONE:
            what = {R.VIEW: "view", R.COLONIZE: "colonize", R.BOMBARD: "bombard",
                    R.INVADE: "invade", R.BLITZ: "blitz", R.SCOUT_SYSTEM: "scout",
                    R.GUARD_WORLD: "guard"}.get(m)
            t.nl()
            t.line(f"Enter coordinates of the {'world to ' + what if what else 'destination'}:")
            t.nl()
            # [OBS oD1, e25] the default is the nearest world [OURS: not
            # one of your own, ties to the lower planet number]
            near = min((p for p in g.planets if p.owner != self.emp),
                       key=lambda p: R.distance(f.x, f.y, p.x, p.y), default=None)
            dx, dy = (near.x, near.y) if near else (f.tx, f.ty)
            xy = self.ask_xy("", dx, dy)
            if not xy:
                return
            tx, ty = xy
            needs_world = m in (R.VIEW, R.COLONIZE, R.BOMBARD, R.INVADE, R.BLITZ,
                                R.SCOUT_SYSTEM, R.GUARD_WORLD)
            if needs_world and g.planet_at(tx, ty) is None:
                t.line(f"There is no solar system at ({tx},{ty}).")
                return
        fleets = group or [f]
        speed = 0
        if m != R.MOVE:
            into = None
        if m not in (R.NONE,):
            slow = min(x.max_speed for x in fleets)
            if compat.ORIGINAL:
                self.show_eta(f, tx, ty, into, m)
            else:
                self.show_eta(f, tx, ty, into, m, speed=slow, group=group,
                              join_host=join_to if m == R.JOIN else None)
            t.nl()
            t.line(f"The {ordinal(f.number)} Fleet's maximum speed is {slow}.")
            t.nl()
            speed = t.number(f"Enter current speed for this fleet (1 - {slow}):", 1, slow, slow,
                             allow_abort=False)   # [OBS ui1] "a" is not a response
            if speed is None:
                return
            if not compat.ORIGINAL and speed != slow:
                self.show_eta(f, tx, ty, into, m, speed=speed, group=group,
                              join_host=join_to if m == R.JOIN else None)
        t.nl()
        t.nl()
        if m == R.JOIN and not compat.ORIGINAL and not self.valid_join(join_to, fleets):
            t.line("That fleet cannot be joined. No orders were changed.")
            return
        t.line(f"NEW ORDERS:  {self.order_text(m, tx, ty, join_to, into)}")
        if not t.yesno("Proceed with orders?", default=True):
            return
        if m == R.JOIN and not compat.ORIGINAL and not self.valid_join(join_to, fleets):
            t.line("That fleet cannot be joined. No orders were changed.")
            return
        for x in fleets:
            if not compat.ORIGINAL:
                x.clamp_speed()
            x.mission, x.tx, x.ty, x.speed = m, tx, ty, min(speed, x.max_speed)
            if not x.combat():
                x.roe = 0     # [OBS uT1] a fleet without warships is set to ROE 0
            if m == R.JOIN:
                x.join_host = join_to   # [OBS e28] host fleet number
            else:
                x._join_ext = None
            if m == R.MOVE:
                # [OBS e30, m4, m5] byte 34 = the fleet is bound into the
                # solar system: 1 for "yes", 0 for "no" or an empty sector
                x.flag34 = into
            elif m in (R.VIEW, R.COLONIZE, R.BOMBARD, R.INVADE, R.BLITZ,
                       R.SCOUT_SYSTEM, R.GUARD_WORLD, R.SALVAGE):
                # [OBS oD1] a world mission sends the fleet into the system
                x.flag34 = 1
        self.save()
        t.line("Orders Received.")
        t.nl()
        t.pause()

    def valid_join(self, n: int, fleets: list[Fleet]) -> bool:
        if not isinstance(n, int) or not 1 <= n <= 999:
            return False
        host = self.g.fleet_by_number(self.emp, n)
        return host is not None and all(host is not f and host.number != f.number for f in fleets)

    def order_text(self, m: int, x: int, y: int, host: int = 0, into: int | None = None) -> str:
        """The NEW ORDERS line. [OBS] move/view/colonize/join; rest [OURS]."""
        system = self.g.planet_at(x, y) is not None
        if m == R.MOVE and into is not None:
            system = system and bool(into)   # [OBS ui1, m5] "Move to Sector"
        place = f"{'System' if system else 'Sector'} ({x},{y})"
        verb = {R.VIEW: "View world", R.COLONIZE: "Colonize world",
                R.BOMBARD: "Bombard world", R.INVADE: "Invade world",
                R.BLITZ: "Blitz world", R.GUARD_WORLD: "Guard/blockade world",
                R.SCOUT_SYSTEM: "Scout", R.SALVAGE: "Salvage fleet",
                R.GUARD_SB: "Guard starbase"}.get(m)
        if m == R.JOIN:
            return f"Join {ordinal(host)} Fleet now in {place}"
        if m == R.SALVAGE:
            return f"SALVAGE Fleet at {place}"     # [OBS uS1 screens]
        if verb:
            return f"{verb} in {place}"
        if m == R.MOVE:
            return f"Move to {place}"
        if m == R.SEEK_HOME:
            return "Seek home"
        if m == R.PATROL:
            return f"Patrol {place}"
        if m == R.SCOUT_SECTOR:
            return f"Scout {place}"
        if m == R.RENDEZVOUS:
            return f"Rendezvous at {place}"
        return "None (hold position)"

    def merge_into(self, f: Fleet, host: Fleet):
        """Move all of f's ships into host and drop f from the fleet list.
        [OBS e28b] the record itself is left in place, only unlinked."""
        for name in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(host, name, getattr(host, name) + getattr(f, name))
        if not compat.ORIGINAL:
            host.clamp_speed()
        self.g.delete_fleet(f, blank=False)

    def group_order(self):
        t, g = self.t, self.g
        line = t.text("Enter the fleet numbers for the group, separated by spaces -> ")
        if not line.strip() and getattr(t, "cancel_on_blank", False):
            return
        nums = [int(x) for x in line.replace(",", " ").split() if x.isdigit()]
        fl = [g.fleet_by_number(self.emp, n) for n in nums]
        fl = [f for f in fl if f]
        if not fl:
            t.line("No such fleets.")
            return
        self.order(fl[0], group=fl)

    def change_fleet(self):
        t, g = self.t, self.g
        f = self.pick_fleet("Change which fleet")
        if not f:
            return
        k = t.token("Change R>OE, I>D number or S>peed? -> ").upper()[:1]
        if not k and getattr(t, "cancel_on_blank", False):
            return
        if k == "R":
            if not f.combat():
                t.line("Fleets without combat ships always have ROE 0.")
                return
            v = self.ask_roe("New ROE (0-10, ? for help)", f.roe)
            if v is not None:
                f.roe = v
        elif k == "I":
            v = t.number("New fleet ID number", 1, 999, f.number)
            if v and v != f.number:
                if g.fleet_by_number(self.emp, v):
                    t.line("That number is in use.")
                    return
                f.number = v
        elif k == "S":
            if not compat.ORIGINAL:
                f.clamp_speed()
            v = t.number(f"New speed (0-{f.max_speed})", 0, f.max_speed, f.speed)
            if v is not None:
                f.speed = v
        self.save()

    def merge(self):
        t, g = self.t, self.g
        a = self.pick_fleet("Merge which fleet")
        if not a:
            return
        b = self.pick_fleet("Into which fleet")
        if not b or b is a:
            return
        if (a.x, a.y) != (b.x, b.y):
            t.line("The fleets must be in the same sector. Use the Join mission instead.")
            return
        if a.total_ships() + b.total_ships() > R.MAX_FLEET_SHIPS:
            t.line("A fleet can hold at most 3000 ships.")
            return
        for at in ("bb", "ca", "dd", "tt", "tt_loaded", "et", "sc"):
            setattr(b, at, getattr(b, at) + getattr(a, at))
        b.max_speed = b.slowest()
        b.speed = min(b.speed, b.max_speed)
        g.delete_fleet(a)
        self.save()
        t.line(f"Merged into the {ordinal(b.number)} Fleet.")

    def split_ships(self, src: Fleet) -> dict:
        t = self.t
        take = {}
        for at, name in (("bb", "Battleships"), ("ca", "Cruisers"), ("dd", "Destroyers"),
                         ("sc", "Scouts"), ("et", "ETACs"), ("tt", "empty Transports"),
                         ("tt_loaded", "loaded Transports")):
            have = getattr(src, at)
            if have:
                n = t.number(f"How many {name} ({have})", 0, have, 0)
                if n:
                    take[at] = n
        return take

    def detach(self):
        t, g = self.t, self.g
        src = self.pick_fleet("Detach ships from which fleet")
        if not src:
            return
        take = self.split_ships(src)
        if not take or sum(take.values()) >= src.total_ships():
            t.line("Nothing detached (a fleet must keep at least one ship).")
            return
        f = g.new_fleet(self.emp, src.x, src.y)
        f.fx, f.fy, f.flag34 = src.fx, src.fy, src.flag34
        for at, n in take.items():
            setattr(src, at, getattr(src, at) - n)
            setattr(f, at, n)
        for x in (src, f):
            x.max_speed = x.slowest()
            x.speed = min(x.speed, x.max_speed)
            if not x.combat():
                x.roe = 0
        f.roe = src.roe if f.combat() else 0
        f.mission, f.tx, f.ty = R.NONE, f.x, f.y
        self.save()
        t.line(f"The {ordinal(f.number)} Fleet has been formed.")

    def transfer(self):
        t, g = self.t, self.g
        a = self.pick_fleet("Transfer ships from which fleet")
        if not a:
            return
        b = self.pick_fleet("To which fleet")
        if not b or b is a:
            return
        if (a.x, a.y) != (b.x, b.y):
            t.line("The fleets must be in the same sector.")
            return
        take = self.split_ships(a)
        for at, n in take.items():
            setattr(a, at, getattr(a, at) - n)
            setattr(b, at, getattr(b, at) + n)
        for x in (a, b):
            if x.total_ships():
                x.max_speed = x.slowest()
                x.speed = min(x.speed, x.max_speed)
        if not a.total_ships():
            g.delete_fleet(a)
        self.save()

    def starbase_menu(self):
        help_ = dict(self.COMMON_HELP, S="list starbases", R="review a starbase", M="move or halt a starbase")
        while True:
            k = self.menu("STARBASE COMMAND:", ["S>tarbases-List", "R>eview a Starbase",
                                                 "M>ove/Halt Starbase"], "STARBASE COMMAND",
                          "HQXVISRM", help_)
            if self.common(k):
                continue
            if k == "Q":
                return
            t, g = self.t, self.g
            bases = g.bases_of(self.emp)
            if not bases:
                t.line("You have no commissioned starbases.")
                continue
            if k == "S":
                t.line(f"{'Base':>5} {'Location':>9} {'Destination':>12}")
                for b in bases:
                    t.line(f"{b.number:>5} {'(' + str(b.x) + ',' + str(b.y) + ')':>9} "
                           f"{'(' + str(b.tx) + ',' + str(b.ty) + ')':>12}")
                continue
            hi = max(b.number for b in bases)
            n = t.number(f"Which starbase (1 - {hi}) or (A)bort?", 1, hi)
            b = next((x for x in bases if x.number == n), None)
            if b is None:
                continue
            if k == "R":
                p = g.planet_at(b.x, b.y)
                t.line(f"Starbase {b.number} is at ({b.x},{b.y})"
                       + (f", orbiting {p.name}" if p and p.owner == self.emp else "")
                       + (f", moving to ({b.tx},{b.ty})." if (b.tx, b.ty) != (b.x, b.y) else "."))
            elif k == "M":
                xy = self.ask_xy("of the destination (same spot = halt) ", b.x, b.y)
                if xy:
                    b.tx, b.ty = xy
                    b.moving = 1 if xy != (b.x, b.y) else 0
                    self.save()
                    t.line("Starbase orders recorded.")


def find_empire(g: Game, user: str) -> int | None:
    """Empire owned by this BBS user, or None."""
    u = user.upper().strip()
    for e, pl in enumerate(g.players, 1):
        if pl.active and pl.handle.strip().upper() == u:
            return e
    return None


def first_time(g: Game, t: Term, user: str, lv: "live.Live | None" = None) -> int | None:
    """FIRST TIME MENU for a caller with no empire [OBS e03]. [IMPROVEMENTS 19]
    With lv, every key re-reads the game, and joining checks and claims the
    empire in one locked step, so two newcomers never get the same one."""
    help_ = {"H": "show this help", "Q": "leave the game", "L": "list the empires in this game",
             "J": "join this game and take an empire", "A": "ANSI colour on or off",
             "V": "read the game introduction", "T": "a short tutorial for new players"}
    if dropin.mode(g.path) == dropin.DROPIN:                       # [IMPROVEMENTS 18]
        help_["J"] = "join this game by taking over an empire the computer runs (Enter picks a random one)"
        help_["L"] = "list the empires in this game (computer-run ones can be taken over)"
    show = True
    while True:
        t.nl()
        if show and not t.expert:
            t.bar("FIRST TIME MENU:")
            t.line("  " + t.hotkey("H>elp with commands") + "     " + t.hotkey("L>ist current empires")
                   + "     " + t.hotkey("A>nsi color ON/OFF"))
            t.line("  " + t.hotkey("Q>uit the game") + "          " + t.hotkey("J>oin this game")
                   + "           " + t.hotkey("V>iew Game Introduction"))
            t.line("  " + t.hotkey("T>utorial for new players"))      # [IMPROVEMENTS 6]
        k = t.token(t.c(BLACK, "FIRST TIME COMMAND", LGRAY) + " " + t.c(YELLOW, "<-H,Q,L,J,A,V,T->") + " ").upper()[:1]
        show = k != ""          # an empty line only repeats the prompt
        if k == "Q":
            return None
        if lv is not None and k:
            try:
                lv.sync()
            except live.Changed as c:
                t.line(c.msg)
        if k == "H":
            for kk, v in help_.items():
                t.line(f"{kk} - {v}")
        elif k == "A":
            t.ansi = not t.ansi
        elif k == "L":
            for e, pl in enumerate(g.players, 1):
                if dropin.takeable(g, e):                          # [IMPROVEMENTS 18]
                    label = "(run by the computer)" if pl.active == dropin.ROGUE else pl.name
                    t.line(f"{e:>3}  {label:<22} open: join to take it over")
                    continue
                t.line(f"{e:>3}  {pl.name:<22} {'taken' if pl.active else 'open'}")
        elif k == "V":
            t.more(INTRO)
        elif k == "T":
            helptext.tutorial(t)
        elif k == "J" and dropin.mode(g.path) == dropin.DROPIN:
            e = dropin.join(g, t, user, lv=lv)                      # [IMPROVEMENTS 18]
            if e is not None:
                return e
        elif k == "J":
            free = [e for e, pl in enumerate(g.players, 1) if not pl.active]
            if not free:
                t.line("Sorry, every empire in this game is taken.")
                continue
            if not t.yesno("Would you like to join the current game?", default=None):
                continue
            while True:
                name = t.text("Enter the name of your empire (up to 20 characters) --> ", 20).strip()
                if name and t.yesno(f'"{name}" <- Is this correct?', default=True):
                    break
            got = []

            def take(G):
                # [IMPROVEMENTS 19] the first open empire as the files are now
                open_ = [e for e, pl in enumerate(G.players, 1) if not pl.active]
                if not open_:
                    raise live.Changed("Sorry, the last open empire was just taken by another player.")
                e = open_[0]
                pl = G.player(e)
                # [OBS e03] joining writes the handle, empire name, year and a 50% tax
                pl.active = 1
                pl.handle = user.upper()
                pl.name = name
                pl.last_year = G.year
                pl.tax = 50
                got.append(e)
            if lv is None:
                take(g)
                g.save()
                return got[0]
            try:
                lv.sync(take)
            except live.Changed as c:
                t.line(c.msg)
                continue
            return got[0]


INTRO = [
    "You lead one planet of a galaxy that fell into civil disorder when its old",
    "rulers vanished. Every empire starts with a home world and four small fleets.",
    "Tax your planets to earn production points, build ships, armies and ground",
    "batteries, colonize empty worlds with ETACs, scout your neighbours, and take",
    "their worlds by invasion or blitz. Each turn is one year; you give orders",
    "between turns and the turn program carries them out for everyone at once.",
    "The empire that the others acknowledge as Emperor wins.",
]


def play(path: str, t: Term, user: str, node: int = 1, wait: float | None = None):
    """One player session. [IMPROVEMENTS 19] Players share the game: the
    session holds the game lock (EC2.LCK) only for the moment each command
    reads or writes the files (live.Live), so any number of players, on web,
    telnet or BBS door nodes, can play at once.  The turn program still holds
    the lock for its whole run; a player arriving then waits up to `wait`
    seconds (default live.WAIT) and is told to try again in a minute."""
    lv = live.Live(path, f"{user} on node {node}", live.WAIT if wait is None else wait)
    try:
        lv.load()
    except live.Busy as b:
        t.nl()
        t.line(b.msg)
        return
    _play(lv, t, user)


def _play(lv: "live.Live", t: Term, user: str):
    g = lv.g
    t.user = user
    # [IMPROVEMENTS 22] a blank Enter at a submenu or an order prompt with
    # no documented default goes back up, in classic and drop-in. The main
    # menu and first-time menu still ignore it, so it never quits.
    t.cancel_on_blank = True
    emp = find_empire(g, user)
    returning = emp is not None
    try:
        if emp is not None and dropin.is_lapsed(g, emp):            # [IMPROVEMENTS 18]
            dropin.announce_return(g, t, emp)

            def back(G):
                if find_empire(G, user) != emp or not dropin.is_lapsed(G, emp):
                    raise live.Changed("")
                dropin.restore(G, emp)
            try:
                lv.sync(back)
            except live.Changed:
                pass
            emp = find_empire(g, user)
        if emp is None:
            t.cls()
            t.line(t.c(LCYAN, PRODUCT))
            lost = dropin.taken_record(g.path, user) if dropin.mode(g.path) == dropin.DROPIN else None
            if lost:
                dropin.announce_taken(t, lost)
            emp = first_time(g, t, user, lv)
            if emp is None:
                return
            returning = False
        s = Session(g, t, emp, lv)
        s.returning = returning
        s.run()
    except Hangup:
        if emp and find_empire(g, user) == emp:
            def seen(G):
                if find_empire(G, user) == emp:
                    G.player(emp).last_year = G.year
            try:
                lv.sync(seen)
            except live.Changed:
                pass
