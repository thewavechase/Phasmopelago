# Developer guide — v1.9.0

This release reorganizes the implementation, not the game. The generator
continues to use Manual's world framework and Archipelago's item fill.
Do not change item/location IDs or slot-data meaning as part of a cleanup.

## Layout

| Path | Responsibility |
| --- | --- |
| `phasmophobia_manual/logic/` | Stable names, map pool, equipment, media catalog, shared requirements, goals |
| `phasmophobia_manual/shop/` | Stock selection, affordability proof and solo route, wallet/offer status |
| `phasmophobia_manual/client/` | Manual check and purchase receipt mixin, shop widget mixin |
| `phasmophobia_manual/hooks/` | Adapters called during Manual generation |
| `phasmophobia_manual/ManualClient.py` | Inherited Manual networking, UI and tracker framework |
| `phasmophobia_manual/data/` | Canonical Manual item, location, option, and region tables |
| `tests/` | Scenario fixture, option regression, native AP fill, UI/receipt tests, frozen baselines |
| `scripts/` | Standalone import adapter, protocol validation, docs sync, native harness setup, optional full generation |
| `.github/workflows/validate.yml` | Push/PR checks and optional end-to-end generator smoke test |

The old `PhasmoConfig.py` and `PhasmoShop.py` entry points re-export the
split modules for compatibility. Production code imports from the focused
modules directly. No broad rewrite of the inherited Manual framework.

## Build

Python 3.12 is the validated development version. Run from the repository root:

```sh
python -m scripts.protocol_ids
python build_media_locations.py --check
python -m scripts.sync_docs
python build_apworld.py
python -m tests.archive
```

The ID guard rejects changes to previously published IDs. New locations may be
appended without invalidating older IDs. Do not sort or remove old table entries.
The APWorld build checks the manifest and data, compiles Python, synchronizes
documentation and writes deterministic archive metadata. Never sort or
regenerate the frozen baseline to silence a test failure.

## Local tests (no Archipelago installation needed)

```sh
# Use PYTHONHASHSEED=0 for the deterministic seed baseline comparison.
PYTHONHASHSEED=0 python -m tests.seed_parity
python -m tests.options
python -m tests.client_queue
python -m tests.shop_panel
```

On Windows PowerShell set `$env:PYTHONHASHSEED = "0"` before the parity test.
The baseline captures v1.8.0 seed-plan signatures, including slot data, starting
items, classifications, shuffled item pools and fixed placements. It is not
an assertion about exact final AP multiworld placement on every AP version.
The option fixture imports the actual pure game modules and executes Manual
hook/parser functions against minimal stand-in objects. The UI tests exercise
real callbacks and shop widget construction with mock widgets; they are not
visual tests of a running Kivy client.

## Native restrictive-fill tests

The automated workflow uses Archipelago 0.6.8, commit
`54803be064fc7e80c4628777ed0b46a9390f255f`. The isolated harness copies real
`Fill.py`, `BaseClasses.py` and generic rules, with small adapters for unrelated
AP infrastructure and representative companion worlds. Use a clean AP source
checkout and a separate harness directory:

```sh
python -m pip install typing_extensions
python -m scripts.prepare_native_harness /path/to/Archipelago .native-harness
PYTHONPATH=.native-harness python -m tests.native_fill --seeds 200
PYTHONPATH=.native-harness python -m tests.native_fill --perfect --seeds 240
PYTHONPATH=.native-harness python -m tests.native_fill --perfect --multiworld --seeds 120
PYTHONPATH=.native-harness python -m tests.native_fill --default-map-wins --seeds 80
PYTHONPATH=.native-harness python -m tests.native_fill --default-map-wins --multiworld --seeds 80
```

The GitHub workflow runs these commands on pushes and pull requests and uploads
a built APWorld. To additionally test the actual APWorld zip loader and full
Generate.py with real AP dependencies, run the optional
`full_generation` workflow input, or install dependencies in a clean AP 0.6.8
source checkout and run `python -m scripts.full_generation_smoke /path/to/Archipelago`.
That optional integration smoke job was not run locally for this release.
Live gameplay and an actual Manual client connection remain important tests.

## Documentation and releases

`RULES.md` is the source for both bundled Manual documentation pages. Update
the README for user-facing summaries and the changelog for release changes.
Build, validate, and playtest a release before publishing.
Keep one active development tree in Git and immutable versioned release
archives; earlier scratch snapshots are retained for comparison.

## Future client (2.0)

The generation logic should remain independent from UI work. A separate
desktop or local-web client can reuse shared goal, inventory, access-rule,
and wallet functions and communicate with the AP server using the existing
network protocol. Keep the current Manual client available as a fallback.
Avoid reimplementing the server-side randomizer or auto-claiming game checks.
