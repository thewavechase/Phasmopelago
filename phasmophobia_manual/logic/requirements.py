"""Shared location requirement helpers for the client and generation planner.

Manual still owns the general expression evaluator. This world uses simple
AND expressions; the client rejects anything outside that supported grammar.
The planner only extracts names, just as it did in v1.8.0.
"""
import re
from .constants import (
    MAP_PREFIX, GEAR_PREFIX, STARTER_GEAR, OPTIONAL_GEAR, OBJECTIVE_GEAR,
    PROGRESSIVE_DIFFICULTY,
)

_TERM = re.compile(r"\|([^|]+)\|")

def requirement_terms(expression):
    return _TERM.findall(expression)

def requirement_names(expression):
    return {term.split(":")[0] for term in requirement_terms(expression)}

def randomized_gear_for_mode(mode):
    return () if mode == 0 else OPTIONAL_GEAR if mode == 1 else STARTER_GEAR + OPTIONAL_GEAR

def randomized_gear(options):
    return randomized_gear_for_mode(options.equipment_randomization.value)

def perfect_victory_gear(gear_mode):
    """Require the same gear as the ordinary Perfect Investigation check."""
    randomized = randomized_gear_for_mode(gear_mode)
    return tuple(GEAR_PREFIX + g for g in OBJECTIVE_GEAR if g in randomized)

def victory_requirements(gear_mode, difficulty, progressive, perfect):
    """Additional trophy gates (the map-access rule remains separate)."""
    return (difficulty if progressive else 0,
            perfect_victory_gear(gear_mode) if perfect else ())

def actual_location_accessible(location, slot, counts):
    """Client-side evaluation of this world's simple AND rules with real items.
    Does not claim contracts automatically. Reject unfamiliar expressions.
    """
    if not slot or "phasmo_map_pool" not in slot:
        return False
    region = location.get("region")
    pool = slot["phasmo_map_pool"]
    if region in pool and not counts.get(MAP_PREFIX + region, 0):
        return False
    req = location.get("requires")
    if not isinstance(req, str) or not req:
        return False
    terms = requirement_terms(req)
    if not terms or _TERM.sub("", req).replace("AND", "").strip():
        return False
    gear_mode = slot.get("equipment_randomization")
    if "Victory Contracts" in location.get("category", []):
        level, gear = victory_requirements(
            gear_mode, slot.get("victory_difficulty", 0),
            slot.get("progressive_difficulty"), slot.get("victory_perfect_investigation"),
        )
        if counts.get(PROGRESSIVE_DIFFICULTY, 0) < level or any(not counts.get(name, 0) for name in gear):
            return False
    for term in terms:
        name = term.split(":")[0]
        if name == "@Map Access":
            if not any(counts.get(MAP_PREFIX+m,0) for m in pool):
                return False
        elif name.startswith(MAP_PREFIX):
            if name[len(MAP_PREFIX):] not in pool or not counts.get(name,0):
                return False
        elif name.startswith(GEAR_PREFIX):
            if gear_mode == 0 or (gear_mode == 1 and name[len(GEAR_PREFIX):] in STARTER_GEAR):
                continue
            if not counts.get(name,0):
                return False
        else:
            return False
    return True
