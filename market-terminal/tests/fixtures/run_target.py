"""A module for tests/test_run.py to run through app.run."""
import sys

mode = sys.argv[1] if len(sys.argv) > 1 else "ok"
if mode == "raise":
    raise RuntimeError("source returned nothing")
if mode == "exit3":
    sys.exit(3)
if mode == "exit0":
    sys.exit(0)
print("ran with", sys.argv[1:])
