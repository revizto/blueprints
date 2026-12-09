"""Check this folder is complete and unchanged, then run the tests. Changes nothing in your user-data folder.

    python check_bundle.py
"""
import sys
sys.dont_write_bytecode = True

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError("Missing or invalid file: %s" % name)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("File has changed: %s" % name)

    with tempfile.TemporaryDirectory(prefix="revizto-api-examples-check-") as scratch:   # removed again when the check ends
        os.environ["REVIZTO_API_EXAMPLES_DATA"] = scratch   # the tests never touch your saved connections
        sys.path.insert(0, str(ROOT))
        from core import VERSION
        if VERSION != manifest["version"]:
            raise ValueError("Version mismatch: core/__init__.py says %s, MANIFEST.json says %s" % (VERSION, manifest["version"]))

        result = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.discover(str(ROOT / "tests")))
        if not result.wasSuccessful():
            raise ValueError("Tests failed")
        print("Check passed. %d files verified, version %s, %d tests." % (len(manifest["files"]), VERSION, result.testsRun))
        print("Signing in to Revizto still needs your own custom app: see README.md.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Check failed: %s" % error, file=sys.stderr)
        sys.exit(1)
