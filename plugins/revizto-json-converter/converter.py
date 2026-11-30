"""Convert exchange files through a reviewed, readable JSON representation.

Binary parsing and field mapping live here. Reviewed meanings and defaults live
in semantic_settings and semantic_search. Keeping them separate makes it possible to change the
readable presentation without hand-writing another Protobuf serializer.

The descriptor profile is a fixed snapshot, not automatic future compatibility.
Unknown data causes an error before semantic cleanup so it cannot be silently
discarded as though it were a reviewed inactive setting.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import copy
import hashlib
import json
import math
import os
import re
import struct
import sys
import tempfile
import uuid
import zlib
from pathlib import Path

from dependency_check import require_dependencies
require_dependencies()

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.message import DecodeError
from jsonschema import Draft202012Validator
import semantic_settings as semantic
import semantic_search
import semantic_selection
import semantic_appearance as appearance

HERE = Path(__file__).resolve().parent
# Decoder output, encoder input and generated editor schema share one exact
# contract version. Bump it whenever the readable layout or meaning changes.
# Never infer compatibility from a smaller version or rewrite it automatically.
SCHEMA_VERSION = 14
PROFILE = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
POOL = descriptor_pool.DescriptorPool()
_descriptor_bytes = (HERE / "profile.pb").read_bytes()
if hashlib.sha256(_descriptor_bytes).hexdigest() != PROFILE["descriptorSha256"]:
    # Mixing metadata and descriptors from different packages could apply the
    # wrong names or meanings to otherwise valid numbers. Check the pair early.
    raise RuntimeError("profile.pb does not match profile.json")
DESCRIPTORS = descriptor_pb2.FileDescriptorSet.FromString(_descriptor_bytes)
for _file in DESCRIPTORS.file:
    POOL.Add(_file)
FORMATS = {
    "searchSets": ("vim.MarkerSearchSetFile", "MarkerSearchSets", ".vimsst"),
    "clashTests": ("Revizto.Clashes.SClashesTestsFile", "RClashTests", ".vimctst"),
    "appearanceTemplates": ("vim.AppearSetFile", "AppearSet", ".aptmpl"),
}
SEARCH = "vim.SearchProto."
CLASH = "Revizto.Clashes."
# Import templates describe reusable configuration. Creation time and locks
# describe a particular project's runtime state; ordinary export clears them.
# Import itself does not clear arbitrary supplied values, so normalizing them
# here is an explicit tool policy, not a promise about the importer's behavior.
CLASH_HEADER_DEFAULTS = {"created": "0", "isLock": False, "isMyLock": False, "lockDateTime": "0"}
CLASH_HIDDEN_HEADER = (*CLASH_HEADER_DEFAULTS, "lockAuthor")
ALIASES = {
    "vim.MarkerSearchSetFile.Sets": "searchSets",
    "vim.AppearSetFile.Sets": "templates",
    "vim.AppearSetFile.Order": "templateOrder",
    SEARCH + "VisualOperation.op": "operation",
    SEARCH + "PropertyCondition.test": "operator",
    SEARCH + "PropertyCondition.flags": "comparison",
    SEARCH + "PropertyCondition.NameType.Internal": "internalName",
    SEARCH + "PropertyCondition.NameType.Value": "displayName",
    SEARCH + "PropertyCondition.DataType.string_items": "stringValues",
    SEARCH + "PropertyCondition.DataType.long_items": "integerValues",
    SEARCH + "PropertyCondition.DataType.double_items": "decimalValues",
    SEARCH + "PropertyCondition.DataType.isNull_items": "nullValues",
    SEARCH + "Condition.prop_cond": "property",
    SEARCH + "Condition.set_cond": "searchSet",
    SEARCH + "Condition.box_cond": "sectionBox",
    SEARCH + "Condition.smart_selection_cond": "smartSelection",
    SEARCH + "Condition.selection_cond": "selection",
    SEARCH + "SelectionCondition.operaion": "operation",
    SEARCH + "Set.prune_below": "pruneBelowResult",
    "vim.MarkerSearchSet.proto_set": "query",
    CLASH + "SClashesTestRule.TestType": "type",
    CLASH + "SClashesTestRule.testRuleOptions": "options",
    CLASH + "SClashesTestIssueAutomation.Prority": "priority",
    CLASH + "SClashesTestIssueAutomation.Wathers": "watchers",
    CLASH + "SAdvancedAutomationActionCreateIssue.Prority": "priority",
    CLASH + "SAdvancedAutomationActionCreateIssue.Wathers": "watchers",
    CLASH + "SClashesTestIssueViewSettings.HeightIsDefinedByNeigboringLevels": "heightIsDefinedByNeighboringLevels",
    CLASH + "SGroupingByProperty.condition_storage": "condition",
    CLASH + "SClashTestIgnoreRule.condition_storage": "condition",
    CLASH + "SClashesNameFormatItem.condition_storage": "condition",
    CLASH + "SClashesTestIssueViewSettings.ScreenshotSettings.Appearence": "appearance",
    CLASH + "SClashesTestIssueAutomation.Stampguid": "stampGuid",
    CLASH + "SAdvancedAutomationActionCreateIssue.Stampguid": "stampGuid",
}
SEARCH_FLAGS = {
    "matchCategoryDisplayName": 1, "matchCategoryInternalName": 2,
    "matchPropertyDisplayName": 4, "matchPropertyInternalName": 8,
    "matchCase": 16, "matchDiacritics": 32, "matchCharacterWidths": 64,
}
RULE_FLAGS = {
    "excludeSameModel": 128, "excludeRooms": 256, "excludeAreas": 512,
    "excludeSpaces": 1024, "excludeZones": 2048, "excludeTouching": 4096,
    "excludeInside": 8192, "ignoreVerticalDistance": 16384,
}
AUTOMATION_FLAGS = {"stamp": 1, "assignee": 2, "priority": 4, "deadline": 8,
                    "watchers": 16, "watcherTags": 32, "customType": 64}
DUPLICATES = {"none": 0, "similar": 1, "strict": 2}
VERTICAL = {"default": 0, "topToBottom": 8, "bottomToTop": 16,
            "topToTop": 24, "bottomToBottom": 32}


class ConversionError(ValueError):
    pass


def fail(path, message):
    raise ConversionError(f"{path}: {message}")


def camel(name):
    parts = re.findall(r"[A-Z]+(?=[A-Z][a-z]|[0-9]|$)|[A-Z]?[a-z]+|[0-9]+", name)
    if not parts:
        return name
    return parts[0].lower() + "".join(p[0].upper() + p[1:] for p in parts[1:])


def key(field):
    return ALIASES.get(field.full_name, camel(field.name))


def message_class(name):
    return message_factory.GetMessageClass(POOL.FindMessageTypeByName(name))


def enum_values(field, path=""):
    """Supply readable names even when storage declares an ordinary integer."""
    if field.full_name == CLASH + "SClashesNameFormatItem.Key":
        # The same stored number has different meanings for clash naming and
        # group naming. Its parent context selects the correct vocabulary.
        if not path:
            return {name: number for values in PROFILE["nameFormatEnums"].values() for name, number in values.items()}
        return PROFILE["nameFormatEnums"]["grouping" if ".grouping." in path else "clashNaming"]
    if field.full_name in PROFILE["enums"]:
        return PROFILE["enums"][field.full_name]
    if field.enum_type:
        return {camel(v.name): v.number for v in field.enum_type.values}
    return None


def is_guid(field):
    return field.type == field.TYPE_BYTES and "guid" in field.name.lower()


def embedded_type(field):
    if field.type == field.TYPE_BYTES and field.name == "condition_storage":
        return SEARCH + "PropertyCondition"
    return None


def mask_schema(kind):
    props = {name: {"type": "boolean"} for name in mask_flags(kind)}
    if kind == "rule":
        props.update(duplicateCheck={"enum": list(DUPLICATES)}, verticalRelation={"enum": list(VERTICAL)})
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def mask_kind(field):
    return {SEARCH + "PropertyCondition.flags": "search",
            CLASH + "SClashesTestRule.testRuleOptions": "rule",
            CLASH + "SClashesTestIssueAutomation.Fields": "automation",
            CLASH + "SAdvancedAutomationActionCreateIssue.Fields": "automation"}.get(field.full_name)


def mask_flags(kind):
    return {"search": SEARCH_FLAGS, "rule": RULE_FLAGS, "automation": AUTOMATION_FLAGS}[kind]


def read_mask(value, kind, path):
    """Separate independent flags from grouped numeric choices inside a mask."""
    flags = mask_flags(kind)
    allowed = sum(flags.values()) | (63 if kind == "rule" else 0)
    if value < 0 or value & ~allowed:
        # An unknown bit might affect active behavior. Do not assume it is safe
        # to drop just because the current profile has no readable name for it.
        fail(path, f"unknown bits in {value}; update the converter profile")
    result = {n: (not bool(value & bit) if kind == "search" else bool(value & bit)) for n, bit in flags.items()}
    if kind == "rule":
        # These masks hold choices, not independent booleans. For example, a
        # combined numeric value can select one surface pairing.
        for name, values, mask in [("duplicateCheck", DUPLICATES, 7), ("verticalRelation", VERTICAL, 56)]:
            selected = [n for n, number in values.items() if number == value & mask]
            if not selected:
                fail(path, f"unknown {name} in {value}; update the converter profile")
            result[name] = selected[0]
    return result


def write_mask(value, kind):
    """Pack named choices back into their reviewed numeric storage positions."""
    flags = mask_flags(kind)
    number = sum(bit for name, bit in flags.items() if (not value[name] if kind == "search" else value[name]))
    if kind == "rule":
        number |= DUPLICATES[value["duplicateCheck"]] | VERTICAL[value["verticalRelation"]]
    return number


def scalar_to_json(value, field, path):
    if mask_kind(field):
        return read_mask(value, mask_kind(field), path)
    choices = enum_values(field, path)
    if choices is not None:
        for label, number in choices.items():
            if number == value:
                return label
        fail(path, f"unknown value {value}; update the converter profile")
    if field.message_type:
        return to_object(value, path)
    if embedded_type(field):
        # Some byte fields contain a known nested message, not arbitrary data.
        # Decode it for readability and apply unknown-field checks inside it too.
        nested = message_class(embedded_type(field))()
        try:
            nested.ParseFromString(value)
        except DecodeError:
            fail(path, "invalid embedded property condition")
        reject_unknown(nested, path)
        validate_message(nested, path)
        return to_object(nested, path)
    if is_guid(field):
        if len(value) != 16:
            fail(path, "expected 16 GUID bytes")
        # The first three GUID components use the byte order expected by .NET.
        # Treating these as network-order UUID bytes would change their identity.
        return str(uuid.UUID(bytes_le=value))
    if field.type == field.TYPE_BYTES:
        return base64.b64encode(value).decode("ascii")
    if field.type in (field.TYPE_INT64, field.TYPE_UINT64, field.TYPE_SINT64, field.TYPE_FIXED64, field.TYPE_SFIXED64):
        # A JSON number can lose precision when an HTML tool reads it in
        # JavaScript. Decimal strings preserve the complete stored integer.
        return str(value)
    if isinstance(value, float) and not math.isfinite(value):
        fail(path, "non-finite numbers are not supported by this JSON format")
    return value


def to_object(message, path="contents"):
    """Read present fields only, before applying mode-specific normalization.

For ordinary optional fields, an absent value differs from an explicitly stored
default. Iterating present fields preserves that distinction.
"""
    empty_slot = message.DESCRIPTOR.full_name == SEARCH + "SelectionStorageSlot" and message.storage_format == 0
    if empty_slot and (message.count != 0 or message.storage or message.storage_hash != 0):
        fail(path, "selection storage format 0 is valid only for an empty selection")
    # The application writes a zero format for an empty selection. It has no
    # packed rows to interpret, so expose an empty reference list rather than
    # treating this default as an unknown nonempty storage encoding.
    obj = {key(f): [scalar_to_json(v, f, f"{path}.{key(f)}[{i}]") for i, v in enumerate(value)]
            if f.is_repeated else scalar_to_json(value, f, f"{path}.{key(f)}")
            for f, value in message.ListFields() if not (empty_slot and f.name == "storage_format")}
    if message.DESCRIPTOR.full_name == SEARCH + "VisualOperation":
        return appearance.decode_rule(obj, fail, path)
    obj = semantic_search.decode_message(obj, message.DESCRIPTOR.full_name, fail, path)
    return semantic_selection.decode(obj, message.DESCRIPTOR.full_name, message_class, fail, path)


def scalar_from_json(value, field, path):
    """Reverse field-level representations after document validation."""
    if mask_kind(field):
        return write_mask(value, mask_kind(field))
    choices = enum_values(field, path)
    if choices is not None:
        if value not in choices:
            fail(path, "expected one of " + ", ".join(choices))
        return choices[value]
    if field.message_type:
        return from_object(value, field.message_type, path)
    if embedded_type(field):
        nested = from_object(value, POOL.FindMessageTypeByName(embedded_type(field)), path)
        validate_message(nested, path)
        return nested.SerializeToString(deterministic=True)
    if is_guid(field):
        return uuid.UUID(value).bytes_le
    if field.type == field.TYPE_BYTES:
        try:
            return base64.b64decode(value, validate=True)
        except (ValueError, binascii.Error):
            fail(path, "expected valid Base64")
    if field.type in (field.TYPE_INT64, field.TYPE_UINT64, field.TYPE_SINT64, field.TYPE_FIXED64, field.TYPE_SFIXED64):
        if len(value.lstrip("-")) > 20:
            fail(path, "decimal integer is outside the stored 64-bit range")
        return int(value)
    if isinstance(value, float) and not math.isfinite(value):
        fail(path, "expected a finite number")
    if field.type == field.TYPE_FLOAT:
        # JSON numbers can fit a double but not the narrower stored field.
        # Reject overflow and loss to zero before a setting changes meaning.
        try:
            stored = struct.unpack("<f", struct.pack("<f", value))[0]
        except (OverflowError, struct.error):
            fail(path, "value is too large for 32-bit numeric storage")
        if not math.isfinite(stored):
            fail(path, "value is too large for 32-bit numeric storage")
        if value != 0 and stored == 0:
            fail(path, "nonzero value is too small for 32-bit numeric storage; it would become zero")
    return value


def from_object(obj, descriptor, path="contents"):
    """Use descriptor types to build messages instead of encoding wire tags here."""
    obj = semantic_selection.encode(obj, descriptor.full_name, message_class, fail, path)
    obj = semantic_search.encode_message(obj, descriptor.full_name, fail, path)
    if descriptor.full_name == SEARCH + "VisualOperation":
        obj = appearance.encode_rule(obj, fail, path)
    message = message_class(descriptor.full_name)()
    fields = {key(f): f for f in descriptor.fields}
    for name, value in obj.items():
        field = fields[name]
        destination = getattr(message, field.name)
        values = value if field.is_repeated else [value]
        for i, item in enumerate(values):
            location = f"{path}.{name}" + (f"[{i}]" if field.is_repeated else "")
            converted = scalar_from_json(item, field, location)
            try:
                if field.message_type:
                    if field.is_repeated:
                        destination.add().CopyFrom(converted)
                    else:
                        destination.CopyFrom(converted)
                elif field.is_repeated:
                    destination.append(converted)
                else:
                    setattr(message, field.name, converted)
            except (ValueError, TypeError, OverflowError) as exc:
                fail(location, str(exc))
    return message


def scalar_schema(field):
    if mask_kind(field):
        return mask_schema(mask_kind(field))
    choices = enum_values(field)
    if choices is not None:
        return {"type": "string", "enum": list(choices)}
    if field.message_type:
        return {"$ref": "#/$defs/" + field.message_type.full_name}
    if embedded_type(field):
        return {"$ref": "#/$defs/" + embedded_type(field)}
    if is_guid(field) or (field.type == field.TYPE_STRING and "guid" in field.name.lower()):
        return {"type": "string", "pattern": "^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$"}
    if field.type in (field.TYPE_BYTES, field.TYPE_STRING):
        return {"type": "string"}
    if field.type == field.TYPE_BOOL:
        return {"type": "boolean"}
    if field.type in (field.TYPE_FLOAT, field.TYPE_DOUBLE):
        return {"type": "number"}
    if field.type in (field.TYPE_INT64, field.TYPE_UINT64, field.TYPE_SINT64, field.TYPE_FIXED64, field.TYPE_SFIXED64):
        return {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)$",
                "description": "A decimal 64-bit integer string preserves precision in HTML and JavaScript."}
    unsigned = field.type in (field.TYPE_UINT32, field.TYPE_FIXED32)
    return {"type": "integer", "minimum": 0 if unsigned else -(2**31), "maximum": 2**32-1 if unsigned else 2**31-1}


def make_schema():
    definitions = {}

    def visit(desc):
        if desc.full_name in definitions:
            return
        definition = {"type": "object", "properties": {}, "additionalProperties": False}
        definitions[desc.full_name] = definition
        for f in desc.fields:
            item = scalar_schema(f)
            definition["properties"][key(f)] = {"type": "array", "items": item} if f.is_repeated else item
            if f.message_type:
                visit(f.message_type)
            elif embedded_type(f):
                visit(POOL.FindMessageTypeByName(embedded_type(f)))

    for root, _, _ in FORMATS.values():
        visit(POOL.FindMessageTypeByName(root))
    visit(POOL.FindMessageTypeByName("vim.SMarker.VisualOperationsStorage"))
    semantic.install_schema(definitions)
    semantic_search.install_schema(definitions)
    semantic_selection.install_schema(definitions)
    appearance.install_schema(definitions)
    metadata = copy.deepcopy(definitions[CLASH + "SClashesTestRevision"])
    for name in ("guid", "testGuid", "customizationGuid"):
        del metadata["properties"][name]
    definitions["ExportStateMetadata"] = metadata
    definitions[CLASH + "SClashesTestCustomization"]["properties"].pop("guid")
    readable_test = copy.deepcopy(definitions[CLASH + "SClashesTest"])
    readable_test["properties"].pop("guid")
    for name in CLASH_HIDDEN_HEADER:
        readable_test["properties"].pop(name)
    readable_test["properties"].update({
        "settings": {"$ref": "#/$defs/" + CLASH + "SClashesTestCustomization"},
        "exportMetadata": {"$ref": "#/$defs/ExportStateMetadata"},
    })
    readable_test["required"] = ["settings", "exportMetadata"]
    definitions["ReadableClashTest"] = readable_test
    definitions["ReadableClashContents"] = {
        "type": "object", "required": ["tests"], "additionalProperties": False,
        "properties": {"tests": {"type": "array", "items": {"$ref": "#/$defs/ReadableClashTest"}}},
    }
    variants = []
    for name, (root, ident, extension) in FORMATS.items():
        desc = POOL.FindMessageTypeByName(root)
        visit(desc)
        contents = definitions[root]["properties"]
        for field in ("ident", "versionMajor", "versionMinor"):
            del contents[field]
        variants.append({"type": "object", "additionalProperties": False,
                         "required": ["format", "schemaVersion", "profile", "fileVersion", "contents"],
                         "properties": {"format": {"const": name}, "schemaVersion": {"const": SCHEMA_VERSION},
                                        "profile": {"const": PROFILE["id"]},
                                        "fileVersion": {"const": {"major": 1, "minor": 0}},
                                        "contents": {"$ref": "#/$defs/" + ("ReadableClashContents" if name == "clashTests" else root)}}})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": f"Revizto exchange JSON pilot v{SCHEMA_VERSION}",
            "oneOf": variants, "$defs": definitions}


SCHEMA = make_schema()


def validate_document(document):
    # Select the known format first so field errors are not hidden by oneOf.
    if (not isinstance(document, dict) or not isinstance(document.get("format"), str)
            or document["format"] not in FORMATS):
        fail("format", "expected " + ", ".join(FORMATS))
    version = document.get("schemaVersion")
    if type(version) is not int or version != SCHEMA_VERSION:
        received = repr(version) if "schemaVersion" in document else "<missing>"
        fail("schemaVersion", f"expected {SCHEMA_VERSION}, got {received}; an exact integer version match is required. "
             "Earlier JSON layouts are not supported. Use a converter for the file's schema version, "
             "or decode the original Revizto export again with this converter. "
             "Changing schemaVersion alone does not migrate the file.")
    semantic.prevalidate(document, fail)
    index = list(FORMATS).index(document["format"])
    schema = {**SCHEMA["oneOf"][index], "$defs": SCHEMA["$defs"]}
    errors = sorted(Draft202012Validator(schema).iter_errors(document), key=lambda e: str(list(e.path)))
    if errors:
        error = errors[0]
        fail(".".join(map(str, error.path)) or "$", error.message)


def validate_query(query, path):
    expect_operand = True
    depth = 0
    for i, token in enumerate(query.expression):
        p = f"{path}.expression[{i}]"
        if not token.HasField("type"):
            fail(p, "token type is required")
        t = token.type
        if t == 0:
            if not expect_operand or not token.HasField("condition"):
                fail(p, "expected one condition after an operator or opening bracket")
            if len(token.condition.ListFields()) != 1:
                fail(p, "condition must contain exactly one condition variant")
            expect_operand = False
        else:
            if token.HasField("condition"):
                fail(p, "only condition tokens may contain a condition")
            if t == 1 and expect_operand:
                depth += 1
            elif t == 2 and not expect_operand and depth:
                depth -= 1
            elif t in (3, 4) and not expect_operand:
                expect_operand = True
            # Both operators precede one operand; Search In is not a binary
            # connector. Keep its operand and parentheses in their saved order.
            elif t in (5, 6) and expect_operand:
                pass
            else:
                fail(p, "invalid expression order or unbalanced brackets")
    if depth or (query.expression and expect_operand):
        fail(path, "incomplete expression or unbalanced brackets")


def validate_message(message, path="contents"):
    if message.DESCRIPTOR.full_name == SEARCH + "Condition" and len(message.ListFields()) != 1:
        fail(path, "condition must contain exactly one condition variant")
    if message.DESCRIPTOR.full_name == SEARCH + "Set":
        validate_query(message, path)
    if message.DESCRIPTOR.full_name == SEARCH + "PropertyCondition.DataType":
        present = [(f.name, value) for f, value in message.ListFields() if f.name.endswith("_items") and f.name != "isNull_items"]
        if len(present) > 1:
            fail(path, "only one value array may be populated")
        expected = {1: "long_items", 2: "double_items", 3: "long_items", 4: "string_items", 5: "string_items",
                    6: "long_items", 7: "double_items", 8: "double_items", 9: "double_items", 10: "double_items"}
        if present and (not message.HasField("type") or present[0][0] != expected.get(message.type)):
            fail(path, "value array does not match the declared value type")
        size = len(present[0][1]) if present else 0
        if message.isNull_items and len(message.isNull_items) != size:
            fail(path, "nullValues must have the same length as the value array")
    for field, value in message.ListFields():
        if field.message_type:
            for i, child in enumerate(value if field.is_repeated else [value]):
                validate_message(child, f"{path}.{key(field)}" + (f"[{i}]" if field.is_repeated else ""))


def unique(items, name, path):
    result = {}
    for i, item in enumerate(items):
        if not item.HasField(name):
            fail(f"{path}[{i}]", f"{name} is required")
        identifier = getattr(item, name)
        if isinstance(identifier, str):
            try:
                identifier = str(uuid.UUID(identifier))
            except ValueError:
                fail(f"{path}[{i}]", "expected a valid GUID")
        if identifier in result:
            fail(f"{path}[{i}]", "duplicate identifier")
        result[identifier] = item
    return result


def validate_links(message, kind):
    if kind == "clashTests":
        tests = unique(message.Tests, "guid", "contents.tests")
        configs = unique(message.Customizations, "guid", "contents.customizations")
        unique(message.Revisions, "guid", "contents.revisions")
        seen = set()
        for i, rev in enumerate(message.Revisions):
            if rev.Test_guid not in tests or rev.Customization_guid not in configs:
                fail(f"contents.revisions[{i}]", "testGuid or customizationGuid does not resolve inside this file")
            if rev.Test_guid in seen:
                fail(f"contents.revisions[{i}]", "multiple revisions for one exported test are unsupported")
            seen.add(rev.Test_guid)
        if seen != set(tests):
            fail("contents.tests", "every test must have one revision")
        used = {rev.Customization_guid for rev in message.Revisions}
        if used != set(configs):
            fail("contents.customizations", "orphan customization")
    elif kind == "appearanceTemplates":
        unique([item for item in message.Sets if item.HasField("guid")], "guid", "contents.templates")
        if message.HasField("Order"):
            unique(message.Order.Items, "guid", "contents.templateOrder.items")
    else:
        sets = unique(message.Sets, "guid", "contents.searchSets")
        for identifier, item in sets.items():
            visited = {identifier}
            parent = item.parent_guid.lower()
            while parent in sets:
                if parent in visited:
                    fail("contents.searchSets", "cyclic parent folder references")
                visited.add(parent)
                parent = sets[parent].parent_guid.lower()


def check_message(message, kind):
    if not message.IsInitialized():
        fail("file", "missing required protobuf fields")
    if not all(message.HasField(n) for n in ("Ident", "VersionMajor", "VersionMinor")):
        fail("file", "missing file identifier or version")
    if message.Ident != FORMATS[kind][1] or (message.VersionMajor, message.VersionMinor) != (1, 0):
        fail("file", "unsupported identifier or file version; this profile accepts 1.0 only")
    validate_message(message)
    validate_links(message, kind)


def reject_unknown(message, path):
    """Detect unknown fields at any parsed message depth before editing.

Compare a copy with unknown fields discarded. Never discard them on the user's
message and continue: that would produce a plausible but potentially incomplete
configuration. Known opaque byte payloads remain opaque unless explicitly mapped.
"""
    clean = message_class(message.DESCRIPTOR.full_name)()
    clean.CopyFrom(message)
    clean.DiscardUnknownFields()
    if clean.SerializeToString(deterministic=True) != message.SerializeToString(deterministic=True):
        fail(path, "unknown binary fields; update the converter profile before editing this file")


def nest_clash_contents(contents):
    """Present independent import templates without disposable identities."""
    states = {state["testGuid"]: state for state in contents.get("revisions", [])}
    settings = {item["guid"]: item for item in contents.get("customizations", [])}
    tests = []
    for test in contents.get("tests", []):
        state = copy.deepcopy(states[test["guid"]])
        settings_id = state.pop("customizationGuid")
        state.pop("testGuid")
        # These three identities join storage records, then get replaced on
        # import. Nesting carries the relationship without copy/paste collisions.
        # References to selected objects inside settings must retain their IDs.
        item = copy.deepcopy(settings[settings_id])
        header = copy.deepcopy(test)
        for name in CLASH_HIDDEN_HEADER:
            header.pop(name, None)
        for record in (state, item, header):
            record.pop("guid")
        tests.append({**header, "settings": item, "exportMetadata": state})
    return {"tests": tests}


def unnest_clash_contents(contents):
    """Allocate independent identities and consistent links for each template."""
    tests, states, settings = [], [], []
    for test in contents["tests"]:
        test = copy.deepcopy(test)
        item = test.pop("settings")
        state = test.pop("exportMetadata")
        # These defaults match a fresh exported test. Visibility and editors
        # remain explicit configuration and must survive copying unchanged.
        test.update(CLASH_HEADER_DEFAULTS)
        # Every copy is a new test with its own settings and state. Generate the
        # binary join keys here, not in the editable JSON. Re-encoding intentionally
        # produces new IDs. Referenced Search Sets, stamps and models are unchanged.
        test["guid"], item["guid"], state["guid"] = (str(uuid.uuid4()) for _ in range(3))
        state.update(testGuid=test["guid"], customizationGuid=item["guid"])
        tests.append(test)
        states.append(state)
        settings.append(item)
    # Empty repeated fields have no binary presence.
    return {name: items for name, items in [("tests", tests), ("revisions", states), ("customizations", settings)] if items}


def decode_appearance_contents(contents, message):
    """Replace packed rule storage with editable rules; never fetch cloud blobs."""
    contents.setdefault("templates", [])
    for i, (item, native) in enumerate(zip(contents["templates"], message.Sets)):
        path = f"contents.templates[{i}].rules"
        # Ordinary export omits template identities and import assigns new ones.
        # Keep referenced Search Set IDs inside rules; those are not disposable.
        item.pop("guid", None)
        item.pop("visualOperations", None)
        item.pop("refs", None)
        item["rules"] = []
        if not native.HasField("visual_operations"):
            continue
        container = native.visual_operations
        if container.storage_format != 0:
            fail(path, "unsupported rule storage format")
        if not container.HasField("storage"):
            if container.file_name or container.storage_hash:
                fail(path, "rule storage is external or missing; export a self-contained template")
            continue
        compressed = container.storage
        if not container.storage_hash or container.storage_hash != appearance.hash64(compressed):
            fail(path, "compressed rule hash does not match")
        raw = appearance.inflate(compressed, fail, path)
        storage = message_class("vim.SMarker.VisualOperationsStorage")()
        try:
            storage.ParseFromString(raw)
        except DecodeError as exc:
            fail(path, f"invalid rule Protobuf: {exc}")
        # Unknown fields inside compression are just as significant as those in
        # the outer file. Check before hiding reviewed dormant rule parameters.
        reject_unknown(storage, path)
        validate_message(storage, path)
        item["rules"] = [to_object(rule, f"{path}[{j}]") for j, rule in enumerate(storage.items)]
    return contents


def encode_appearance_contents(contents):
    """Build inline compressed storage and its derived reference cache."""
    for i, item in enumerate(contents.get("templates", [])):
        storage = message_class("vim.SMarker.VisualOperationsStorage")()
        refs, seen = [], set()
        for j, rule in enumerate(item.pop("rules")):
            path = f"contents.templates[{i}].rules[{j}]"
            native = from_object(rule, POOL.FindMessageTypeByName(SEARCH + "VisualOperation"), path)
            validate_message(native, path)
            storage.items.add().CopyFrom(native)
            # The application cache tracks direct single-Search-Set rules. The
            # rule itself retains the live reference and any inline fallback;
            # this cache is derived rather than another editable source of truth.
            if native.op != 0 and native.HasField("selection") and len(native.selection.items) == 1:
                condition = native.selection.items[0]
                if condition.HasField("set_cond") and condition.set_cond.HasField("set_ref"):
                    ref = condition.set_cond.set_ref
                    identifier = ref.guid.lower()
                    if identifier not in seen:
                        refs.append(to_object(ref))
                        seen.add(identifier)
        raw = storage.SerializeToString(deterministic=True)
        if len(raw) > appearance.LIMIT:
            fail(f"contents.templates[{i}].rules", "rules exceed the 32 MiB pilot limit")
        compressed = zlib.compress(raw)
        item["visualOperations"] = {"storageFormat": 0, "storageHash": str(appearance.hash64(compressed)),
                                    "storage": base64.b64encode(compressed).decode("ascii")}
        item["refs"] = {"items": refs}
    return contents


def decode_bytes(data, kind, *, output_unit="m"):
    """Validate binary data first, then expose reviewed readable settings."""
    if not isinstance(output_unit, str) or output_unit not in semantic.FACTORS:
        fail("outputUnit", "expected m, mm, or ft")
    message = message_class(FORMATS[kind][0])()
    try:
        message.ParseFromString(data)
    except DecodeError as exc:
        fail("file", f"invalid Protobuf: {exc}")
    reject_unknown(message, "file")
    check_message(message, kind)
    contents = to_object(message)
    for name in ("ident", "versionMajor", "versionMinor"):
        del contents[name]
    if kind == "clashTests":
        contents = nest_clash_contents(contents)
        for i, test in enumerate(contents["tests"]):
            test["settings"] = semantic.transform_settings(test["settings"], False, fail, f"contents.tests[{i}].settings")
            test["settings"] = semantic.output_units(test["settings"], output_unit, fail)
    elif kind == "appearanceTemplates":
        contents = decode_appearance_contents(contents, message)
    document = {"format": kind, "schemaVersion": SCHEMA_VERSION, "profile": PROFILE["id"],
                "fileVersion": {"major": 1, "minor": 0}, "contents": contents}
    validate_document(document)
    return document


def encode_document(document):
    """Validate user intent before restoring storage details on a private copy."""
    validate_document(document)
    # An omitted repeated collection represents an empty export. Restore it on
    # a private copy so validation accepts decoded files without editing input.
    if document["format"] == "searchSets" and "searchSets" not in document["contents"]:
        document = copy.deepcopy(document)
        document["contents"]["searchSets"] = []
    semantic.validate_encode_limits(document, fail)
    semantic_search.validate_encode_links(document, fail)
    validate_history_ticks(document)
    kind = document["format"]
    root = POOL.FindMessageTypeByName(FORMATS[kind][0])
    contents = copy.deepcopy(document["contents"])
    if kind == "clashTests":
        for i, test in enumerate(contents["tests"]):
            test["settings"] = semantic.transform_settings(test["settings"], True, fail, f"contents.tests[{i}].settings")
        contents = unnest_clash_contents(contents)
    elif kind == "appearanceTemplates":
        contents = encode_appearance_contents(contents)
    message = from_object(contents, root)
    message.Ident = FORMATS[kind][1]
    message.VersionMajor = 1
    message.VersionMinor = 0
    if kind == "clashTests":
        for i, test in enumerate(document["contents"]["tests"]):
            size = test["settings"].get("issueViewSettings", {}).get("sectionBoxSizeLimit")
            if size and size["value"] > 0 and message.Customizations[i].IssueViewSettings.DefaultBoxSize == 0:
                fail(f"contents.tests[{i}].settings.issueViewSettings.sectionBoxSizeLimit",
                     "positive size is too small for binary float storage")
    check_message(message, kind)
    # Also exercises every enum, flag, byte field and scalar conversion.
    to_object(message)
    data = message.SerializeToString(deterministic=True)
    if kind in ("clashTests", "appearanceTemplates"):
        # Re-read stored output before writing: verify packed rule integrity and
        # detect float underflow that could change a distance-based test to Hard.
        decode_bytes(data, kind, output_unit="ft")
    return data


def validate_history_ticks(document):
    """Check date history against its calendar range, not just integer storage."""
    kind = document["format"]
    if kind == "searchSets":
        records = [(item.get("metadata", {}), f"contents.searchSets[{i}].metadata", ("created", "updated"))
                   for i, item in enumerate(document["contents"]["searchSets"])]
    elif kind == "appearanceTemplates":
        records = [(item, f"contents.templates[{i}]", ("created", "updated"))
                   for i, item in enumerate(document["contents"]["templates"])]
    else:
        records = [(item["exportMetadata"], f"contents.tests[{i}].exportMetadata",
                    ("created", "localCreatedAt", "clashDetectionAt", "syncITAt"))
                   for i, item in enumerate(document["contents"]["tests"])]
    for record, path, fields in records:
        for field in fields:
            if field in record and (len(record[field]) > 19 or not 0 <= int(record[field]) <= 3155378975999999999):
                fail(path + "." + field, "expected date ticks from 0 to 3155378975999999999 "
                     "(years 0001 through 9999); remove optional history if it is not needed")


def load_json(path):
    def number(literal):
        value = float(literal)
        if not math.isfinite(value):
            fail("$", "JSON number is too large for numeric parsing")
        mantissa = re.split("[eE]", literal, maxsplit=1)[0]
        if value == 0 and any(char in "123456789" for char in mantissa):
            fail("$", "nonzero JSON number is too small for numeric parsing; it would become zero")
        return value

    def pairs(items):
        obj = {}
        for k, v in items:
            if k in obj:
                fail(k, "duplicate JSON key")
            obj[k] = v
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=pairs,
                      parse_float=number,
                      parse_constant=lambda value: fail("$", f"invalid JSON number {value}"))


def read_decoder_settings(path):
    """Only a missing file falls back to metres; damaged preferences are errors."""
    try:
        settings = load_json(path)
    except FileNotFoundError:
        return "m"
    if not isinstance(settings, dict) or set(settings) != {"outputUnit"}:
        fail("settings", f"{path}: expected an object containing only outputUnit")
    unit = settings["outputUnit"]
    if not isinstance(unit, str) or unit not in semantic.FACTORS:
        fail("settings.outputUnit", f"{path}: expected m, mm, or ft")
    return unit


def write_decoder_settings(path, unit):
    """Save preferences atomically without turning unrelated files into settings."""
    if not isinstance(unit, str) or unit not in semantic.FACTORS:
        fail("settings.outputUnit", "expected m, mm, or ft")
    path = Path(path)
    if path.exists():
        read_decoder_settings(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False,
                                         dir=path.parent, prefix=".decoder-settings-", suffix=".tmp") as handle:
            temporary = Path(handle.name)
            json.dump({"outputUnit": unit}, handle, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(mode=None):
    # The standalone decoder also exposes the same settings commands as the
    # combined CLI. Both entry points write one portable settings file.
    if mode == "decode" and sys.argv[1:2] in (["set-units"], ["show-units"]):
        mode = None
    parser = argparse.ArgumentParser(description=__doc__)
    if mode is None:
        parser.add_argument("mode", choices=["decode", "encode", "validate", "schema", "set-units", "show-units"])
    parser.add_argument("input", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--settings", type=Path, default=HERE / "decoder-settings.json",
                        help="Decoder preferences file; missing file means metres.")
    args = parser.parse_args()
    action = mode or args.mode
    try:
        if action in ("set-units", "show-units"):
            if args.output is not None or (action == "show-units" and args.input is not None):
                parser.error("unexpected extra argument")
            if action == "set-units":
                write_decoder_settings(args.settings, str(args.input) if args.input else None)
            print(f"Decoder output unit: {read_decoder_settings(args.settings)}; settings: {args.settings}")
            return 0
        if action == "schema":
            data = (json.dumps(SCHEMA, indent=2) + "\n").encode()
            destination = args.input
        else:
            if args.input is None:
                parser.error("input is required")
            if action == "decode":
                kind = next((k for k, v in FORMATS.items() if v[2] == args.input.suffix.lower()), None)
                if kind is None:
                    fail("input", "expected " + ", ".join(item[2] for item in FORMATS.values()))
                document = decode_bytes(args.input.read_bytes(), kind, output_unit=read_decoder_settings(args.settings))
                data = (json.dumps(document, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
            else:
                document = load_json(args.input)
                data = encode_document(document)
                if action == "validate":
                    print("Valid for this converter profile. Revizto import has not been tested.")
                    return 0
            destination = args.output
            if destination is None:
                parser.error("output is required")
            expected = FORMATS[document["format"]][2] if action == "encode" else ".json"
            if destination.suffix.lower() != expected:
                fail("output", f"expected {expected} extension")
        if destination is None:
            parser.error("output is required")
        # Exclusive creation protects both the original export and earlier output.
        with destination.open("xb") as handle:
            handle.write(data)
        print(f"Created {destination}")
        return 0
    except RecursionError:
        print("Error: input nesting is too deep for this converter; reduce nested queries or selections", file=sys.stderr)
        return 2
    except (ConversionError, OSError, ValueError, KeyError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
