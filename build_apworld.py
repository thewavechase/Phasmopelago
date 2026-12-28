"""Build the self-contained APWorld archive from the open-source world package."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import json
from scripts.protocol_ids import validate_protocol
from scripts.sync_docs import sync_docs

ROOT = Path(__file__).resolve().parent
PACKAGE = ROOT / "phasmophobia_manual"
OUTPUT = ROOT / "phasmophobia_manual.apworld"

def main():
    if not (PACKAGE / "__init__.py").is_file():
        raise SystemExit("Missing source package.")
    validate_protocol()
    sync_docs()
    files = sorted(
        p for p in PACKAGE.rglob("*") if p.is_file()
        and "journal" not in p.relative_to(PACKAGE).parts
        and "__pycache__" not in p.parts and p.suffix not in {".pyc", ".pyo"}
    )
    for path in files:
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
        elif path.suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))
    with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as archive:
        for path in files:
            # Stable timestamps, file modes and ordering produce identical
            # bytes for identical source trees on the same compression runtime.
            info = ZipInfo(path.relative_to(ROOT).as_posix(), (1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    with ZipFile(OUTPUT) as archive:
        if archive.testzip() is not None:
            raise SystemExit("Archive CRC verification failed.")
        assert all(n.startswith("phasmophobia_manual/") for n in archive.namelist())
    print(f"Built {OUTPUT.name} ({OUTPUT.stat().st_size:,} bytes).")

if __name__ == "__main__":
    main()
