"""Load the very same catalog and option schema used by the APWorld."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(name):
    return json.loads((ROOT / 'data' / (name + '.json')).read_text(encoding='utf-8'))

def named_records(kind):
    counter = read('game').get('starting_index', 1)
    result = {}
    for row in read(kind)['data']:
        counter = row.get('id', counter)
        result[row['name']] = {**row, 'id': counter}
        counter += 1
    return result

LOCATIONS = named_records('locations')
ITEMS = named_records('items')
ITEM_IDS = {name: row['id'] for name, row in ITEMS.items()}
LOCATION_IDS = {name: row['id'] for name, row in LOCATIONS.items()}
LOCATION_NAMES = {v: k for k, v in LOCATION_IDS.items()}
OPTIONS = read('options')['user']
