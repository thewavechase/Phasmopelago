"""Catalog and seed-specific media roll selection."""
from .constants import MAPS, MAP_PREFIX, GEAR_PREFIX
from .maps import enabled_maps

# Seed-randomized media tasks. Entries list suffix, extra tools, whether a
# particular ghost/possession/rare behavior or map prop may be required,
# optional map allowlist, and whether a teammate must be present.
# Sources: https://phasmophobia.wattle.wiki/wiki/Media
# https://phasmophobia.wattle.wiki/wiki/Fire_Source
# https://phasmophobia.wattle.wiki/wiki/Toy
# Use conservative map allowlists for physical props until more maps are
# verified. Seasonal and custom-mode-only media are not legal contracts.
HOUSES = ("6 Tanglewood Drive", "42 Edgefield Road", "10 Ridgeview Court", "13 Willow Street")
RADIO_MAPS = ("42 Edgefield Road",)
ROCKING_MAPS = ("Bleasdale Farmhouse", "Maple Lodge Campsite")
FIRE_SOURCE_MAPS = ("42 Edgefield Road", "Camp Woodwind", "Point Hope")
TOY_MAPS = ("6 Tanglewood Drive", "42 Edgefield Road", "10 Ridgeview Court", "Bleasdale Farmhouse",
            "Camp Woodwind", "Maple Lodge Campsite", "Sunny Meadows")
MEDIA_TOOLS = {"photo": "Photo Camera", "video": "Video Camera", "sound": "Sound Recorder"}
LEGACY_MEDIA = ("Photograph the ghost", "Capture 3 unique videos", "Record 2 unique sounds")

def media(suffix, extra=(), rng=False, maps=None, coop=False):
    return dict(suffix=suffix, extra=extra, rng=rng, maps=maps, coop=coop)

MEDIA_CATALOG = {
    "photo": (
        media("Photograph the ghost"),
        media("Photograph shadow ghost", rng=True),
        media("Photograph translucent ghost", rng=True),
        media("Photograph mist form", rng=True),
        media("Photograph D.O.T.S. ghost", ("D.O.T.S. Projector",), True),
        media("Photograph bone"),
        media("Photograph burned crucifix", ("Crucifix",)),
        media("Photograph dead body", rng=True, coop=True),
        media("Photograph dirty water", rng=True, maps=HOUSES),
        media("Photograph EMF reading", ("EMF Reader",)),
        media("Photograph EMF Level 5", ("EMF Reader",), True),
        media("Photograph Obake fingerprint", ("UV Light",), True),
        media("Photograph UV fingerprint", ("UV Light",), True),
        media("Photograph UV footprint", ("UV Light", "Salt"), True),
        media("Photograph freezing temperatures", ("Thermometer",), True),
        media("Photograph ghost writing", ("Ghost Writing Book",), True),
        media("Photograph levitating object", rng=True),
        *(media("Photograph " + obj, rng=True) for obj in (
            "Haunted Mirror", "Monkey Paw", "Music Box", "Ouija Board", "Summoning Circle", "Tarot Cards", "Voodoo Doll")),
    ),
    "video": (
        media("Capture ghost shapeshift", rng=True),
        media("Capture hunting ghost"),
        media("Capture ghost"),
        media("Capture shadow ghost", rng=True),
        media("Capture translucent ghost", rng=True),
        media("Capture mist form", rng=True),
        media("Capture D.O.T.S. ghost", ("D.O.T.S. Projector",), True),
        media("Capture burning crucifix", ("Crucifix",)),
        media("Capture wall crucifix", rng=True, maps=("Sunny Meadows", "Sunny Meadows Restricted")),
        media("Capture dead body", rng=True, coop=True),
        media("Capture disturbed salt", ("Salt",), True),
        media("Capture door movement"),
        media("Capture fire extinguished", ("Firelight", "Igniter")),
        media("Capture fire interaction", rng=True, maps=FIRE_SOURCE_MAPS),
        media("Capture ghost writing", ("Ghost Writing Book",), True),
        media("Capture ghost orbs", rng=True),
        media("Capture interaction"),
        media("Capture light flickering"),
        media("Capture light exploding", rng=True),
        media("Capture light switched", rng=True),
        media("Capture fuse box interaction", rng=True),
        media("Capture motion sensed", ("Motion Sensor",)),
        media("Capture thrown object"),
        media("Capture distorted music", rng=True, maps=RADIO_MAPS),
        media("Capture rocking chair", rng=True, maps=ROCKING_MAPS),
        media("Capture shower turned on", rng=True, maps=HOUSES),
        media("Capture Ouija Board response", rng=True),
    ),
    "sound": (
        media("Record paranormal scream", rng=True),
        media("Record paranormal breathing", ("Spirit Box",), True),
        media("Record hunting ghost"),
        media("Record mist form", rng=True),
        media("Record ghost event"),
        media("Record burning crucifix", ("Crucifix",)),
        media("Record EMF Level 5", ("EMF Reader",), True),
        media("Record fire extinguished", ("Firelight", "Igniter")),
        media("Record ghost writing", ("Ghost Writing Book",), True),
        media("Record paranormal groaning", rng=True),
        media("Record paranormal laughing", rng=True),
        media("Record paranormal talking", rng=True),
        media("Record paranormal whisper", rng=True),
        media("Record possessed toy", rng=True, maps=TOY_MAPS),
        media("Record distorted music", rng=True, maps=RADIO_MAPS),
        media("Record Spirit Box response", ("Spirit Box",), True),
        media("Record Music Box", rng=True),
        media("Record Ouija Board response", rng=True),
    ),
}

def media_candidates(map_name, kind, coop=False):
    return [entry for entry in MEDIA_CATALOG[kind]
            if (entry["maps"] is None or map_name in entry["maps"])
            and (coop or not entry["coop"])]

def media_location_name(map_name, entry):
    return map_name + " - " + entry["suffix"]

def media_locations():
    """Every possible static AP location; only three per selected map enabled."""
    for map_name in MAPS:
        for kind, base in MEDIA_TOOLS.items():
            for entry in media_candidates(map_name, kind, coop=True):
                equipment = dict.fromkeys((base,) + entry["extra"])
                requirements = [f"|{MAP_PREFIX}{map_name}|"] + [
                    f"|{GEAR_PREFIX}{gear}:all|" for gear in equipment]
                categories = ["Media"]
                if entry["rng"]:
                    categories.append("RNG Media")
                yield dict(name=media_location_name(map_name, entry), region=map_name,
                           category=categories, requires=" AND ".join(requirements))

def choose_media(world, previous=None):
    """Roll one per type per map, preserve exact choices for tracker replays."""
    previous = previous or {}
    world.phasmo_media_version = 1
    world.phasmo_media_rolls = set()
    if not world.options.media_checks.value:
        return
    if previous and previous.get("phasmo_media_version", 0) == 0:
        world.phasmo_media_version = 0
        world.phasmo_media_rolls.update(m+" - "+suffix for m in enabled_maps(world) for suffix in LEGACY_MEDIA)
        return
    coop = bool(world.options.media_coop_checks.value)
    saved = set(previous.get("phasmo_media_rolls", ()))
    valid = set()
    chosen = set()
    for map_name in enabled_maps(world):
        pools = [media_candidates(map_name, kind, coop) for kind in MEDIA_TOOLS]
        for pool in pools:
            valid.update(media_location_name(map_name, entry) for entry in pool)
        if previous:
            for pool in pools:
                matches = saved & {media_location_name(map_name, entry) for entry in pool}
                if len(matches) != 1:
                    raise RuntimeError("Saved seed has invalid media rolls for "+map_name)
                chosen.update(matches)
        else:
            # Favor achievable checks without eliminating the rare ones. If
            # all three are RNG-gated, reroll one category from common media.
            rolls = [world.random.choices(pool, weights=[1 if e["rng"] else 3 for e in pool], k=1)[0] for pool in pools]
            if all(entry["rng"] for entry in rolls):
                index = world.random.randrange(len(pools))
                rolls[index] = world.random.choice([e for e in pools[index] if not e["rng"]])
            chosen.update(media_location_name(map_name, entry) for entry in rolls)
    if previous and (saved != chosen or not saved <= valid):
        raise RuntimeError("Saved seed media rolls do not match the configured maps.")
    world.phasmo_media_rolls = chosen
