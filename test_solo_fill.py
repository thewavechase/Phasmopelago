"""Compatibility entry point; implementation lives in tests/native_fill.py."""
if __name__ == "__main__":
    import runpy
    runpy.run_module("tests.native_fill", run_name="__main__")
else:
    from tests.native_fill import *
