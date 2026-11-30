Subject: Try the Revizto JSON Converter Blueprint

Hello,

We have prepared an experimental converter for Revizto Search Sets, Clash Tests,
and Appearance Templates. It converts exported files to readable JSON and back,
so you can inspect settings, edit templates, or try generating them with AI tools.
We would like to learn whether this workflow is useful for your team and which
parts need improvement.

The Revizto JSON Converter Blueprint is available as files in the
[Revizto Blueprints repository](https://github.com/revizto/blueprints/tree/main/plugins/revizto-json-converter).
It contains the Python converter, setup instructions, synthetic examples,
a package check, and a short feedback form. It contains no customer
project exports. Version 0.1.0 uses JSON schema version 14 and targets the file
formats reviewed for Revizto Windows build 5.18.0.64503; it is not a supported
public API.

Please involve your IT/security team if approval is required to run Python scripts
or install packages. You will need Python 3.10 or later and two direct dependencies:
protobuf 6.33.5 to read/write the exported binary files, and jsonschema 4.25.1 to
validate JSON before encoding. The README lists their indirect dependencies and
purposes. For a fixed set matching our Windows Python 3.12 checks, we also include
requirements-tested.txt; that package set requires Python 3.11 or later. Dependencies
are not bundled or installed automatically, and IT can provide an approved internal
or offline installation method.

Conversion runs locally. The converter does not require Revizto cloud credentials
or upload your files. Dependency installation may require network access. If you
choose to use an external AI service, please follow your organization's rules for
sharing project data; the converter does not anonymize exports.

Once approved, follow the README to run the package check, then try a small export
that you understand. Change one setting, encode it, import into a test project or
test area, and compare the settings and selected objects with your intention.
Please retain your original files.

The included LIMITS.md lists validation rules, automatic transformations and
checks that still require the application or project. Please read it before
building larger files with the JSON format.

We would appreciate feedback on setup, readability, validation errors, successful
imports, unexpected selections, and missing capabilities. The included FEEDBACK.md
form provides a suggested structure. Please share only anonymized examples or
screenshots that you are permitted to send.

Please read the accompanying LICENSE and TERMS.md before using the Blueprint.
Thank you for helping us evaluate this experimental tool.
