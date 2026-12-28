"""Stable game names, map and equipment catalog constants."""
GAME_NAME = "Phasmophobia (Manual)"
MAPS = (
    '6 Tanglewood Drive', '42 Edgefield Road', '10 Ridgeview Court', "Nell's Diner",
    'Grafton Farmhouse', '13 Willow Street', 'Point Hope Restricted', 'Prison Restricted',
    'Camp Woodwind', 'Point Hope', 'Brownstone High School Restricted', 'Bleasdale Farmhouse',
    'Sunny Meadows Restricted', 'Prison', 'Maple Lodge Campsite', 'Brownstone High School',
    'Sunny Meadows',
)
SMALL_MAPS = MAPS[:9]
# These are the in-game map-size classifications. Restricted variants
# have their own size, rather than inheriting the size of the full map.
MEDIUM_MAPS = frozenset((
    "Point Hope", "Brownstone High School Restricted", "Bleasdale Farmhouse",
    "Sunny Meadows Restricted", "Prison", "Maple Lodge Campsite",
))
LARGE_MAPS = frozenset(("Brownstone High School", "Sunny Meadows"))
DIFFICULTIES = ('Amateur', 'Intermediate', 'Professional', 'Nightmare', 'Insanity')
STARTER_GEAR = (
    'EMF Reader', 'Spirit Box', 'UV Light', 'Thermometer', 'Video Camera', 'D.O.T.S. Projector',
    'Ghost Writing Book', 'Flashlight',
)
EVIDENCE_GEAR = tuple(gear for gear in STARTER_GEAR if gear != "Flashlight")
OPTIONAL_GEAR = (
    'Photo Camera', 'Sound Recorder', 'Motion Sensor', 'Sound Sensor', 'Parabolic Microphone',
    'Crucifix', 'Salt', 'Tripod', 'Head Gear', 'Firelight', 'Igniter', 'Incense', 'Sanity Medication',
    'Dowsing Rods',
)
# Covers the gear used by the current optional objective pool, including lighting
# Incense/Firelight and the possible EMF reading photo and video objectives.
OBJECTIVE_GEAR = (
    'EMF Reader', 'Video Camera', 'Photo Camera', 'Sound Recorder', 'Motion Sensor',
    'Parabolic Microphone', 'Crucifix', 'Firelight', 'Igniter', 'Incense',
)
GHOSTS = (
    'Aswang', 'Banshee', 'Dayan', 'Deildegast', 'Demon', 'Deogen', 'Gallu', 'Goryo', 'Hantu', 'Jinn',
    'Kormos', 'Mare', 'Moroi', 'Myling', 'Obake', 'Obambo', 'Oni', 'Onryo', 'Phantom', 'Poltergeist',
    'Raiju', 'Revenant', 'Shade', 'Spirit', 'Thaye', 'The Mimic', 'The Twins', 'Wraith', 'Yokai',
    'Yurei',
)
MAP_PREFIX = "Map Access - "
TROPHY_PREFIX = "Map Victory Trophy - "
GEAR_PREFIX = "Equipment Unlock - "
GOAL_NAME = "Master Investigator - Complete the selected goal"
MAP_GOAL, SOUL_GOAL = 0, 1
COIN = "Phasmocoin"
SOUL = "Soul"
PROGRESSIVE_DIFFICULTY = "Progressive Difficulty"
DIFFICULTY_UNLOCKS = len(DIFFICULTIES) - 1
SHOP_PREFIX = "Shop Purchase - "
SHOP_CATEGORY = "Phasmocoin Shop"
RNG_CATEGORIES = frozenset(("Ghost Discoveries", "Cursed Objects", "RNG Media"))
MAX_SOUL_STOCK = 2
MAX_MULTIWORLD_STOCK = 3
MULTIWORLD_PREFIX = SHOP_PREFIX + "Multiworld Offer "
