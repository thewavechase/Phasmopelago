"""Opt-in smoke test with an actual Archipelago 0.6.8 source installation.

Install its requirements first, build the APWorld, then pass its checkout.
This copies the archive temporarily to worlds/ so its real loader imports it.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def smoke(ap):
    ap = ap.resolve()
    if not (ap / "Generate.py").is_file():
        raise SystemExit("Expected a real Archipelago source checkout.")
    source = ROOT / "phasmophobia_manual.apworld"
    destination = ap / "worlds" / source.name
    if destination.exists() or (ap / "worlds" / "phasmophobia_manual").exists():
        raise SystemExit("A Phasmophobia world already exists in this checkout; remove it or use a clean checkout.")
    shutil.copyfile(source, destination)
    try:
        with TemporaryDirectory(prefix="phasmo-full-smoke-") as directory:
            folder = Path(directory)
            players = folder / "Players"
            out = folder / "output"
            players.mkdir()
            out.mkdir()
            template = (ROOT / "Phasmophobia_Manual.yaml").read_text()
            for seed, goal in ((1900, "map_wins"), (1901, "souls")):
                (players / "Phasmophobia.yaml").write_text(template.replace("victory_goal: map_wins", f"victory_goal: {goal}"))
                subprocess.run([
                    sys.executable, "Generate.py", "--player_files_path", str(players),
                    "--outputpath", str(out), "--seed", str(seed), "--multi", "1", "--spoiler", "2",
                ], cwd=ap, env={**os.environ, "SKIP_REQUIREMENTS_UPDATE": "1"}, check=True, timeout=300)
            output = list(out.glob("*.zip"))
            if len(output) < 2:
                raise SystemExit(f"Expected two generated seed archives, got {output}")
            print("Full Archipelago generation passed for Map Wins and Souls.")
    finally:
        destination.unlink()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ap_source", type=Path)
    smoke(parser.parse_args().ap_source)
