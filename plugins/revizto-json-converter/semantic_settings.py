"""Translate stored settings into controls that make sense for the selected mode.

The binary format shares fields between several modes and retains values that
are currently inactive. This JSON view deliberately omits reviewed inactive
values. Encoding restores suitable storage values instead of recovering those
old values. The contract is to preserve the active configuration, not every byte.

This module handles meaning and defaults. The separate binary converter handles
Protobuf, identifiers, masks and file structure. The schema describes the same
mode-specific choices for editors and validators.

Some branches are intentionally unchanged until their dependencies are reviewed.
Do not infer that a field is safe to remove just because it is hidden in the UI.
The readable names and default output units are choices of this tool, rather
than promises about a public application interface.
"""
import copy
import math
import re
import struct

C = "Revizto.Clashes."
# Reviewed measured fields use feet in storage. Keeping units explicit prevents
# a bare number from depending on the exporting project's display preferences.
FACTORS = {"ft": 1.0, "m": 1 / 0.3048, "mm": 1 / 304.8}
# Simple and separate horizontal/vertical modes share one readable type. The
# measurement's shape tells the encoder which storage variant to choose.
SPLIT = {"toleranceSplit": "tolerance", "clearanceSplit": "clearance",
         "requiredObjectProximityVerticalHorizontal": "requiredObjectProximity"}
# One stored vector can describe penetration, clearance or a required-object
# search distance. Naming it by its current meaning avoids suggesting that all
# these tests have a penetration tolerance.
DISTANCES = {"tolerance": "penetrationTolerance", "clearance": "clearance",
             "directlyAbove": "verticalClearance", "directlyBelow": "verticalClearance",
             "requiredObjectProximity": "requiredProximity",
             "requiredObjectProximityAbove": "requiredDistance",
             "requiredObjectProximityBelow": "requiredDistance"}
DIRECTIONAL = {"directlyAbove", "directlyBelow", "requiredObjectProximityAbove", "requiredObjectProximityBelow"}
REQUIRED = {"requiredObjectProximity", "requiredObjectProximityAbove", "requiredObjectProximityBelow", "requiredObjectProximityInside"}
INSIDE_TOGGLE = {"hard", "tolerance"}
TOUCH_TOGGLE = {"hard"} | DIRECTIONAL
TYPES = ["hard", "clearance", "tolerance", "directlyAbove", "directlyBelow", "inside", "duplicates",
         "requiredObjectProximity", "requiredObjectProximityAbove", "requiredObjectProximityBelow", "requiredObjectProximityInside"]
EXCLUSIONS = {"sameModel": "excludeSameModel", "roomObjects": "excludeRooms", "areaObjects": "excludeAreas",
              "spaceObjects": "excludeSpaces", "zoneObjects": "excludeZones"}
SURFACES = ["topToBottom", "bottomToTop", "topToTop", "bottomToBottom"]
PAYLOADS = {"selection": "selection", "proximity": "proximity", "chainedProximity": "chainedProximity",
            "property": "property", "searchSet": "searchSet"}
NO_PAYLOAD = {"grid", "level", "room", "zone", "area", "space", "groupAllTogether"}
METADATA_SELECTORS = ("isLevel", "isRoom", "isZone", "isArea", "isSpace", "isGrid", "isRoad")
VIEW_COLORS = ("clashColorSelectionA", "clashColorSelectionB", "clashColorResolvedIgnored")
SECTION_MODEL = "sectionBoxHorizontalExtentModel"
STORED_SECTION_MODEL = "sectionBoxExtendModelLIIL"
# These pairs are stored pitch/yaw. The UI calls them vertical/horizontal.
# A preset supplies its own direction; its saved manual pair is not a control.
CAMERA_PRESETS = {"top": (-90, 0), "automatic": (0, 0), "bottom": (90, 0),
                  "left": (0, 90), "right": (0, -90), "front": (0, 0), "back": (0, 180),
                  "topFrontLeft": (-35, 45), "topFrontRight": (-35, -45),
                  "topBackLeft": (-35, 135), "topBackRight": (-35, -135)}


def camera_and_size(view, encode):
    """Expose the full UI size and one effective camera selector."""
    result = copy.deepcopy(view)
    if encode:
        if "sectionBoxSizeLimit" in result:
            # JSON measures the full size. Storage keeps half that size in feet.
            result["defaultBoxSize"] = in_feet(result.pop("sectionBoxSizeLimit")) / 2
        if "camera" in result:
            camera = result.pop("camera")
            direction = camera["direction"]
            result["cameraAngle"] = direction
            if direction == "manual":
                pitch, yaw = camera["verticalAngleDegrees"], camera["horizontalAngleDegrees"]
            else:
                pitch, yaw = CAMERA_PRESETS[direction]
            result["cameraHorizontalAngle"], result["cameraVerticalAngle"] = pitch, yaw
    else:
        if "defaultBoxSize" in result:
            # Build measured objects in feet first. The decoder applies one
            # output-unit preference to all reviewed distances afterward.
            result["sectionBoxSizeLimit"] = distance(result.pop("defaultBoxSize") * 2)
        fields = ("cameraAngle", "cameraHorizontalAngle", "cameraVerticalAngle")
        if any(name in result for name in fields):
            direction = result.pop("cameraAngle", "top")
            pitch = result.pop("cameraHorizontalAngle", 0)
            yaw = result.pop("cameraVerticalAngle", 0)
            camera = {"direction": direction}
            if direction == "manual":
                camera.update(verticalAngleDegrees=pitch, horizontalAngleDegrees=yaw)
            result["camera"] = camera
        # Current camera construction uses the selector above. Keeping the older
        # selector beside it falsely suggests two competing effective settings.
        # Omission restores its zero default without retaining a dormant value.
        result.pop("defaultCameraAngle", None)
    return result


def section_model(view, encode):
    """Expose the model reference only when the section box fits a level."""
    result = copy.deepcopy(view)
    source, target = (SECTION_MODEL, STORED_SECTION_MODEL) if encode else (STORED_SECTION_MODEL, SECTION_MODEL)
    if source in result:
        reference = result.pop(source)
        # Fit to Clash builds around the clash and does not resolve this model.
        # Dropping the dormant reference avoids suggesting that it still applies.
        # Fit to Level needs the stored reference; its opaque parts locate the
        # selected model and cannot be reconstructed from a display name alone.
        if result.get("sectionBoxFitAround", "clash") == "level":
            result[target] = reference
    return result


def view_colors(view, encode, fail, path):
    """Translate reviewed packed colors without changing their four bytes."""
    result = copy.deepcopy(view)
    for name in VIEW_COLORS:
        if name not in result:
            continue
        if encode:
            value = result[name]
            if not isinstance(value, str) or re.fullmatch(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?", value) is None:
                fail(path + "." + name, "expected #RRGGBB or #RRGGBBAA")
            # Six digits imply full opacity; eight digits retain alpha exactly.
            # Storage is signed, so colors with the red high bit set are negative.
            packed = int(value[1:] + ("FF" if len(value) == 7 else ""), 16)
            result[name] = packed if packed < 2**31 else packed - 2**32
        else:
            # The sign is a storage detail, not a negative channel. Mask it away
            # to read R, G, B, A in order and preserve even transparent colors.
            result[name] = f"#{result[name] & 0xFFFFFFFF:08X}"
    return result


def distance(value):
    """Use feet in the semantic layer; output preferences are applied afterward."""
    return {"value": value, "unit": "ft"}


def output_units(settings, unit, fail):
    """Convert only reviewed measured controls, never arbitrary numeric data.

Search property values, coordinates, legacy offsets, ratios, angles and opaque
payloads do not inherit this preference. Their unit semantics are separate.
"""
    result = copy.deepcopy(settings)

    def convert(measurement):
        for name in ("value", "horizontal", "vertical"):
            if name in measurement:
                value = measurement[name] * FACTORS[measurement["unit"]] / FACTORS[unit]
                if not math.isfinite(value):
                    fail("outputUnit", "distance is too large for the selected output unit")
                measurement[name] = value
        measurement["unit"] = unit

    rule = result.get("rule", {})
    for name in set(DISTANCES.values()):
        if name in rule:
            convert(rule[name])
    for item in result.get("grouping", {}).get("items", []):
        fields = ("distance",) if item.get("type") == "proximity" else (
            "chainingDistance", "maximumChainSize") if item.get("type") == "chainedProximity" else ()
        for name in fields:
            convert(item[name])
    view = result.get("issueViewSettings", {})
    if "sectionBoxSizeLimit" in view:
        convert(view["sectionBoxSizeLimit"])
    return result


def in_feet(value, name="value"):
    """Reject overflow before a distance reaches binary numeric storage."""
    try:
        converted = value[name] * FACTORS[value["unit"]]
    except OverflowError:
        raise ValueError("distance is too large to convert") from None
    if not math.isfinite(converted):
        raise ValueError("distance must remain finite after unit conversion")
    if value[name] != 0 and converted == 0:
        raise ValueError("nonzero distance is too small after unit conversion; it would become zero")
    return converted


def rule_properties(kind):
    """List active controls so errors and generated schemas share one policy."""
    names = {"type", "objects", "ignore", "ignoreClashesWithinSameElement"}
    if kind in DISTANCES:
        names.add(DISTANCES[kind])
    if kind in INSIDE_TOGGLE:
        names.add("treatContainedObjectsAsClashes")
    if kind in TOUCH_TOGGLE:
        names.add("treatTouchingAsClash")
    if kind in DIRECTIONAL:
        names.add("surfaces")
    if kind in REQUIRED:
        names.add("requiredObjectCount")
    return names


def decode_rule(raw, fail, path):
    """Export effective controls and discard only reviewed dormant rule values.

Input is a dictionary already decoded from the binary format, not binary data.
Missing scalar values below use storage defaults, not new-test UI defaults.
"""
    raw_type = raw.get("type", "hard")
    kind = SPLIT.get(raw_type, raw_type)
    opts = raw.get("options", {})
    result = {"type": kind, "objects": "elements" if raw.get("isCollideAsFirstObject", False) else "geometries",
              "ignore": {name: opts.get(native, False) for name, native in EXCLUSIONS.items()}}
    # The calculation reads this independently of Elements/Geometries mode.
    # Retain it even though its UI control may be disabled for Elements.
    result["ignoreClashesWithinSameElement"] = not raw.get("isCollideInFirstObject", False)
    if kind != "duplicates":
        # For ordinary modes this chooses whether duplicate geometry is ignored.
        # The Duplicate mode itself uses that storage area to perform matching,
        # so presenting it as an ignore-duplicates control would be misleading.
        result["ignore"]["duplicates"] = opts.get("duplicateCheck", "none")
    elif opts.get("duplicateCheck", "none") not in ("none", "similar"):
        fail(path, "non-default Duplicate comparison mode is not mapped by this profile")
    if kind in INSIDE_TOGGLE:
        # Storage uses exclusion flags; readable controls describe what counts
        # as a clash, so their boolean sense is reversed.
        result["treatContainedObjectsAsClashes"] = not opts.get("excludeInside", False)
    if kind in TOUCH_TOGGLE:
        result["treatTouchingAsClash"] = not opts.get("excludeTouching", False)
    if kind in DISTANCES:
        vector = raw.get("tolerance", {})
        normalize = (lambda v: v) if kind in REQUIRED else abs
        # Ordinary distance modes normalize negative stored values to magnitude.
        # Required-object modes do not share that reviewed normalization; leave
        # a negative value for validation to reject instead of silently fixing it.
        if raw_type in SPLIT:
            # A separate vertical value is meaningful only for split modes.
            # The third vector component is restored from horizontal on encode.
            measurement = {"horizontal": normalize(vector.get("x", 0)), "vertical": normalize(vector.get("y", 0)), "unit": "ft"}
        else:
            measurement = distance(normalize(vector.get("x", 0)))
        result[DISTANCES[kind]] = measurement
    if kind in DIRECTIONAL:
        surface = opts.get("verticalRelation", "default")
        if surface == "default":
            # The legacy zero selector has conflicting interpretations in the
            # inspected implementation. Guessing here could change a test.
            fail(path + ".surfaces", "stored surface mode 0 is ambiguous; select and save surfaces in Revizto before exporting")
        result["surfaces"] = surface
        if surface in ("topToBottom", "bottomToTop"):
            # A choice between the two distance algorithms applies to opposite
            # surfaces. Same-surface measurements have no such active control.
            result["distanceCalculation"] = "extremePoints" if opts.get("ignoreVerticalDistance", False) else "vertical"
    if kind in REQUIRED:
        # A stored count of zero means one required object during calculation.
        result["requiredObjectCount"] = raw.get("requiredObjectCount", 0) or 1
    return result


def encode_rule(rule):
    """Restore shared fields from validated controls for the selected mode.

An inactive distance is deliberately zero. An active distance must have been
provided and validated; these defaults must never replace missing active input.
"""
    kind = rule["type"]
    raw_type = kind
    vector = {"x": 0.0, "y": 0.0, "z": 0.0}
    if kind in DISTANCES:
        value = rule[DISTANCES[kind]]
        if "horizontal" in value:
            # Separate dimensions select the split storage variant automatically.
            raw_type = {v:k for k,v in SPLIT.items()}[kind]
            x, y = in_feet(value, "horizontal"), in_feet(value, "vertical")
        else:
            x = y = in_feet(value)
        # Horizontal applies to both horizontal axes; vertical is the middle
        # component. A single distance therefore fills all three components.
        vector = {"x": x, "y": y, "z": x}
    opts = {**{native: rule["ignore"][name] for name, native in EXCLUSIONS.items()},
            "duplicateCheck": rule["ignore"].get("duplicates", "none"),
            "excludeInside": not rule.get("treatContainedObjectsAsClashes", True),
            "excludeTouching": not rule.get("treatTouchingAsClash", True),
            "verticalRelation": rule.get("surfaces", "default"),
            "ignoreVerticalDistance": rule.get("distanceCalculation") == "extremePoints"}
    # These bits are inactive outside their modes. Preserve only active choices.
    if kind not in INSIDE_TOGGLE:
        opts["excludeInside"] = False
    if kind not in TOUCH_TOGGLE:
        opts["excludeTouching"] = False
    return {"type": raw_type, "isCollideAsFirstObject": rule["objects"] == "elements",
            "isCollideInFirstObject": not rule.get("ignoreClashesWithinSameElement", True),
            "tolerance": vector, "options": opts,
            "requiredObjectCount": rule.get("requiredObjectCount", 0)}


def decode_group(item, fail, path):
    """Keep only the parameters consumed by the selected grouping variant."""
    kind = item.get("type", "selection")
    if kind in NO_PAYLOAD:
        # These reviewed variants need their type, not the other saved variants.
        return {"type": kind}
    payload = item.get(PAYLOADS.get(kind), {})
    if kind == "proximity":
        # Ordinary Proximity stores half the UI distance. Export the full UI
        # quantity so clients do not need to know the storage convention.
        return {"type": kind, "distance": distance(2 * payload.get("distance", 0))}
    if kind == "chainedProximity":
        # Chained distances are stored directly. Do not apply the ordinary
        # Proximity factor merely because both modes contain a distance field.
        return {"type": kind, "chainingDistance": distance(payload.get("distance", 0)),
                "maximumChainSize": distance(payload.get("maxChainLength", 0))}
    if kind == "selection":
        return {"type": kind, "selection": {"select": payload.get("select", "elementA")}}
    if kind == "property":
        return {"type": kind, "property": {"select": payload.get("select", "elementA"),
                                                **({"condition": payload["condition"]} if "condition" in payload else {})}}
    if kind == "searchSet":
        return {"type": kind, "searchSet": copy.deepcopy(payload)}
    # Road is outside the reviewed wrapper switch. Retain all its known fields.
    return copy.deepcopy(item)


def encode_group(item):
    """Reverse the reviewed grouping representation and its distance scaling."""
    kind = item["type"]
    if kind == "proximity":
        # Undo the UI-distance expansion exactly once, after converting units.
        return {"type": kind, "proximity": {"distance": in_feet(item["distance"]) / 2}}
    if kind == "chainedProximity":
        return {"type": kind, "chainedProximity": {"distance": in_feet(item["chainingDistance"]),
                                                   "maxChainLength": in_feet(item["maximumChainSize"])}}
    return copy.deepcopy(item)


# Each entry gives the readable name, controlling storage flag, stored value
# name, and value used when an enabled field has no explicit stored payload.
# None remains distinct from an absent override: it enables a nullable override
# with no value, rather than allowing stamp inheritance to supply one.
OVERRIDES = {"assignee": ("assignee", "assignee", None), "priority": ("priority", "priority", "none"),
             "deadline": ("deadline", "deadline", None), "watchers": ("watchers", "watchers", []),
             "watcherTags": ("watcherTags", "tags", []), "customType": ("customType", "customType", None)}


def automation_view(value, encode):
    """Separate stamp inheritance from explicit field overrides.

The presence of a value in storage is not sufficient: its enable flag decides
whether it is an override. Dormant stored values are omitted. Conversely, an
explicit null override must retain its enable flag when encoded.
"""
    result = copy.deepcopy(value)
    if encode:
        stamp = result.pop("stamp", None)
        overrides = result.pop("overrides", {})
        fields = {"stamp": stamp is not None, **{flag: name in overrides for name, (flag, _, _) in OVERRIDES.items()}}
        result["fields"] = fields
        if stamp is not None:
            if "guid" in stamp:
                result["stampGuid"] = stamp["guid"]
            if "abbreviation" in stamp:
                result["stamp"] = stamp["abbreviation"]
        for name, (_, native, _) in OVERRIDES.items():
            if name in overrides and overrides[name] is not None:
                # A null override keeps its flag above but writes no payload.
                result[native] = copy.deepcopy(overrides[name])
    else:
        fields = result.pop("fields", {})
        stamp = result.pop("stamp", None)
        guid = result.pop("stampGuid", None)
        if fields.get("stamp", False):
            result["stamp"] = {**({"guid": guid} if guid is not None else {}),
                               **({"abbreviation": stamp} if stamp is not None else {})}
        overrides = {}
        for name, (flag, native, default) in OVERRIDES.items():
            stored = result.pop(native, copy.deepcopy(default))
            if fields.get(flag, False):
                # A disabled explicit field may inherit from the stamp. Do not
                # turn its stale stored value into a new manual override.
                overrides[name] = stored
        if overrides:
            result["overrides"] = overrides
    return result


def advanced_automation_view(value, encode):
    """Use the same override rules for nested Create Issue actions.

Other action/condition data is traversed without inventing a pruning policy for
whether an entire advanced rule will execute.
"""
    if isinstance(value, list):
        return [advanced_automation_view(item, encode) for item in value]
    if isinstance(value, dict):
        return {key: automation_view(child, encode) if key == "createIssue" else advanced_automation_view(child, encode)
                for key, child in value.items()}
    return value


def transform_settings(settings, encode, fail, path):
    """Transform reviewed branches on a copy; leave unreviewed branches intact."""
    result = copy.deepcopy(settings)
    if "issueViewSettings" in result:
        view = camera_and_size(result["issueViewSettings"], encode)
        view = section_model(view, encode)
        result["issueViewSettings"] = view_colors(view, encode, fail, path + ".issueViewSettings")
    if result.get("clashMetadata", {}).get("collectAll", False):
        # Collect All enables every supported category regardless of each saved
        # selector. Hide those dormant choices so false cannot look like an
        # exclusion. Encoding resets them; turning Collect All off later starts
        # with no explicit selections. Grouping requirements remain independent.
        result["clashMetadata"] = {"collectAll": True}
        if encode:
            result["clashMetadata"].update({name: False for name in METADATA_SELECTORS})
    if "rule" in result:
        result["rule"] = encode_rule(result["rule"]) if encode else decode_rule(result["rule"], fail, path + ".rule")
    if "grouping" in result:
        result["grouping"]["items"] = [encode_group(item) if encode else decode_group(item, fail, f"{path}.grouping.items[{i}]")
                                         for i, item in enumerate(result["grouping"].get("items", []))]
    if "levelModel" in result:
        # Project source uses the target project's level configuration. Keeping
        # dormant custom-model details would falsely suggest they still apply.
        level = result["levelModel"]
        if encode:
            result["levelModel"] = {"isUseThisSettings": level["source"] == "custom"}
            if level["source"] == "custom":
                result["levelModel"].update(linkIdNamed=level["model"], isUseLevelAboveClash=level["useLevelAboveClash"])
        else:
            result["levelModel"] = {"source": "project"}
            if level.get("isUseThisSettings", False):
                result["levelModel"] = {"source": "custom", "model": level.get("linkIdNamed", {}),
                                         "useLevelAboveClash": level.get("isUseLevelAboveClash", False)}
    if "issueAutomation" in result:
        automation = automation_view(result["issueAutomation"], encode)
        if "advancedAutomationData" in automation:
            automation["advancedAutomationData"] = advanced_automation_view(automation["advancedAutomationData"], encode)
        result["issueAutomation"] = automation
    return result


def prevalidate(document, fail):
    """Explain mode errors before the schema reports a generic variant failure.

Reject inapplicable controls instead of ignoring edits that cannot affect this
mode. Also require newly active controls after a user changes the test type.
"""
    if document.get("format") != "clashTests":
        return
    contents = document.get("contents", {})
    if not isinstance(contents, dict) or not isinstance(contents.get("tests"), list):
        return
    for i, test in enumerate(contents["tests"]):
        if not isinstance(test, dict) or not isinstance(test.get("settings"), dict):
            continue
        rule = test["settings"].get("rule")
        if not isinstance(rule, dict) or rule.get("type") not in TYPES:
            continue
        path = f"contents.tests[{i}].settings.rule"
        kind = rule["type"]
        allowed = rule_properties(kind)
        if kind in DIRECTIONAL and rule.get("surfaces") in ("topToBottom", "bottomToTop"):
            allowed.add("distanceCalculation")
        extra = set(rule) - allowed
        if extra:
            fail(path, f"{', '.join(sorted(extra))} is not applicable to {kind} with these settings")
        missing = allowed - set(rule)
        if missing:
            fail(path, "required for " + kind + ": " + ", ".join(sorted(missing)))
        if kind in DISTANCES:
            value = rule.get(DISTANCES[kind])
            if isinstance(value, dict):
                numbers = [value.get("value")] if "value" in value else [value.get("horizontal"), value.get("vertical")]
                def valid_number(n):
                    try:
                        return type(n) in (int, float) and math.isfinite(n) and n >= 0
                    except OverflowError:
                        return False
                valid = all(valid_number(n) for n in numbers)
                if not valid:
                    fail(path + "." + DISTANCES[kind], "expected finite nonnegative distances")
                if kind in ("clearance", "tolerance") and not any(numbers):
                    # Zero can normalize these modes into Hard. It is not a
                    # harmless fallback for a forgotten active measurement.
                    fail(path + "." + DISTANCES[kind], "zero distance changes calculation to Hard; use a positive distance or choose hard")


def validate_encode_limits(document, fail):
    """Refuse out-of-range edits while allowing inspection of original exports."""
    if document["format"] != "clashTests":
        return
    for i, test in enumerate(document["contents"]["tests"]):
        view = test["settings"].get("issueViewSettings", {})
        zoom = view.get("defaultZoomFactor")
        if zoom is not None and not 0 <= zoom <= 1:
            # A normalized zoom factor is a fraction, not a percentage. Reject
            # edits instead of relying on application paths to clamp them.
            fail(f"contents.tests[{i}].settings.issueViewSettings.defaultZoomFactor",
                 "expected a zoom factor from 0 to 1 inclusive (for example, 0.5); "
                 "values outside this range are clamped by the application")
        for j, group in enumerate(test["settings"].get("grouping", {}).get("items", [])):
            kind = group["type"]
            fields = ("distance",) if kind == "proximity" else (
                "chainingDistance", "maximumChainSize") if kind == "chainedProximity" else ()
            for field in fields:
                path = f"contents.tests[{i}].settings.grouping.items[{j}].{field}"
                try:
                    feet = in_feet(group[field])
                    stored = struct.unpack("<f", struct.pack("<f", feet / 2 if kind == "proximity" else feet))[0]
                    # Regular grouping can use twice its stored radius. Chained
                    # grouping compares squared stored distances. Check these
                    # operations too, not just whether the input field fits.
                    calculated = struct.unpack("<f", struct.pack("<f", 2 * stored if kind == "proximity" else stored * stored))[0]
                except (OverflowError, struct.error):
                    fail(path, "distance is too large for numeric grouping calculations")
                except ValueError as exc:
                    fail(path, str(exc))
                if not math.isfinite(calculated):
                    fail(path, "distance is too large for numeric grouping calculations")
                if feet != 0 and (stored == 0 or calculated == 0):
                    fail(path, "nonzero distance is too small for numeric grouping calculations; it would become zero")


def install_schema(definitions):
    """Replace generic stored-message shapes with the reviewed JSON shapes.

This keeps editor suggestions and schema validation aligned with conversion.
The numeric profile and binary field definitions themselves are not changed.
"""
    raw = copy.deepcopy(definitions)
    view_schema = definitions[C + "SClashesTestIssueViewSettings"]
    for name in ("defaultBoxSize", "defaultCameraAngle", "cameraAngle", "cameraHorizontalAngle", "cameraVerticalAngle"):
        view_schema["properties"].pop(name)
    view_schema["properties"]["sectionBoxSizeLimit"] = {
        "type": "object", "additionalProperties": False, "required": ["value", "unit"],
        "properties": {"value": {"type": "number", "minimum": 0}, "unit": {"enum": list(FACTORS)}},
        "description": "Full UI size limit; encoding converts to half-size in feet."}
    view_schema["properties"]["camera"] = {"oneOf": [
        {"type": "object", "additionalProperties": False, "required": ["direction"],
         "properties": {"direction": {"enum": list(CAMERA_PRESETS)}}},
        {"type": "object", "additionalProperties": False,
         "required": ["direction", "verticalAngleDegrees", "horizontalAngleDegrees"],
         "properties": {"direction": {"const": "manual"},
                        "verticalAngleDegrees": {"type": "number", "minimum": -90, "maximum": 90},
                        "horizontalAngleDegrees": {"type": "number"}}}]}
    view_schema["properties"][SECTION_MODEL] = view_schema["properties"].pop(STORED_SECTION_MODEL)
    view_schema["allOf"] = [{
        "if": {"required": ["sectionBoxFitAround"], "properties": {"sectionBoxFitAround": {"const": "level"}}},
        "then": {}, "else": {"not": {"required": [SECTION_MODEL]}}}]
    for name in VIEW_COLORS:
        definitions[C + "SClashesTestIssueViewSettings"]["properties"][name] = {
            "type": "string", "pattern": r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$",
            "description": "#RRGGBBAA; #RRGGBB input implies full opacity. Output uses eight uppercase hex digits."}
    metadata = copy.deepcopy(raw[C + "SClashesTestClashMetadata"])
    metadata["properties"]["collectAll"] = {"const": False}
    definitions[C + "SClashesTestClashMetadata"] = {"oneOf": [
        {"type": "object", "additionalProperties": False, "required": ["collectAll"],
         "properties": {"collectAll": {"const": True}}}, metadata]}
    number = {"type": "number", "minimum": 0}
    units = {"type": "string", "enum": list(FACTORS)}
    scalar_distance = {"type": "object", "additionalProperties": False, "required": ["value", "unit"],
                       "properties": {"value": number, "unit": units}}
    split_distance = {"type": "object", "additionalProperties": False,
                      "required": ["horizontal", "vertical", "unit"],
                      "properties": {"horizontal": number, "vertical": number, "unit": units}}
    variants = []
    for kind in TYPES:
        ignore = {name: {"type": "boolean"} for name in EXCLUSIONS}
        if kind != "duplicates":
            ignore["duplicates"] = {"enum": ["none", "similar", "strict"]}
        props = {"type": {"const": kind}, "objects": {"enum": ["elements", "geometries"]},
                 "ignore": {"type": "object", "additionalProperties": False, "required": list(ignore), "properties": ignore}}
        for name in rule_properties(kind) - set(props):
            if name in DISTANCES.values():
                scalar, split = copy.deepcopy(scalar_distance), copy.deepcopy(split_distance)
                if kind in ("clearance", "tolerance"):
                    scalar["properties"]["value"]["exclusiveMinimum"] = 0
                    split["anyOf"] = [{"properties": {axis: {"exclusiveMinimum": 0}}} for axis in ("horizontal", "vertical")]
                props[name] = {"oneOf": [scalar, split]} if kind in ("clearance", "tolerance", "requiredObjectProximity") else scalar
            elif name == "surfaces":
                props[name] = {"enum": SURFACES}
            elif name == "requiredObjectCount":
                props[name] = {"type": "integer", "minimum": 1, "maximum": 2**31-1}
            else:
                props[name] = {"type": "boolean"}
        props["ignoreClashesWithinSameElement"] = {"type": "boolean"}
        if kind in DIRECTIONAL:
            props["distanceCalculation"] = {"enum": ["vertical", "extremePoints"]}
        variant = {"type": "object", "additionalProperties": False,
                   "required": sorted(rule_properties(kind)), "properties": props}
        if kind in DIRECTIONAL:
            variant["allOf"] = [{"if": {"properties": {"surfaces": {"enum": ["topToBottom", "bottomToTop"]}}},
                                 "then": {"required": ["distanceCalculation"]},
                                 "else": {"not": {"required": ["distanceCalculation"]}}}]
        variants.append(variant)
    definitions[C + "SClashesTestRule"] = {"oneOf": variants}
    grouping = raw[C + "SClashesTestGrouping.Item"]["properties"]
    variants = []
    for kind in list(PAYLOADS) + sorted(NO_PAYLOAD) + ["road"]:
        props = {"type": {"const": kind}}
        if kind == "proximity":
            props["distance"] = scalar_distance
        elif kind == "chainedProximity":
            props.update(chainingDistance=scalar_distance, maximumChainSize=scalar_distance)
        elif kind in PAYLOADS:
            props[PAYLOADS[kind]] = grouping[PAYLOADS[kind]]
        elif kind == "road":
            # Keep the original known shape until this variant is reviewed.
            props = {**grouping, "type": {"const": kind}}
        variants.append({"type": "object", "additionalProperties": False,
                         "required": ["type"] if kind == "road" else list(props), "properties": props})
    definitions[C + "SClashesTestGrouping.Item"] = {"oneOf": variants}
    definitions[C + "SClashesTestLevelModel"] = {"oneOf": [
        {"type": "object", "additionalProperties": False, "required": ["source"], "properties": {"source": {"const": "project"}}},
        {"type": "object", "additionalProperties": False, "required": ["source", "model", "useLevelAboveClash"],
         "properties": {"source": {"const": "custom"}, "model": raw[C + "SClashesTestLevelModel"]["properties"]["linkIdNamed"],
                        "useLevelAboveClash": {"type": "boolean"}}}]}
    for name in ("SClashesTestIssueAutomation", "SAdvancedAutomationActionCreateIssue"):
        props = copy.deepcopy(raw[C + name]["properties"])
        props.pop("fields")
        stamp_guid = props.pop("stampGuid")
        stamp_name = props.pop("stamp")
        overrides = {}
        for label, (_, native, default) in OVERRIDES.items():
            item = props.pop(native)
            overrides[label] = {"anyOf": [item, {"type": "null"}]} if default is None else item
        props["stamp"] = {"type": "object", "additionalProperties": False,
                          "properties": {"guid": stamp_guid, "abbreviation": stamp_name}}
        props["overrides"] = {"type": "object", "additionalProperties": False, "properties": overrides}
        definitions[C + name] = {"type": "object", "additionalProperties": False, "properties": props}
