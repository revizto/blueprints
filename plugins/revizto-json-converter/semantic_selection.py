"""Expose saved selection references without executing them against a project.

Constructing references from an object export:

* entityId is the object's existing Revizto Id. It cannot be calculated from
  its name, category, geometry, or authoring-tool ElementId.
* sceneBindUniqueId identifies the owning model node. Obtain that node's
  existing binding UID and keep the object-to-model association in the export.
  Do not substitute the top-level scene's displayed Revizto Id.
* The reviewed application lookup first resolves that binding UID, then looks
  for entityId inside the resolved model. In this branch cadId and
  instanceCadPartId can both be "0". This is an implementation-based recipe;
  verify a generated file by importing it into the target application before
  relying on the workflow. The converter does not validate project lookups.
  Lookup returns all matching nodes, so one reference need not select one tree
  row. Identical IDs can match several nodes within the same model.
* For the fallback address, instanceCadPartId is the owning model node's
  Revizto Id truncated to 32 bits and interpreted as signed: take n &
  0xffffffff, then subtract 2**32 if the result is at least 2**31.
* cadId is a hash of the scene's underlying UUID. It is not the displayed
  scene Revizto Id. Without that UUID and the matching hash definition, retain
  an existing exported cadId rather than inventing one.

These are existing project addresses, not IDs to generate for new objects.
Copying the same address repeats the lookup, which may match several nodes.
A flat export containing
only object IDs, names, and authoring IDs may lack the owning-model mapping.
Search Set references avoid enumerating individual objects when a query can
describe the required population. No lookup or selection is executed here.
"""
import base64
import copy
import struct
import re

from google.protobuf.message import DecodeError
from semantic_appearance import hash64

PREFIX = "vim.SearchProto."
FIELDS = ("sceneBindUniqueId", "cadId", "instanceCadPartId", "entityId")
WIRE_FIELDS = ("sceneBindUniqueId", "cad_id", "instance_cad_part_id", "entity_id")
ROW = struct.Struct("<qiiq")
BITS = (64, 32, 32, 64)


def identifier(text, bits, fail, path):
    # IDs are labels in JSON, even when their storage is an integer. Preserve
    # the signed value; changing to unsigned would hide the UI's negative IDs.
    if (not isinstance(text, str) or len(text) > 20
            or not re.fullmatch(r"-?(0|[1-9][0-9]*)", text)
            or not -2**(bits - 1) <= int(text) < 2**(bits - 1)):
        fail(path, f"expected a signed {bits}-bit integer string")
    return int(text)


def signed_hash(raw):
    value = hash64(raw)
    return value if value < 2**63 else value - 2**64


def decode(obj, name, message_class, fail, path):
    result = copy.deepcopy(obj)
    if name in (PREFIX + "SelectionStorageItemLIIL", PREFIX + "SelectionStorageItemLIILS"):
        for key in FIELDS:
            if key in result:
                result[key] = str(result[key])
    elif name == PREFIX + "SelectionCondition":
        slot = result.pop("storageSlot", None)
        if slot is not None:
            result.update(slot)
    elif name == PREFIX + "SelectionStorageSlot":
        raw = base64.b64decode(result.get("storage", ""), validate=True)
        count = result.get("count", 0)
        kind = result.get("storageFormat")
        if count < 0:
            fail(path, "reference count cannot be negative")
        # These are stored addresses, not names or newly generated identities.
        # Keep their order and zero values: zero can denote a model node.
        if "storageHash" in result and int(result["storageHash"]) != signed_hash(raw):
            fail(path, "selection storage hash does not match its bytes")
        if kind == "liil" or (kind is None and not raw and count == 0):
            if len(raw) != count * ROW.size:
                fail(path, "selection storage size does not match its reference count")
            refs = []
            for values in ROW.iter_unpack(raw):
                refs.append({key: str(value) for key, value in zip(FIELDS, values)})
            result = {"references": refs}
        elif kind == "liils":
            items = message_class(PREFIX + "SelectionStorageItemsLIILS")()
            try:
                items.ParseFromString(raw)
            except DecodeError:
                fail(path, "invalid saved references with authoring IDs")
            clean = copy.deepcopy(items)
            clean.DiscardUnknownFields()
            if clean.SerializeToString(deterministic=True) != items.SerializeToString(deterministic=True):
                fail(path, "unknown fields in saved references with authoring IDs")
            if len(items.items) != count:
                fail(path, "saved reference count does not match its items")
            refs = []
            for row in items.items:
                ref = {key: str(getattr(row, field)) for key, field in zip(FIELDS, WIRE_FIELDS)}
                ref["authoringToolId"] = row.authoring_tool_id
                refs.append(ref)
            # The two restore modes differ, including for zero entity IDs.
            # Preserve the mode even when authoring IDs happen to be empty.
            result = {"referencesWithAuthoringIds": refs}
        else:
            fail(path, "unsupported saved selection storage format")
    return result


def encode(obj, name, message_class, fail, path):
    result = copy.deepcopy(obj)
    if name in (PREFIX + "SelectionStorageItemLIIL", PREFIX + "SelectionStorageItemLIILS"):
        for key, bits in zip(FIELDS, BITS):
            if key in result:
                value = identifier(result[key], bits, fail, f"{path}.{key}")
                if bits == 32:
                    result[key] = value
    elif name == PREFIX + "SelectionCondition":
        for key in ("references", "referencesWithAuthoringIds"):
            if key in result:
                result["storageSlot"] = {key: result.pop(key)}
    elif name == PREFIX + "SelectionStorageSlot":
        extended = "referencesWithAuthoringIds" in result
        refs = result["referencesWithAuthoringIds" if extended else "references"]
        for index, ref in enumerate(refs):
            for key, bits in zip(FIELDS, BITS):
                identifier(ref[key], bits, fail, f"{path}[{index}].{key}")
        if extended:
            items = message_class(PREFIX + "SelectionStorageItemsLIILS")()
            for ref in refs:
                row = items.items.add()
                for key, field in zip(FIELDS, WIRE_FIELDS):
                    setattr(row, field, int(ref[key]))
                row.authoring_tool_id = ref["authoringToolId"]
            raw = items.SerializeToString(deterministic=True)
        else:
            raw = b"".join(ROW.pack(*(int(ref[key]) for key in FIELDS)) for ref in refs)
        # Any edit changes the bytes. Rebuild the cache key and count instead
        # of asking the user to maintain them alongside the readable list.
        result = {"count": len(refs), "storageFormat": "liils" if extended else "liil",
                  "storageHash": str(signed_hash(raw)), "storage": base64.b64encode(raw).decode("ascii")}
    return result


def install_schema(definitions):
    integer_string = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)$", "maxLength": 20}
    # Schema shape validation is followed by exact signed integer range checks.
    props = {key: copy.deepcopy(integer_string) for key in FIELDS}
    for name in ("SelectionStorageItemLIIL", "SelectionStorageItemLIILS"):
        if PREFIX + name in definitions:
            for key in FIELDS:
                definitions[PREFIX + name]["properties"][key] = copy.deepcopy(integer_string)
    basic = {"type": "object", "additionalProperties": False, "required": list(FIELDS), "properties": props}
    extended = copy.deepcopy(basic)
    extended["required"].append("authoringToolId")
    extended["properties"]["authoringToolId"] = {"type": "string"}
    fields = {"references": {"type": "array", "items": basic},
              "referencesWithAuthoringIds": {"type": "array", "items": extended}}
    definitions[PREFIX + "SelectionStorageSlot"] = {
        "type": "object", "additionalProperties": False, "properties": fields,
        "oneOf": [{"required": [key]} for key in fields]}
    condition = definitions[PREFIX + "SelectionCondition"]
    condition["properties"].pop("storageSlot")
    condition["properties"].update(copy.deepcopy(fields))
    condition["not"] = {"required": list(fields)}
