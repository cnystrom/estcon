# How to play: a sample game of Esterian Conquest 2.0

This walkthrough follows a short two-player game from the first login to a
first battle and the capture of an enemy world. Chris Nystrom plays the empire
"Nystromia"; Barb plays "Barbaria" and mostly stays at home. In eight game years
Chris settles new worlds, sends a scout, builds a strike fleet, and takes one of
Barb's colonies.

**Every screen below is real output from the current code (v2.1.0).** The script
`tools/walkthrough.py` played this game and wrote this page. Screens are cut
between two lines of a session; nothing inside a screen has been retyped or edited.
Sessions were captured with ANSI colour off (as with `estcon play --plain`), with
each typed line echoed the way a terminal shows it.

## Reproduce it

The galaxy and every turn are seeded, so the game comes out the same each time:

- Galaxy: `python -m estcon new game --players 4 --seed 2026`
- Turns: `python -m estcon maint game --seed N`, with N for each year: 3000: 1, 3001: 2, 3002: 3, 3003: 4, 3004: 5, 3005: 6, 3006: 7, 3007: 1
- Players: `python -m estcon play game --user "CHRIS NYSTROM"` and
  `python -m estcon play game --user BARB`, typing the keys listed in
  [Appendix: every key typed](#appendix-every-key-typed). Or run
  `python3 tools/walkthrough.py`, which does all of it and rewrites this page.

Each turn (the "maintenance") runs after both players have entered their orders
for the year. In a real game the sysop runs it once a day.

## 1. Starting a game

The sysop creates the game files in an empty directory:

```text
$ python -m estcon new game --players 4 --seed 2026
New 4-player game created in game
```

Chris logs in for the first time. New players see the FIRST TIME MENU; `T` starts
a short tutorial, `J` joins. He joins, names his empire, and names his home world:

```text
FIRST TIME MENU:
  H>elp with commands     L>ist current empires     A>nsi color ON/OFF
  Q>uit the game          J>oin this game           V>iew Game Introduction
  T>utorial for new players
FIRST TIME COMMAND <-H,Q,L,J,A,V,T-> j
Would you like to join the current game? Y/N -> y
Enter the name of your empire (up to 20 characters) --> Nystromia
"Nystromia" <- Is this correct? [Y]/N -> y

Esterian Conquest 2.0  (version 2.2.0)
A clean-room re-creation, compatible with Esterian Conquest 1.5 game files.
Public domain (Unlicense).

CHRIS, you are "Nystromia", (Empire #1)

The year is: 3000 A.D.

Last year on: NEVER

You have 60 minutes left to play.

Autopilot is off.

(Press Return)

You have a world in the solar system at X=4, Y=11. Its current production
is 100 of a possible 100 points (100% efficiency).

Name this world (20 characters or less) -> New Hope
"New Hope" <- Is this correct? Y/[N] -> y

MAIN MENU:
  H>elp with commands   A>nsi color ON/OFF         T>otal Planet Database
  Q>uit the game        G>ENERAL COMMAND MENU...   I>nfo about a Planet
  X>pert mode ON/OFF    P>LANET COMMAND MENU...    B>rief Empire Report
  V>iew Partial Map     F>LEET COMMAND MENU...     D>etailed Empire Report

MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> h
```

The naming screen gives his home as the solar system at X=4, Y=11, producing
100 of a possible 100 points.

## 2. Asking for help

`H` on any menu lists the commands. EC 2.0 then offers more detail on any of them,
or the tutorial with `?`:

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> h

H - show this help
Q - leave the game
X - turn the option list off or on
V - show a 17 x 17 part of the galaxy map
A - ANSI colour on or off
G - general command menu
P - planet command menu
F - fleet command menu
T - list your planet database
I - show what you know about a planet
B - brief empire report
D - detailed empire report

Details on which command? (letter, ? = tutorial, Enter = done) -> g

Empire-wide commands: status, profile, reports, messages, enemies, the
galaxy map and autopilot.

Details on which command? (letter, ? = tutorial, Enter = done) ->
```

## 3. Year 3000: building

Before spending anything, Chris checks the detailed empire report (`D` on the main
menu). It shows a 50% tax rate, 35 points on hand, and four fleets. From next year,
50% of New Hope's 100 points of production will bring in 50 points a year:

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> d

This function displays your empire information in detailed format
to allow you to capture it to a text file.
Confirm: Display report? [Y]/N ->

                            Empire Name: Nystromia

Number of Planets     : 1             Rank by Number of Planets    : 1st
Present Production    : 100           Rank by Present Production   : 1st
Potential Production  : 100           Tax Rate of Empire           : 50.0%
Total Available Points: 35            Maximum # of Fleets & Bases  : 500
Efficiency of Empire  : 100.0%        Current # of Fleets & Bases  : 4

SHIPS & OTHER UNITS IN ACTIVE DUTY      SHIPS & OTHER UNITS IN STARDOCK
Destroyers     : 2                     Destroyers     : 0
Cruisers       : 2                     Cruisers       : 0
Battleships    : 0                     Battleships    : 0
Scouts         : 0                     Scouts         : 0
Transports     : 0                     Transports     : 0
ETACs          : 2                     ETACs          : 0
StarBases      : 0                     StarBases      : 0
Armies         : 10
Ground Batteries: 4

                              Autopilot is OFF.
```

The brief report (`B`) lists the planet and the four fleets. Fleets 1 and 2 each
hold a cruiser and an ETAC; fleets 3 and 4 are single destroyers, all still at
New Hope:

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> b

Planet                    Loc   Cur   Max  Points   Arm   GB
New Hope               (4,11)   100   100      35    10    4

Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (4,11)   (4,11)  Guard/Blockade a Worl   0/3     6  1CA 1ET
    2   (4,11)   (4,11)  Guard/Blockade a Worl   0/3     6  1CA 1ET
    3   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
```

Building is done from the PLANET menu (`P`, then `B`, then `S` to specify builds).
Chris orders an ETAC colony ship (20 points) and a scout (15 points). They will be
ready next year:

```text
PLANET COMMAND <-H,Q,X,V,C,A,B,I,D,P,T,S,L,U-> b

You have spent 0 out of 35 points.  You have 35 points left to spend.

BUILD ON CURRENT PLANET: "New Hope" IN SYSTEM (4,11):
H>elp with commands       R>eview current planet    A>bort planet's builds
Q>uit to previous menu    C>hange current planet    L>ist builds
X>pert mode ON/OFF        N>ext planet              V>iew Partial Starmap
P>lanets, List your       S>pecify Build Orders     I>nfo about a Planet

BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> s

You have spent 0 out of 35 points.  You have 35 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (0)      <6> ETACs                  20  (0)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 6
How many ETACs (0 - 1) [0] -> 1

You have spent 20 out of 35 points.  You have 15 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (0)      <6> ETACs                  20  (1)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 4
How many Scouts (0 - 1) [0] -> 1

You have spent 35 out of 35 points.  You have 0 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (0)      <6> ETACs                  20  (1)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (1)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 0
```

## 4. Year 3000: first fleet orders

Chris has not looked at the map yet, so he does not know where the nearby stars
are. `V` on the main menu shows a 17 x 17 part of the galaxy. He presses Enter
twice to centre it on New Hope (the prompts default to his home, 4 and 11):

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v

Enter X coordinate for center of partial map or <A>bort: [4] ->

Enter Y coordinate for center of partial map or <A>bort: [11] ->

 Map Center at Sector (4,11)                Col: 4, Row: 11
    +----------------------------------------------------+
19 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "."= Empty Sector
18 -|  ~  ~  ~  ~  ~  .  .  ?  |  .  .  .  .  .  .  .  . | "*"= Unowned Planet
17 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . | "#"= Owned by Emp #
16 -|  ~  ~  ~  ~  ~  ?  .  .  |  .  .  .  .  .  .  .  . | "O"= Planet You Own
15 -|  ~  ~  ~  ~  ~  .  .  .  ?  .  .  .  .  .  ?  .  ? | "?"= Unexplored
14 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . | "~"= Unknown Space
13 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
12 -|  ~  ~  ~  ~  ~  ?  .  .  |  .  .  .  .  .  .  .  ? |   STARMAP MENU
11 -|--~--~--~--~--~--------?--O-------------------------|    7 8 9  Enter
10 -|  ~  ~  ~  ~  ~  .  .  .  ?  ?  .  .  .  .  .  .  . |    4   6  number to
 9 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |    1 2 3  move map.
 8 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |   5=show max prod.
 7 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  ?  . |
 6 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
 5 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
 4 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
 3 -|  ~  ~  ~  ~  ~  ?  .  .  |  .  .  .  .  .  .  .  . |
    +----------------------------------------------------+

      -4 -3 -2 -1  0  1  2  3  4  5  6  7  8  9 10 11 12

Map Command:(1 2 3 4 5 6 7 8 9) [Enter]=quit ->
```

How to read it: X runs along the bottom, Y up the left side. "O" is a world you
own, "?" is a star nobody has explored yet, and "." is empty space. The crosshair
marks the sector you asked for. The view is centred exactly on (4,11). Near the
edge of this 18 x 18 galaxy, cells off the board are "~" (Unknown Space).

The three stars next to New Hope are unexplored: (3,11) just to the west, (4,10)
just south, and (5,10) south-east. Chris sends fleets 1 and 2 to colonize (3,11)
and (4,10), and destroyer fleet 3 to view the star at (5,10). Here is the first
order. The order screen shows the arrival year:

```text
FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> o
Give orders to which fleet (1 - 4) or [A]bort?  -> 1

Note: All missions also include movement (if required).
1st Fleet's current mission : Guard/blockade world in System (4,11)
1st Fleet's current location: Solar System at (4,11)

Possible missions for the 1st Fleet:
-------------------------------------------------------------------------------
      <0> None (hold position)            <9> View a World
      <1> Move Fleet (only)              <12> Colonize a World
      <2> Seek Home                      <13> Join Another Fleet
      <3> Patrol a Sector                <14> Rendezvous at Sector
      <5> Guard/Blockade a World         <15> Salvage Fleet
      <6> Bombard a World
-------------------------------------------------------------------------------

Enter the number corresponding to the mission or [A]bort. -> 12

Enter coordinates of the world to colonize:

Enter X coordinate or <A>bort: [4] -> 3

Enter Y coordinate or <A>bort: [10] -> 11

Destination is System (3,11). At maximum speed, travel
time would be 1 year. ETA would be year 3001 A.D.

The 1st Fleet's maximum speed is 3.

Enter current speed for this fleet (1 - 3): [3] ->

NEW ORDERS:  Colonize world in System (3,11)
Proceed with orders? [Y]/N ->
Orders Received.

(Press Return)
```

After all three orders, the brief fleet list (`B`) shows where everyone is going:

```text
Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (4,11)   (3,11)  Colonize a World        3/3     6  1CA 1ET
    2   (4,11)   (4,10)  Colonize a World        3/3     6  1CA 1ET
    3   (4,11)   (5,10)  View a World            6/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
```

## 5. Barb joins and declares war

Barb joins as empire #2. The naming screen puts her home at X=17, Y=17. She names
it Citadel:

```text
FIRST TIME MENU:
  H>elp with commands     L>ist current empires     A>nsi color ON/OFF
  Q>uit the game          J>oin this game           V>iew Game Introduction
  T>utorial for new players
FIRST TIME COMMAND <-H,Q,L,J,A,V,T-> j
Would you like to join the current game? Y/N -> y
Enter the name of your empire (up to 20 characters) --> Barbaria
"Barbaria" <- Is this correct? [Y]/N -> y

Esterian Conquest 2.0  (version 2.2.0)
A clean-room re-creation, compatible with Esterian Conquest 1.5 game files.
Public domain (Unlicense).

BARB, you are "Barbaria", (Empire #2)

The year is: 3000 A.D.

Last year on: NEVER

You have 60 minutes left to play.

Autopilot is off.

(Press Return)

You have a world in the solar system at X=17, Y=17. Its current production
is 100 of a possible 100 points (100% efficiency).

Name this world (20 characters or less) -> Citadel
"Citadel" <- Is this correct? Y/[N] -> y

MAIN MENU:
  H>elp with commands   A>nsi color ON/OFF         T>otal Planet Database
  Q>uit the game        G>ENERAL COMMAND MENU...   I>nfo about a Planet
  X>pert mode ON/OFF    P>LANET COMMAND MENU...    B>rief Empire Report
  V>iew Partial Map     F>LEET COMMAND MENU...     D>etailed Empire Report
```

She views the map, centred on Citadel (Enter twice; the prompts default to 17 and
17):

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v

Enter X coordinate for center of partial map or <A>bort: [17] ->

Enter Y coordinate for center of partial map or <A>bort: [17] ->

 Map Center at Sector (17,17)               Col: 17, Row: 17
    +----------------------------------------------------+
25 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "."= Empty Sector
24 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "*"= Unowned Planet
23 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "#"= Owned by Emp #
22 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "O"= Planet You Own
21 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "?"= Unexplored
20 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "~"= Unknown Space
19 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ |
18 -|  .  .  .  .  ?  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |   STARMAP MENU
17 -|--------------?-----------O-----~--~--~--~--~--~--~-|    7 8 9  Enter
16 -|  .  .  .  .  .  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |    4   6  number to
15 -|  .  ?  .  ?  .  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |    1 2 3  move map.
14 -|  .  .  .  .  .  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |   5=show max prod.
13 -|  .  .  .  .  .  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |
12 -|  .  .  .  ?  .  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |
11 -|  .  .  .  .  .  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |
10 -|  .  .  .  .  .  .  .  .  |  ?  ~  ~  ~  ~  ~  ~  ~ |
 9 -|  .  .  .  .  ?  .  .  .  |  .  ~  ~  ~  ~  ~  ~  ~ |
    +----------------------------------------------------+

       9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25

Map Command:(1 2 3 4 5 6 7 8 9) [Enter]=quit ->
```

Her window is clamped to (10,10) and shows columns 2 through 18. Citadel is the
"O" at (17,17). The nearest unexplored stars are (13,17) and (13,18), a few
sectors west. A far-off "?" sits at (4,11); the map does not say anyone lives
there.

She is suspicious of her neighbour from the start: on the GENERAL menu, `E`
declares Nystromia an enemy, so her fleets may attack Chris's fleets when they
meet (if their rules of engagement allow):

```text
GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E-> e

  1  Nystromia              neutral
  3  In Civil Disorder      neutral
  4  In Civil Disorder      neutral
Change which empire (0 = done) [0] -> 1
Empire #1 is now an ENEMY.
Change which empire (0 = done) [0] -> 0
```

She sends her two colony fleets to those nearby stars, (13,17) and (13,18), and
destroyer fleet 3 to view the distant star at (4,11). After the orders, the brief
fleet list shows where everyone is going:

```text
Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1  (17,17)  (13,17)  Colonize a World        3/3     6  1CA 1ET
    2  (17,17)  (13,18)  Colonize a World        3/3     6  1CA 1ET
    3  (17,17)   (4,11)  View a World            6/6     6  1DD
    4  (17,17)  (17,17)  Guard/Blockade a Worl   0/6     6  1DD
```

## 6. The first turn

With everyone's orders in, the sysop runs the turn:

```text
$ python -m estcon maint game --seed 1
Turn complete. The year is now 3001 A.D.
```

## 7. Year 3001: reports, new colonies and a scout

When Chris logs in, his fleets' reports are waiting. Both colony fleets succeeded
and the destroyer found a rich unowned world (potential 135) at (5,10):

```text
Reports: Current game year is 3001 A.D.

 -> From your 3rd Fleet, located in System(5,10)           Stardate: 30/3000
 -> Viewing mission report: We have entered System(5,10) and have completed
 -> a long range viewing analysis of the world found within. The world is
 -> unowned but has a potential of 135 points. Until ordered otherwise, we
 -> will be moving out of the solar system.
 -> <end of transmission>

 -> From your 3rd Fleet, located in Sector(5,10)           Stardate: 39/3000
 -> Move mission report: We have arrived at our destination and are
 -> awaiting new orders.
 -> <end of transmission>

 -> From your 2nd Fleet, located in System(4,10)           Stardate: 52/3000
 -> Colonization mission report: We have arrived at our target world,
 -> successfully terraformed it, and have started a new colony. We await
 -> new orders...
 -> <end of transmission>

 -> From your 1st Fleet, located in System(3,11)           Stardate: 52/3000
 -> Colonization mission report: We have arrived at our target world,
 -> successfully terraformed it, and have started a new colony. We await
 -> new orders...
 -> <end of transmission>

All reports seen.
```

New worlds have to be named. Each starts at 1% of its potential production and grows
over the years:

```text
You have a world in the solar system at X=4, Y=10. Its current production
is 1 of a possible 139 points (1% efficiency).

Name this world (20 characters or less) -> Second Light
"Second Light" <- Is this correct? Y/[N] -> y

You have a world in the solar system at X=3, Y=11. Its current production
is 1 of a possible 144 points (1% efficiency).

Name this world (20 characters or less) -> Bastion
"Bastion" <- Is this correct? Y/[N] -> y
```

Chris looks at the map again, still centred on New Hope. The two new colonies are
now "O". The world at (5,10) that the destroyer just viewed (potential 135) shows
as "*" (unowned, explored). Three unexplored "?" still matter: (1,12) west of
Bastion, (4,15) north of New Hope, and (12,12) farther east:

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v

Enter X coordinate for center of partial map or <A>bort: [4] ->

Enter Y coordinate for center of partial map or <A>bort: [11] ->

 Map Center at Sector (4,11)                Col: 4, Row: 11
    +----------------------------------------------------+
19 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "."= Empty Sector
18 -|  ~  ~  ~  ~  ~  .  .  ?  |  .  .  .  .  .  .  .  . | "*"= Unowned Planet
17 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . | "#"= Owned by Emp #
16 -|  ~  ~  ~  ~  ~  ?  .  .  |  .  .  .  .  .  .  .  . | "O"= Planet You Own
15 -|  ~  ~  ~  ~  ~  .  .  .  ?  .  .  .  .  .  ?  .  ? | "?"= Unexplored
14 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . | "~"= Unknown Space
13 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
12 -|  ~  ~  ~  ~  ~  ?  .  .  |  .  .  .  .  .  .  .  ? |   STARMAP MENU
11 -|--~--~--~--~--~--------O--O-------------------------|    7 8 9  Enter
10 -|  ~  ~  ~  ~  ~  .  .  .  O  *  .  .  .  .  .  .  . |    4   6  number to
 9 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |    1 2 3  move map.
 8 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |   5=show max prod.
 7 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  ?  . |
 6 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
 5 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
 4 -|  ~  ~  ~  ~  ~  .  .  .  |  .  .  .  .  .  .  .  . |
 3 -|  ~  ~  ~  ~  ~  ?  .  .  |  .  .  .  .  .  .  .  . |
    +----------------------------------------------------+

      -4 -3 -2 -1  0  1  2  3  4  5  6  7  8  9 10 11 12

Map Command:(1 2 3 4 5 6 7 8 9) [Enter]=quit ->
```

Last year's ETAC and scout are in New Hope's stardock. `A` on the PLANET menu
(auto-commission) turns everything in stardock into fleets. Then Chris spends this
year's 50 points: two destroyers, an ETAC and a ground battery. The first planet in
the build menu is a new colony with nothing to spend, so `N` moves on to New Hope:

```text
PLANET COMMAND <-H,Q,X,V,C,A,B,I,D,P,T,S,L,U-> a
1 fleet(s) commissioned.
```
```text
BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> n

You have spent 0 out of 50 points.  You have 50 points left to spend.

BUILD ON CURRENT PLANET: "New Hope" IN SYSTEM (4,11):
H>elp with commands       R>eview current planet    A>bort planet's builds
Q>uit to previous menu    C>hange current planet    L>ist builds
X>pert mode ON/OFF        N>ext planet              V>iew Partial Starmap
P>lanets, List your       S>pecify Build Orders     I>nfo about a Planet

BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> s

You have spent 0 out of 50 points.  You have 50 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (0)      <6> ETACs                  20  (0)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 1
How many Destroyers (0 - 10) [0] -> 2

You have spent 10 out of 50 points.  You have 40 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (2)      <6> ETACs                  20  (0)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 6
How many ETACs (0 - 2) [0] -> 1

You have spent 30 out of 50 points.  You have 20 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (2)      <6> ETACs                  20  (1)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 10
How many Ground Batteries (0 - 1) [0] -> 1

You have spent 50 out of 50 points.  You have 0 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (2)      <6> ETACs                  20  (1)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (1)

Enter the unit's number or "0" if done (0 - 10): [0] -> 0
```

Auto-commission put the scout and the ETAC in one fleet (5). `D` (detach) splits the
scout off into a fleet of its own:

```text
FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> d
Detach ships from which fleet (1 - 5) or [A]bort?  -> 5
How many Scouts (1) [0] -> 1
How many ETACs (1) [0] -> 0
The 6th Fleet has been formed.
```

Then the orders: scout fleet 6 goes to scout the star at (12,12) (mission 11, Scout a
Solar System), fleet 5's ETAC colonizes (5,10), cruiser fleet 2 returns to guard New
Hope, fleet 1 colonizes (1,12), and destroyer fleet 3 views (4,15):

```text
Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (3,11)   (1,12)  Colonize a World        3/3     6  1CA 1ET
    2   (4,10)   (4,11)  Guard/Blockade a Worl   3/3     6  1CA 1ET
    3   (5,10)   (4,15)  View a World            6/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
    5   (4,11)   (5,10)  Colonize a World        3/3     0  1ET
    6   (4,11)  (12,12)  Scout a Solar System    6/6     0  1SC
```

Finally, a friendly message to Barb from the GENERAL menu (`C`, communicate). EC 2.0
also lets you type `S` here to write to the sysop, or `*` to write to every empire:

```text
GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E-> c

Enter an Empire's ID Number to send it a message, or type "L" to
see a list of empires, or "0" to abort.
Type "S" to write to the sysop, or "*" to write to every empire.

Empire ID, <L>, <S> or <*>? [0] -> 2
Enter your message. A blank line ends it.
 1: Greetings from Nystromia. We come in peace.
 2:

MESSAGE COMMAND CENTER:
H>elp with commands       L>ist message             R>emove message from memory
Q>uit to previous menu    S>end (transmit) message  V>iew Partial Starmap
X>pert mode ON/OFF        E>dit a line              I>nfo about a Planet
N>ew addressee for message D>elete a line
C>ontinue message         M>ove a line

MESSAGE COMMAND <-H,Q,X,N,C,L,S,I,E,D,M,R-> s
Send the message now? [Y]/N ->
Message sent.
```

Barb reads it the next time she logs in:

```text
Reports: Current game year is 3001 A.D.

 -> Message from Nystromia (#1), year 3001:
 -> Greetings from Nystromia. We come in peace.

All reports seen.
```

She does not answer.

## 8. Year 3002: preparing for trouble

No reply from Barb. Chris declares Barbaria an enemy too, and spends New Hope's 50
points on four destroyers and six troop transports. This time he picks the planet
with `C` (change planet):

```text
GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E-> e

  2  Barbaria               neutral
  3  In Civil Disorder      neutral
  4  In Civil Disorder      neutral
Change which empire (0 = done) [0] -> 2
Empire #2 is now an ENEMY.
Change which empire (0 = done) [0] -> 0
```
```text
BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> c
  1  Second Light         (4,10)
  2  Bastion              (3,11)
  3  New Hope             (4,11)
Which planet (1-3) or (A)bort -> 3

You have spent 0 out of 50 points.  You have 50 points left to spend.

BUILD ON CURRENT PLANET: "New Hope" IN SYSTEM (4,11):
H>elp with commands       R>eview current planet    A>bort planet's builds
Q>uit to previous menu    C>hange current planet    L>ist builds
X>pert mode ON/OFF        N>ext planet              V>iew Partial Starmap
P>lanets, List your       S>pecify Build Orders     I>nfo about a Planet

BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I-> s

You have spent 0 out of 50 points.  You have 50 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (0)      <6> ETACs                  20  (0)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 1
How many Destroyers (0 - 10) [0] -> 4

You have spent 20 out of 50 points.  You have 30 points left to spend.

NO. UNIT TYPE          COST  QTY.     NO. UNIT TYPE            COST  QTY.
<0> DONE                              <5> Troop transports        5  (0)
<1> Destroyers            5  (4)      <6> ETACs                  20  (0)
<2> Cruisers             15  (0)      <7> Starbases              50  (0)
<3> Battleships          45  (0)      <9> Armies                  2  (0)
<4> Scouts               15  (0)      <10> Ground batteries      20  (0)

Enter the unit's number or "0" if done (0 - 10): [0] -> 5
How many Troop Transports (0 - 6) [0] -> 6
```

## 9. Year 3003: more colonies, and a scout report

The year 3002 turn brought news from every fleet:

```text
Reports: Current game year is 3003 A.D.

 -> From your 3rd Fleet, located in System(4,15)            Stardate: 1/3002
 -> Viewing mission report: We have entered System(4,15) and have completed
 -> a long range viewing analysis of the world found within. The world is
 -> unowned but has a potential of 132 points. Until ordered otherwise, we
 -> will be moving out of the solar system.
 -> <end of transmission>

 -> From your 2nd Fleet, located in System(4,11)            Stardate: 1/3002
 -> Guard/Blockade World mission report: We have arrived at planet "New
 -> Hope" in Sector(4,11) and are beginning our guarding/blockading
 -> assignment.
 -> <end of transmission>

 -> From your 5th Fleet, located in System(5,10)            Stardate: 8/3002
 -> Colonization mission report: We have arrived at our target world,
 -> successfully terraformed it, and have started a new colony. We await
 -> new orders...
 -> <end of transmission>

 -> From your 3rd Fleet, located in Sector(4,15)           Stardate: 10/3002
 -> Move mission report: We have arrived at our destination and are
 -> awaiting new orders.
 -> <end of transmission>

 -> From your 1st Fleet, located in System(1,12)           Stardate: 22/3002
 -> Colonization mission report: We have arrived at our target world,
 -> successfully terraformed it, and have started a new colony. We await
 -> new orders...
 -> <end of transmission>

 -> From your 6th Fleet, located in System(12,12)          Stardate: 36/3002
 -> Scouting mission report: We are in extended orbit around the world in
 -> System(12,12). The world is unowned but has a potential value of 117
 -> points.
 -> <end of transmission>

All reports seen.
```

The scout is at (12,12). Chris centres a map on that star (he types 12 and 12
instead of taking the New Hope defaults) to see what is next to it:

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v

Enter X coordinate for center of partial map or <A>bort: [4] -> 12

Enter Y coordinate for center of partial map or <A>bort: [11] -> 12

 Map Center at Sector (12,12)               Col: 12, Row: 12
    +----------------------------------------------------+
20 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "."= Empty Sector
19 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "*"= Unowned Planet
18 -|  .  .  .  .  .  .  .  .  |  ?  .  .  .  .  .  ~  ~ | "#"= Owned by Emp #
17 -|  .  .  .  .  .  .  .  .  |  ?  .  .  .  ?  .  ~  ~ | "O"= Planet You Own
16 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ | "?"= Unexplored
15 -|  *  .  .  .  .  .  ?  .  ?  .  .  .  .  .  .  ~  ~ | "~"= Unknown Space
14 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ |
13 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ |   STARMAP MENU
12 -|--------------------------*--------------------~--~-|    7 8 9  Enter
11 -|  O  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ |    4   6  number to
10 -|  O  O  .  .  .  .  .  .  |  .  .  .  .  .  ?  ~  ~ |    1 2 3  move map.
 9 -|  .  .  .  .  .  .  .  .  |  ?  .  .  .  .  .  ~  ~ |   5=show max prod.
 8 -|  .  .  .  .  .  .  .  .  |  .  .  ?  .  .  .  ~  ~ |
 7 -|  .  .  .  .  .  .  .  ?  |  .  .  .  .  .  .  ~  ~ |
 6 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ |
 5 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ |
 4 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  .  ~  ~ |
    +----------------------------------------------------+

       4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20

Map Command:(1 2 3 4 5 6 7 8 9) [Enter]=quit ->
```

The scout's star is now "*". One sector east and five north is an unexplored "?"
at (13,17). The 132-point world fleet 3 just viewed at (4,15) shows as "*".

After auto-commissioning, fleet 7 holds everything built in 3001 and 3002. Chris
detaches its ETAC as fleet 8 and sends it to colonize (4,15). The scout moves on
to (13,17), and New Hope builds two cruisers and ten armies:

```text
FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> b

Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (1,12)   (1,12)  None (hold position)    0/3     6  1CA 1ET
    2   (4,11)   (4,11)  Guard/Blockade a Worl   0/3     6  1CA 1ET
    3   (4,15)   (4,15)  None (hold position)    0/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
    5   (5,10)   (5,10)  None (hold position)    0/3     0  1ET
    6  (12,12)  (12,12)  Scout a Solar System    0/6     0  1SC
    7   (4,11)   (4,11)  None (hold position)    0/3     6  6DD 6TT 1ET

FLEET COMMAND CENTER:                    E>TA Calculation    O>rder a Fleet
  H>elp on Options   S>TARBASE MENU...   C>hg ROE,ID,Speed   G>ROUP FLEET ORDER
  Q>uit: Main Menu   B>rief Fleet List   I>nfo about Planet  M>erge a Fleet
  X>pert Mode        F>ull Fleet List    D>etach Ships       L>oad TTs w/Armies
  V>iew Partial Map  R>eview a Fleet     T>ransfer Ships     U>nload TT Armies

FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> d
Detach ships from which fleet (1 - 7) or [A]bort?  -> 7
How many Destroyers (6) [0] -> 0
How many ETACs (1) [0] -> 1
How many empty Transports (6) [0] -> 0
The 8th Fleet has been formed.
```

After the two orders, the brief fleet list shows fleet 8 heading for (4,15) and
the scout heading for (13,17):

```text
Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (1,12)   (1,12)  None (hold position)    0/3     6  1CA 1ET
    2   (4,11)   (4,11)  Guard/Blockade a Worl   0/3     6  1CA 1ET
    3   (4,15)   (4,15)  None (hold position)    0/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
    5   (5,10)   (5,10)  None (hold position)    0/3     0  1ET
    6  (12,12)  (13,17)  Scout a Solar System    6/6     0  1SC
    7   (4,11)   (4,11)  None (hold position)    0/5     6  6DD 6TT
    8   (4,11)   (4,15)  Colonize a World        3/3     0  1ET
```

## 10. Year 3004: assembling a strike fleet

The two new cruisers become fleet 9. `M` merges them into fleet 7, and `L` loads six
armies from New Hope onto fleet 7's six troop transports:

```text
FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> m
Merge which fleet (1 - 9) or [A]bort?  -> 9
Into which fleet (1 - 9) or [A]bort?  -> 7
Merged into the 7th Fleet.

FLEET COMMAND CENTER:                    E>TA Calculation    O>rder a Fleet
  H>elp on Options   S>TARBASE MENU...   C>hg ROE,ID,Speed   G>ROUP FLEET ORDER
  Q>uit: Main Menu   B>rief Fleet List   I>nfo about Planet  M>erge a Fleet
  X>pert Mode        F>ull Fleet List    D>etach Ships       L>oad TTs w/Armies
  V>iew Partial Map  R>eview a Fleet     T>ransfer Ships     U>nload TT Armies

FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> l
Which fleet (1 - 8) or [A]bort?  -> 7
Load how many armies (0-6) [6] -> 6
```
```text
Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (1,12)   (1,12)  None (hold position)    0/3     6  1CA 1ET
    2   (4,11)   (4,11)  Guard/Blockade a Worl   0/3     6  1CA 1ET
    3   (4,15)   (4,15)  None (hold position)    0/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
    5   (5,10)   (5,10)  None (hold position)    0/3     0  1ET
    6  (13,17)  (13,17)  Scout a Solar System    6/6     0  1SC
    7   (4,11)   (4,11)  None (hold position)    0/5     6  6DD 2CA 6TT (6 loaded)
    8   (4,13)   (4,15)  Colonize a World        3/3     0  1ET
```

## 11. Year 3005: what the scout found

The scout reached (13,17) and found Barb's colony Northgate: one army, no ground
batteries. It was then spotted by Barb's fleet 1, a cruiser with an ETAC, and fled
home without losses:

```text
Reports: Current game year is 3005 A.D.

 -> From your 6th Fleet, located in System(13,17)          Stardate: 10/3004
 -> Scouting mission report: We are in extended orbit around planet
 -> "Northgate" and have compiled the following data:
 ->   Owned by: "Barbaria", (Empire #2)
 ->   Potential production: 67 points
 ->   Estimated present production: 8 points
 ->   Estimated amount of stored goods: 9 points
 ->   Number of armies: 1
 ->   Number of ground batteries: 0
 ->   The planet's stardock appears to be empty.
 -> <end of transmission>

 -> From your 6th Fleet, located in System(13,17)          Stardate: 19/3004
 -> Scouting mission report: Sensor contact shows an alien fleet in
 -> System(13,17) traveling at sublight speed. Closing to check it out...
 -> <end of transmission>

 -> From your 6th Fleet, located in System(13,17)          Stardate: 19/3004
 -> Scouting mission report: We have located and identified the alien fleet
 -> in System(13,17). It is the 1st Fleet of "Barbaria", (Empire #2). Their
 -> fleet contains 1 large and 1 medium vessel(s) of unknown type. In
 -> accordance with our ROE, we are avoiding this enemy fleet...
 -> <end of transmission>

 -> From your 6th Fleet, located in System(13,17)          Stardate: 19/3004
 -> Scouting mission report: We were attacked by the 1st Fleet of
 -> "Barbaria", (Empire #2) in System(13,17). Our force contained 1 scout.
 -> Alien force contained 1 cruiser and 1 ETAC ship. To avoid the total
 -> destruction of our fleet, we were forced to scatter. No alien ships
 -> were destroyed. Luckily, we suffered no losses. After reassembling our
 -> fleet, we've decided to seek the safety of a friendly controlled solar
 -> system at maximum speed. Until ordered otherwise, we are going to avoid
 -> contact with alien craft. Our new destination is planet "Far Reach",
 -> located in System(5,10).
 -> <end of transmission>

 -> From your 8th Fleet, located in System(4,15)           Stardate: 52/3004
 -> Colonization mission report: We have arrived at our target world,
 -> successfully terraformed it, and have started a new colony. We await
 -> new orders...
 -> <end of transmission>

All reports seen.
```

Northgate is weakly held. Chris raises fleet 7's rules of engagement to 8 (fight even
when outgunned 2:1), then orders it to invade (mission 7):

```text
FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> c
Change which fleet (1 - 8) or [A]bort?  -> 7
Change R>OE, I>D number or S>peed? -> r
New ROE (0-10) [6] -> 8

FLEET COMMAND CENTER:                    E>TA Calculation    O>rder a Fleet
  H>elp on Options   S>TARBASE MENU...   C>hg ROE,ID,Speed   G>ROUP FLEET ORDER
  Q>uit: Main Menu   B>rief Fleet List   I>nfo about Planet  M>erge a Fleet
  X>pert Mode        F>ull Fleet List    D>etach Ships       L>oad TTs w/Armies
  V>iew Partial Map  R>eview a Fleet     T>ransfer Ships     U>nload TT Armies

FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> o
Give orders to which fleet (1 - 8) or [A]bort?  -> 7

Note: All missions also include movement (if required).
7th Fleet's current mission : No standing orders
7th Fleet's current location: Solar System at (4,11)

Possible missions for the 7th Fleet:
-------------------------------------------------------------------------------
      <0> None (hold position)            <7> Invade a World
      <1> Move Fleet (only)               <8> Blitz a World
      <2> Seek Home                       <9> View a World
      <3> Patrol a Sector                <13> Join Another Fleet
      <5> Guard/Blockade a World         <14> Rendezvous at Sector
      <6> Bombard a World                <15> Salvage Fleet
-------------------------------------------------------------------------------

Enter the number corresponding to the mission or [A]bort. -> 7

Enter coordinates of the world to invade:

Enter X coordinate or <A>bort: [1] -> 13

Enter Y coordinate or <A>bort: [16] -> 17

Destination is System (13,17). At maximum speed, travel
time would be 3 years. ETA would be year 3008 A.D.

The 7th Fleet's maximum speed is 5.

Enter current speed for this fleet (1 - 5): [5] ->

NEW ORDERS:  Invade world in System (13,17)
Proceed with orders? [Y]/N ->
Orders Received.
```

Barb logs in and has her own reports waiting. A Nystromian scout was at Northgate
and fled:

```text
Reports: Current game year is 3005 A.D.

 -> From your 1st Fleet, located in System(13,17)          Stardate: 19/3004
 -> We successfully intercepted the 6th Fleet of "Nystromia", (Empire #1).
 -> We had 1 cruiser and 1 ETAC ship. Alien force contained 1 scout. Though
 -> we were unable to inflict losses, we did force the alien fleet to
 -> scatter. Luckily, we suffered no losses.
 -> <end of transmission>

All reports seen.
```

Having seen that, she orders her fleet 1 to guard the colony with ROE 10 (fight
anything):

```text
FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> c
Change which fleet (1 - 4) or [A]bort?  -> 1
Change R>OE, I>D number or S>peed? -> r
New ROE (0-10) [6] -> 10

FLEET COMMAND CENTER:                    E>TA Calculation    O>rder a Fleet
  H>elp on Options   S>TARBASE MENU...   C>hg ROE,ID,Speed   G>ROUP FLEET ORDER
  Q>uit: Main Menu   B>rief Fleet List   I>nfo about Planet  M>erge a Fleet
  X>pert Mode        F>ull Fleet List    D>etach Ships       L>oad TTs w/Armies
  V>iew Partial Map  R>eview a Fleet     T>ransfer Ships     U>nload TT Armies

FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U-> o
Give orders to which fleet (1 - 4) or [A]bort?  -> 1

Note: All missions also include movement (if required).
1st Fleet's current mission : No standing orders
1st Fleet's current location: Solar System at (13,17)

Possible missions for the 1st Fleet:
-------------------------------------------------------------------------------
      <0> None (hold position)            <9> View a World
      <1> Move Fleet (only)              <12> Colonize a World
      <2> Seek Home                      <13> Join Another Fleet
      <3> Patrol a Sector                <14> Rendezvous at Sector
      <5> Guard/Blockade a World         <15> Salvage Fleet
      <6> Bombard a World
-------------------------------------------------------------------------------

Enter the number corresponding to the mission or [A]bort. -> 5

Enter coordinates of the world to guard:

Enter X coordinate or <A>bort: [12] -> 13

Enter Y coordinate or <A>bort: [15] -> 17

Destination is System (13,17). At maximum speed, travel
time would be 1 year. ETA would be year 3006 A.D.

The 1st Fleet's maximum speed is 3.

Enter current speed for this fleet (1 - 3): [3] ->

NEW ORDERS:  Guard/blockade world in System (13,17)
Proceed with orders? [Y]/N ->
Orders Received.
```

## 12. Years 3006 and 3007: the fleet travels

The strike fleet moves at the speed of its slowest ships (5) and needs three years.
Both players log in, find little news, and quit. The turns run:

```text
$ python -m estcon maint game --seed 6
Turn complete. The year is now 3006 A.D.
$ python -m estcon maint game --seed 7
Turn complete. The year is now 3007 A.D.
$ python -m estcon maint game --seed 1
Turn complete. The year is now 3008 A.D.
```

## 13. Year 3008: the first battle

Fleet 7 arrived at Northgate. Its reports tell the story: Barb's guard fleet was
destroyed for the loss of a destroyer and a transport, then the five remaining armies
landed and took the planet:

```text
Reports: Current game year is 3008 A.D.

 -> From your 7th Fleet, located in System(13,17)          Stardate: 27/3007
 -> Invasion mission report: Sensor contact shows an alien fleet in
 -> System(13,17) traveling at sublight speed. Closing to check it out...
 -> <end of transmission>

 -> From your 7th Fleet, located in System(13,17)          Stardate: 27/3007
 -> Invasion mission report: We have located and identified the alien fleet
 -> in System(13,17). It is the 1st Fleet of "Barbaria", (Empire #2). Their
 -> fleet contains 1 large and 1 medium vessel(s) of unknown type.
 -> Accelerating to engage the enemy...
 -> <end of transmission>

 -> From your 7th Fleet, located in System(13,17)          Stardate: 27/3007
 -> Invasion mission report: We successfully intercepted the 1st Fleet of
 -> "Barbaria", (Empire #2). We had 2 cruisers, 6 destroyers and 6 troop
 -> transport ships carrying 6 armies. Alien force contained 1 cruiser and
 -> 1 ETAC ship. The aliens were completely destroyed. We lost 1 destroyer
 -> and 1 troop transport ship.
 -> <end of transmission>

 -> From your 7th Fleet, located in System(13,17)          Stardate: 31/3007
 -> Invasion mission report: We have successfully invaded and taken planet
 -> "Northgate" from "Barbaria", (Empire #2). The target world was defended
 -> by 1 army. In the attack, we managed to capture 23 production point(s)
 -> worth of goods. Our force initially contained 2 cruisers, 5 destroyers
 -> and 5 troop transports carrying 5 armies. We suffered no losses. After
 -> the smoke cleared, we had 5 armies enforcing control on the planet. We
 -> are holding our position and are awaiting new orders.
 -> <end of transmission>

All reports seen.
```

Barb's side of it:

```text
Reports: Current game year is 3008 A.D.

 -> From your Fleet Command Center:                        Stardate: 27/3007
 -> We lost all contact with the 1st Fleet shortly after it was attacked by
 -> the 7th Fleet of "Nystromia", (Empire #1) in System(13,17). Records
 -> show the 1st Fleet was composed of 1 cruiser and 1 ETAC ship. According
 -> to a burnt flight recorder we recovered, the alien force initially
 -> contained 2 cruisers, 6 destroyers and 6 troop transport ships. The
 -> flight recorder recorded alien ship casualties of 1 destroyer and 1
 -> troop transport ship.
 -> <end of transmission>

 -> From planet "Northgate" in System(13,17):              Stardate: 31/3007
 -> We have been invaded and conquered by the 7th Fleet of empire
 -> "Nystromia", (Empire #1). The invading fleet initially contained 2
 -> cruisers, 5 destroyers and 5 troop transports carrying 5 armies. We
 -> failed to inflict any alien casualties. Our defensive force consisted
 -> of 1 army. When we realized that the battle was lost, we tried to
 -> destroy anything we thought the aliens could use. We estimate that the
 -> production of the world is down to 3 point(s) out of a possible 67.
 -> Unfortunately, the aliens managed to capture 23 production point(s)
 -> worth of goods.
 -> <end of transmission>

All reports seen.
```

Northgate now belongs to Chris. The fleet list shows fleet 7
holding position over its prize:

```text
Fleet      Loc     Dest  Mission               Spd/Max ROE  Ships
    1   (1,12)   (1,12)  None (hold position)    0/3     6  1CA 1ET
    2   (4,11)   (4,11)  Guard/Blockade a Worl   0/3     6  1CA 1ET
    3   (4,15)   (4,15)  None (hold position)    0/6     6  1DD
    4   (4,11)   (4,11)  Guard/Blockade a Worl   0/6     6  1DD
    5   (5,10)   (5,10)  None (hold position)    0/3     0  1ET
    6   (5,10)   (5,10)  None (hold position)    0/6     0  1SC
    7  (13,17)  (13,17)  None (hold position)    0/5     8  5DD 2CA 5TT
    8   (4,15)   (4,15)  None (hold position)    0/3     0  1ET
```

## 14. Looking around

Chris looks at the map again, this time asking for it centred on Northgate
(13,17). The 17 x 17 window sits exactly on that sector; cells off the 18 x 18
galaxy are "~" (Unknown Space). "O" marks his own worlds, now including Northgate
at (13,17), and "?" stars nobody has explored yet:

```text
MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D-> v

Enter X coordinate for center of partial map or <A>bort: [4] -> 13

Enter Y coordinate for center of partial map or <A>bort: [11] -> 17

 Map Center at Sector (13,17)               Col: 13, Row: 17
    +----------------------------------------------------+
25 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "."= Empty Sector
24 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "*"= Unowned Planet
23 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "#"= Owned by Emp #
22 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "O"= Planet You Own
21 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "?"= Unexplored
20 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ | "~"= Unknown Space
19 -|  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~  ~ |
18 -|  .  .  .  .  .  .  .  .  ?  .  .  .  .  .  ~  ~  ~ |   STARMAP MENU
17 -|--------------------------O-----------?-----~--~--~-|    7 8 9  Enter
16 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  ~  ~  ~ |    4   6  number to
15 -|  .  .  .  .  .  ?  .  ?  |  .  .  .  .  .  ~  ~  ~ |    1 2 3  move map.
14 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  ~  ~  ~ |   5=show max prod.
13 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  ~  ~  ~ |
12 -|  .  .  .  .  .  .  .  *  |  .  .  .  .  .  ~  ~  ~ |
11 -|  .  .  .  .  .  .  .  .  |  .  .  .  .  .  ~  ~  ~ |
10 -|  O  .  .  .  .  .  .  .  |  .  .  .  .  ?  ~  ~  ~ |
 9 -|  .  .  .  .  .  .  .  .  ?  .  .  .  .  .  ~  ~  ~ |
    +----------------------------------------------------+

       5  6  7  8  9 10 11 12 13 14 15 16 17 18 19 20 21

Map Command:(1 2 3 4 5 6 7 8 9) [Enter]=quit ->
```

And the detailed empire report (`D` on the main menu) sums up eight years of work:

```text
                            Empire Name: Nystromia

Number of Planets     : 7             Rank by Number of Planets    : 1st
Present Production    : 224           Rank by Present Production   : 1st
Potential Production  : 793           Tax Rate of Empire           : 50.0%
Total Available Points: 488           Maximum # of Fleets & Bases  : 500
Efficiency of Empire  : 28.3%         Current # of Fleets & Bases  : 8

SHIPS & OTHER UNITS IN ACTIVE DUTY      SHIPS & OTHER UNITS IN STARDOCK
Destroyers     : 7                     Destroyers     : 0
Cruisers       : 4                     Cruisers       : 0
Battleships    : 0                     Battleships    : 0
Scouts         : 1                     Scouts         : 0
Transports     : 5                     Transports     : 0
ETACs          : 4                     ETACs          : 0
StarBases      : 0                     StarBases      : 0
Armies         : 24
Ground Batteries: 5

                              Autopilot is OFF.
```

## 15. The turn log

Every turn EC 2.0 runs is logged with its seed, so the sysop can list and replay them:

```text
$ python -m estcon turns game
3000 A.D.  turn   years 1  seed 1           2026-11-28T14:38:20  EC 2.0 2.2.0
3001 A.D.  turn   years 1  seed 2           2026-11-28T14:38:20  EC 2.0 2.2.0
3002 A.D.  turn   years 1  seed 3           2026-11-28T14:38:20  EC 2.0 2.2.0
3003 A.D.  turn   years 1  seed 4           2026-11-28T14:38:20  EC 2.0 2.2.0
3004 A.D.  turn   years 1  seed 5           2026-11-28T14:38:20  EC 2.0 2.2.0
3005 A.D.  turn   years 1  seed 6           2026-11-28T14:38:20  EC 2.0 2.2.0
3006 A.D.  turn   years 1  seed 7           2026-11-28T14:38:20  EC 2.0 2.2.0
3007 A.D.  turn   years 1  seed 1           2026-11-28T14:38:21  EC 2.0 2.2.0
```

`--replay` reruns a logged turn from the saved copies with the same seed, in a
scratch directory, and checks the result against the game. Here is the turn that
produced the battle:

```text
$ python -m estcon maint game --replay 3007
Replay of the 3007 turn matches the log byte for byte.
```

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

- Names, Chris: New Hope, Second Light, Bastion, Far Reach, Lantern, Haven
- Names, Barb: Citadel, Northgate, Farside

**3000, Chris:** `j` `y` `Nystromia` `y` `h` `g` `""` `d` `""` `b` `v` `""` `""` `""` `p` `b` `s` `6` `1` `4` `1` `0` `q` `q` `f` `o` `1` `12` `3` `11` `""` `o` `2` `12` `4` `10` `""` `o` `3` `9` `5` `10` `""` `b` `q` `q` `y`

**3000, Barb:** `j` `y` `Barbaria` `y` `v` `""` `""` `""` `g` `e` `1` `0` `q` `f` `o` `1` `12` `13` `17` `""` `o` `2` `12` `13` `18` `""` `o` `3` `9` `4` `11` `""` `b` `q` `q` `y`

**3001, Chris:** `v` `""` `""` `""` `p` `a` `b` `n` `s` `1` `2` `6` `1` `10` `1` `0` `q` `q` `f` `d` `5` `1` `0` `b` `o` `6` `11` `12` `12` `""` `o` `5` `12` `5` `10` `""` `o` `2` `5` `4` `11` `""` `o` `1` `12` `1` `12` `""` `o` `3` `9` `4` `15` `""` `b` `q` `g` `c` `2` `Greetings from Nystromia. We come in peace.` `""` `s` `""` `q` `q` `q` `y`

**3001, Barb:** `p` `a` `q` `q` `y`

**3002, Chris:** `g` `e` `2` `0` `q` `p` `b` `c` `3` `s` `1` `4` `5` `6` `0` `q` `q` `q` `y`

**3002, Barb:** `q` `y`

**3003, Chris:** `v` `12` `12` `""` `p` `a` `q` `f` `b` `d` `7` `0` `1` `0` `o` `8` `12` `4` `15` `""` `o` `6` `11` `13` `17` `""` `b` `q` `p` `b` `c` `4` `s` `2` `2` `9` `10` `0` `q` `q` `q` `y`

**3003, Barb:** `q` `y`

**3004, Chris:** `p` `a` `q` `f` `b` `m` `9` `7` `l` `7` `6` `b` `q` `q` `y`

**3004, Barb:** `q` `y`

**3005, Chris:** `f` `c` `7` `r` `8` `o` `7` `7` `13` `17` `""` `b` `q` `q` `y`

**3005, Barb:** `f` `c` `1` `r` `10` `o` `1` `5` `13` `17` `""` `q` `q` `y`

**3006, Chris:** `q` `y`

**3006, Barb:** `q` `y`

**3007, Chris:** `q` `y`

**3007, Barb:** `q` `y`

**3008, Chris:** `f` `b` `q` `v` `13` `17` `""` `d` `""` `""` `q` `y`

**3008, Barb:** `q` `y`

