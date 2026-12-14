"""Maintainers: build the ZIP to attach to a GitHub Release (python make_release_zip.py).

Run it from a clean, up-to-date checkout of the commit you are releasing. It checks every file against MANIFEST.json first, then writes
dist/revizto-api-examples-<version>.zip containing exactly the files MANIFEST.json lists plus MANIFEST.json, inside one folder named
revizto-api-examples, so the people who download it unzip a single ready-to-run folder. It then unzips the result into a temporary folder
and runs check_bundle.py there, so what you attach to the release is proven to work. The ZIP never holds anyone's data: the program
keeps that outside its own folder. Standard library only.
"""
import sys
sys.dont_write_bytecode = True

import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FOLDER = "revizto-api-examples"
STAMP = (2026, 1, 1, 0, 0, 0)   # a fixed time, so the same files always give the same ZIP


def main():
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    version = manifest["version"]
    problems = []
    for rel, digest in manifest["files"].items():
        p = ROOT / rel
        if not p.is_file():
            problems.append("missing: " + rel)
        elif hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            problems.append("changed since MANIFEST.json was written: " + rel)
    if problems:
        print("Not building the ZIP. Run  py make_manifest.py  and  py check_bundle.py  first.\n  " + "\n  ".join(problems))
        return 1
    out_dir = ROOT / "dist"
    out_dir.mkdir(exist_ok=True)
    target = out_dir / ("revizto-api-examples-%s.zip" % version)
    names = sorted(list(manifest["files"]) + ["MANIFEST.json"])
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in names:
            info = zipfile.ZipInfo("%s/%s" % (FOLDER, rel), STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, (ROOT / rel).read_bytes())
    print("Wrote %s (%d files, version %s)." % (target, len(names), version))
    print("Checking the ZIP: unzipping it into a temporary folder and running check_bundle.py there ...")
    with tempfile.TemporaryDirectory(prefix="revizto-api-examples-release-") as tmp:
        with zipfile.ZipFile(target) as z:
            z.extractall(tmp)
        done = subprocess.run([sys.executable, "-B", "check_bundle.py"], cwd=str(Path(tmp) / FOLDER), capture_output=True, text=True)
        if done.returncode != 0:
            target.unlink()
            print("The ZIP did not pass its own check, so it was deleted:\n" + (done.stdout + done.stderr)[-2000:])
            return 1
    print("The ZIP passed its own check.")
    print("Next: draft a GitHub Release with the tag revizto-api-examples-v%s on the merged commit and attach this file." % version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
