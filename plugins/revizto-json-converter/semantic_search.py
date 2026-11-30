"""Readable Search Set shapes, with explicit limits on normalization.

Identity and reference fields are retained: folders and linked conditions need
them, and other exchange files may point to these sets. This is not the same
identity policy as a standalone Clash Test import template.
"""
import copy
import time

PREFIX = "vim.SearchProto."
NO_VALUE = {"hasCategory", "hasNoCategory", "hasProperty", "hasNoProperty", "empty", "notEmpty", "notDefined"}
ARRAYS = {"integer": "integerValues", "boolean": "integerValues", "time": "integerValues",
          "decimal": "decimalValues", "length": "decimalValues", "angle": "decimalValues",
          "area": "decimalValues", "volume": "decimalValues",
          "identifierString": "stringValues", "displayString": "stringValues"}

# Keep generated comparison groups within the application's usual group size.
# This is an execution safeguard, not a Protobuf field-size restriction.
MAX_VALUES_PER_CONDITION = 99
SPLIT_OPERATORS = {"equals", "notEquals", "lessThan", "lessOrEqual", "greaterOrEqual",
                   "greaterThan", "contains", "wildcard"}


def grouped_property(condition, fail, path):
    """Return replacement expression tokens, or None for an unchanged operand."""
    prop = condition.get("property", {})
    values = prop.get("value", {}).get("values", [])
    if len(values) <= MAX_VALUES_PER_CONDITION:
        return None
    operator = prop.get("operator")
    if operator not in SPLIT_OPERATORS:
        return None
    # A property value must differ from every excluded value, so all negative
    # groups must pass. Positive comparisons accept a match in any group.
    join = "and" if operator == "notEquals" else "or"
    tokens = [{"type": "leftBracket"}]
    for start in range(0, len(values), MAX_VALUES_PER_CONDITION):
        if start:
            tokens.append({"type": join})
        # Copy the entire condition so names, matching controls, type and nulls
        # stay attached to every chunk. Preserve duplicates and input order.
        # Slice before deep-copying, so large lists are not copied once per chunk.
        part = copy.deepcopy({**condition, "property": {**prop, "value": {
            **prop["value"], "values": values[start:start + MAX_VALUES_PER_CONDITION]}}})
        tokens.append({"type": "condition", "condition": part})
    tokens.append({"type": "rightBracket"})
    return tokens


def decode_message(obj, name, fail, path):
    result = copy.deepcopy(obj)
    if name == "vim.MarkerSearchSet":
        # UI import makes every imported entry Personal. Exposing sharing here
        # would suggest that editing it can create a shared import.
        result.pop("share", None)
        metadata = {field: result.pop(field) for field in ("created", "updated") if field in result}
        if metadata:
            result["metadata"] = metadata
        role = result.pop("nodeRole", "unknown")
        if role not in ("folder", "node"):
            fail(path, "expected a folder or Search Set node")
        result["type"] = "folder" if role == "folder" else "searchSet"
        if role == "folder":
            # Folders store hierarchy, not an executable query. A dormant body
            # must not look like a filter applied to every child of the folder.
            result.pop("query", None)
    elif name == PREFIX + "PropertyCondition.DataType":
        array = ARRAYS.get(result.get("type"))
        values = result.pop(array, []) if array else []
        nulls = result.pop("nullValues", [])
        if values:
            output = []
            for i, value in enumerate(values):
                if nulls and nulls[i]:
                    output.append(None)
                elif result.get("type") == "boolean":
                    if value not in ("0", "1"):
                        fail(path, "boolean storage must contain 0 or 1")
                    output.append(value == "1")
                else:
                    output.append(value)
            result["values"] = output
    elif name == PREFIX + "PropertyCondition" and result.get("operator") in NO_VALUE:
        value = result.pop("value", None)
        if value is not None:
            # These operators ignore the comparison values, but the type still
            # filters which properties are searched. Keep it separately instead
            # of deleting the whole value object and broadening the search.
            result["valueType"] = value.get("type", "none")
    return result


def encode_message(obj, name, fail, path):
    result = copy.deepcopy(obj)
    if name == PREFIX + "SectionBoxCondition":
        # The search evaluator uses a closed box made from exactly six planes.
        # Other counts serialize but do not execute as a section-box search.
        if len(result.get("sectioncuts", [])) != 6:
            fail(path + ".sectioncuts", "a Section Box search requires exactly 6 planes; "
                 "export a box from the application rather than adding or removing planes")
    elif name == PREFIX + "Set":
        tokens = []
        for i, token in enumerate(result.get("expression", [])):
            replacement = grouped_property(token.get("condition", {}), fail,
                                           f"{path}.expression[{i}].condition")
            tokens.extend(replacement if replacement is not None else [token])
        if "expression" in result:
            # Parentheses keep NOT, Search In and surrounding joins scoped to
            # the whole replacement. Resolution and pruning remain unchanged.
            result["expression"] = tokens
    elif name == PREFIX + "Condition":
        tokens = grouped_property(result, fail, path)
        if tokens is not None:
            # Smart selections also hold bare conditions outside token streams.
            # A local query supplies grouping without adding hierarchy pruning
            # or a first-object filter to this operand.
            result = {"searchSet": {"set": {"expression": tokens,
                                           "resolution": "any", "pruneBelowResult": False}}}
    elif name == "vim.MarkerSearchSet":
        # Dates are history, not query settings. Keep supplied history, but use
        # fresh UTC ticks for omitted dates rather than creating year-one dates.
        metadata = result.pop("metadata", {})
        now = str(621355968000000000 + time.time_ns() // 100)
        result["created"] = metadata.get("created", now)
        result["updated"] = metadata.get("updated", now)
        result["share"] = "personal"
        result["nodeRole"] = "folder" if result.pop("type") == "folder" else "node"
    elif name == PREFIX + "PropertyCondition":
        if "valueType" in result:
            result["value"] = {"type": result.pop("valueType")}
    elif name == PREFIX + "PropertyCondition.DataType" and "values" in result:
        values = result.pop("values")
        array = ARRAYS[result["type"]]
        default = "0" if array == "integerValues" else 0 if array == "decimalValues" else ""
        # Nulls live next to their values in JSON, avoiding index mistakes when
        # users copy or edit a list. Restore the parallel mask only when needed.
        result[array] = [default if value is None else ("1" if value else "0")
                         if result["type"] == "boolean" else value for value in values]
        if any(value is None for value in values):
            result["nullValues"] = [value is None for value in values]
    return result


def validate_encode_links(document, fail):
    """Reject proven local live-reference cycles without requiring project data."""
    if document["format"] != "searchSets":
        return
    sets = document["contents"]["searchSets"]
    known = {item["guid"].lower(): i for i, item in enumerate(sets)}
    edges = {identifier: [] for identifier in known}
    for identifier, index in known.items():
        query = sets[index].get("query", {})
        pending = [(query, f"contents.searchSets[{index}].query")]
        while pending:
            query, path = pending.pop()
            for i, token in enumerate(query.get("expression", [])):
                condition = token.get("condition", {})
                link = condition.get("searchSet")
                if link is None:
                    # Saved smart selections have their own snapshot/reference
                    # semantics. Their references must not become live edges
                    # merely because they share the same JSON field names.
                    continue
                location = f"{path}.expression[{i}].condition.searchSet"
                target = link.get("setRef", {}).get("guid", "").lower()
                if target and target != "00000000-0000-0000-0000-000000000000":
                    if target in known:
                        edges[identifier].append((target, location + ".setRef.guid"))
                    # A live reference takes precedence over an embedded copy.
                    # External targets need project data and are left unresolved.
                elif "set" in link:
                    pending.append((link["set"], location + ".set"))
    # Use an explicit stack so a long, valid chain does not consume Python's
    # recursion budget. Only a reference to an active ancestor is a cycle.
    colors = {}
    for origin in known:
        if colors.get(origin):
            continue
        colors[origin] = 1
        stack = [(origin, iter(edges[origin]))]
        while stack:
            source, children = stack[-1]
            edge = next(children, None)
            if edge is None:
                colors[source] = 2
                stack.pop()
                continue
            target, path = edge
            if colors.get(target) == 1:
                fail(path, "cyclic live Search Set references inside this file; "
                     "remove the reference that leads back to an earlier set")
            if not colors.get(target):
                colors[target] = 1
                stack.append((target, iter(edges[target])))


def install_schema(definitions):
    header = definitions["vim.MarkerSearchSet"]
    metadata = {field: header["properties"].pop(field) for field in ("created", "updated")}
    header["properties"].pop("share")
    header["properties"]["metadata"] = {"type": "object", "additionalProperties": False,
                                           "properties": metadata}
    header["properties"].pop("nodeRole")
    header["properties"]["type"] = {"enum": ["folder", "searchSet"]}
    header["required"] = ["guid", "type"]
    header["allOf"] = [{"if": {"properties": {"type": {"const": "folder"}}},
                         "then": {"not": {"required": ["query"]}}, "else": {"required": ["query"]}}]

    data_name = PREFIX + "PropertyCondition.DataType"
    old = definitions[data_name]
    type_schema = old["properties"]["type"]
    variants = []
    for kind in type_schema["enum"]:
        props = {"type": {"const": kind}}
        if kind in ARRAYS:
            item = {"type": "boolean"} if kind == "boolean" else old["properties"][ARRAYS[kind]]["items"]
            props["values"] = {"type": "array", "items": {"anyOf": [item, {"type": "null"}]}}
        variants.append({"type": "object", "additionalProperties": False,
                         "required": ["type"], "properties": props})
    # Empty optional value messages remain distinguishable from absent messages.
    variants.append({"type": "object", "maxProperties": 0})
    definitions[data_name] = {"oneOf": variants}

    condition = definitions[PREFIX + "PropertyCondition"]
    condition["properties"]["valueType"] = copy.deepcopy(type_schema)
    condition["allOf"] = [{
        "if": {"required": ["operator"], "properties": {"operator": {"enum": sorted(NO_VALUE)}}},
        "then": {"not": {"required": ["value"]}},
        "else": {"not": {"required": ["valueType"]}}}]
