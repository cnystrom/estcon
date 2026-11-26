# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Spelling fixes against the original v1.5 wording.

EC 2.0 prints the corrected text. The lab harnesses (docs/lab) compare
against files and screens of the original, so they call to_original() on
our report texts before wrapping (maint.TEXT_HOOK) and fix_screen() on the
original's decoded screens; everything else stays byte-identical."""
import re

# (original v1.5, EC 2.0) for report texts, before wrapping
REPORT_FIXES = [
    ("conquored", "conquered"),
    ("transfered", "transferred"),
    ("seek to safety of a friendly controlled world", "seek the safety of a friendly controlled world"),
    ("In accordance to our ROE", "In accordance with our ROE"),
    ("alien crafts.", "alien craft."),
]
# the blitz report put a space before the full stop: "and 1 ground battery ."
_BAT_FIXED = re.compile(r"(worth of goods and \d+ ground batter(?:y|ies))\.")
_BAT_ORIG = re.compile(r"(worth of goods and \d+ ground batter(?:y|ies)) \.")

# (original v1.5, EC 2.0) for screen lines
SCREEN_FIXES = [
    ("reports(s)?", "reports?"),
    ("5=show max produx", "5=show max prod."),   # slang; kept within 80 columns
    # unit plurals built with + "s" (formats.UNIT_PLURALS)
    ("Ground Batterys", "Ground Batteries"),
    ("Armys", "Armies"),
]


def to_original(text: str) -> str:
    """Our report text back in the original's spelling (lab comparisons)."""
    for old, new in REPORT_FIXES:
        text = text.replace(new, old)
    return _BAT_FIXED.sub(r"\1 .", text)


def fix_text(text: str) -> str:
    """The original's report text in EC 2.0's spelling."""
    for old, new in REPORT_FIXES:
        text = text.replace(old, new)
    return _BAT_ORIG.sub(r"\1.", text)


def fix_screen(line: str) -> str:
    """A line of the original's screen in EC 2.0's spelling."""
    for old, new in SCREEN_FIXES + REPORT_FIXES:
        line = line.replace(old, new)
    return _BAT_ORIG.sub(r"\1.", line)
