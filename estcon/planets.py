# EC 2.0 - public domain (Unlicense). See LICENSE.
"""Planet names: who names a world, and what the computer calls its worlds.

The original (v1.5) names a world only when a player lands a colony: the new
world is "Not Named Yet" until its owner logs in and types a name. Computer-
run empires never name anything there, and a conquered world keeps whatever
name it had. EC 2.x adds, when planet naming is on (`planet_names` in
EC2.CFG, see config.planet_names):

* a computer-run (rogue) empire names every world it colonizes, and renames
  a world it conquers, from a list that fits its empire's name (EMPIRE_THEMES).
  No two worlds of a game ever share a computer-chosen name (a name already
  on any world, whoever gave it, is skipped);
* a player can rename any world of their own with N>ame a Planet on the
  PLANET menu (the original only asked once, for a new colony);
* worlds that are already computer-owned but still "Not Named Yet" (older
  saves, and the homeworlds of empires made computer-run) are named on the
  next nightly turn.

With planet naming off (a classic game with no `--classic improved`, or compat.ORIGINAL) none of this happens and play is the v1.5 play.
"""
from __future__ import annotations

import random

NOT_NAMED = "Not Named Yet"
MAX_LEN = 20                      # PStr[20] in PLANETS.DAT
RESERVED = frozenset(n.casefold() for n in (NOT_NAMED, "Unowned", "UNKNOWN"))
ROGUE = 255                       # PLAYER byte 0 of a computer-run empire

# Per-empire themes, keyed by the catalog names of ai.AI_EMPIRE_NAMES. Every
# name fits 20 characters and no name is on two lists (tests/test_planet_names).
EMPIRE_THEMES = {
    "Esterian Hegemony": (
        "Esteria Prime", "Hegemon's Rest", "Esterhold", "New Esteria", "Ester Crown",
        "Hegemony Gate", "Esterwatch", "Ester Throne", "Primarch's Seat", "Esterfall",
        "Esteran Reach", "Ester Vanguard", "Hegemon Hold", "Esteria Minor"),
    "Stellar Concord": (
        "Concord Prime", "Accord Station", "Harmony's Rest", "Unity Gate", "Starlight Haven",
        "Tranquil Star", "Concordia", "Accord Landing", "Stellar Haven", "Harmony Reach",
        "Pact Harbor", "Amity", "Starsong", "Concord Rise"),
    "Iron Syndicate": (
        "Ironforge", "Foundry Prime", "Anvil", "Steelhaven", "Rivet", "Ingot", "Ferrum",
        "Smelter's Rest", "Crucible", "Cold Iron", "Rust Belt", "Ironclad", "Slag Heap",
        "Forge Station"),
    "Valkyrie Directorate": (
        "Valhalla", "Skuld", "Brynhild", "Sigrun", "Hildr", "Gunnr", "Eir", "Freyja's Rest",
        "Gjallar", "Bifrost Gate", "Asgard Reach", "Svipul", "Rota", "Valkyrie Hall"),
    "Orion Dominion": (
        "Betelgeuse", "Rigel", "Bellatrix", "Saiph", "Mintaka", "Alnilam", "Alnitak",
        "Meissa", "Orion's Belt", "Hunter's Rest", "Heka", "Tabit", "Hatysa", "Orion Gate"),
    "Cygnus Collective": (
        "Deneb", "Albireo", "Sadr", "Gienah", "Fawaris", "Aljanah", "Swan Landing",
        "Northern Cross", "Cygnus Rest", "Rukh", "Azelfafage", "Ruchba", "Cygnet", "Swan Song"),
    "Draconis Imperium": (
        "Thuban", "Eltanin", "Rastaban", "Altais", "Aldhibah", "Edasich", "Grumium", "Kuma",
        "Giausar", "Dragon's Rest", "Wyrm Hold", "Drake Landing", "Draco Prime", "Nodus"),
    "Aurelian League": (
        "Aurum", "Golden Gate", "Aurelia", "Sunhaven", "Gilded Reach", "Aurora Port",
        "Marcus Landing", "Laurel", "Solidus", "Denarius", "Aureate", "League Harbor",
        "Amber Dawn", "Brightwater"),
    "Vega Freeholds": (
        "Vega Prime", "Freehold", "Homestead", "Yeoman's Rest", "Free Harbor", "Liberty Landing",
        "Plowshare", "Commons", "Meadowlark", "Settler's Rest", "Harvest Moon", "Fallow Fields",
        "Quillon", "Open Range"),
    "Solari Covenant": (
        "Solace", "Sunspire", "Covenant Hall", "Helio Gate", "Dawnfire", "Solar Vigil",
        "Noonday", "Sunward", "Solstice", "Zenith", "Eclipse", "Corona", "Sunrise Pledge",
        "Solari Prime"),
    "Kestrel Armada": (
        "Kestrel Nest", "Windhover", "Stoop", "Talon", "Aerie", "Falconer's Rest", "Updraft",
        "Skyhook", "Pinion", "Hovering", "Mews", "Jess", "Crosswind", "Thermal"),
    "Nebula Consortium": (
        "Cloudbank", "Nimbus", "Cloudgate", "Crab Nebula", "Horsehead", "Eagle Haze", "Lagoon",
        "Trifid", "Carina Mist", "Helix Gate", "Ring Haven", "Dust Harbor", "Vapor Reach",
        "Nebulon Prime"),
    "Hyperion Ascendancy": (
        "Hyperion Prime", "Ascent", "Summit", "Pinnacle", "Titan's Crown", "Ascendant",
        "Zenith Hold", "Apex", "Highcrown", "Skyreach", "Crest", "Aerial Throne", "Theia's Rise",
        "Elevation"),
    "Centauri Republic": (
        "Proxima", "Rigil Kent", "Toliman", "Centaur's Rest", "Senate Hill", "Forum", "Curia",
        "Republic Square", "Tribune", "Consul's Rest", "Quorum", "Civitas", "Agora", "Ballot"),
    "Obsidian Compact": (
        "Obsidian Gate", "Black Glass", "Onyx", "Jet", "Basalt", "Shard", "Nightstone",
        "Dark Mirror", "Flint", "Sable Hold", "Vitrine", "Glasswall", "Ebon Reach", "Umbra Pact"),
    "Altair Sovereign": (
        "Altair Prime", "Sovereign's Rest", "Eagle's Crown", "Tarazed", "Alshain", "Crown Landing",
        "Scepter", "Regalia", "Royal Harbor", "Altair Keep", "Sovereign Hold", "Diadem",
        "Aquila Gate", "Altair Minor"),
    "Polaris Federation": (
        "Polaris Prime", "North Star", "Lodestar", "Pole Station", "Cynosure", "Navigator's Rest",
        "Guidestar", "Northgate", "Federation Hall", "Compass Rose", "Fixed Point", "Meridian",
        "Polar Dawn", "Bearing"),
    "Helios Combine": (
        "Helios Prime", "Sunforge", "Combine Works", "Heliopolis", "Solar Array", "Photosphere",
        "Fusion Gate", "Radiant", "Heliostat", "Lumen", "Dynamo", "Plasma Reach", "Flare",
        "Helios Dock"),
    "Taurus Vanguard": (
        "Aldebaran", "Elnath", "Alcyone", "Maia", "Merope", "Electra", "Taygeta", "Pleione",
        "Atlas", "Celaeno", "Asterope", "Bull's Run", "Vanguard Post", "Hyades"),
    "Lyra Star Empire": (
        "Sheliak", "Sulafat", "Aladfar", "Lyra Prime", "Lyre Landing", "Orpheus", "Eurydice",
        "Harp's Rest", "Lyrebird", "Star Lyre", "Epsilon Lyrae", "Zeta Lyrae", "Aria", "Melody"),
}

# For a computer empire whose name is not in the catalog (a player's empire the
# computer took over, say): "<first word> <ending>", then numbered.
GENERIC_ENDINGS = ("Prime", "Landing", "Reach", "Haven", "Hold", "Gate", "Rest", "Harbor",
                   "Outpost", "Watch", "Crossing", "Rise")
ROMAN = ("II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")


def theme_for(empire_name: str) -> str | None:
    """The catalog empire whose theme fits this empire name: the catalog name
    itself or one of its " II", " III" ... variants (ai.pick_ai_empire_names)."""
    from .ai import _ai_name_variant
    n = " ".join((empire_name or "").split()).casefold()
    if not n:
        return None
    for gen in range(1, 40):
        for base in EMPIRE_THEMES:
            if _ai_name_variant(base, gen).casefold() == n:
                return base
    return None


def taken_names(g) -> set[str]:
    """Every name on any world of the game (case-insensitive)."""
    return {(p.name or "").strip().casefold() for p in g.planets if (p.name or "").strip()}


def _stem(empire_name: str) -> str:
    words = (empire_name or "").split()
    word = words[0] if words else "Colony"
    return word[:12] or "Colony"


def pick_name(empire_name: str, used: set[str], rng=None) -> str:
    """A name for a world of this computer empire that is not in `used`
    (casefolded); the chosen name is added to `used`. Themed names first,
    then "<first word> <ending>", then "<first word> II", "III", ... then
    numbers; always at most 20 characters."""
    rng = random if rng is None else rng
    theme = theme_for(empire_name)
    pool = [n for n in EMPIRE_THEMES.get(theme, ()) if n.casefold() not in used]
    if pool:
        name = rng.choice(pool)
    else:
        stem = _stem(empire_name)
        ends = [f"{stem} {e}" for e in GENERIC_ENDINGS]
        free = [c for c in ends if c.casefold() not in used]
        if free:
            name = rng.choice(free)
        else:
            name = next(c for c in [f"{stem} {r}" for r in ROMAN] + [f"{stem} {i}" for i in range(13, 10000)]
                        if c.casefold() not in used)
    used.add(name.casefold())
    return name


def is_computer(g, e: int) -> bool:
    return 1 <= e <= len(g.players) and g.player(e).active == ROGUE


def name_computer_planets(g, rng=None, captured=()) -> list[tuple[int, str, str]]:
    """Name the worlds of computer-run empires. A world still "Not Named Yet"
    gets a name from its owner's theme; a world in `captured` (planet
    numbers conquered this turn) that a computer empire now holds is
    renamed. The owner's own database record gets the new name. Returns
    (planet number, old name, new name) for each; the caller saves."""
    captured = set(captured)
    used = taken_names(g)
    out = []
    for pno, p in enumerate(g.planets, 1):
        if not p.owner or not is_computer(g, p.owner):
            continue
        old = (p.name or "").strip()
        if old != NOT_NAMED and pno not in captured:
            continue
        name = pick_name(g.player(p.owner).name, used, rng)
        p.name = name
        g.intel_for(p.owner, pno).name = name
        out.append((pno, old, name))
    return out


def clean_name(text: str) -> str | None:
    """A player's world name, or None if it cannot be used: 1 to 20
    printable characters, not one the game uses for "no name"."""
    name = " ".join((text or "").split())
    if not name or len(name) > MAX_LEN or not name.isprintable():
        return None
    try:
        name.encode("cp437")
    except UnicodeEncodeError:
        return None
    if name.casefold() in RESERVED:
        return None
    return name


def rename(g, emp: int, pno: int, text: str) -> str | None:
    """A player renames a world they own. Returns the new name, or None if
    the world is not theirs or the name cannot be used. Caller saves."""
    name = clean_name(text)
    if name is None or not 1 <= pno <= len(g.planets) or g.planets[pno - 1].owner != emp:
        return None
    g.planets[pno - 1].name = name
    g.intel_for(emp, pno).name = name
    return name
