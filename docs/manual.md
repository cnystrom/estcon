# Esterian Conquest 2.0 Manual

Version 2.3.6. Esterian Conquest 2.0 (EC 2.0) is a clean-room re-creation, in Python,
of the 1992 BBS door game *Esterian Conquest* v1.5. It plays by the same rules and
reads and writes the same game files.

This manual follows the layout of the v1.5 Player's Guide and Sysop's Guide. It has
been rewritten and brought up to date for EC 2.0. For a guided first game, with real
screens, see the [walkthrough](walkthrough.md).

**License.** EC 2.0 is public domain, released under the Unlicense: anyone may copy,
change, sell or give it away, for any purpose, without asking. See `LICENSE`. There
is no registration, no key file and no shareware limit; every feature is on.

## Contents

- [Credits](#credits)
- **Part 1. Player's Guide**
  - [Introduction](#introduction)
  - [Background](#background)
  - [The game](#the-game)
  - [The play](#the-play)
  - [Basic features](#basic-features)
  - [Strategy hints](#strategy-hints)
  - [Reference](#reference)
  - [Conclusions](#conclusions)
- **Part 2. Sysop's Guide**
  - [Installing EC 2.0](#installing-ec-20)
  - [Running a game](#running-a-game)
  - [Playing: local, BBS door, telnet and the web](#playing-local-bbs-door-telnet-and-the-web)
  - [Sysop tools](#sysop-tools)
  - [Command reference](#command-reference)
  - [Files in the game directory](#files-in-the-game-directory)
  - [Troubleshooting](#troubleshooting)
- **Part 3. [What is different from v1.5](#part-3-what-is-different-from-v15)**
- **Appendices**
  - [A. Quick reference](#appendix-a-quick-reference)
  - [B. Rules of engagement](#appendix-b-rules-of-engagement-roe)
  - [C. The menus](#appendix-c-the-menus)

## Credits

*Esterian Conquest* was written by **Bentley C. Griffith** and published by Griffith
International (1990-1992). Its Player's Guide was written by **Joel B. Cohen**. The
game design, the rules and the structure of this manual are theirs. All credit for
the original goes to them.

EC 2.0 was re-created by Chris Nystrom. It contains none of the original's program
code, data files or manuals: the rules come from the manuals, and the file formats
from watching the files the original program writes (see `FORMATS.md`).

EC 2.0 is an independent, unofficial project. It is not affiliated with or endorsed
by Bentley C. Griffith, Griffith International or Joel B. Cohen. "Esterian Conquest"
is a trademark of its owner.

---

# Part 1. Player's Guide

## Introduction

Esterian Conquest is a game of galactic empire for 4 to 25 players. Each player rules
one planet at the start and tries to become emperor of the galaxy by settling new
worlds, building fleets and armies, making and breaking alliances, and conquering the
other empires. Each game year is one round. You give your orders whenever you like
during the round; the sysop's maintenance run then plays out the whole year for every
empire at once and leaves you the reports.

The rules take an evening to learn. Winning takes longer. This guide covers the
rules and the commands, with some strategy hints. The game itself has help on every
menu (`H`) and a short tutorial for new players (see [Help and the
tutorial](#help-and-the-tutorial)).

## Background

The year is 3000. For five centuries the Esterians ruled the galaxy, and then they
vanished, suddenly and without explanation. Interplanetary government collapsed with
them. Over the next hundred years the Esterian empire decayed into a scatter of
one-planet kingdoms.

Now the mood has changed. The people want their old greatness back and are looking
for a leader to bring it, but no one can agree on who that should be. A galactic
conference, where each kingdom put forward its own candidate for emperor, ended in
declarations of war. Only someone who can tame the galaxy will wear the crown.

You lead one of those planetary kingdoms. Your people will follow you, out of loyalty
or out of fear. There may be as many as 24 rivals. Plan well and survive, and you may
yet achieve the Esterian Conquest.

## The game

### Number of players

A game has 4, 9, 16 or 25 empires. The sysop chooses when creating the game.

### Object of the game

Become ruler of the new empire, in one of two ways:

1. Have every other player surrender and acknowledge you as emperor.
2. Fight to the end: wipe out every serious rival and force the rest to surrender.

### How to get there

Own enough planets, by colonizing and by conquest, to be recognized as emperor.
Defeat the other empires' fleets and take their planets.

### The galaxy

The galaxy is a square grid of sectors. Its size depends on the number of players:

| Players | Galaxy  | Solar systems |
|---------|---------|---------------|
| 4       | 18 x 18 | 20            |
| 9       | 27 x 27 | 45            |
| 16      | 36 x 36 | 80            |
| 25      | 45 x 45 | 125           |

Each sector is one light year across and is either empty or holds a solar system.
Solar systems are placed at random when the game is created, five for every player,
and each has one planet that can be colonized. A planet's worth is its potential
production: the production points it could make in a year at full efficiency,
somewhere between 10 and 150.

## The play

### Starting the game

You begin with one planet producing 100 points a year, and four fleets: two with a
cruiser and an ETAC (colony ship) each, and two with one destroyer each.

Set a tax rate to raise production points, then spend them on ships, armies, ground
batteries and starbases. As you colonize, you may want to lower the tax rate so the
new planets can grow towards their potential.

### Game time: the round

Each round is one year of game time. Players enter their orders for the year; the
game keeps them and carries them all out together when the sysop runs maintenance at
the end of the round. Rounds can be as often as once a day; the sysop sets the
schedule.

You can enter and change your orders until maintenance runs. It makes no difference
whether you give them early or late in the round.

During maintenance the game moves every fleet and plays every battle, ship by ship
and army by army, then writes up the results as reports for each player to read in
the next round.

### What you can do in a round

1. **Manage your planets:** set the tax rate, order what each planet builds, and
   commission newly built ships into fleets.
2. **Order your fleets:** colonize unowned planets, merge fleets or split them,
   fight enemy fleets, spy on your rivals, or conquer their planets.
3. **Talk to the other players:** negotiate alliances or non-aggression pacts, or
   arrange to gang up on a rival. Diplomacy (some call it lying) can buy time to
   bring a fleet home, or put a rival off guard before you attack. You can also write
   to the sysop.
4. **Look things up:** the Information Database (`I` on most menus) remembers
   everything your fleets have learned about each planet, and the starmap (`V`)
   shows owners and potential production of the planets you have seen.
5. **Turn on autopilot** (GENERAL menu, `A`) when you will be away. The computer
   then runs your empire: fleets and planets with orders carry on, and the rest take
   up defensive positions.

### Winning

You win when the other players recognize you as emperor, through masterful diplomacy
or your foot on their throats.

### Losing

You lose when all of your planets, fleets and armies are gone. If you lose all of
your planets, your fleets will start to defect unless you capture another one.

### Marginal existence

Planets are the key to everything. If you lose all of your planets but still have
fleets that can take one, you can rebuild. If you lose your fleets and armies but
still have planets, you can build more. Either way you are very vulnerable, which is
why planetary defence matters.

## Basic features

### The forces at your command

You control five kinds of things: planets, ships, starbases, armies and ground
batteries.

**Planets** provide the production points for everything you build.
*Potential production* is what a planet could make in a year with its factories at
full efficiency and taxed at 100%. *Current production* is what its factories can
make now, at their present efficiency, if taxed at 100%.

Taxes turn production into points to spend. For example, a 60% tax on a planet whose
current production is 50 raises 30 points to build with next round.

**Ships** are organized into fleets. A fleet can be as small as one ship or as large
as 3,000 ships of mixed types, and it moves at the speed of its slowest ship: ten
destroyers (speed 6) with one ETAC (speed 3) move at speed 3.

There are three combat ship types and three special types. Smaller ships are faster.
Speeds are in sectors per year; costs are in production points.

- **Destroyer** (small, speed 6, 5 points). Small, fast, cheap. Best against unarmed
  ships it can catch, and fast enough to escape heavier fleets.
- **Cruiser** (medium, speed 5, 15 points). About three times as strong as a
  destroyer. A good compromise: strong enough to hit what it cannot outrun, fast
  enough to outrun what it cannot outgun.
- **Battleship** (large, speed 4, 45 points). Three times as strong as a cruiser:
  the anchor of any serious fleet, but slow and expensive.
- **Scout** (small, speed 6, 15 points). A spy ship with excellent sensors and
  stealth. Expensive, but hard for enemy fleets to detect.
- **Troop transport** (medium, speed 5, 5 points). Unarmed; carries one army. It is
  the only way to land armies on a planet, so you need transports to capture
  planets (the Invade and Blitz missions).
- **ETAC**, Environmental Transformation And Colonization ship (large, speed 3,
  20 points). Terraforms and colonizes unowned planets. An ETAC is not used up when
  it founds a colony, so it can go on to colonize more.

**Starbases** (50 points) are large space fortresses. A starbase in orbit around a
planet lets it bear a higher tax rate, lets it spend up to five times its current
production in one year (if it has that many points stored), and helps its production
grow faster. Away from a planet, a starbase reports any alien fleets it sees. It
moves only one sector a year, so it cannot attack, but it defends itself: it has a
little more firepower than a battleship and can take more hits.

**Armies** (2 points) defend your planets against invasion and blitz, and invade or
blitz enemy planets. The only way to take a planet from another empire is to land
armies on it and defeat its armies.

**Ground batteries** (20 points) are planetary guns that fire on hostile ships. They
give more firepower per point than any ship, roughly a battleship's worth for less
than half the price, but they cannot move and are easier to hit.

### Combat

A fleet with at least one combat ship (destroyer, cruiser or battleship) can fight.
How aggressive it is depends on its rules of engagement (ROE), from 0 (avoid
everything) to 10 (attack anything, however outnumbered). See [Appendix
B](#appendix-b-rules-of-engagement-roe). The stronger fleet usually wins, but a weaker
fleet sometimes does more damage than it takes.

Your fleets may attack fleets of empires you have declared enemies (GENERAL menu,
`E`), and they always fight back when attacked. Fleets guarding or blockading a world
also engage alien fleets that try to reach or leave it.

### Fleet missions

A fleet can be ordered on one of 15 missions. Some need particular ships, shown in
parentheses. Every mission includes moving to the target first.

| No. | Mission | Needs | What it does |
|----:|---------|-------|--------------|
| 0 | None | any ships | Hold position. |
| 1 | Move | any ships | Move to a sector. |
| 2 | Seek home | any ships | Go to the nearest planet you own; if it falls, go to the next nearest. |
| 3 | Patrol a sector | any ships | Cruise the deep space of a sector (not inside a solar system) and try to intercept enemies passing through. Reports anything seen. |
| 4 | Guard a starbase | combat ships | Escort one of your starbases and help it fight. A fleet with a high ROE may leave the base to attack an enemy fleet that comes close. |
| 5 | Guard/blockade a world | combat ships | Keep aliens away from a planet: guards your own planets, or blockades another empire's planet to catch its ships arriving and leaving. |
| 6 | Bombard a world | combat ships | Pound a planet: destroy its production and anything in orbit, including new ships in its stardock. |
| 7 | Invade a world | combat ships and loaded troop transports | Destroy the planet's ground batteries, soften up its armies, then land your armies. Succeeds if all batteries are destroyed and your armies then beat theirs. Costlier for the planet (its people have time to sabotage factories) but better odds for your armies. |
| 8 | Blitz a world | loaded troop transports (combat ships recommended) | Rush the armies down past the ground batteries. Succeeds if your armies beat theirs. Less damage to the planet, but your armies are more exposed: bring twice as many as the defenders, or more. |
| 9 | View a world | any ships | Scan a planet from the edge of its system: learn its owner and potential, then back off into deep space. |
| 10 | Scout a sector | at least one scout | Watch the deep space of a sector for alien fleets without engaging. Less thorough than Patrol, but a lone scout is unlikely to be noticed. |
| 11 | Scout a solar system | at least one scout | Get close to a world and count its ground batteries and armies, estimate its production and stardock, and scan the system for fleets. A lone scout is least likely to be detected. |
| 12 | Colonize a world | at least one ETAC | Terraform and settle an unowned planet. If the planet is owned when you arrive, report its owner and potential and leave the system. |
| 13 | Join another fleet | any ships | Find the given fleet and merge into it. If that fleet is destroyed, the mission is abandoned. |
| 14 | Rendezvous | any ships | Go to a sector and merge with every other fleet ordered to rendezvous there; the lowest-numbered fleet becomes the host. Good for gathering a large fleet near an enemy. |
| 15 | Salvage | any ships | Go to the nearest planet you own and scrap the fleet there for about half of what its ships cost, in production points. |

The order screen shows the year the fleet will arrive. In EC 2.0 this is worked out
with the same movement rules the turn uses, so it is the year the fleet really gets
there (see [Part 3](#part-3-what-is-different-from-v15)).

## Strategy hints

### Early game

- **Keep a starmap.** `M` on the GENERAL menu shows the whole galaxy, and `V` on most
  menus shows a 17 x 17 part of it, centred on the sector you ask for, with what your
  database knows. Off the edge of the galaxy the cells are `~` (Unknown Space).
  Capture it to a file and keep it up to date as you learn more; it is the best
  planning tool you have.
- **Build ETACs.** Everyone starts with one planet and there are five times as many
  planets as players. The early game is about colonizing. ETACs also tell you when a
  planet has already been taken, and the database marks it for later.
- **Set the tax rate.** One rate applies to all your planets. You can set 0% to
  100%, but above 65% production starts to fall each year (a planet with a starbase
  can bear up to about 70%). Low taxes let new colonies grow towards their potential
  much faster, so you trade money now for production later.
- **Build defences.** Spend a fair share on ground batteries, armies, combat ships
  and starbases. After a few rounds your neighbours will find you.
- **Build combat fleets.** They guard your planets now and take other planets later.
- **Build starbases.** More spending, better defence, faster growth.
- **Explore cheaply.** A single destroyer costs 5 points and moves fast. Send them to
  view nearby planets and fill your database.

### Middle and end game

- **Get tough.** Once the unowned planets are gone, the only way to grow is to take
  planets from others, and they are thinking the same about you. Build for attack and
  defence. Diplomacy can neutralize threats, but expect betrayal.
- **Defend your planets.** Keep armies on every planet or a blitz will overrun it.
  Ground batteries fire on invading ships and on troop transports trying to land.
- **Build strike fleets** with plenty of troop transports carrying armies. For a
  blitz, bring at least twice the defenders' armies.
- **Scout before you strike.** A scout's report on a planet's defences tells you
  whether your fleet is strong enough, which beats finding out the hard way.

## Reference

### The menus

You give commands by choosing from menus: type the option letter and press Enter.
Every menu is listed in [Appendix C](#appendix-c-the-menus).

A blank Enter at a submenu goes back one level (the same as `Q`), in classic
and drop-in, on the web, telnet and the BBS door. A blank Enter at an order
prompt that has no documented default (a fleet number, a line number, "which
empire") cancels that order and returns to the menu, with nothing recorded. At
the main menu and the first-time menu, a blank Enter does nothing and never
quits. Where a prompt already names a default in brackets (for example `[0]`,
`[I]`, `[Y]`, `[Enter]=quit` on the starmap, or Enter for a random drop-in
empire), that default is unchanged in every mode.

**Options on every menu:**

- `Q` quit: back to the previous menu. From the main menu, leaves the game.
- `H` help: describes the menu's options. In EC 2.0 it then asks "Details on which
  command?": type a letter for more about that command, `?` for the tutorial, or
  Enter to go back.
- `X` expert mode on/off: skips the option list and shows only the prompt. Type `X`
  again to see the full menus.
- `V` view partial starmap: a 17 x 17 part of the map, centred exactly on the
  coordinates you give, with the owners and potential production your database knows.
  Cells off the edge of the galaxy are shown as `~` (Unknown Space). A centre outside
  the galaxy is refused and you are asked again. Number keys slide the map and stop
  at the edge of the board; `5` toggles the potential production display.
- `I` information database: everything your fleets have found out about a planet.

**Main menu:** `G`, `P` and `F` go to the GENERAL, PLANET and FLEET menus. `A` turns
ANSI colour on or off. `D` is a detailed empire summary (laid out for capturing to a
file) and `B` a brief one. `T` lists your whole planet database: first choose which
planets (all, enemy-owned, neutral-owned, one empire, unowned or unexplored), then how
to sort them (location, range from a point, empire or potential production).

**GENERAL menu:**

1. `A` autopilot on/off. While you are away the computer plays your empire, mostly
   building planetary defences. Turn it off when you are back.
2. Information: `O` other empires (rankings), `P` your empire's profile, `S` status,
   `M` the full galaxy map, `R` review your reports and messages, `D` delete all of
   them.
3. `E` declare other empires enemies or neutral. Your fleets attack enemies' fleets
   when they meet, as their ROE allows.
4. `C` communicate: the message editor.

**Messages.** `C` asks for the addressee: an empire number, `L` for a list of empires,
`S` for the sysop, or `*` for every empire at once. Then type the message, up to 50
lines; a blank line ends it. The MESSAGE COMMAND menu lets you list it, continue it,
edit, delete or move lines, pick a new addressee (`N`), remove it, or send it (`S`).
Messages to empires arrive at once and appear with the recipient's reports; messages
to the sysop are kept for the sysop to read outside the game.

**PLANET menu:** `P` brief and `D` detailed planet lists; `T` the empire tax rate;
`S` scorched earth (destroy a planet's factories and stored points so an invader
cannot use them); `L` and `U` load and unload armies to and from troop transports;
`B` the build menu; `C` the commission menu; and `A` auto-commission, which turns
every ship in every stardock into fleets. When planet naming is on (see
[Computer empires and planet names](#computer-empires-and-planet-names)), `N` names
or renames one of your worlds: pick the world if you have several, type a new name of
up to 20 characters (a blank Enter keeps the old one) and confirm it.

- **Build menu.** Works on one planet at a time. `S` specify builds shows the points
  you can spend and what each unit costs; `R` reviews the planet, `L` lists its builds,
  `A` cancels them, `N` moves to the next planet with points to spend and `C` picks a
  planet from a list. Everything takes one year to build.
- **Commission menu.** Gives new ships in a planet's stardock a fleet number and lifts
  them out (`F`), commissions starbases (`B`), and lists the stardock (`L`). `N` and `C`
  move between planets.

**FLEET menu:** `B` brief and `F` full fleet lists; `R` review one fleet; `E` ETA to
any sector; `C` change a fleet's ROE, ID number or speed; `D` detach ships into a new
fleet; `T` transfer ships between fleets; `O` order a fleet on a mission; `G` give a
group of fleets the same order; `M` merge two fleets; `L` and `U` load and unload
armies; and `S` the STARBASE menu: list (`S`), review (`R`) and move or halt (`M`)
starbases.

**Typing ahead.** Once you know which prompts come next, you can type several answers
on one line, separated by spaces, semicolons or commas. For example `P;B` at the main
menu goes straight to the build menu.

### Planning offline

Capture the galaxy map (GENERAL menu, `M`) and the detailed empire report (main menu,
`D`) to a file, log off, and plan your moves at leisure.

### How to colonize a planet

You need a fleet with at least one ETAC. On the FLEET menu, order it on mission 12
(colonize) and give the planet's coordinates. When it arrives it terraforms the planet
if it is unowned, or reports the owner and potential if it is not. ETACs draw their
materials from the planet itself, so one ETAC can found colony after colony. You name
each new colony the next time you log in.

### How to defend your planets

1. Build armies, so the planet cannot easily be invaded.
2. Build ground batteries to shoot at attacking ships and landing transports.
3. Keep fleets guarding or blockading the planet.
4. Build a starbase; if a fleet and a starbase are both at a planet, order the fleet
   to guard the starbase.
5. Destroy your enemies before they reach you.

Guarding from space keeps enemy ships off the planet and stops them firing on it, but
fast ships may slip through. Armies and batteries are the last line: enemy ships fire
on them, and landed armies fight yours, with the planet going to whoever wins. Combine
both, and always keep armies on your planets, because a blitz lands its armies past
your guns. If an unstoppable fleet is coming, scorched earth (PLANET menu, `S`)
destroys your factories so the enemy gains nothing.

### Building and commissioning fleets

Spend production points on the build menu. Everything takes one year. New ships wait
in the planet's stardock until you commission them into fleets: all at once with
auto-commission (PLANET menu, `A`), or one planet at a time from the commission menu.

Troop transports are commissioned empty. Load them with armies from the planet (`L` on
the PLANET or FLEET menu); only loaded transports can capture planets, so build spare
armies.

To add new ships to an existing fleet, merge them (`M`) if they are in the same
sector, or order the new fleet to join the other (mission 13).

Set each combat fleet's ROE to suit its job (`C` on the FLEET menu). A high ROE
fights stronger fleets; a low ROE flees sooner, though a fleeing fleet can still be
shot at. At the ROE prompt (when you commission a combat fleet, or `C` then `R`
on the FLEET menu), type `?` or `H` to see the 0-10 scale.

Match the ships to the mission: colonizing needs an ETAC, scouting a planet needs a
scout, blockading needs firepower, invading needs combat ships and loaded transports.
Mixed fleets can do more and their combat ships protect the others, and a mix of
destroyers, cruisers and battleships fights better than one type alone. But a fleet
moves at the speed of its slowest ship, and a few large fleets cover less ground than
many medium ones. Many players keep one or two big fleets and send them where smaller
scouting and guard fleets find targets.

### Spying on your rivals

Once the unowned planets are gone you must take planets by force, so you need
intelligence. Any ship can view a planet and learn its owner and potential. A scout
learns much more: ground batteries, armies, stardock contents, and fleets or starbases
in orbit.

### Taking an enemy planet

There are three ways to attack a planet. Blitz and invade try to capture it; bombard
only wrecks it. After a capture, guard the planet against a counter-attack. A
conquered planet's factories take two years to convert before they pay you taxes.

- **Blitz:** needs loaded troop transports, far more armies than the planet has
  (defenders know their ground), and preferably combat ships as escort. Your fleet
  distracts the ground batteries while the armies land. Little damage to the planet.
- **Invade:** needs enough combat ships to destroy the ground batteries, then enough
  loaded transports to beat the remaining armies. Your bombardment also kills
  defending armies, which improves the odds, but the planet suffers more damage and
  its people have time for sabotage.
- **Bombard:** needs enough combat ships to damage the planet. Cuts its production and
  makes it useless to its owner, when you cannot take it or simply want to weaken a
  rival.

### Help and the tutorial

New in EC 2.0: after `H` lists a menu's commands, the game asks "Details on which
command?". Type a command letter for a paragraph on what it does, `?` for the
tutorial, or Enter to go back. New players also get `T>utorial for new players` on the
FIRST TIME MENU: seven short pages on the goal, points and taxes, building, fleets and
orders, the map, war, and what to do each turn.

![Help details on the main menu](shots/ours-help.png)

![The tutorial for new players](shots/ours-tutorial.png)

## Conclusions

This guide gets you started. As in chess, the moves are learned quickly and mastery
takes much longer. Coordinating your forces is up to you, and elaborate campaigns,
bluffs and betrayals are all possible.

Now stop reading and play. There is a galaxy to conquer.

---

# Part 2. Sysop's Guide

## Installing EC 2.0

EC 2.0 needs **Python 3.11 or newer** and nothing else: it uses only Python's
standard library. Download a release from GitHub
(<https://github.com/cnystrom/estcon/releases>).

### Windows

1. Install Python 3.11 or newer from <https://www.python.org/downloads/windows/>. In
   the installer, tick "Add python.exe to PATH".
2. Unzip the downloaded Windows `.zip` file, for example to `C:\estcon`.
3. Double-click `run.bat`. The first time, it creates a 4-player game in
   `games\default` and starts it.

From a Command Prompt in that folder, `run.bat` takes the same commands as
`python -m estcon` (see [Command reference](#command-reference)):

```
run.bat new games\mygame --players 9 --difficulty normal
run.bat play games\mygame
run.bat maint games\mygame
```

`run.bat` uses the `py` launcher if there is one, otherwise `python`, and checks the
Python version first.

### Linux, BSD and macOS

Unpack the source release, open the extracted folder and install it with pip, which gives you an `estcon`
command:

```
# Run these commands in the extracted source folder.
pip install .
estcon new games/one --players 4
estcon play games/one
```

Or run it without installing, from the unpacked directory: `python3 -m estcon ...`.
(On systems that protect the system Python, install into a virtual environment
first: `python3 -m venv ~/estcon-venv && ~/estcon-venv/bin/pip install .`.)

To check the installation, run the tests from the source directory:
`python3 -m unittest discover -s tests`.

## Running a game

1. **Create the game** in its own directory:
   `estcon new games/one --players 4|9|16|25 [--seed N] [--difficulty LEVEL] [--mode MODE]`.
   This writes the data files and `GALAXY.MAP`. Use a separate directory for each
   game you run.
2. **Announce it** and let players join. Each player joins with `J` on the FIRST TIME
   MENU the first time they play.
3. **Close sign-ups** when you are ready: `estcon maint games/one --close` turns every
   empire nobody claimed into a computer-run "rogue" empire. This is optional.
4. **Run maintenance** once per round, typically once a day from a scheduled task
   (cron on Unix, Task Scheduler on Windows, or your BBS's daily event):
   `estcon maint games/one`. Each run plays one year (`--years N` plays several),
   backs up the data files to `*.SAV` first (unless `--no-backup`), and writes the
   player rankings to `RANKINGS.TXT`, which you can copy to a bulletin.

Adding maintenance to the schedule starts the game, so give players a few days to
join first.

**Computer-run empires.** Rogue empires, and players' empires on autopilot, are played
by the computer. The sysop chooses how well:

| Level | What the computer does |
|-------|------------------------|
| `classic` (default) | Exactly v1.5's behaviour: random builds, defends home only. The weakest. |
| `easy` | Also settles one nearby free world at a time. |
| `normal` | Settles further and several at once, scouts unknown worlds, builds colony ships and scouts, taxes for growth. |
| `hard` | Settles anywhere; rogue empires declare war on every empire, build troop transports and invade worlds they can beat. A player's empire on autopilot fights only the enemies its owner declared. |

Set it at creation with `estcon new ... --difficulty LEVEL`, or at any time with
`estcon config games/one --difficulty LEVEL`. `estcon config games/one` shows the
current setting. It is stored in `EC2.CFG`; without that file a game is classic.


**Game modes.** `--mode classic` (the default) is the original: open empires sit idle
until you close the game with `maint --close`. `--mode drop-in` makes every open
empire computer-run from the start, at the game's difficulty, and a newcomer joins
by taking one over as it stands (they choose from a list, or press Enter for a
random one, and confirm after seeing its worlds and fleets). In a drop-in game,
`--idle-turns N` (default 3; 0 turns it off) has the computer take over a player's
empire after N nightly turns with no sign-in. The empire stays tied to their name
(and PIN, on the web). They get it back as it stands when they return, with the
reports from that time, unless a newcomer has taken it over — they are then told,
and can take another computer-run empire. Set these with `estcon new ... --mode
drop-in --idle-turns 3`, or later with `estcon config`. A typical public web game
uses `--mode drop-in --difficulty easy`.

### Computer empires and planet names

In the original, only a player names a world, once, when it is colonized (the
"Name this world" question at sign-in), and a conquered world keeps its name. With
planet naming on, computer-run empires also name their worlds: each new colony, each
homeworld of an empire the computer runs, and each world a computer empire conquers
gets a name that fits its empire (Lyra Star Empire: Sheliak, Aladfar, Harp's Rest;
Iron Syndicate: Ironforge, Anvil, Cold Iron). A computer-chosen name is never used
twice in a game, and a name a player gave a world is never picked again. A world
that is already computer-owned but still "Not Named Yet" (an older saved game) is
named at the next nightly turn. Players rename their own worlds with `N` on the
PLANET menu, and the scoreboard shows each empire's capital by name. A player who
takes a world keeps its name until they change it.

`--planet-names on|off|auto` (on `new` and `config`, kept in `EC2.CFG` as
`planet_names`) can set it directly. For `--difficulty classic` there is also
`--classic original|improved`: `original` (the default, and any classic game
made before this flag) is the BBS original, with no `N` command, "Not Named Yet"
worlds for the computer, and no Capital column; `improved` turns naming on, as
at easy, normal and hard. `--classic original` is only for classic difficulty.
`estcon config GAMEDIR` prints `classic: original` or `classic: improved` when
the difficulty is classic.


## Playing: local, BBS door, telnet and the web

### Local play

`estcon play GAMEDIR [--user NAME] [--plain] [--modern-term]` plays in the current
console. `--user` is the player's name (default: your login name, in capitals);
`--plain` turns ANSI colour off.

### BBS door

`estcon door GAMEDIR DROPFILE [--modern-term]` runs EC 2.0 as a door: it reads the
drop file your BBS writes, then plays over standard input and output. `DROPFILE` is
either the drop file itself or the node directory that holds it. EC 2.0 reads, in
this order of preference:

- `DOOR32.SYS`: user (alias), time left, ANSI or not, node number, and the
  connection type and handle;
- `DOOR.SYS`;
- `CHAIN.TXT` (WWIV): alias, ANSI and seconds left;
- `DORINFOx.DEF`.

From the drop file it takes the player's name, whether to use ANSI colour, the time
left (shown at login), and the node number. When a DOOR32.SYS says the caller is on a
telnet socket (connection type 2) and passes its handle, EC 2.0 talks on that socket
directly. This socket hand-over works on Linux, BSD and macOS; on Windows, have the
BBS redirect the door's standard input and output instead.

A typical door command line on Windows:

```
C:\estcon\run.bat door C:\estcon\games\mygame C:\BBS\NODE%1
```

and on Unix:

```
estcon door /srv/estcon/games/mygame /srv/bbs/node$NODE/DOOR32.SYS
```

### Telnet

`estcon telnet GAMEDIR [--host H] [--port P] [--modern-term]` serves the game over
telnet (default `127.0.0.1`, port 2323). Each caller is asked for a name and whether
they want ANSI colour. **There are no passwords:** a caller can give any name, so
serve on the open internet only if you trust your players, or put it behind your BBS
or a private network.

### Web play

`estcon web GAMEDIR --state DIR [--host H] [--port P] [--prefix /play] [--idle SECONDS] [--vendor DIR]`
serves the game to web browsers (default `127.0.0.1`, port 18090, path `/play`). The
page asks for a player name and a PIN, then opens a terminal over a WebSocket that
runs the same session as telnet. The PIN is stored as a salted hash in
`ACCOUNTS.JSON` in the `--state` directory, so only that player can take the empire
tied to the name. After `--idle` seconds without a key press (default 600) the
session is signed out so someone else can play. `--vendor` is the directory holding
xterm.js (MIT; not in this source tree). systemd units and a Caddy snippet are in
`packaging/web/`; see `packaging/web/INSTALL.md`.

The sysop can be notified when someone other than a listed name joins or first plays
that day (ntfy and/or e-mail; settings come from environment variables, with
`CHANGEME` in the example file). `estcon webadmin --state DIR` lists or deletes web
sign-ins and can send a test notice. A public scoreboard is served at
`PREFIX/scores/` (the year, next turn, mode, difficulty, and each empire's name, who
runs it, planets and production). It does not show fleet positions, planet locations,
PINs or player sign-in names.

A public always-on game is typically created with `--mode drop-in --difficulty easy`
(see [Running a game](#running-a-game)).

### Multi-node play and the lock file

Several nodes can share one game, and any number of players can be in it at the same
time (as in v1.5, which used temporary token files). EC 2.0 guards the files with an
operating-system lock on `EC2.LCK` in the game directory, held only for the moment
each command reads or writes them. Every menu key re-reads the game, so a player
always sees the others' latest orders, and every order is merged into the files at
once, so nobody's orders are lost. If two players change the very same thing at the
same moment, the second is told the order was not recorded and sees the current game.

Maintenance holds the lock for the whole turn. It waits a few seconds for a command in
progress, or longer with `--wait SECONDS`. A player who gives a command during the
turn is asked to try again in a minute; a player still in the game afterwards is told
the new year. The lock is released automatically if a node crashes; a leftover
`EC2.LCK` file does no harm.

### Modern terminals: `--modern-term`

Off by default: EC 2.0 sends the same CP437 text as the original. With
`--modern-term` on `play`, `door` or `telnet`, the output is UTF-8, and the starmap
and divider lines use box-drawing characters. Over telnet it also turns on line
editing: Backspace and Delete, the left and right arrows, Home and End, Ctrl-A,
Ctrl-E and Ctrl-U, and up and down for the history of lines typed. It does not depend
on any other option.

## Sysop tools

### Messages to and from the sysop

Players write to the sysop by typing `S` at the message prompt; those messages are
kept in `EC2SYSOP.MSG`, a plain text file. Read them with:

```
estcon sysop GAMEDIR
```

Write to one empire, or to all of them:

```
estcon sysop GAMEDIR --to 3 --message "Maintenance is late tonight." --message "Sorry!"
estcon sysop GAMEDIR --to all --message "Game ends in year 3050."
```

Repeat `--message` for each line. The messages arrive in the game like any other,
from "the Sysop".

### The turn log and replays

Every maintenance run is seeded and logged. Before each turn EC 2.0 copies the data
files to `EC2TURNS/<year>/` and adds a line to `EC2TURNS/MAINT.LOG` with the seed,
the time, the version and a SHA-256 of every file before and after.

- `estcon turns GAMEDIR` lists the logged runs.
- `estcon maint GAMEDIR --replay YEAR [--out DIR]` reruns the turn that started in
  YEAR from the saved copies, with the same seed, in a scratch directory (or `DIR`),
  and checks that the result matches the game byte for byte. Use it to settle a
  disputed result.
- `estcon maint GAMEDIR --seed N` runs a turn with a seed of your choosing (for tests
  and demonstrations).

The `EC2TURNS` directory grows by one copy of the game files per turn; delete old
year directories if space matters (replays of those years will then not be possible).

## Command reference

Run `estcon --help`, or `estcon COMMAND --help`, for the same list. Without installing,
use `python3 -m estcon` (or `run.bat` on Windows) in place of `estcon`.

| Command | What it does |
|---------|--------------|
| `estcon new DIR [--players {4,9,16,25}] [--seed N] [--difficulty LEVEL] [--mode MODE] [--idle-turns N] [--planet-names {on,off,auto}] [--classic {original,improved}]` | Create a game in DIR (default 4 players, classic mode). |
| `estcon config DIR [--difficulty {classic,easy,normal,hard}] [--mode {classic,drop-in}] [--idle-turns N] [--planet-names {on,off,auto}] [--classic {original,improved}]` | Show or change the game's sysop options. |
| `estcon play DIR [--user NAME] [--plain] [--modern-term]` | Play in this console. |
| `estcon maint DIR [--years N] [--seed N] [--no-backup] [--wait SECONDS]` | Run the yearly turn (v1.5's ECMAINT). |
| `estcon maint DIR --close [--no-backup]` | Close the game: unclaimed empires become rogues (v1.5's ECMAINT /C). No year is played. |
| `estcon maint DIR --replay YEAR [--out DIR2]` | Rerun a logged turn and check it matches. |
| `estcon turns DIR` | List the logged maintenance runs. |
| `estcon sysop DIR` | Read players' messages to the sysop. |
| `estcon sysop DIR --to {EMPIRE,all} --message LINE [--message LINE ...]` | Write to one empire or all. |
| `estcon door DIR DROPFILE [--modern-term]` | Run as a BBS door on standard input and output. |
| `estcon telnet DIR [--host H] [--port P] [--modern-term]` | Serve the game over telnet (default 127.0.0.1:2323). |
| `estcon web DIR --state DIR [--host H] [--port P] [--prefix PATH] [--idle SECONDS] [--vendor DIR]` | Serve the game to web browsers (default 127.0.0.1:18090, path `/play`). |
| `estcon webadmin --state DIR [--list] [--delete NAME] [--test-notice]` | List or delete web sign-ins, or send a test notice. |

For v1.5 sysops: `ECUTIL`'s "initialize a game" is `estcon new`; `ECGAME` is `estcon
play` / `door` / `telnet`; `ECMAINT` is `estcon maint`, where `/B` is `--no-backup`,
`/C` is `--close`, `/Y=n` is `--years n`, and `/R` is not needed because the rankings
are always written.

## Files in the game directory

The game's own data files are the same as v1.5's, and games move between EC 2.0 and
v1.5 in both directions:

| File | Contents |
|------|----------|
| `PLANETS.DAT` | Every planet: position, owner, production, defences, stardock. |
| `PLAYER.DAT` | Every empire. |
| `FLEETS.DAT` | Every fleet. |
| `BASES.DAT` | Every starbase. |
| `DATABASE.DAT` | What each empire knows about each planet. |
| `MESSAGES.DAT` | Messages between players (and from the sysop). |
| `RESULTS.DAT` | Fleet, planet and combat reports. |
| `CONQUEST.DAT`, `SETUP.DAT` | General game information. |
| `IPBM.DAT` | Reserved (as in v1.5). |
| `GALAXY.MAP` | The galaxy as a text map, for players to download. |
| `*.SAV` | Backups of the `.DAT` files from before the last turn. |
| `RANKINGS.TXT` | Player rankings, written by each turn. |

EC 2.0's own files, which v1.5 ignores:

| File | Contents |
|------|----------|
| `EC2TURNS/` | Turn log: data files before each turn, and `MAINT.LOG`. |
| `EC2SYSOP.MSG` | Players' messages to the sysop (text). |
| `EC2.LCK` | Game lock (may be left behind harmlessly). |
| `EC2.CFG` | Sysop options (difficulty, mode, idle_turns), JSON. |
| `EC2DROPIN.JSON` | Drop-in notes (for example, a lapsed empire a newcomer took). |

The byte layouts are in `FORMATS.md`.

## Troubleshooting

- **"The game is in use ... turn not run."** The lock was held when maintenance ran
  (another maintenance run, or a sysop command). Run it again later, or schedule it
  with `--wait SECONDS`.
- **A player is told the nightly turn is being run.** Commands wait while the turn
  runs; try again in a minute.
- **Something went wrong in a turn.** Every turn keeps the files from before it: the
  `*.SAV` files (last turn) and `EC2TURNS/<year>/` (every logged turn). Copy them back
  to restore the game to that point. `estcon maint DIR --replay YEAR` shows whether a
  turn reproduces exactly.
- **Garbled lines or boxes on screen.** Use `--modern-term` for UTF-8 terminals, and
  leave it off for CP437 (DOS/ANSI-BBS) terminals.
- **"No DOOR32.SYS, DOOR.SYS, CHAIN.TXT or DORINFOx.DEF in ..."**. The door was given a
  directory without a drop file; check the node path the BBS passes.

---

# Part 3. What is different from v1.5

EC 2.0 aims to be v1.5 exactly: the same rules, screens and data files. These are the
differences, all deliberate. The game files stay compatible with v1.5 in both
directions.

### Spelling and typo fixes

EC 2.0 corrects the original's typos on screens and in reports:

| v1.5 | EC 2.0 |
|------|--------|
| conquored | conquered |
| transfered | transferred |
| seek to safety of | seek the safety of |
| In accordance to our ROE | In accordance with our ROE |
| alien crafts | alien craft |
| 1 ground battery . | 1 ground battery. |
| reports(s)? | reports? |
| 5=show max produx | 5=show max prod. |
| How many Ground Batterys | How many Ground Batteries |
| How many Armys | How many Armies |

The last two rows are the build prompt's plurals. EC 2.0.0 still printed them; they are
fixed after 2.0.0. The original's own build prompt was not captured, so it is not
known for certain that v1.5 had this typo; the lab comparisons map it either way.

### Bug fixes

- **Bombardment reports.** v1.5 reported a bombarding fleet "lost with all hands" (and
  told the planet "The attackers were totally destroyed") while the fleet survived
  unharmed. EC 2.0's fleet sends a bombardment report of what it destroyed, and the
  planet's report no longer claims the attackers were destroyed.
- **Failed blitz reports.** The same false "lost with all hands" report after a failed
  blitz, though the fleet survived with its armies aboard. EC 2.0 reports that the
  attempt failed and the fleet pulled back.
- **Arrival estimate (ETA).** v1.5's order screen divided the straight-line distance
  by the fleet's speed, which was often a year early. EC 2.0 runs the turn's own
  movement rules, so the order screen and the ETA command show the year the fleet
  really arrives.
- **Rankings title.** `RANKINGS.TXT` is headed "EC 2.0: Player Rankings".

### New features

- **Help and tutorial:** details on every menu command after `H`, and a seven-page
  tutorial (`T` on the first-time menu, `?` after `H`).
- **Messages to the sysop and to every empire:** `S` and `*` at the message prompt;
  `estcon sysop` to read and reply.
- **Logged, replayable turns:** `EC2TURNS/`, `estcon turns`, `maint --replay`.
- **Drop files and nodes:** DOOR32.SYS (with socket hand-over on Unix) and CHAIN.TXT,
  and the `EC2.LCK` game lock.
- **`--modern-term`:** UTF-8 box drawing and telnet line editing, off by default.
- **Difficulty levels** for computer-run empires: classic (v1.5), easy, normal, hard.
- **Telnet server** built in, and local console play.
- **Web play:** `estcon web` (browser terminal, name and PIN, scoreboard); install notes in `packaging/web/`.
- **Game modes:** `--mode classic|drop-in`, and `--idle-turns` for a drop-in game (see [Running a game](#running-a-game)).

### Not carried over

- **ECUTIL.** There is no separate setup program. Creating a game is `estcon new`;
  closing sign-ups is `maint --close`. v1.5's ECUTIL options are not in EC 2.0: the
  maintenance schedule (use your system's scheduler instead), reserving empires for
  particular users, editing the player file, auto-purging old messages, snoop,
  keyboard time-outs, minimum daily time, and COM-port settings (EC 2.0 leaves the
  line to the BBS or uses telnet). Automatic autopilot for inactive players is off
  in classic mode; in drop-in mode `--idle-turns` does that job (default 3).
- **ECMAINT `/F`, `/I`, `/S=n`** have no equivalent; maintenance always runs when
  called.
- **Simultaneous players.** As in v1.5, several players can be in the same game at
  once (see [Multi-node play](#multi-node-play-and-the-lock-file)).
- **Time limits.** The time left from the drop file is shown at login, but EC 2.0 does
  not end the session when it runs out; leave that to the BBS.
- **Registration screens** and the original's credits and story screens are not
  reproduced.

### Not yet matched exactly

Some of the original's random draws (combat losses, contact chances, colony growth and
so on) are fitted from observation rather than known exactly, so a given turn will not
always come out the same as v1.5 would have played it. The details are under "Not yet
matched" in `FORMATS.md`.

---

# Appendix A. Quick reference

**What you can build:**

| Item | Cost | Size | Speed | Purpose |
|------|-----:|:----:|:-----:|---------|
| Destroyer | 5 | S | 6 | Combat, defence |
| Cruiser | 15 | M | 5 | Combat, defence |
| Battleship | 45 | L | 4 | Combat, defence |
| Scout | 15 | S | 6 | Spy on a planet or sector |
| Troop transport | 5 | M | 5 | Land armies on a planet |
| ETAC | 20 | L | 3 | Colonize an unowned planet |
| Ground battery | 20 | L | - | Defend a planet |
| Army | 2 | S | - | Defend a planet's surface |
| Starbase | 50 | L | 1 | Enhance and defend a planet |

**Fleet missions by number:**

| No. | Mission | Needs |
|----:|---------|-------|
| 0 | None (hold position) | - |
| 1 | Move fleet | - |
| 2 | Seek home | - |
| 3 | Patrol a sector | - |
| 4 | Guard a starbase | Combat ships |
| 5 | Guard/blockade a world | Combat ships |
| 6 | Bombard a world | Combat ships |
| 7 | Invade a world | Combat ships and loaded troop transports |
| 8 | Blitz a world | Loaded troop transports |
| 9 | View a world | - |
| 10 | Scout a sector | At least one scout |
| 11 | Scout a solar system | At least one scout |
| 12 | Colonize a world | At least one ETAC |
| 13 | Join another fleet | - |
| 14 | Rendezvous at a sector | - |
| 15 | Salvage | - |

The order screen lists only the missions the chosen fleet can carry out.

# Appendix B. Rules of engagement (ROE)

You set an ROE only for fleets with combat ships; a fleet without them always has ROE
0, so it avoids armed enemies.

| ROE | Engage hostile fleets when... |
|----:|-------------------------------|
| 0 | Never: avoid all hostile fleets (non-combat fleets). |
| 1 | Only if they are defenceless. |
| 2 | Only with an advantage of 4:1 or better. |
| 3 | Only with an advantage of 3:1 or better. |
| 4 | Only with an advantage of 2:1 or better. |
| 5 | Only with an advantage of 3:2 or better. |
| 6 | When they are of equal or lesser strength. |
| 7 | Even when outgunned 3:2. |
| 8 | Even when outgunned 2:1. |
| 9 | Even when outgunned 3:1. |
| 10 | Whatever their size. |

At the ROE prompt, type `?` or `H` to see this scale. A blank Enter keeps the
default shown in brackets (6 when you commission a fleet, or the fleet's
current ROE when you change it). A fleet in a system you own engages regardless
of its ROE. A mix of destroyers, cruisers and battleships is 10% stronger for
each extra type.

# Appendix C. The menus

These are EC 2.0's menus as the game shows them (captured from version 2.0.0, ANSI
off). Every menu also accepts `H`, `Q`, `X`, and on most menus `V` and `I`.

```text
FIRST TIME MENU:
  H>elp with commands     L>ist current empires     A>nsi color ON/OFF
  Q>uit the game          J>oin this game           V>iew Game Introduction
  T>utorial for new players
FIRST TIME COMMAND <-H,Q,L,J,A,V,T->
```

```text
MAIN MENU:
  H>elp with commands   A>nsi color ON/OFF         T>otal Planet Database
  Q>uit the game        G>ENERAL COMMAND MENU...   I>nfo about a Planet
  X>pert mode ON/OFF    P>LANET COMMAND MENU...    B>rief Empire Report
  V>iew Partial Map     F>LEET COMMAND MENU...     D>etailed Empire Report

MAIN COMMAND <-H,Q,X,V,A,G,P,F,T,I,B,D->
```

```text
GENERAL COMMAND CENTER:   I>nfo about a Planet     C>ommunicate (send message)
  H>elp with commands     A>utopilot ON/OFF        R>eview messages/results
  Q>uit to main menu      S>tatus, your            D>elete ALL messages/results
  X>pert mode ON/OFF      P>rofile of your empire  O>ther empires (rankings)
  V>iew Partial Starmap   M>ap of the galaxy       E>nemies, declare or list

GENERAL COMMAND <-H,Q,X,V,I,A,S,P,M,C,R,D,O,E->
```

```text
MESSAGE COMMAND CENTER:
H>elp with commands       L>ist message             R>emove message from memory
Q>uit to previous menu    S>end (transmit) message  V>iew Partial Starmap
X>pert mode ON/OFF        E>dit a line              I>nfo about a Planet
N>ew addressee for message D>elete a line
C>ontinue message         M>ove a line

MESSAGE COMMAND <-H,Q,X,N,C,L,S,I,E,D,M,R->
```

```text
PLANET COMMANDS:    V>iew Partial Map                       T>ax rate: Empire
  H>elp on Options  C>OMMISSION MENU   D>etail Planet List  S>corch planets
  Q>uit: Main Menu  A>UTO-COMMISSION   P>lanet: Brief List  L>oad TTs w/Armies
  X>pert mode       B>UILD MENU...     I>nfo about Planet   U>nload TT Armies

PLANET COMMAND <-H,Q,X,V,C,A,B,I,D,P,T,S,L,U->
```

```text
BUILD ON CURRENT PLANET: "Home" IN SYSTEM (9,12):
H>elp with commands       R>eview current planet    A>bort planet's builds
Q>uit to previous menu    C>hange current planet    L>ist builds
X>pert mode ON/OFF        N>ext planet              V>iew Partial Starmap
P>lanets, List your       S>pecify Build Orders     I>nfo about a Planet

BUILD COMMAND <-H,Q,X,V,P,R,C,N,S,A,L,I->
```

```text
COMMISSION FROM PLANET: "Home" IN SYSTEM (9,12):
H>elp with commands       R>eview current planet    F>leet, commission
Q>uit to previous menu    C>hange current planet    L>ist stardock contents
X>pert mode ON/OFF        N>ext planet              V>iew Partial Starmap
P>lanets, List your       B>ases, commission        I>nfo about a Planet

COMMISSION COMMAND <-H,Q,X,V,P,R,C,N,B,F,L->
```

```text
FLEET COMMAND CENTER:                    E>TA Calculation    O>rder a Fleet
  H>elp on Options   S>TARBASE MENU...   C>hg ROE,ID,Speed   G>ROUP FLEET ORDER
  Q>uit: Main Menu   B>rief Fleet List   I>nfo about Planet  M>erge a Fleet
  X>pert Mode        F>ull Fleet List    D>etach Ships       L>oad TTs w/Armies
  V>iew Partial Map  R>eview a Fleet     T>ransfer Ships     U>nload TT Armies

FLEET COMMAND <-H,Q,X,V,S,B,F,R,E,C,I,D,T,O,G,M,L,U->
```

```text
STARBASE COMMAND:
H>elp with commands       S>tarbases-List           V>iew Partial Starmap
Q>uit to previous menu    R>eview a Starbase        I>nfo about a Planet
X>pert mode ON/OFF        M>ove/Halt Starbase

STARBASE COMMAND <-H,Q,X,V,I,S,R,M->
```

Messages to every empire, from the message prompt:

![Writing to every empire with "*"](shots/ours-message-all.png)
