#!/usr/bin/env python3
# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Play the sample game of docs/walkthrough.md and write that file.

Every screen in the walkthrough is cut from the text this script captures
while it plays: nothing is typed in by hand.  Run it again and you get the
same game, because the galaxy (`new --seed`) and every turn (`maint --seed`)
are seeded.

    python3 tools/walkthrough.py            # writes docs/walkthrough.md
"""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
from capture import session  # noqa: E402

GALAXY_SEED = 2026
TURN_SEEDS = {3000: 1, 3001: 2, 3002: 3, 3003: 4, 3004: 5, 3005: 6, 3006: 7, 3007: 1}
CHRIS, BARB = "CHRIS NYSTROM", "BARB"
NAMES = {CHRIS: ["New Hope", "Second Light", "Bastion", "Far Reach", "Lantern", "Haven"],
         BARB: ["Citadel", "Northgate", "Farside", "Ember", "Lodestar"]}

WORK = tempfile.mkdtemp(prefix="ec2-walkthrough-")
GAME = os.path.join(WORK, "game")
LOG = []        # (who, year, keys typed, auto answers given)


def cli(*args):
    """Run `python -m estcon ARGS` in the work directory; return 'command + output'."""
    env = dict(os.environ, PYTHONPATH=HERE)
    r = subprocess.run([sys.executable, "-m", "estcon", *args], cwd=WORK, env=env,
                       capture_output=True, text=True, check=True)
    shown = " ".join(a if " " not in a else f'"{a}"' for a in args)
    return f"$ python -m estcon {shown}\n{r.stdout}"


def turn(year):
    return cli("maint", "game", "--seed", str(TURN_SEEDS[year]))


def play(who, year, keys):
    auto = {"Name this world": NAMES[who], "Is this correct? Y/[N]": ["y"] * 20,
            "(Press Return)": [""] * 50, "View them?": ["NS"] * 3,
            "delete ALL of your reports": ["y"] * 3, "Proceed with orders?": [""] * 50}
    before = len(NAMES[who])
    txt = session(GAME, who, keys, auto=auto)
    del NAMES[who][:txt.count("Name this world")]
    bad = re.search(r"Invalid|is not an option", txt)
    if bad:
        raise SystemExit(f"script out of step ({who}, {year}):\n{txt[max(0, bad.start() - 2000):bad.start() + 200]}")
    LOG.append((who, year, list(keys), before - len(NAMES[who])))
    return "\n".join(l.rstrip() for l in txt.split("\n"))


def cut(txt, start, end=None, after=None, ends=None, drop_last=0):
    """Lines of txt from the first line containing `start` (searched after the
    first line containing `after`, if given) to the next line containing `end`."""
    lines = txt.split("\n")
    i = 0
    if after:
        i = next(n for n, l in enumerate(lines) if after in l)
    i = next(n for n in range(i, len(lines)) if start in lines[n])
    if ends:      # the next line that ends with `ends`
        j = next(n for n in range(i + 1, len(lines)) if lines[n].rstrip().endswith(ends))
    else:
        def hit(l):
            return l.startswith(end[1:]) if end.startswith("^") else end in l
        j = len(lines) - 1 if end is None else next(n for n in range(i + 1, len(lines)) if hit(lines[n]))
    j -= drop_last
    out = lines[i:j + 1]
    # collapse runs of blank lines (the game prints many) to one
    res = []
    for l in out:
        if l.strip() or (res and res[-1].strip()):
            res.append(l)
    return "\n".join(res).strip("\n")


def dump(name, txt):
    with open(os.path.join("/tmp", f"wt-{name}.txt"), "w") as fh:
        fh.write(txt)


def block(s):
    return "```text\n" + s + "\n```\n"


def o(f, m, x, y):
    return ["o", str(f), str(m), str(x), str(y), ""]


QUIT = ["q", "y"]

# ------------------------------------------------------------------ the game
os.makedirs(WORK, exist_ok=True)
new_out = cli("new", "game", "--players", "4", "--seed", str(GALAXY_SEED))

c0 = play(CHRIS, 3000, ["j", "y", "Nystromia", "y", "h", "g", "",
                        "d", "", "b", "v", "", "", "",
                        "p", "b", "s", "6", "1", "4", "1", "0", "q", "q",
                        "f"] + o(1, 12, 3, 11) + o(2, 12, 4, 10) + o(3, 9, 5, 10) + ["b", "q", "q", "y"])
b0 = play(BARB, 3000, ["j", "y", "Barbaria", "y", "v", "", "", "",
                       "g", "e", "1", "0", "q",
                       "f"] + o(1, 12, 13, 17) + o(2, 12, 13, 18) + o(3, 9, 4, 11) + ["b", "q", "q", "y"])
t3000 = turn(3000)

c1 = play(CHRIS, 3001, ["v", "", "", "", "p", "a", "b", "n", "s", "1", "2", "6", "1", "10", "1", "0", "q", "q",
                        "f", "d", "5", "1", "0", "b"] + o(6, 11, 12, 12) + o(5, 12, 5, 10)
          + o(2, 5, 4, 11) + o(1, 12, 1, 12) + o(3, 9, 4, 15) + ["b", "q",
          "g", "c", "2", "Greetings from Nystromia. We come in peace.", "", "s", "", "q", "q", "q", "y"])
b1 = play(BARB, 3001, ["p", "a", "q"] + QUIT)
t3001 = turn(3001)

c2 = play(CHRIS, 3002, ["g", "e", "2", "0", "q", "p", "b", "c", "3", "s", "1", "4", "5", "6", "0",
                        "q", "q"] + QUIT)
b2 = play(BARB, 3002, QUIT)
t3002 = turn(3002)

c3 = play(CHRIS, 3003, ["v", "12", "12", "", "p", "a", "q", "f", "b", "d", "7", "0", "1", "0"] + o(8, 12, 4, 15)
          + o(6, 11, 13, 17) + ["b", "q", "p", "b", "c", "4", "s", "2", "2", "9", "10", "0", "q", "q"] + QUIT)
b3 = play(BARB, 3003, QUIT)
t3003 = turn(3003)

c4 = play(CHRIS, 3004, ["p", "a", "q", "f", "b", "m", "9", "7", "l", "7", "6", "b", "q"] + QUIT)
b4 = play(BARB, 3004, QUIT)
t3004 = turn(3004)

c5 = play(CHRIS, 3005, ["f", "c", "7", "r", "8"] + o(7, 7, 13, 17) + ["b", "q"] + QUIT)
b5 = play(BARB, 3005, ["f", "c", "1", "r", "10"] + o(1, 5, 13, 17) + ["q"] + QUIT)
t3005 = turn(3005)

c6 = play(CHRIS, 3006, QUIT)
b6 = play(BARB, 3006, QUIT)
t3006 = turn(3006)

c7 = play(CHRIS, 3007, QUIT)
b7 = play(BARB, 3007, QUIT)
t3007 = turn(3007)

c8 = play(CHRIS, 3008, ["f", "b", "q", "v", "13", "17", "", "d", "", ""] + QUIT)
b8 = play(BARB, 3008, QUIT)
turns_out = cli("turns", "game")
replay_out = cli("maint", "game", "--replay", "3007")

if os.environ.get("WT_DUMP"):
    for k, v in list(globals().items()):
        if re.fullmatch(r"[cb]\d", k):
            dump(k, v)

# ------------------------------------------------------------------ the page
P = []
w = P.append
w("""# How to play: a sample game of Esterian Conquest 2.0

This walkthrough follows a short two-player game from the first login to a
first battle and the capture of an enemy world. Chris Nystrom plays the empire
"Nystromia"; Barb plays "Barbaria" and mostly stays at home. In eight game years
Chris settles new worlds, sends a scout, builds a strike fleet, and takes one of
Barb's colonies.

**Every screen below is real output from the current code (v2.0.0 plus the
post-release fixes listed in the [CHANGELOG](../CHANGELOG.md)).** The script
`tools/walkthrough.py` played this game and wrote this page. Screens are cut
between two lines of a session; nothing inside a screen has been retyped or edited.
Sessions were captured with ANSI colour off (as with `estcon play --plain`), with
each typed line echoed the way a terminal shows it.

## Reproduce it

The galaxy and every turn are seeded, so the game comes out the same each time:

""")
w("- Galaxy: `python -m estcon new game --players 4 --seed %d`\n" % GALAXY_SEED)
w("- Turns: `python -m estcon maint game --seed N`, with N for each year: "
  + ", ".join(f"{y}: {s}" for y, s in TURN_SEEDS.items()) + "\n")
w("""- Players: `python -m estcon play game --user "CHRIS NYSTROM"` and
  `python -m estcon play game --user BARB`, typing the keys listed in
  [Appendix: every key typed](#appendix-every-key-typed). Or run
  `python3 tools/walkthrough.py`, which does all of it and rewrites this page.

Each turn (the "maintenance") runs after both players have entered their orders
for the year. In a real game the sysop runs it once a day.

## 1. Starting a game

The sysop creates the game files in an empty directory:

""")
w(block(new_out.rstrip()))
w("""
Chris logs in for the first time. New players see the FIRST TIME MENU; `T` starts
a short tutorial, `J` joins. He joins, names his empire, and names his home world:

""")
w(block(cut(c0, "FIRST TIME MENU:", "MAIN COMMAND")))
w("""
The naming screen gives his home as the solar system at X=4, Y=11, producing
100 of a possible 100 points.

## 2. Asking for help

`H` on any menu lists the commands. EC 2.0 then offers more detail on any of them,
or the tutorial with `?`:

""")
w(block(cut(c0, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> h", ends="Enter = done) ->")))
w("""
## 3. Year 3000: building

Before spending anything, Chris checks the detailed empire report (`D` on the main
menu). It shows a 50% tax rate, 35 points on hand, and four fleets. From next year,
50% of New Hope's 100 points of production will bring in 50 points a year:

""")
w(block(cut(c0, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> d", "Autopilot is OFF.")))
w("""
The brief report (`B`) lists the planet and the four fleets. Fleets 1 and 2 each
hold a cruiser and an ETAC; fleets 3 and 4 are single destroyers, all still at
New Hope:

""")
w(block(cut(c0, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> b", "^    4 ")))
w("""
Building is done from the PLANET menu (`P`, then `B`, then `S` to specify builds).
Chris orders an ETAC colony ship (20 points) and a scout (15 points). They will be
ready next year:

""")
w(block(cut(c0, "PLANET COMMAND <-H,Q,X,V,C,A,B,I,D,P,T,S,L,U-> b", "-> 0")))
w("""
## 4. Year 3000: first fleet orders

Chris has not looked at the map yet, so he does not know where the nearby stars
are. `V` on the main menu shows a 17 x 17 part of the galaxy. He presses Enter
twice to centre it on New Hope (the prompts default to his home, 4 and 11):

""")
w(block(cut(c0, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v", "Map Command")))
w("""
How to read it: X runs along the bottom, Y up the left side. "O" is a world you
own, "?" is a star nobody has explored yet, and "." is empty space. The crosshair
marks the sector you asked for. This galaxy is 18 x 18, so a 17 x 17 window cannot
sit exactly on (4,11) and the header says the window is centred at (9,10); the
crosshair is still on New Hope at (4,11).

The three stars next to New Hope are unexplored: (3,11) just to the west, (4,10)
just south, and (5,10) south-east. Chris sends fleets 1 and 2 to colonize (3,11)
and (4,10), and destroyer fleet 3 to view the star at (5,10). Here is the first
order. The order screen shows the arrival year:

""")
w(block(cut(c0, "FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> o", "(Press Return)")))
w("""
After all three orders, the brief fleet list (`B`) shows where everyone is going:

""")
w(block(cut(c0, "Fleet      Loc", "^    4 ", after="Orders Received")))
w("""
## 5. Barb joins and declares war

Barb joins as empire #2. The naming screen puts her home at X=17, Y=17. She names
it Citadel:

""")
w(block(cut(b0, "FIRST TIME MENU:", "MAIN COMMAND", drop_last=1)))
w("""
She views the map, centred on Citadel (Enter twice; the prompts default to 17 and
17):

""")
w(block(cut(b0, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v", "Map Command")))
w("""
Her window is clamped to (10,10) and shows columns 2 through 18. Citadel is the
"O" at (17,17). The nearest unexplored stars are (13,17) and (13,18), a few
sectors west. A far-off "?" sits at (4,11); the map does not say anyone lives
there.

She is suspicious of her neighbour from the start: on the GENERAL menu, `E`
declares Nystromia an enemy, so her fleets may attack Chris's fleets when they
meet (if their rules of engagement allow):

""")
w(block(cut(b0, "GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E-> e", "-> 0")))
w("""
She sends her two colony fleets to those nearby stars, (13,17) and (13,18), and
destroyer fleet 3 to view the distant star at (4,11). After the orders, the brief
fleet list shows where everyone is going:

""")
w(block(cut(b0, "Fleet      Loc", "^    4 ", after="View world in System (4,11)")))
w("""
## 6. The first turn

With everyone's orders in, the sysop runs the turn:

""")
w(block(t3000.rstrip()))
w("""
## 7. Year 3001: reports, new colonies and a scout

When Chris logs in, his fleets' reports are waiting. Both colony fleets succeeded
and the destroyer found a rich unowned world (potential 135) at (5,10):

""")
w(block(cut(c1, "Reports: Current game year", "All reports seen")))
w("""
New worlds have to be named. Each starts at 1% of its potential production and grows
over the years:

""")
w(block(cut(c1, "You have a world in the solar system at X=4, Y=10", "MAIN MENU", drop_last=1)))
w("""
Chris looks at the map again, still centred on New Hope. The two new colonies are
now "O". The world at (5,10) that the destroyer just viewed (potential 135) shows
as "*" (unowned, explored). Three unexplored "?" still matter: (1,12) west of
Bastion, (4,15) north of New Hope, and (12,12) farther east:

""")
w(block(cut(c1, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v", "Map Command")))
w("""
Last year's ETAC and scout are in New Hope's stardock. `A` on the PLANET menu
(auto-commission) turns everything in stardock into fleets. Then Chris spends this
year's 50 points: two destroyers, an ETAC and a ground battery. The first planet in
the build menu is a new colony with nothing to spend, so `N` moves on to New Hope:

""")
w(block(cut(c1, "PLANET COMMAND <-H,Q,X,V,C,A,B,I,D,P,T,S,L,U-> a", "1 fleet(s) commissioned.")))
w("")
w(block(cut(c1, "BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> n", "-> 0")))
w("""
Auto-commission put the scout and the ETAC in one fleet (5). `D` (detach) splits the
scout off into a fleet of its own:

""")
w(block(cut(c1, "FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> d", "has been formed")))
w("""
Then the orders: scout fleet 6 goes to scout the star at (12,12) (mission 11, Scout a
Solar System), fleet 5's ETAC colonizes (5,10), cruiser fleet 2 returns to guard New
Hope, fleet 1 colonizes (1,12), and destroyer fleet 3 views (4,15):

""")
w(block(cut(c1, "Fleet      Loc", "^    6 ", after="Scout in System (12,12)")))
w("""
Finally, a friendly message to Barb from the GENERAL menu (`C`, communicate). EC 2.0
also lets you type `S` here to write to the sysop, or `*` to write to every empire:

""")
w(block(cut(c1, "GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E-> c", "Message sent.")))
w("""
Barb reads it the next time she logs in:

""")
w(block(cut(b1, "Reports: Current game year", "All reports seen")))
w("""
She does not answer.

## 8. Year 3002: preparing for trouble

No reply from Barb. Chris declares Barbaria an enemy too, and spends New Hope's 50
points on four destroyers and six troop transports. This time he picks the planet
with `C` (change planet):

""")
w(block(cut(c2, "GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E-> e", "-> 0")))
w("")
w(block(cut(c2, "BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> c", "How many Troop Transports")))
w("""
## 9. Year 3003: more colonies, and a scout report

The year 3002 turn brought news from every fleet:

""")
w(block(cut(c3, "Reports: Current game year", "All reports seen")))
w("""
The scout is at (12,12). Chris centres a map on that star (he types 12 and 12
instead of taking the New Hope defaults) to see what is next to it:

""")
w(block(cut(c3, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v", "Map Command")))
w("""
The scout's star is now "*". One sector east and five north is an unexplored "?"
at (13,17). The 132-point world fleet 3 just viewed at (4,15) shows as "*".

After auto-commissioning, fleet 7 holds everything built in 3001 and 3002. Chris
detaches its ETAC as fleet 8 and sends it to colonize (4,15). The scout moves on
to (13,17), and New Hope builds two cruisers and ten armies:

""")
w(block(cut(c3, "FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> b", "has been formed")))
w("""
After the two orders, the brief fleet list shows fleet 8 heading for (4,15) and
the scout heading for (13,17):

""")
w(block(cut(c3, "Fleet      Loc", "^    8 ", after="has been formed")))
w("""
## 10. Year 3004: assembling a strike fleet

The two new cruisers become fleet 9. `M` merges them into fleet 7, and `L` loads six
armies from New Hope onto fleet 7's six troop transports:

""")
w(block(cut(c4, "FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> m", "Load how many armies")))
w("")
w(block(cut(c4, "Fleet      Loc", "^    8 ", after="Load how many armies")))
w("""
## 11. Year 3005: what the scout found

The scout reached (13,17) and found Barb's colony Northgate: one army, no ground
batteries. It was then spotted by Barb's fleet 1, a cruiser with an ETAC, and fled
home without losses:

""")
w(block(cut(c5, "Reports: Current game year", "All reports seen")))
w("""
Northgate is weakly held. Chris raises fleet 7's rules of engagement to 8 (fight even
when outgunned 2:1), then orders it to invade (mission 7):

""")
w(block(cut(c5, "FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> c", "Orders Received.")))
w("""
Barb logs in and has her own reports waiting. A Nystromian scout was at Northgate
and fled:

""")
w(block(cut(b5, "Reports: Current game year", "All reports seen")))
w("""
Having seen that, she orders her fleet 1 to guard the colony with ROE 10 (fight
anything):

""")
w(block(cut(b5, "FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> c", "Orders Received.")))
w("""
## 12. Years 3006 and 3007: the fleet travels

The strike fleet moves at the speed of its slowest ships (5) and needs three years.
Both players log in, find little news, and quit. The turns run:

""")
w(block("\n".join(x.rstrip() for x in (t3005, t3006, t3007))))
w("""
## 13. Year 3008: the first battle

Fleet 7 arrived at Northgate. Its reports tell the story: Barb's guard fleet was
destroyed for the loss of a destroyer and a transport, then the five remaining armies
landed and took the planet:

""")
w(block(cut(c8, "Reports: Current game year", "All reports seen")))
w("""
Barb's side of it:

""")
w(block(cut(b8, "Reports: Current game year", "All reports seen")))
w("""
Northgate now belongs to Chris. The fleet list shows fleet 7
holding position over its prize:

""")
w(block(cut(c8, "Fleet      Loc", "^    8 ")))
w("""
## 14. Looking around

Chris looks at the map again, this time asking for it centred on Northgate
(13,17). In a 4-player galaxy (18 x 18) the 17 x 17 window cannot move that far,
so it shows as much as fits. "O" marks his own worlds, now including Northgate at
(13,17), and "?" stars nobody has explored yet:

""")
w(block(cut(c8, "MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v", "Map Command", after="Fleet      Loc")))
w("""
And the detailed empire report (`D` on the main menu) sums up eight years of work:

""")
w(block(cut(c8, "Empire Name:", "Autopilot is OFF.")))
w("""
## 15. The turn log

Every turn EC 2.0 runs is logged with its seed, so the sysop can list and replay them:

""")
w(block(turns_out.rstrip()))
w("""
`--replay` reruns a logged turn from the saved copies with the same seed, in a
scratch directory, and checks the result against the game. Here is the turn that
produced the battle:

""")
w(block(replay_out.rstrip()))
w("""
## Where next

- Read the full rules in the [manual](manual.md): ship types, missions, rules of
  engagement, combat, and the strategy hints.
- In the game, `H` on any menu, and the tutorial (`T` on the first-time menu, or `?`
  after `H`).

## Appendix: every key typed

Each line is one line typed at a prompt (`""` is a bare Enter). Some prompts appear
only sometimes, so the script answers them as they come up, and they are not in the
lists: "(Press Return)" gets Enter, "View them?" (reports) gets `NS` (non-stop),
"delete ALL of your reports" gets `y`, "Proceed with orders?" gets Enter, and a new
world gets the next name in its owner's list below, confirmed with `y`.

""")
w("- Names, Chris: " + ", ".join(["New Hope", "Second Light", "Bastion", "Far Reach", "Lantern", "Haven"][:6 - len(NAMES[CHRIS])]) + "\n")
w("- Names, Barb: " + ", ".join(["Citadel", "Northgate", "Farside", "Ember", "Lodestar"][:5 - len(NAMES[BARB])]) + "\n\n")
for who, year, keys, named in LOG:
    w(f"**{year}, {'Chris' if who == CHRIS else 'Barb'}:** " + " ".join(f"`{k}`" if k else '`""`' for k in keys) + "\n\n")

out_path = os.path.join(HERE, "docs", "walkthrough.md")
with open(out_path, "w", encoding="utf-8") as fh:
    fh.write("".join(P))
shutil.rmtree(WORK, ignore_errors=True)
print(f"wrote {out_path}")
