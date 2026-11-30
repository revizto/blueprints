"""Check package integrity and synthetic examples without changing user files."""
import sys
sys.dont_write_bytecode = True

import hashlib
import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "MANIFEST.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"Missing or invalid package file: {name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Package file has changed: {name}")

    import converter as c
    schema = json.loads((root / "exchange.schema.json").read_text(encoding="utf-8"))
    if schema != c.SCHEMA:
        raise ValueError("The supplied JSON schema does not match the converter")
    for kind, stem in (("searchSets", "search-sets"), ("searchSets", "search-sets-linked"),
                       ("clashTests", "clash-tests"), ("appearanceTemplates", "appearance-templates")):
        document = json.loads((root / "examples" / (stem + ".json")).read_text(encoding="utf-8"))
        binary = (root / "examples" / (stem + c.FORMATS[kind][2])).read_bytes()
        if c.decode_bytes(binary, kind) != document:
            raise ValueError(f"Example does not match its JSON: {stem}")
        if c.decode_bytes(c.encode_document(document), kind) != document:
            raise ValueError(f"Example conversion failed: {stem}")
    print(f"Package check passed. Schema {c.SCHEMA_VERSION}; four synthetic example pairs verified.")
    print("Application imports and project reference resolution still need your test.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Check failed: {error}", file=sys.stderr)
        sys.exit(1)
