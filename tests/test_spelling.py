# EC 2.0 - public domain (Unlicense). See LICENSE.
"""EC 2.0 fixes the original's spelling; the lab compares with the original
by mapping our text back (estcon/spelling.py)."""
import unittest

from helpers import fresh, session, JOIN
from estcon import spelling

# [OBS] sentences of the original v1.5 reports with their typos
ORIGINAL = [
    'We have been invaded and conquored by the 3rd Fleet of empire "Alpha", (Empire #1). ',
    "In addition, we have transfered the 2 armies we were transporting to the planet's surface.",
    "Until ordered otherwise, we are going to seek to safety of a friendly controlled world.",
    "In accordance to our ROE, we are avoiding this enemy fleet...",
    "we are going to avoid contact with alien crafts. Our new destination",
    "we managed to capture 47 production point(s) worth of goods and 1 ground battery . Our force",
]
FIXED = [
    'We have been invaded and conquered by the 3rd Fleet of empire "Alpha", (Empire #1). ',
    "In addition, we have transferred the 2 armies we were transporting to the planet's surface.",
    "Until ordered otherwise, we are going to seek the safety of a friendly controlled world.",
    "In accordance with our ROE, we are avoiding this enemy fleet...",
    "we are going to avoid contact with alien craft. Our new destination",
    "we managed to capture 47 production point(s) worth of goods and 1 ground battery. Our force",
]


class SpellingTest(unittest.TestCase):
    def test_fixes_and_maps_back(self):
        for old, new in zip(ORIGINAL, FIXED):
            self.assertEqual(spelling.fix_text(old), new)
            self.assertEqual(spelling.to_original(new), old)

    def test_battery_fix_only_touches_the_blitz_goods(self):
        s = "In the attack, we lost 2 ground batteries."
        self.assertEqual(spelling.to_original(s), s)

    def test_screen_prompts_are_spelled_right(self):
        d = fresh()
        out = session(d, JOIN + ["v", "", "", "q", "q", "y"])
        self.assertNotIn("produx", out)
        self.assertEqual(spelling.fix_screen("Would you like to delete ALL of your reports(s)? Y/[N] ->"),
                         "Would you like to delete ALL of your reports? Y/[N] ->")

    def test_unit_plurals(self):
        # the build prompt said "How many Ground Batterys" / "Armys"
        d = fresh()
        out = session(d, JOIN + ["p", "b", "s", "10", "1", "9", "1", "0", "q", "q", "q", "y"])
        self.assertIn("How many Ground Batteries (0 - 1)", out)
        self.assertIn("How many Armies (0 - 7)", out)
        self.assertNotIn("Batterys", out)
        self.assertNotIn("Armys", out)
        self.assertEqual(spelling.fix_screen("How many Ground Batterys (0 - 1) [0] ->"),
                         "How many Ground Batteries (0 - 1) [0] ->")
