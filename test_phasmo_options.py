"""Compatibility entry point; implementation lives in tests/options.py."""
if __name__ == "__main__":
    import runpy
    runpy.run_module("tests.options", run_name="__main__")
else:
    from tests.options import *
