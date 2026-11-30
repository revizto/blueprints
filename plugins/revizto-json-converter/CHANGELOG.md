# Changelog

## 0.1.0 — 30 November 2026

- Publish the Revizto JSON Converter as an independent Blueprint with local
  Python commands for Search Sets, Clash Tests, and Appearance Templates.
- Use JSON schema version 14, named operators and modes, readable colors,
  active settings, and configurable units for reviewed Clash measurements.
- Include validation rules, automatic grouping of long Search Set value lists,
  dependency guidance, and four synthetic JSON/native example pairs.
- Include a release manifest and a check for file integrity and example
  round trips, including empty exports in all three formats. An omitted
  Search Set collection is accepted as empty during validation and encoding.
  The reviewed file-format profile targets Revizto Windows
  build 5.18.0.64503; other builds have not been comprehensively tested.
- Apply the repository's Apache License 2.0, NOTICE and Repository Terms 2.0,
  with identical local copies for separately shared folders.
- Keep setup, IT guidance and issue-reporting instructions in the README.

The Blueprint version and JSON schema version are separate. This publication
uses schema version 14 and rejects other schema versions.
