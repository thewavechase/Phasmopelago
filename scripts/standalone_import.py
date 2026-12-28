"""Load pure APWorld submodules without executing ManualWorld registration.

Tests and the media-data builder may use this in standalone Python processes.
Production imports always use the real APWorld package.
"""
import importlib
import sys
from pathlib import Path
from types import ModuleType

PACKAGE = Path(__file__).resolve().parents[1] / "phasmophobia_manual"

def load_pure_module(name):
    if "phasmophobia_manual" not in sys.modules:
        package = ModuleType("phasmophobia_manual")
        package.__path__ = [str(PACKAGE)]
        sys.modules[package.__name__] = package
    return importlib.import_module("phasmophobia_manual." + name)

def public_exports(name):
    """Compatibility names for the existing isolated Manual hook fixture."""
    return {k: v for k, v in vars(load_pure_module(name)).items() if not k.startswith("_")}
