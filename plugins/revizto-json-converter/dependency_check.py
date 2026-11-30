"""Report startup requirements before loading the binary converter."""
import importlib
from pathlib import Path
import sys


def require_dependencies():
    checks = (("protobuf", "google.protobuf.descriptor_pb2", None),
              ("protobuf", "google.protobuf.message_factory", "GetMessageClass"),
              ("jsonschema", "jsonschema", "Draft202012Validator"))
    problems = {}
    for package, module, attribute in checks:
        if package in problems:
            continue
        try:
            loaded = importlib.import_module(module)
            if attribute and not hasattr(loaded, attribute):
                problems[package] = "the installed version lacks a required feature"
        except ImportError as error:
            # A missing transitive dependency also means the parent package
            # cannot run. Report it without installing anything automatically.
            problems[package] = str(error)
    if problems:
        print("Error: required Python dependencies are missing or incomplete.", file=sys.stderr)
        for package, reason in problems.items():
            print(f"  {package}: {reason}", file=sys.stderr)
        requirements = Path(__file__).resolve().with_name("requirements.txt")
        print("Install the dependencies in the same Python environment:", file=sys.stderr)
        print(f'  python -m pip install -r "{requirements}"', file=sys.stderr)
        print(f"Python in use: {sys.executable}", file=sys.stderr)
        print("If installation needs approval, ask your IT/security team first.", file=sys.stderr)
        raise SystemExit(2)
