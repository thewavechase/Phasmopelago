"""Check package contents, manifest, nested imports and reproducible output."""
import hashlib
import json
import importlib
import sys
from types import ModuleType
from pathlib import Path
from zipfile import ZipFile
from zipimport import zipimporter
from build_apworld import main

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "phasmophobia_manual.apworld"
before = hashlib.sha256(FILE.read_bytes()).hexdigest()
main()
after = hashlib.sha256(FILE.read_bytes()).hexdigest()
assert before == after, "Build output not reproducible"
with ZipFile(FILE) as archive:
    assert archive.testzip() is None
    manifest = json.loads(archive.read("phasmophobia_manual/archipelago.json"))
    assert manifest["game"] == "Phasmophobia (Manual)"
    assert manifest["compatible_version"] == 7
    assert manifest["world_version"] == "2.0.2"
    assert not any(n.startswith("phasmophobia_manual/journal/") for n in archive.namelist())
    for name in ("logic", "shop", "client"):
        assert f"phasmophobia_manual/{name}/__init__.py" in archive.namelist()
assert zipimporter(str(FILE)).find_spec("phasmophobia_manual")
for package, module in (("logic", "requirements"), ("shop", "stock"), ("client", "session")):
    assert zipimporter(str(FILE) + "/phasmophobia_manual/" + package).find_spec(module)
package = ModuleType("phasmophobia_manual")
package.__path__ = [str(FILE) + "/phasmophobia_manual"]
sys.modules[package.__name__] = package
rules = importlib.import_module("phasmophobia_manual.logic.requirements")
stock = importlib.import_module("phasmophobia_manual.shop.stock")
client = importlib.import_module("phasmophobia_manual.client.session")
assert len(rules.perfect_victory_gear(1)) > 0
assert callable(stock.choose_shop) and callable(client.PhasmoSessionMixin.phasmo_buy)
print("Verified reproducible APWorld, version manifest and real nested zip imports.")
