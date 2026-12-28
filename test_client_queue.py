"""Compatibility entry point; implementation lives in tests/client_queue.py."""
if __name__ == "__main__":
    import runpy
    runpy.run_module("tests.client_queue", run_name="__main__")
else:
    from tests.client_queue import *
