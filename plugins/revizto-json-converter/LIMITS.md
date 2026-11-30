# Limits and validation

This file describes what this test bundle accepts, changes automatically, and
cannot check. It covers Search Sets (`.vimsst`), Clash Tests (`.vimctst`) and
Appearance Templates (`.aptmpl`). It describes this converter profile, not a
supported public Revizto API or a guarantee for every application version.

Run the complete check before importing an edited JSON file:

```powershell
python converter.py validate my-sets.json
```

Replace the filename with your JSON file. Validation runs the encoder without
writing an output file. JSON schema validation alone does not run every check.
Successful validation confirms conversion for this profile. Import into a test
project and verify the settings and selected objects as well.

## How errors are reported

The command prints `Error:` and an explanation to the terminal and exits with
code 2. A field path such as
`contents.tests[0].settings.issueViewSettings.defaultZoomFactor` identifies the
first test and the setting to correct. Array positions start at zero.

Some checks run after conversion to the binary layout. Their paths can refer to
the generated storage layout instead of the original JSON layout. Keep the
original file and change only the setting identified by the error. For schema
errors involving several alternatives, check the required fields and accepted
values in `exchange.schema.json`.

## Shared rules

| Input or operation | Rule and action when it fails |
| --- | --- |
| JSON schema version | `schemaVersion` must be the exact integer `14`. An earlier or later version, a string such as `"14"`, or a missing version is rejected. Decode the original export with this bundle instead of changing the version number by hand. |
| Profile and file version | The profile must match this bundle. The supported binary exchange envelope is `1.0`. Other identifiers or envelope versions are rejected. |
| Fields, modes and operators | Use the names and combinations in `exchange.schema.json`. Unknown fields, enum names, binary enum numbers, flag bits and binary fields are rejected. A typo is not silently ignored. |
| JSON syntax | Invalid JSON, duplicate object keys and nonstandard numeric values such as `NaN` or `Infinity` are rejected. Use valid JSON without comments. |
| Numeric values | Numbers must be finite and fit the parser and stored field. Numeric overflow or loss of a nonzero value to zero during JSON parsing, unit conversion or 32-bit storage is rejected. Normal floating-point rounding is allowed. Very large integers and decimal strings must also fit the field's signed or unsigned integer range. |
| Integer ranges | Signed 32-bit fields accept -2147483648 through 2147483647; unsigned 32-bit fields accept 0 through 4294967295. Signed 64-bit fields accept -9223372036854775808 through 9223372036854775807; unsigned 64-bit fields accept 0 through 18446744073709551615. Field-specific rules can narrow these ranges. |
| 32-bit floating-point storage | The largest finite stored magnitude is approximately `3.40282347e38`; the smallest nonzero stored magnitude is approximately `1.40129846e-45`. Inputs undergo ordinary rounding. The converter checks the rounded result rather than treating these approximate numbers as exact input cutoffs. Unit conversion and grouping calculations can narrow the usable input range. |
| 64-bit integer representation | Use plain decimal strings, for example `"638396640000000000"`, to avoid precision loss in JavaScript and spreadsheet tools. Leading zeros, a plus sign and scientific notation are not accepted. JSON numbers are rejected for these fields. Boolean value lists require `true`/`false`, not `0`/`1` or strings. |
| Date history | Supplied Search Set `metadata.created/updated`, Appearance Template `created/updated`, and Clash Test `exportMetadata.created/localCreatedAt/clashDetectionAt/syncITAt` must be decimal tick strings from `"0"` through `"3155378975999999999"`, covering calendar years 0001 through 9999. Values outside that calendar range are rejected on encode even if they fit a 64-bit integer. Remove optional history if you do not need it. |
| GUIDs | Use a valid GUID string such as `00000000-0000-0000-0000-000000000001`. Duplicate identities in collections that require unique IDs are rejected. Changing an ID can also require changing references to it. |
| Colors | Use `#RRGGBB` or `#RRGGBBAA`. A six-digit input means full opacity. Invalid hex characters or lengths are rejected. Output uses eight digits. |
| Units | Reviewed Clash measurements accept `m`, `mm` or `ft`. Negative distances and unsupported units are rejected. Overflow during conversion is rejected. The decoder setting affects reviewed Clash measurements only; Search property values, raw coordinates and Section Box geometry retain stored units. |
| Deeply nested input | Very deep queries or selections can exceed the installed parser or Python runtime's nesting capacity. The CLI reports that nesting is too deep. There is no promised universal application depth or total-query-size limit. Reduce unnecessary embedded nesting and test a smaller file. |
| Output files | The output extension must match the requested format. Existing files are not overwritten. Use a new output filename. File access errors are reported by the command. |
| Dependencies and settings | Missing or incomplete Python dependencies are reported with an installation command; they are not installed automatically. Decoder settings must contain only a supported `outputUnit`. A missing settings file defaults to metres; a damaged settings file produces an error. See README for installation and IT review. |

## Search Sets and embedded queries

These rules also apply when an Appearance Template or another supported file
contains the same query/selection structures.

| Input | Rule and action |
| --- | --- |
| Long property value lists | Encoding automatically divides active comparisons into groups of at most **99 values**. `equals`, `contains`, `wildcard`, `<`, `<=`, `>` and `>=` use `or` between groups. `notEquals` uses `and`. Brackets preserve the scope of the replacement. JSON names for ordering are `lessThan`, `lessOrEqual`, `greaterThan` and `greaterOrEqual`. |
| Values after batching | All input values, duplicates, order, types, null positions and matching controls are retained. Decoding the result displays the generated groups; it does not combine them into one list. The 99-value group size is not a total number-of-values limit. Large searches still need an application performance check. |
| Expression syntax | Conditions, brackets, `and`, `or`, `not` and `searchIn` must form a complete expression. Missing operands, unbalanced brackets, multiple condition variants and conditions attached to operator-only tokens are rejected. `searchIn` is a prefix operator. |
| Value type and operator | Values must match their declared type. Operators that do not compare values use `valueType` where applicable rather than a `value` list. Incompatible or inactive fields are rejected by the schema. |
| Folder structure | Folders do not have queries. Search Set nodes require queries. Duplicate GUIDs and cyclic folder-parent references are rejected. |
| Live reference cycles | Encoding rejects an ordinary live-reference cycle that can be proved using Search Sets in the same JSON file, including a set referring to itself. Remove the reference that returns to an earlier set. External/project links and saved-selection snapshots are not treated as equivalent local live edges. |
| Section Box query | `sectionBox.sectioncuts` must contain exactly **6 planes** on encode. Other counts can be serialized but do not execute as a box search in the reviewed application path. Export the geometry from the application and retain all six planes. Geometry values must fit their stored numeric types. The converter does not verify that the planes describe your intended region. |
| Saved object references | `sceneBindUniqueId` and `entityId` are signed 64-bit decimal strings. `cadId` and `instanceCadPartId` are signed 32-bit decimal strings. Negative values are valid. Do not reinterpret them as unsigned numbers. |
| Saved selection integrity | On decode, the packed format, reference count, byte length and hash must agree. Corruption, unsupported formats, external storage that is not available in the export and unknown packed fields are rejected. On encode, counts, payloads and hashes are generated from the readable references. |
| Identity when copying | Search Set GUIDs and parent links remain in JSON. Give a copied set a new GUID and update links that should point to the copy. The converter does not infer your intended link changes. |

## Clash Tests

| Setting | Rule and action |
| --- | --- |
| Active rule controls | A rule requires the controls for its selected type. Missing active controls and supplied controls that do not apply to that mode are rejected. Changing the rule type can require adding or removing fields. |
| Distances | Active distances must be finite and nonnegative. Clearance and Tolerance require a positive scalar distance or at least one positive horizontal/vertical distance. Both axes zero would change the calculation to Hard, so encoding rejects that input. Choose `hard` explicitly if that is what you want. |
| Required objects | `requiredObjectCount` is an integer from **1 through 2147483647** for required-object rules. It is not a control for ordinary rules. The stored range does not promise acceptable performance for very large counts. |
| Default zoom | `defaultZoomFactor` must be **0 through 1 inclusive** on encode. Use `0.5` for the midpoint, not `50`. The decoder can show an out-of-range original value for correction. |
| Manual camera | `verticalAngleDegrees` must be **-90 through 90 inclusive**. Manual direction requires both vertical and horizontal angles. Preset directions do not accept manual-angle fields. The horizontal angle has no additional converter range beyond finite numeric storage. |
| Section Box size | `sectionBoxSizeLimit.value` must be finite and nonnegative in `m`, `mm` or `ft`. It is the full size shown to users; encoding restores the stored half-size. The application editor uses a full-size range of **2–200 ft**, equivalent to **0.6096–60.96 m**. This UI range is not enforced as an exchange-file limit, because imports can retain other stored values and the field can be inactive. Editing it in the application may clamp it. |
| Grouping distances | Proximity, chaining distance and maximum chain size must be finite and nonnegative with supported units. Their calculation must also fit 32-bit numeric storage: Proximity can double the stored radius; chained grouping squares its stored distances. Overflow or loss of a nonzero distance to zero in these steps is rejected. Zero remains allowed. No relationship between the two chained distances or cap taken from dialog defaults is imposed. |
| Directional rules | Choose an explicit supported surface combination. Distance-calculation controls apply only to the relevant combinations. Unknown or ambiguous active directional encodings are rejected rather than guessed. |
| Revisions/settings in a native input | Every exported test must have one associated revision and resolvable settings. Multiple revisions for one exported test, missing associations and orphan settings are rejected. The readable JSON nests each test's settings instead of exposing these joins. |
| Test identities and dormant state | Encoding generates new own identities and restores reviewed defaults for omitted inactive fields. It does not recover every original stored value. Referenced Search Sets, models, stamps and users remain project-specific. |
| Version history | Native import recalculates the test capability version for supported rule/grouping types. This is separate from the required JSON schema version and exchange envelope. Do not use history metadata to request unsupported future behavior. |

## Appearance Templates

| Setting | Rule and action |
| --- | --- |
| Operation | Use one of the operation names in the schema. Unsupported operations or parameters for another operation are rejected. Rule order is retained. |
| Transparency | `transparencyPercent` and `surroundingTransparencyPercent`, where applicable, accept only **25, 50 or 75**. Other percentages are rejected rather than rounded. |
| Global actions | Actions that apply globally do not accept a selection. Parameterless actions do not accept a color or transparency parameter. |
| Packed rules | Incomplete, corrupted, trailing or unsupported compressed rule data and mismatched hashes are rejected. External rule storage must be included in the original export; the converter does not download it. |
| Expanded rules size | The converter allows at most **32 MiB (33,554,432 bytes)** of uncompressed rule data per template. This is a pilot resource limit, not a declared Revizto format maximum. Reduce the template or split it into templates you apply separately when that preserves your workflow. JSON text size and compressed file size are different measurements. |

## Checks that require the application or project

The converter does not load the destination project. It cannot confirm that a
referenced Search Set, model, object, stamp, user or Appearance Template exists,
that permissions allow the operation, or that the project contains the expected
objects. Cycles passing through external sets need project data as well.

A Clash Test needs usable A and B selections to run. The converter accepts an
incomplete template with empty selections so you can finish it in the
application. Resolve these selections before running the test. Level-dependent
settings likewise require suitable project models and levels.

Signed section-box offsets are retained. Their effect depends on the actual
levels and model bounds; the converter cannot prove that the resulting box has
the intended size. `mapZoomFactor` is retained as a stored finite numeric field;
this bundle does not apply the default camera zoom's [0, 1] range to it or promise
that editing it affects every screenshot path.

There is no converter-wide fixed maximum number of Search Sets, templates or
rules, or a universal name-length cap. Choose meaningful nonempty names and
test large collections in the application. Storage-routing thresholds, page
sizes and new-dialog defaults are not exported-file limits. Accepted encoding
does not guarantee sufficient memory or reasonable execution time.

Keep original exports. Conversion is intended to preserve the reviewed active
configuration, with documented normalization, rather than every stored byte,
dormant value or project-side import effect. Report unexpected errors as described
in the [README](README.md#report-a-problem), including the command, error message
and converter schema version.
