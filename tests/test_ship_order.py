# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Fleet ship lists: original destroyer-first order, improved largest-first."""
import unittest

from helpers import fresh, session, JOIN
from estcon import compat, config
from estcon.formats import (DD, CA, BB, SC, TT, ET, SHIPS, SHIPS_DISPLAY_IMPROVED,
                            display_ship_types, ships_listed)
from estcon.state import Game


ORIGINAL_SHIPS = "2DD 2CA 2BB 1SC 1TT 1ET"
IMPROVED_SHIPS = "2BB 2CA 2DD 1SC 1TT 1ET"
ORIGINAL_DETAIL = ["Destroyers   : 2", "Cruisers     : 2", "Battleships  : 2",
                   "Scouts       : 1", "Troop Transports: 1", "ETACs        : 1"]
IMPROVED_DETAIL = ["Battleships  : 2", "Cruisers     : 2", "Destroyers   : 2",
                   "Scouts       : 1", "Troop Transports: 1", "ETACs        : 1"]


def mixed(d):
    g = Game.load(d)
    f = g.fleet_by_number(1, 1)
    f.dd, f.ca, f.bb, f.sc, f.tt, f.tt_loaded, f.et = 2, 2, 2, 1, 1, 0, 1
    g.save()
    return d


def show(d):
    return session(d, JOIN + ["f", "f", "r", "1", "q", "d", "", "", "q", "y"])


def between(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j]


class HelperTest(unittest.TestCase):
    def test_display_order(self):
        self.assertEqual(display_ship_types(False), SHIPS)
        self.assertEqual(display_ship_types(True), SHIPS_DISPLAY_IMPROVED)
        self.assertEqual(SHIPS, (DD, CA, BB, SC, TT, ET))
        self.assertEqual(SHIPS_DISPLAY_IMPROVED, (BB, CA, DD, SC, TT, ET))

    def test_ships_listed_skips_zeros_and_leaves_storage_order_alone(self):
        ships = {DD: 2, CA: 2, BB: 2, SC: 1, TT: 1, ET: 1}
        self.assertEqual(ships_listed(ships, False),
                         [(DD, 2), (CA, 2), (BB, 2), (SC, 1), (TT, 1), (ET, 1)])
        self.assertEqual(ships_listed(ships, True),
                         [(BB, 2), (CA, 2), (DD, 2), (SC, 1), (TT, 1), (ET, 1)])
        self.assertEqual(list(ships), [DD, CA, BB, SC, TT, ET])

    def test_fleet_ships_dict_stays_destroyer_first(self):
        d = mixed(fresh())
        g = Game.load(d)
        self.assertEqual(list(g.fleet_by_number(1, 1).ships()),
                         [DD, CA, BB, SC, TT, ET])


class ScreenTest(unittest.TestCase):
    def assert_order(self, out, compact, detail, report_first, report_second):
        listing = between(out, "Spd/Max", "FLEET COMMAND CENTER")
        self.assertIn(compact, listing)
        other = ORIGINAL_SHIPS if compact == IMPROVED_SHIPS else IMPROVED_SHIPS
        self.assertNotIn(other, listing)
        review = between(out, "The 1st Fleet", "FLEET COMMAND CENTER")
        for i, line in enumerate(detail[:-1]):
            self.assertLess(review.index(line), review.index(detail[i + 1]),
                            f"{line!r} should precede {detail[i + 1]!r}")
        report = between(out, "SHIPS & OTHER UNITS IN ACTIVE DUTY", "Autopilot is")
        self.assertLess(report.index(report_first), report.index(report_second))

    def test_classic_original_keeps_destroyer_first(self):
        d = mixed(fresh())
        self.assertEqual(config.classic_rules(d), "original")
        out = show(d)
        self.assert_order(out, ORIGINAL_SHIPS, ORIGINAL_DETAIL,
                          "Destroyers", "Battleships")

    def test_easy_improved_lists_largest_first(self):
        d = mixed(fresh())
        config.save(d, difficulty="easy")
        self.assertEqual(config.classic_rules(d), "improved")
        out = show(d)
        self.assert_order(out, IMPROVED_SHIPS, IMPROVED_DETAIL,
                          "Battleships", "Destroyers")

    def test_classic_improved_flag_lists_largest_first(self):
        d = mixed(fresh())
        config.set_classic_rules(d, "improved")
        out = show(d)
        self.assert_order(out, IMPROVED_SHIPS, IMPROVED_DETAIL,
                          "Battleships", "Destroyers")

    def test_easy_with_classic_original_keeps_destroyer_first(self):
        d = mixed(fresh())
        config.save(d, difficulty="easy")
        config.set_classic_rules(d, "original")
        self.assertEqual(config.classic_rules(d), "original")
        out = show(d)
        self.assert_order(out, ORIGINAL_SHIPS, ORIGINAL_DETAIL,
                          "Destroyers", "Battleships")

    def test_compat_original_keeps_destroyer_first_even_at_easy(self):
        d = mixed(fresh())
        config.save(d, difficulty="easy")
        compat.ORIGINAL = True
        try:
            self.assertEqual(config.classic_rules(d), "original")
            out = show(d)
        finally:
            compat.ORIGINAL = False
        self.assert_order(out, ORIGINAL_SHIPS, ORIGINAL_DETAIL,
                          "Destroyers", "Battleships")

    def test_loaded_transports_suffix_is_unchanged(self):
        d = fresh()
        g = Game.load(d)
        f = g.fleet_by_number(1, 1)
        f.dd, f.ca, f.bb, f.sc, f.tt, f.tt_loaded, f.et = 2, 2, 2, 0, 0, 1, 0
        g.save()
        config.save(d, difficulty="easy")
        out = session(d, JOIN + ["f", "f", "q", "q", "y"])
        listing = between(out, "Spd/Max", "FLEET COMMAND CENTER")
        self.assertIn("2BB 2CA 2DD 1TT (1 loaded)", listing)
