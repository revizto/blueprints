# Revizto JSON Converter Blueprint

Convert exported Revizto Search Sets, Clash Tests, and Appearance Templates to
readable JSON and back. Inspect settings, edit or generate templates, and build
your own workflows, including with AI tools.

This Blueprint is a standalone Python command-line tool. It runs locally without
Claude, an AI subscription, a Revizto MCP connector, or cloud credentials.

**Status:** experimental, `0.1.0`. See [CHANGELOG.md](CHANGELOG.md) for version
history and [LIMITS.md](LIMITS.md) for validation rules and constraints.

[Download converter 0.1.0 (ZIP)](https://github.com/revizto/blueprints/releases/download/revizto-json-converter-v0.1.0/revizto-json-converter-0.1.0.zip)
or read the [release notes](https://github.com/revizto/blueprints/releases/tag/revizto-json-converter-v0.1.0).
The ZIP includes the converter, schemas, examples, instructions and legal files.
Python and dependencies must be installed separately as described below.

| Export | Extension | Conversion |
| --- | --- | --- |
| Search Sets | `.vimsst` | Revizto file ↔ readable JSON |
| Clash Tests | `.vimctst` | Revizto file ↔ readable JSON |
| Appearance Templates | `.aptmpl` | Revizto file ↔ readable JSON |

The converter uses JSON schema version 14 and targets the file formats reviewed for
Revizto Windows build 5.18.0.64503. Other builds have not been comprehensively
tested. This experimental Blueprint is not a supported public Revizto API.

## Install and check

First read the [licence](LICENSE), [notice](NOTICE) and [repository terms](TERMS.md). Install
Python 3.10 or later through your organization's approved process. Conversion
was tested on Windows with Python 3.12.

Download the converter ZIP linked above and extract it. Open a terminal in the
extracted `revizto-json-converter` folder. Alternatively, clone or download the
[Revizto Blueprints repository](https://github.com/revizto/blueprints) and open a
terminal in `plugins/revizto-json-converter/`. No build step is needed.

From the converter folder, run:

```powershell
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell, or
`source .venv/bin/activate` in a POSIX shell. If your organization restricts
activation, use `.venv\Scripts\python.exe` (Windows) or `.venv/bin/python`
in place of `python` in the commands below.

Then install dependencies and verify the supplied files:

```powershell
python -m pip install -r requirements.txt
python -B check_bundle.py
```

The check verifies the packaged files and converts the synthetic examples in
both directions. It does not open Revizto or test an import into your project.
It also checks empty exports in each supported format.
Run it before changing the supplied files or saving a different unit preference.
`MANIFEST.json` lists the release file hashes; it is an integrity check, not a
publisher signature. Keep the whole converter folder together because the
scripts load the adjacent schema, profile, and settings files.
Conversion runs locally and does not upload files. Installing dependencies
downloads packages from your configured Python package index.

If required dependencies are missing or incomplete, commands print their names,
an installation command, and the Python interpreter in use, then exit with code
2. Nothing is installed automatically. Run commands in a terminal so the message
remains visible; double-clicking a Python file can close its window immediately.

## Dependencies and IT review

If your organization requires approval to run Python scripts or install packages,
ask your IT/security team before installing.

The converter directly uses the following two packages, pinned in
`requirements.txt`:

| Package | Version | Purpose |
| --- | --- | --- |
| protobuf | 6.33.5 | Read and write the binary exchange messages using the bundled format schema. |
| jsonschema | 4.25.1 | Validate edited JSON against the converter's schema before encoding it. |

The JSON validator also needs the following packages. Versions below describe
the Python 3.12 environment used for our bundle tests; the basic requirements
file lets the installer resolve compatible indirect versions for your Python.

| Indirect package | Tested version | Purpose |
| --- | --- | --- |
| attrs | 26.1.0 | Define internal data structures used by the validation libraries. |
| referencing | 0.37.0 | Resolve JSON Schema references. The converter schema uses local references. |
| jsonschema-specifications | 2025.9.1 | Supply the standard JSON Schema definitions used by the validator. |
| rpds-py | 2026.9.1 | Supply data structures used by the reference library. |
| typing_extensions | 4.16.0 | Provide typing compatibility needed by referencing on Python versions below 3.13. |

`requirements-tested.txt` pins all seven packages to that tested set. It requires
Python 3.11 or later because the listed rpds-py version requires it. IT can use
this file to review a fixed dependency set and install it with:

```powershell
python -m pip install -r requirements-tested.txt
```

For Python 3.10, use `requirements.txt` with an IT-approved compatible dependency
resolution. The bundle contains no dependency wheels or Python installer. IT can
provide approved packages through an internal package index or a prepared wheel
folder. For an offline installation from such a folder, use:

```powershell
python -m pip install --no-index --find-links approved-wheels -r requirements-tested.txt
```

The tool also uses Python's standard library for file access, JSON, compression,
hashes, identifiers, timestamps, and command-line arguments. No separate install
is needed for those modules. Some package distributions contain native binary
components, so IT should review the packages for the chosen operating system and
Python version as well as the supplied scripts.

The runtime works with explicitly selected local files, reads the bundled schema
and preferences, and writes requested output files. It does not use a Revizto
login, ask for cloud credentials, or upload your files. Package installation may
require network access, depending on the installation method approved by IT.
The package check does not audit dependency vulnerabilities, licences, or
organizational policy compliance.

## Try your own export

Start with a small export that you understand, and keep the original file.
Store your exports and generated output in `user-data/` (create it first),
which this Blueprint excludes from Git. Open a terminal in the converter folder.
The following commands illustrate a Search Set export:

```powershell
python decode.py user-data/my-sets.vimsst user-data/my-sets.json
python converter.py validate user-data/my-sets.json
python encode.py user-data/my-sets.json user-data/changed-sets.vimsst
```

Edit one setting in `user-data/my-sets.json` before encoding it. Import the new file into
a test project or a suitable test area and compare the result with the original.
Check the settings and selected objects, including the selection count.
Use the same commands for `.vimctst` and `.aptmpl`, keeping the corresponding
extension when encoding. Output files must have new names; existing files are
not overwritten.

You can also inspect `examples/`. Every supplied example is synthetic. Its
Walls/Doors property values and Search Set links are illustrative and may not
resolve in your project. None of the examples is a customer export.

## Read the JSON

Operators and modes use names. Colors use `#RRGGBBAA`, and appearance
transparency uses percentages 25, 50, or 75. Reviewed inactive settings are
omitted and reconstructed when encoding. A conversion preserves the readable
active configuration; it is not intended to reproduce every original byte or
every dormant value.

Search Sets retain `guid` and `parentGuid` to express hierarchy and references.
Copying a set requires a new GUID and corresponding updates to internal links.
Search Set `share` is omitted and encoding writes Personal, matching ordinary
UI import. Optional `metadata` retains creation/update dates as tick strings.
If a date is omitted, encoding supplies the current date. The application may
rename imported entries and assign new identities. Check references after import.

You can supply a long property `values` list for `equals`, `contains`, `wildcard`,
`lessThan`, `lessOrEqual`, `greaterThan`, or `greaterOrEqual`. Encoding splits lists
longer than 99 into conditions of at most 99 values, joined by `or` inside brackets.
The same rule applies to embedded queries and selections. Types, nulls, matching
settings and value order are retained. Decoding the result shows the generated
groups; it does not merge them back into one list. This avoids oversized individual
comparisons but does not guarantee that any total query size will run quickly.

`notEquals` lists are also split into groups of at most 99 values. Their groups
are joined with `and` inside brackets because the property value must differ
from every excluded value.

Clash Tests and Appearance Templates omit their own disposable identities.
References to other project objects, Search Sets, stamps, or users remain
project-specific. One explicit object reference can resolve to several tree
nodes when those nodes share the same identifiers. The converter cannot check
whether a reference exists in your project.

`schemaVersion` must match the converter exactly. Old JSON layouts are rejected.
Decode the original Revizto export again with the matching bundle rather than
changing the version number by hand. Unknown file versions, enum values, flags,
and fields produce errors rather than being silently discarded.

## Encoding limits

See [LIMITS.md](LIMITS.md) for the complete list of validation rules, automatic
transformations, error remedies and checks that require the application/project.

Encoding also checks numeric storage limits. A number that is too large for its
stored field, or a nonzero number that would become zero in a 32-bit field,
produces an error with the field path. Small rounding differences are normal.
Clash Test `defaultZoomFactor` must be between 0 and 1 inclusive. Use `0.5` for
the midpoint, not `50`. A decoder can show an out-of-range original value, but
you must correct it before encoding. The `validate` command checks encoding
limits as well as the JSON schema.

## Units

The decoder defaults to metres for the reviewed Clash Test measurements.
Change and save the preference with:

```powershell
python decode.py set-units mm
python decode.py show-units
```

Accepted units are `m`, `mm`, and `ft`. If `decoder-settings.json` is absent,
metres are used. Encoding reads the units written in the JSON. Search property
filter values, raw coordinates, Section Box geometry, and unreviewed offsets
retain their stored numeric values; the preference does not convert them.

## Report a problem

Report problems through [GitHub Issues](https://github.com/revizto/blueprints/issues).
Include the Revizto build, operating system, Python version, Blueprint/schema
version, command and full error message. Describe the expected and actual result,
including import results and selected-object counts if relevant.
GitHub Issues are public; share only information that you are permitted to publish.
An error message and a small anonymized example are more useful than a large
project export. Before sharing a file or sending it to an external AI tool,
check it for project names, email addresses, references, and other project data.
The converter does not anonymize your exports.

The Python files are provided so you can inspect and adapt the converter's
logic. `profile.pb` is the binary-format schema required to read and write the
files. It contains format message and field definitions, not application source
methods. The bundle contains no original application source files.

## Files

| File | Purpose |
| --- | --- |
| `decode.py` / `encode.py` | Convert an export to JSON / convert JSON to an export. |
| `converter.py` / `semantic_*.py` | Conversion and validation logic you can inspect and adapt. |
| `exchange.schema.json` | Readable JSON structure and allowed values. |
| `profile.pb` / `profile.json` | Binary-format definitions and readable value mappings. |
| `decoder-settings.json` | Saved output-unit preference. |
| `requirements*.txt` | Direct dependencies and the separately pinned tested set. |
| `check_bundle.py` / `MANIFEST.json` | Release file hashes and synthetic roundtrip checks. |
| `examples/` | Four synthetic JSON/native example pairs. |
| `LIMITS.md` | Validation rules, automatic transformations and project-dependent checks. |

## Licence and terms

This item is licensed under the [Apache License, Version 2.0](LICENSE), except
for Revizto's names, logos, trademarks, service marks and other brand assets
(the Excluded Materials, Section 5 of the Terms) and the third-party components
listed in [NOTICE](NOTICE), which keep their own licences. Its use is subject to
the [Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November 2026](TERMS.md).
The local `LICENSE`, `NOTICE` and `TERMS.md` are identical copies of the repository
files, included so the legal information accompanies a separately shared folder.
They do not introduce different terms for this Blueprint.
The converter contains no vendored dependency packages; the dependencies you
install retain their own licences.
