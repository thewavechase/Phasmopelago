"""Synchronize the two Manual documentation pages from the canonical rules."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def sync_docs(check=False):
    canonical = (ROOT / "RULES.md").read_bytes()
    for name in ("en_Phasmophobia (Manual).md", "setup_en.md"):
        dest = ROOT / "phasmophobia_manual" / "docs" / name
        if dest.read_bytes() != canonical:
            if check:
                raise SystemExit(f"Documentation out of sync: {name}")
            dest.write_bytes(canonical)
    print("Manual documentation synchronized.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    sync_docs(parser.parse_args().check)
