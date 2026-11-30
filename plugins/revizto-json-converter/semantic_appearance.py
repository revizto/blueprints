"""Readable ordered appearance rules and their self-contained storage encoding.

Rule order and Search Set references affect the result. Do not sort, flatten,
expand live references, or execute a selection while converting a file.
"""
import copy
import re
import zlib

OPERATIONS = ("none", "hide", "unhide", "isolate", "color", "transparent", "isolateInTransparency",
              "resetColor", "resetTransparency", "unhideAll", "resetAllColor", "resetAllTransparency",
              "require", "unrequire", "unrequireAll", "showAll")
GLOBAL = {"unhideAll", "resetAllColor", "resetAllTransparency", "unrequireAll", "showAll"}
TRANSPARENCY = {64: 75, 128: 50, 192: 25}
LIMIT = 32 * 1024 * 1024
MASK = 2**64 - 1
P1, P2, P3, P4, P5 = 11400714785074694791, 14029467366897019727, 1609587929392839161, 9650029242287828579, 2870177450012600261


def hash64(data):
    """Standard seed-zero XXH64; empty buffers use the storage convention zero.

The hash covers its input bytes: compressed appearance rules or raw saved
selection references. Recalculate it after edits. It is an integrity/cache key,
not an identity for a rule or object.
"""
    if not data:
        return 0

    def rotate(value, count):
        value &= MASK
        return ((value << count) | (value >> (64 - count))) & MASK

    def lane(acc, word):
        return rotate(acc + word * P2, 31) * P1 & MASK

    def word(offset, size):
        return int.from_bytes(data[offset:offset + size], "little")

    offset = 0
    if len(data) >= 32:
        accumulators = [(P1 + P2) & MASK, P2, 0, -P1 & MASK]
        while offset <= len(data) - 32:
            accumulators = [lane(acc, word(offset + i * 8, 8)) for i, acc in enumerate(accumulators)]
            offset += 32
        result = sum(rotate(acc, shift) for acc, shift in zip(accumulators, (1, 7, 12, 18))) & MASK
        for acc in accumulators:
            result = ((result ^ lane(0, acc)) * P1 + P4) & MASK
    else:
        result = P5
    result = (result + len(data)) & MASK
    while offset <= len(data) - 8:
        result = (rotate(result ^ lane(0, word(offset, 8)), 27) * P1 + P4) & MASK
        offset += 8
    if offset <= len(data) - 4:
        result = (rotate(result ^ (word(offset, 4) * P1 & MASK), 23) * P2 + P3) & MASK
        offset += 4
    while offset < len(data):
        result = rotate(result ^ (data[offset] * P5 & MASK), 11) * P1 & MASK
        offset += 1
    result ^= result >> 33
    result = result * P2 & MASK
    result ^= result >> 29
    result = result * P3 & MASK
    return (result ^ (result >> 32)) & MASK


def inflate(data, fail, path):
    """Read one bounded zlib stream; reject corruption and hidden trailing data."""
    try:
        stream = zlib.decompressobj()
        raw = stream.decompress(data, LIMIT + 1)
    except zlib.error as exc:
        fail(path, f"invalid compressed rules: {exc}")
    if len(raw) > LIMIT or stream.unconsumed_tail:
        fail(path, "expanded rules exceed the 32 MiB pilot limit")
    if not stream.eof or stream.unused_data:
        fail(path, "incomplete rules or unexpected trailing compressed data")
    return raw


def decode_rule(obj, fail, path):
    result = copy.deepcopy(obj)
    kind = result.setdefault("operation", "none")
    color = result.pop("color", 0)
    if kind == "color":
        result["color"] = f"#{color & 0xFFFFFFFF:08X}"
    elif kind in ("transparent", "isolateInTransparency"):
        alpha = color & 255
        if alpha not in TRANSPARENCY:
            fail(path, "unsupported transparency encoding; expected a saved 25%, 50%, or 75% level")
        name = "surroundingTransparencyPercent" if kind == "isolateInTransparency" else "transparencyPercent"
        result[name] = TRANSPARENCY[alpha]
    # Other operations do not consume a color. Global operations ignore their
    # selection; hiding these dormant values avoids ineffective edit controls.
    if kind in GLOBAL:
        result.pop("selection", None)
    return result


def encode_rule(obj, fail, path):
    result = copy.deepcopy(obj)
    kind = result["operation"]
    if kind == "color":
        if re.fullmatch(r"#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?", result["color"]) is None:
            fail(path + ".color", "expected #RRGGBB or #RRGGBBAA")
        value = result["color"][1:]
        packed = int(value + ("FF" if len(value) == 6 else ""), 16)
        result["color"] = packed if packed < 2**31 else packed - 2**32
    elif kind in ("transparent", "isolateInTransparency"):
        name = "surroundingTransparencyPercent" if kind == "isolateInTransparency" else "transparencyPercent"
        # Transparency uses a discrete alpha level, not a tint. RGB stays zero.
        result["color"] = {percent: alpha for alpha, percent in TRANSPARENCY.items()}[result.pop(name)]
    else:
        result["color"] = 0
    return result


def install_schema(definitions):
    operation = definitions["vim.SearchProto.VisualOperation"]
    selection = operation["properties"]["selection"]
    variants = []
    for name in OPERATIONS:
        props = {"operation": {"const": name}}
        required = ["operation"]
        if name not in GLOBAL:
            props["selection"] = selection
        if name == "color":
            props["color"] = {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$"}
            required.append("color")
        elif name in ("transparent", "isolateInTransparency"):
            field = "surroundingTransparencyPercent" if name == "isolateInTransparency" else "transparencyPercent"
            props[field] = {"type": "integer", "enum": [25, 50, 75]}
            required.append(field)
        variants.append({"type": "object", "additionalProperties": False, "required": required, "properties": props})
    definitions["vim.SearchProto.VisualOperation"] = {"oneOf": variants}
    template = definitions["vim.AppearSet"]
    template["properties"].pop("guid")
    template["properties"].pop("visualOperations")
    template["properties"].pop("refs")
    template["properties"]["rules"] = {"type": "array", "items": {"$ref": "#/$defs/vim.SearchProto.VisualOperation"}}
    template["required"] = ["rules"]
    definitions["vim.AppearSetFile"]["required"] = ["templates"]
