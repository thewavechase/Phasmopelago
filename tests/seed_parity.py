"""Compare seed outcomes with the v1.8.0 maintenance baseline."""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests.options import config

def cases():
    for seed in range(16):
        yield seed, {"maps_required": 6, "progressive_difficulty": False}, 1 + seed % 5, seed % 4 == 0
    for seed in range(16, 80):
        r = random.Random(seed)
        values = dict(
            victory_goal=r.randrange(2), victory_difficulty=r.randrange(5),
            victory_perfect_investigation=r.randrange(2), progressive_difficulty=r.randrange(2),
            start_with_media_equipment=r.randrange(2), starting_optional_equipment=r.randrange(15),
            equipment_randomization=r.randrange(3), starting_map=r.randrange(3),
            starting_map_count=r.randrange(1, 6), map_pool_size=r.randrange(1, 18),
            restricted_maps=r.randrange(2), maps_required=r.randrange(1, 18),
            souls_required=r.randrange(1, 51), extra_souls=r.randrange(51),
            shop_enabled=r.randrange(2), shop_multiworld_slots=r.randrange(4),
            perfect_investigation_checks=r.randrange(2), optional_objective_checks=r.randrange(2),
            media_checks=r.randrange(2), media_coop_checks=r.randrange(2),
            cursed_object_checks=r.randrange(2), ghost_discovery_checks=r.randrange(2),
        )
        yield seed, values, 1 + seed % 5, seed % 4 == 0

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def calculate():
    rows = {}
    for seed, values, players, fallback in cases():
        world, mw, result = config(values, seed=seed, players=players, fallback=fallback, return_fixture=True)
        assert result["slot"].pop("exclude_large_maps") is False
        assert result["slot"].pop("exclude_medium_maps") is False
        # Include generated slot data, item classifications, and all fixed
        # placements and randomized pool order, not just the victory target.
        def item(i):
            return (i.name, i.player, i.classification, i.advancement, getattr(i,'useful',False))
        data = dict(result=result, starts=[item(i) for i in mw.started],
                    pool=[item(i) for i in mw.itempool],
                    placements=[(n,item(l.item)) for n,l in mw.locs.items() if l.item])
        rows[str(seed)] = digest(data)
    return rows

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--capture-baseline', action='store_true',
                   help='Maintainer only: capture from the original release, never during ordinary validation.')
    args = p.parse_args()
    file = ROOT / 'tests/fixtures/seed_baseline_v1.8.0.json'
    current = calculate()
    if args.capture_baseline:
        file.write_text(json.dumps(current, indent=2) + "\n")
    else:
        baseline = json.loads(file.read_text())
        bad = [seed for seed in baseline if baseline[seed] != current.get(seed)]
        if bad or baseline.keys() != current.keys():
            raise SystemExit(f"Seed parity failed: {bad}")
        print(f"{len(current)} seed plans, slot data, item pools and placements match v1.8.0 exactly.")
