"""Maintainers: rewrite MANIFEST.json after changing any file here (python make_manifest.py), then run check_bundle.py.

Lists every file in this folder except MANIFEST.json itself, user-data/ (left by version 0.1.0, may hold plaintext secrets), dist/ and caches. Keep .gitignore in step with that.
"""
import sys
sys.dont_write_bytecode = True

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIP_DIRS = {"__pycache__", "user-data", "dist", ".venv", ".git"}


def main():
    sys.path.insert(0, str(ROOT))
    from core import APP_NAME, VERSION
    files = {}
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if not p.is_file() or SKIP_DIRS & set(rel.parts) or rel.name == "MANIFEST.json" or p.suffix in (".pyc", ".pyo"):
            continue
        files[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    out = {"bundle": APP_NAME, "version": VERSION, "files": files}
    (ROOT / "MANIFEST.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("MANIFEST.json written: %d files, version %s." % (len(files), VERSION))


if __name__ == "__main__":
    main()
