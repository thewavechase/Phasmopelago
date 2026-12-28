"""Release guard for the append-only Archipelago item and location IDs."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "tests/fixtures/protocol_ids_v1.8.0.json"

def protocol_ids(package):
    data = package / "data"
    game = json.loads((data / "game.json").read_text())
    result = {}
    for kind in ("items", "locations"):
        records = json.loads((data / (kind + ".json")).read_text())["data"]
        if kind == "items":
            filler = game.get("filler_item_name", "Filler")
            if filler and not any(r["name"] == filler for r in records):
                records.append({"name": filler})
        counter = int(game.get("starting_index", 1))
        names = {}
        for record in records:
            assigned = record.get("id", counter)
            if assigned < counter or record["name"] in names:
                raise ValueError(f"Invalid {kind} ID/name: {record}")
            names[record["name"]] = assigned
            counter = assigned + 1
        if kind == "locations" and not any(r.get("victory") for r in records):
            names["__Manual Game Complete__"] = counter + 1
        result[kind] = names
    return result

def validate_protocol():
    current = protocol_ids(ROOT / "phasmophobia_manual")
    expected = json.loads(BASELINE.read_text())
    for kind, names in expected.items():
        changes = [n for n, i in names.items() if current[kind].get(n) != i]
        if changes:
            raise SystemExit(f"Protocol ID changes in {kind}: {changes}")
    print("Protocol IDs verified:", *(f"{len(v)} existing {k}" for k,v in expected.items()))

if __name__ == "__main__":
    validate_protocol()
