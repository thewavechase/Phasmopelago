"""Prepare an isolated harness using real Archipelago core files.

Pass a checkout of Archipelago 0.6.8 (or another deliberately selected version).
Only Fill.py, BaseClasses.py and generic Rules.py are copied. Tiny adapters
replace unrelated world loading and option classes; this is a restrictive-fill
test environment, not an installation of the full Archipelago launcher.
"""
from pathlib import Path
import argparse
import shutil

ADAPTERS = {
    "Utils.py": """from functools import lru_cache
from itertools import chain

def cache_self1(f): return lru_cache(None)(f)

class RepeatableChain:
    def __init__(self, items): self.items = items
    def __iter__(self): return chain.from_iterable(self.items)

def deprecate(*args, **kwargs): pass
def get_file_safe_name(name): return name
""",
    "Options.py": 'class Accessibility:\n    option_minimal = "minimal"\n',
    "NetUtils.py": "class SlotType:\n    player = 1\n    group = 2\n",
    "worlds/__init__.py": "",
    "worlds/generic/__init__.py": "",
    "worlds/AutoWorld.py": """def call_all(multiworld, method, *args):
    for world in multiworld.worlds.values():
        getattr(world, method)(*args)
""",
}
CORE = ("Fill.py", "BaseClasses.py", "worlds/generic/Rules.py")

def prepare(source, destination):
    source, destination = source.resolve(), destination.resolve()
    if source == destination or source in destination.parents:
        raise SystemExit("Use a separate directory outside the Archipelago checkout.")
    if (destination / ".git").exists():
        raise SystemExit("Refusing to write adapters inside a Git repository.")
    destination.mkdir(parents=True, exist_ok=True)
    # Refuse to overwrite a real installation; this directory is harness-only.
    marker = destination / ".phasmo-native-harness"
    if any(destination.iterdir()) and not marker.is_file():
        raise SystemExit("Destination must be empty or an existing Phasmophobia harness.")
    for filename in CORE:
        src = source / filename
        if not src.is_file():
            raise SystemExit(f"Missing Archipelago source file: {src}")
        dest = destination / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    for filename, content in ADAPTERS.items():
        dest = destination / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content)
    marker.write_text(str(source) + "\n")
    print(f"Native core harness ready: {destination}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ap_source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    prepare(args.ap_source, args.destination)
