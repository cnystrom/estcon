# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Fuller help for every menu and a short tutorial (IMPROVEMENTS 6).

The texts are EC 2.0's own. After the one-line list that "H" shows in a
menu, the player can ask for details on one command or start the tutorial."""
from __future__ import annotations

from .formats import DD, CA, BB, SC, TT, ET, SB, ARMY, GB, UNIT_COST, SHIP_SPEED


def _costs() -> str:
    names = ((DD, "destroyer"), (CA, "cruiser"), (BB, "battleship"), (SC, "scout"),
             (TT, "troop transport"), (ET, "ETAC"), (SB, "starbase"))
    ships = ", ".join(f"{n} {UNIT_COST[u]} (speed {SHIP_SPEED[u]})" for u, n in names)
    return (f"Costs in production points: {ships}; army {UNIT_COST[ARMY]}, "
            f"ground battery {UNIT_COST[GB]}.")


# Shown at the ROE prompt when the player types ? or H. Ratios match
# rules.ROE_RATIO and Appendix B; the two notes match maint.battle
# (own_system engages regardless of ROE) and rules.fleet_strength.
ROE_SCALE = [
    "Rules of engagement (0-10):",
    "  0  Never fight; avoid all hostile fleets.",
    "  1  Fight only if they are defenceless.",
    "  2  Fight only at 4:1 or better.",
    "  3  Fight only at 3:1 or better.",
    "  4  Fight only at 2:1 or better.",
    "  5  Fight only at 3:2 or better.",
    "  6  Fight when of equal or lesser strength.",
    "  7  Fight even when outgunned 3:2.",
    "  8  Fight even when outgunned 2:1.",
    "  9  Fight even when outgunned 3:1.",
    " 10  Always fight, whatever their size.",
    "A fleet in a system you own engages regardless of its ROE.",
    "A mix of destroyers, cruisers and battleships adds 10% strength for each extra type.",
]


# menu prompt -> letter -> paragraphs
DETAILS: dict[str, dict[str, list[str]]] = {
    "MAIN COMMAND": {
        "T": ["Lists every world your empire knows about: its owner, potential and the "
              "year of your last look. You can filter (all, enemy, neutral, one empire, "
              "unowned, unexplored) and sort by location, range or production."],
        "I": ["Shows what your database holds on one solar system: name, owner, "
              "potential, production, armies and batteries as of your last report. "
              "Scouts and view missions keep this up to date."],
        "B": ["One screen with your planets, production, fleets and rank."],
        "D": ["The same facts laid out for capturing to a text file: totals, ranks, "
              "tax rate, efficiency and every unit in service and in stardock."],
        "G": ["Empire-wide commands: status, profile, reports, messages, enemies, "
              "the galaxy map and autopilot."],
        "P": ["Your worlds: taxes, building ships and armies, commissioning new ships "
              "into fleets, loading and unloading armies, and scorched earth."],
        "F": ["Your fleets and starbases: orders, merging, detaching and transferring "
              "ships, rules of engagement and travel estimates."],
        "A": ["Turns ANSI colour on or off for this session."],
    },
    "GENERAL COMMAND": {
        "S": ["How your empire stands this year."],
        "P": ["Your empire's profile: name, home world, tax rate and totals."],
        "M": ["The whole galaxy map with what you know of each sector."],
        "R": ["Reads this year's reports from your fleets, planets and starbases and "
              "any messages. Reports stay until you delete them."],
        "D": ["Deletes all of your reports and messages at once."],
        "O": ["Ranks the empires by ID, production or number of planets, with last "
              "year's figures in parentheses."],
        "E": ["Declare another empire an enemy, or neutral again. Your fleets attack "
              "enemy fleets and worlds when their rules of engagement allow; neutral "
              "fleets are identified and left alone."],
        "C": ["Write a message of up to 50 lines. Address it to an empire number, to "
              "\"*\" for every empire at once, or to \"S\" for the sysop. Messages to "
              "empires arrive at once; the sysop reads theirs outside the game."],
        "A": ["Autopilot lets the computer run your empire while you are away: tax "
              "65%, defend home, build with what is in store. Fleets with orders keep "
              "them. Turn it off when you are back."],
    },
    "PLANET COMMAND": {
        "B": ["Choose what each planet builds with its stored points. "
              + _costs() + " Ships wait in the stardock until you commission them; "
              "armies and batteries go straight to the planet at the turn."],
        "C": ["Moves new ships from a planet's stardock into a fleet. A new fleet gets "
              "its own number and rules of engagement."],
        "A": ["Commissions every ship waiting in every stardock, one new fleet per planet."],
        "T": ["Sets the tax rate for the whole empire. Higher taxes earn more points "
              "now but slow the growth of your worlds."],
        "L": ["Puts armies from the planet onto troop transports in orbit (one army "
              "per transport). Loaded transports can invade or blitz."],
        "U": ["Lands armies from transports in orbit onto your planet."],
        "S": ["Scorched earth: destroys the factories and stored points of one of your "
              "worlds so an invader gains nothing. It cannot be undone."],
        "D": ["Every planet in detail: production, stored points, armies, batteries, "
              "stardock and build queue."],
        "P": ["One line per planet."],
        "N": ["Names or renames one of your worlds (up to 20 characters). New "
              "colonies are named when you next sign in; this changes a name any time. "
              "Computer empires name their own worlds."],
    },
    "FLEET COMMAND": {
        "O": ["Gives one fleet a mission: move, seek home, patrol, guard a world or "
              "starbase, bombard, invade, blitz, view, scout, colonize, join another "
              "fleet, rendezvous or salvage. A fleet moves at its slowest ship's speed. "
              "The screen shows when the fleet will really arrive."],
        "G": ["Gives several fleets the same mission at once; they travel at the "
              "slowest fleet's speed."],
        "E": ["Estimates the arrival year for a fleet and a destination, by the same "
              "movement rules the turn uses."],
        "C": ["Changes a fleet's rules of engagement (0 = never fight, 10 = always "
              "attack), its ID number or its speed. At the ROE prompt, ? or H shows "
              "the 0-10 scale. Fleets without warships stay at 0."],
        "M": ["Merges one fleet into another in the same sector."],
        "D": ["Splits ships off a fleet into a new fleet."],
        "T": ["Moves ships from one fleet to another in the same sector."],
        "L": ["Loads armies onto a fleet's transports at one of your planets."],
        "U": ["Unloads a fleet's armies onto one of your planets."],
        "R": ["Everything about one fleet: ships, mission, target, speed and ROE."],
        "B": ["One line per fleet."],
        "F": ["Every fleet in detail."],
        "S": ["Your starbases: review them and move them (one sector a year)."],
    },
    "BUILD COMMAND": {
        "S": ["Pick a unit by number and say how many. " + _costs()],
        "A": ["Cancels this planet's build orders and gives the points back."],
        "L": ["Lists what every planet is building."],
        "N": ["Moves on to the next planet that still has points to spend."],
    },
    "COMMISSION COMMAND": {
        "C": ["Choose ships from the stardock for a new fleet and give it rules of "
              "engagement."],
        "B": ["Starbases are commissioned on their own; each counts against your "
              "limit of fleets and bases."],
        "L": ["Lists what is waiting in this planet's stardock."],
    },
    "MESSAGE COMMAND": {
        "N": ["Adds an addressee: an empire number, \"*\" for every empire, or \"S\" "
              "for the sysop."],
        "S": ["Sends the message to everyone it is addressed to."],
        "E": ["Retypes one line."],
        "I": ["Inserts a new line before a line number."],
        "R": ["Throws the message away and starts over."],
    },
}

TUTORIAL: list[list[str]] = [
    ["TUTORIAL 1/7: THE GOAL",
     "You rule one home world in a galaxy of solar systems. Each turn is one",
     "year. You give orders now; the sysop's turn program then plays the year",
     "for every empire at once and leaves you reports for next time. Grow,",
     "take worlds and become the empire the others call Emperor."],
    ["TUTORIAL 2/7: POINTS",
     "Your worlds produce production points each year. The tax rate (Planet",
     "menu, T) decides how much goes to you to spend and how much goes into",
     "growth. 50% is a sound start. Unspent points stay in store on the planet."],
    ["TUTORIAL 3/7: BUILDING",
     "Planet menu, B: choose what to build. Destroyers are cheap and fast,",
     "cruisers and battleships hit harder. ETACs found colonies; troop",
     "transports carry armies; scouts look around. Ships land in the planet's",
     "stardock at the turn: commission them into a fleet (Planet menu, C)."],
    ["TUTORIAL 4/7: FLEETS AND ORDERS",
     "Fleet menu, O: pick a fleet and a mission. For your first turn, send an",
     "ETAC fleet to colonize the nearest empty world and a scout to look at",
     "your neighbours. The order screen tells you the year the fleet arrives."],
    ["TUTORIAL 5/7: THE MAP",
     "V shows a 17 x 17 part of the map, centred on the sector you give:",
     "\".\" empty, \"*\" unowned world, \"#\" another empire's world (its number),",
     "\"O\" yours, \"?\" unexplored, \"~\" off the map (Unknown Space). You cannot",
     "centre the map off the board. Your database (T and I) holds what you know."],
    ["TUTORIAL 6/7: WAR",
     "Declare an empire an enemy (General menu, E) before you attack it. Guard",
     "your worlds with warships and ground batteries. To take a world, bring",
     "warships to silence its batteries and transports full of armies to invade,",
     "or blitz with transports alone and accept heavy losses."],
    ["TUTORIAL 7/7: EACH TURN",
     "Read your reports, adjust taxes, build, commission, give orders, and talk",
     "to the other empires (General menu, C; \"*\" writes to everyone, \"S\" to the",
     "sysop). Press H in any menu for help, then a letter for details. Good luck!"],
]


def details(prompt: str, letter: str) -> list[str]:
    return DETAILS.get(prompt, {}).get(letter.upper(), [])


def tutorial(t):
    """Show the tutorial a page at a time."""
    for i, page in enumerate(TUTORIAL):
        t.nl()
        t.bar(page[0])
        for l in page[1:]:
            t.line(l)
        t.nl()
        if i + 1 < len(TUTORIAL):
            v = t.token("[Enter] next page, Q to stop -> ").upper()
            if v.startswith("Q"):
                return
