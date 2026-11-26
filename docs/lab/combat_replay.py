#!/usr/bin/env python3
"""Replay a combat run of the original in EC 2.0 with the random draws pinned
to what the original's reports show (stardate of contact, which fleet found
which, ships left), then diff every data file. What remains is everything
that is not random: report wording and layout, record effects, packing."""
import os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/workspace/esterian-conquest/estcon')
from dos import diff_dirs, RS, SNAPS
from estcon import maint, spelling
# EC 2.0 fixes the original's typos; compare in the original's spelling
maint.TEXT_HOOK = spelling.to_original
from estcon.formats import DD, CA, BB

# name: (base, [events], pins).  An event is
#   (stardate, (finder empire, fleet), (found empire, fleet), finder left, found left, guard choice)
# with "left" the ship counts after the fight (None = unchanged).
TT, ET = 4, 5
from estcon.formats import TT, ET, SC, SB, ARMY, GB
CASES = {
    "cA-t1":   ("cA", [(11, (1, 3), (2, 3), {DD: 1}, {DD: 0}, None)], {}),
    "cA-t1r2": ("cA", [(24, (1, 3), (2, 3), {DD: 0}, {DD: 4}, None)], {}),
    "cC-t1":   ("cC", [(10, (2, 3), (1, 3), {DD: 0}, {CA: 1}, None)], {}),
    "cC-t1r2": ("cC", [(21, (2, 3), (1, 3), {DD: 2}, {CA: 0}, None)], {}),
    "cA-t1r4": ("cA", [(4, (1, 3), (2, 3), {DD: 0}, {DD: 0}, None)], {}),
    "cA-t1r5": ("cA", [(18, (1, 3), (2, 3), {DD: 4}, {DD: 0}, None)], {}),
    "cA-t1r6": ("cA", [(47, (2, 3), (1, 3), {DD: 0}, {DD: 0}, None)], {}),
    "cA-t1r8": ("cA", [(4, (2, 3), (1, 3), {DD: 5}, {DD: 0}, None)], {}),
    "cA-t1r9": ("cA", [(5, (2, 3), (1, 3), {DD: 1}, {DD: 0}, None)], {}),
    "cC-t1r4": ("cC", [(38, (2, 3), (1, 3), {DD: 6}, {CA: 0}, None)], {}),
    "cC-t1r7": ("cC", [(1, (1, 3), (2, 3), {CA: 0}, {DD: 6}, None)], {}),
    "cA-t1r7": ("cA", [], {}), "cC-t1r3": ("cC", [], {}), "cC-t1r5": ("cC", [], {}),
    "cC-t1r6": ("cC", [], {}),
    # no contact drawn all year: everything else must still match
    "cA-t1r3": ("cA", [], {}), "cB-t1": ("cB", [], {}), "cH-t1": ("cH", [], {}),
    "cI-t1": ("cI", [], {}), "cD-t1": ("cD", [], {}), "cE-t1": ("cE", [], {}),
    "cF-t1": ("cF", [], {}), "cG-t1": ("cG", [], {}),
    # bombard / invade / blitz ordered through the original's order screen
    "oD1-t1-a": ("oD1", [(16, (2, 3), (1, 3), None, None, "flee")], {}),
    "oD1-t2-a": ("oD1", [(16, (2, 1), (1, 3), None, None, "unable")], {}),
    "oE1-t1-a": ("oE1", [(20, (2, 2), (1, 3), {CA: 0, ET: 0}, None, "fight")],
                 {"inv_ships": {BB: 3, CA: 0, DD: 0, SC: 0, ET: 0, TT: 15}, "lost_arm": 5}),
    "oE1-t2-a": ("oE1", [(20, (2, 4), (1, 3), None, None, "flee"),
                         (35, (1, 3), (2, 2), None, {CA: 0, ET: 0}, None)],
                 {"inv_ships": {BB: 2, CA: 0, DD: 0, SC: 0, ET: 0, TT: 15}, "lost_arm": 3}),
    "oF1-t1-a": ("oF1", [(16, (2, 3), (1, 3), {DD: 0}, None, "fight"),
                         (23, (2, 2), (1, 3), None, None, None),
                         (25, (2, 4), (1, 3), None, "-1", None),
                         (25, (2, 1), (1, 3), None, None, None)],
                 {"tt_lost": 21, "inside": 12, "lost_arm": 21, "got": 45, "bat_got": 1}),
    "oF1-t2-a": ("oF1", [(17, (2, 1), (1, 3), None, None, "unable"),
                         (23, (2, 3), (1, 3), None, "-1", None),
                         (25, (2, 3), (1, 3), None, "-1", None),
                         (26, (2, 3), (1, 3), None, "-1", None),
                         (27, (2, 1), (1, 3), None, None, None),
                         (27, (2, 4), (1, 3), None, "-1", None),
                         (28, (2, 3), (1, 3), None, "-2", None),
                         (28, (2, 2), (1, 3), None, "-1", None),
                         (28, (2, 4), (1, 3), None, "-1", None)],
                 {"tt_lost": 17, "inside": 8, "lost_arm": 15, "got": 47, "bat_got": 4}),
    "oG1-t1-a": ("oG1", [(16, (2, 1), (1, 3), {CA: 0, ET: 0}, {CA: 1}, "fight"),
                         (23, (2, 2), (1, 3), None, {CA: 0, TT: 2}, None),
                         (23, (2, 4), (1, 3), None, "-1", None),
                         (27, (2, 4), (1, 3), None, {TT: 0}, None)],
                 {"inv_ships": {BB: 0, CA: 1, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 0}),
    "oG1-t2-a": ("oG1", [(16, (2, 2), (1, 3), None, None, "unable"),
                         (30, (1, 3), (2, 2), {CA: 0}, {CA: 0}, None),
                         (31, (2, 4), (1, 3), None, "-1", None),
                         (32, (2, 4), (1, 3), None, "-1", None),
                         (32, (2, 3), (1, 3), None, "-1", None),
                         (34, (2, 4), (1, 3), None, "-1", None),
                         (34, (2, 1), (1, 3), None, {TT: 0}, None)],
                 {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 1}),
    # failed assaults (batch8)
    "oH1-t1-a": ("oH1", [], {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 5,
                             "def_lost": 2, "stored_pct": 8}),
    "oH1-t2-a": ("oH1", [], {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 5,
                             "def_lost": 3, "stored_pct": 21}),
    "oI1-t1-a": ("oI1", [], {"inv_ships": {BB: 0, CA: 0, DD: 0, SC: 0, ET: 0, TT: 5}}),
    "oI1-t2-a": ("oI1", [], {"inv_ships": {BB: 0, CA: 0, DD: 0, SC: 0, ET: 0, TT: 5}}),
    "oK1-t1-a": ("oK1", [], {"tt_lost": 5, "inside": 0, "lost_arm": 5}),
    "oK1-t2-a": ("oK1", [], {"tt_lost": 5, "inside": 0, "lost_arm": 5}),
    # byte 32 (batch9 predictions) and more conquests
    "oJ1-t1-a": ("oJ1", [], {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 1}),
    "oJ1-t2-a": ("oJ1", [], {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 0}),
    "oN1-t1-a": ("oN1", [], {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 0}),
    "oN1-t2-a": ("oN1", [], {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 1}),
    "oP1-t1-a": ("oP1", [(17, (2, 3), (1, 3), {DD: 0}, None, "fight")],
                 {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 1}),
    "oP1-t2-a": ("oP1", [(16, (2, 3), (1, 3), {DD: 0}, None, "fight")],
                 {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 0}),
    # no war declared: guard vs invader, blocking guard, neutral in our system
    "oM1-t1-a": ("oM1", [(16, (2, 4), (1, 3), None, None, "flee"),
                         (50, (1, 3), (2, 2), {CA: 1}, {CA: 0, ET: 0}, None)],
                 {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 1}),
    "oM1-t2-a": ("oM1", [(16, (2, 4), (1, 3), None, None, "flee"),
                         (18, (1, 3), (2, 1), None, {CA: 0, ET: 0}, None),
                         (51, (1, 3), (2, 3), None, None, None)],
                 {"inv_ships": {BB: 0, CA: 2, DD: 0, SC: 0, ET: 0, TT: 5}, "lost_arm": 0}),
    # starbases: ("spot", sd, (base owner, base no), (fleet owner, no)) and
    # ("attack", sd, (fleet owner, no), (base owner, base no), fleet left, base destroyed)
    "sA-t1": ("sA", [("spot", 6, (2, 1), (1, 3))], {}),
    "sA-t2": ("sA", [("spot", 2, (2, 1), (1, 3)), ("attack", 47, (1, 3), (2, 1), {DD: 0}, False)], {}),
    "sA-t3": ("sA", [("spot", 7, (2, 1), (1, 3))], {}),
    "sB-t1": ("sB", [("spot", 4, (2, 1), (1, 3))], {}),
    "sB-t2": ("sB", [("spot", 7, (2, 1), (1, 3))], {}),
    "sB-t3": ("sB", [("spot", 2, (2, 1), (1, 3)), ("attack", 23, (1, 3), (2, 1), {DD: 0}, False)], {}),
    "sC-t1": ("sC", [(1, (2, 3), (1, 3), {DD: 0}, None, None),
                     ("attack", 1, (1, 3), (2, 1), {BB: 5}, True),
                     (30, (1, 3), (2, 1), None, {CA: 0, ET: 0}, None),
                     (41, (1, 3), (2, 2), None, {CA: 0, ET: 0}, None)], {}),
    "sC-t2": ("sC", [("spot", 1, (2, 1), (1, 3)), ("attack", 5, (1, 3), (2, 1), {BB: 5}, True),
                     (6, (1, 3), (2, 2), None, {CA: 0, ET: 0}, None),
                     (8, (1, 3), (2, 4), None, None, None)], {}),
    "sC-t3": ("sC", [("spot", 5, (2, 1), (1, 3)),
                     (19, (1, 3), (2, 2), None, {CA: 0, ET: 0}, None),
                     ("attack", 21, (1, 3), (2, 1), {BB: 6}, True),
                     (31, (1, 3), (2, 4), None, None, None),
                     (34, (1, 3), (2, 1), None, {CA: 0, ET: 0}, None)], {}),
    # scouting (batch10): peaceful contacts report "Ignoring alien fleet..."
    "tA-t1": ("tA", [(10, (1, 3), (2, 4), None, None, None), (48, (2, 4), (1, 3), None, None, None)],
              {"order": {5: [(1, 3), (1, 4), (1, 2), (1, 1)]}}),
    "tA-t2": ("tA-t1", [], {}),
    "tB-t1": ("tB", [], {"order": {5: [(1, 1), (1, 3), (1, 4), (1, 2)]}}),
    "tB-t2": ("tB-t1", [(8, (1, 3), (2, 4), None, None, None)], {"order": {1: [(1, 2), (1, 1)]}}),
    # salvage
    "tC-t1": ("tC", [], {}), "tC-t2": ("tC-t1", [], {}),
    "tD-t1": ("tD", [], {}), "tD-t2": ("tD-t1", [], {}),
    # autopilot (tE) and rogues after ECMAINT /C (tF): builds pinned
    "tE-t1": ("tE", [], {"auto": {1: {ARMY: 17}}}),
    "tE-t2": ("tE-t1", [], {"auto": {1: {SB: 1, ARMY: 8}}}),
    "tE-t3": ("tE-t2", [], {"auto": {1: {GB: 1, ARMY: 16}}}),
    "tF-t1": ("b2-two-joined", [], {"close": True}),
    "tF-t2": ("tF-t1", [], {"auto": {3: {ARMY: 17}, 4: {DD: 1, CA: 2}}}),
    "tF-t3": ("tF-t2", [], {"auto": {3: {SB: 1, ARMY: 8}, 4: {SB: 1, ARMY: 7}}}),
    "tF-t4": ("tF-t3", [], {"auto": {3: {GB: 1, ARMY: 16}, 4: {ARMY: 24}}}),
    # orders given through the original's screen (batch11)
    "uS1-t1": ("uS1", [], {}), "uS1-t2": ("uS1-t1", [], {}),
    "uT1-t1": ("uT1", [(25, (1, 1), (2, 1), None, None, None), ("note", 38, (2, 1), (1, 1)),
                       (48, (1, 1), (2, 3), None, None, None)], {"order": {18: [(1, 1), (1, 2)]}}),
    "uT1-t2": ("uT1-t1", [(12, (1, 1), (2, 2), None, None, None), ("note", 16, (2, 1), (1, 1)),
                          (44, (1, 1), (2, 3), None, None, None)], {"order": {1: [(1, 2), (1, 1)]}}),
    "uU1-t1": ("uU1", [("note", 16, (2, 1), (1, 1)), (24, (1, 1), (2, 3), None, None, None),
                       (34, (1, 1), (2, 2), None, None, None), (43, (1, 1), (2, 4), None, None, None)], {}),
    "uU1-t2": ("uU1-t1", [(2, (1, 1), (2, 3), None, None, None), (10, (1, 1), (2, 2), None, None, None),
                          ("note", 10, (2, 1), (1, 1)), ("spot", 14, (2, 1), (1, 1)),
                          (14, (2, 4), (1, 1), None, {SC: 0}, None)], {}),
    # peace contacts between armed fleets (cI reruns, batch12)
    "cI-t1r10": ("cI", [(8, (1, 3), (2, 3), None, None, None)], {}),
    "cI-t1r11": ("cI", [], {}),
    "cI-t1r12": ("cI", [(46, (1, 3), (2, 3), None, None, None)], {}),
    "cI-t1r13": ("cI", [(4, (2, 3), (1, 3), None, None, None), (20, (1, 3), (2, 3), None, None, None)], {}),
    # computer play reruns: the other build choice
    "tE-t1r2": ("tE", [], {"auto": {1: {DD: 1, CA: 2}}}),
    "tF-t2r2": ("tF-t1", [], {"auto": {3: {DD: 1, CA: 2}, 4: {DD: 1, CA: 2}}}),
}

def replay_turn(events, pins):
    bevents = [e for e in events if isinstance(e[0], str)]
    events = [e for e in events if not isinstance(e[0], str)]
    class T(maint.Turn):
        def base_encounters(self, spot_phase=False):
            for ev in [e for e in bevents if e[1] == self.stardate and (e[0] == "spot") == spot_phase]:
                base = next(b for b in self.g.bases if (b.owner, b.number) == ev[2 if ev[0] in ("spot", "note") else 3])
                if ev[0] == "spot":
                    self.base_spot(base, self.g.fleet_by_number(*ev[3]))
                elif ev[0] == "note":
                    self.base_note(self.g.fleet_by_number(*ev[3]), base)
                else:
                    self._bev = ev
                    self.base_battle(self.g.fleet_by_number(*ev[2]), base)
        def base_fight(self, ships):
            ships.update(self._bev[4])
            return 0 if self._bev[5] else 1
        def encounters(self):
            for ev in [e for e in events if e[0] == self.stardate]:
                sd, att, dfn, la, ld, choice = ev
                a = self.g.fleet_by_number(*att); b = self.g.fleet_by_number(*dfn)
                self._ev = ev
                self.pins = dict(pins, guard=choice) if choice else dict(pins)
                self.battle(a, b)
            self.pins = dict(pins)
        def fight(self, a, b, sa, sb):
            sd, att, dfn, la, ld, choice = self._ev
            for side, left in ((sa, la), (sb, ld)):
                if isinstance(left, str):        # "-n": transports lost while scattering
                    side[TT] += int(left)
                elif left:
                    side.update(left)
            return False, False
    T.pins = dict(pins)
    return T

def run(name):
    base, events, pins = CASES[name]
    t = "/tmp/crep-" + name; shutil.rmtree(t, ignore_errors=True)
    shutil.copytree(os.path.join(SNAPS, base), t)
    if base.startswith(("oD", "oE", "oF", "oG", "oH", "oJ", "oM", "oN", "oP")):
        # the conquest's random results: production left and goods taken
        # (real numbers) as the original stored them in planet 16
        from estcon.state import Game
        gb = Game.load(os.path.join(SNAPS, base))
        f3 = gb.fleet_by_number(1, 3)
        p = Game.load(os.path.join(SNAPS, name)).planets[gb.planet_no(gb.planet_at(f3.tx, f3.ty)) - 1]
        pins = dict(pins, production=p.production, got=p.stored)
    if pins.get("close"):
        maint.close(t, seed=1)
    else:
        maint.run(t, seed=1, turn_cls=replay_turn(events, pins))
    d = diff_dirs(os.path.join(SNAPS, name), t)
    out = {}
    for f, v in d.items():
        if f in ("RANKINGS.TXT", "DORINFO1.DEF") or f.endswith(".SAV"): continue
        ch = v if isinstance(v, str) else [(o // RS[f], o % RS[f], a, b) if f in RS else (o, a, b) for o, a, b in v["changes"]]
        if f == "PLANETS.DAT" and not isinstance(ch, str):
            ch = [c for c in ch if not 3 <= c[1] <= 14]     # random growth
        if f == "DATABASE.DAT" and not isinstance(ch, str):
            ch = [c for c in ch if c[1] not in (29, 30, 31)]
        if ch: out[f] = ch
    return out

if __name__ == "__main__":
    names = sys.argv[1:] or list(CASES)
    ok = 0
    for n in names:
        d = run(n); ok += not d
        print(f"{n:10s}", "IDENTICAL (apart from random growth)" if not d else "")
        for f, v in d.items():
            print("   ", f, v if isinstance(v, str) else (len(v), v[:10]))
    print(f"{ok}/{len(names)} identical")
