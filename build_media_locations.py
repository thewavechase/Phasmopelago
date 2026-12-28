"""Append the catalog's new static location records without changing older IDs."""
from pathlib import Path
import json
import argparse
from scripts.standalone_import import load_pure_module
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check",action="store_true",help="Validate without changing the ID table")
args=parser.parse_args()
root=Path(__file__).resolve().parent
media = load_pure_module('logic.media')
path=root/'phasmophobia_manual'/'data'/'locations.json'
data=json.loads(path.read_text())
existing={row['name']:row for row in data['data']}
added=0
for loc in media.media_locations():
    if loc['name'] in existing:
        assert existing[loc['name']]==loc, f"Conflicting prior record {loc['name']}"
    else:
        data['data'].append(loc)
        existing[loc['name']]=loc
        added+=1
if args.check and added:
    raise SystemExit(f'{added} catalog locations missing from the ID table')
if not args.check:
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
print(f'Added {added} candidate locations; {len(existing)} total static location IDs.')
