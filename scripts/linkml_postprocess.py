#!/usr/bin/env python3
"""Post-process LinkML generator output for JSON-LD / discoverability fidelity.

The LinkML generators (`gen-json-schema`, `gen-jsonld-context`) produce faithful
*validation* artifacts but drop a handful of things the legacy hand-rolled
generator emitted and that downstream consumers (Google Dataset Search, JSON-LD
processors) rely on. This module re-applies those, driven generically from a
`linkml_runtime.SchemaView` so the same logic works for every schema:

  a. Publish the `schema:` prefix, not the internal `sdo:` workaround label.
  b. Inject the `@type` const for the tree_root class (schema.org node type).
  c. Add `@container: @set` (or `@list` for numeric ranges) to multivalued terms.
  d. Fix the self-referential `@id` LinkML emits for reserved slots (e.g. `name`).
  e. Surface `exact_mappings` (secondary IRIs) in the published context.
  f. Add a per-property `title` to schema.json (snake_case -> Title Case).

The `sdo`-prefix workaround exists only to dodge a `schema:` vs `linkml:types`
collision at generation time; it must never leak into published artifacts.
"""
from __future__ import annotations

from typing import Any, Dict

from linkml_runtime import SchemaView

# The internal prefix label used in the LinkML source to dodge the
# `schema:` (https) vs linkml:types `schema:` (http) collision, and the
# published label/URI it must be normalized back to.
SDO_INTERNAL_PREFIX = "sdo"
SDO_PUBLISHED_PREFIX = "schema"
SDO_NAMESPACE = "https://schema.org/"

_NUMERIC_RANGES = {"integer", "float", "double", "decimal"}

# The name a dataset gives a column of its own in a table of a family that opts in with the
# schema-level annotation `custom_columns: true`. No family defines a column that matches it.
CUSTOM_COLUMN_PATTERN = "^custom_[a-z][a-z0-9_]*$"

# The name a program gives a key of its own in a map of `bdm:` keys (the event family's
# `extensions`), in a family that opts in with the schema-level annotation
# `custom_keys_prefixed: true`. BDM's own keys take the prefix `bdm:`.
CUSTOM_KEY_PATTERN = "^custom:[a-z][a-z0-9_]*$"


def _title_case(name: str) -> str:
    """`pretty_name` -> `Pretty Name` (mirrors legacy auto-titling)."""
    return name.split(":")[-1].replace("_", " ").title()


def _to_published_curie(curie_or_uri: str) -> str:
    """Rewrite an `sdo:...` CURIE to `schema:...`; leave everything else alone."""
    if curie_or_uri.startswith(SDO_INTERNAL_PREFIX + ":"):
        return SDO_PUBLISHED_PREFIX + ":" + curie_or_uri[len(SDO_INTERNAL_PREFIX) + 1:]
    return curie_or_uri


def _slot_uri_published(sv: SchemaView, slot) -> str:
    """slot_uri in published (`schema:`) CURIE form, or a sensible default."""
    uri = slot.slot_uri
    if not uri:
        # LinkML falls back to default_prefix:slot_name when slot_uri is unset.
        return uri
    return _to_published_curie(uri)


def postprocess_schema(schema: Dict[str, Any], sv: SchemaView) -> Dict[str, Any]:
    """Apply schema.json transforms (a-type-const, f-titles, a-sdo-normalize, g-versioned-$id)."""
    tree_root = _tree_root_class(sv)

    # (g) Versioned, self-identifying `$id` (VERSIONING.md: each release bumps `$id`,
    # and snapshots under versions/vYY.MMDD/ must carry their own immutable identifier).
    # LinkML emits the bare schema `id`; restore the `.../vYY.MMDD/schema.json` form.
    schema_id = str(sv.schema.id).rstrip("/")
    if sv.schema.version:
        schema["$id"] = f"{schema_id}/v{sv.schema.version}/schema.json"

    # (h) Union ranges: LinkML emits `anyOf` for an `any_of` slot but *also* leaves the
    # default range's `type` beside it. JSON Schema applies both, so `type: string` +
    # `anyOf: [string, integer]` silently means "string only" — the union never takes
    # effect. Drop the redundant sibling so the artifact means what the source says.
    # A multivalued union carries the pair on its `items`, so the same applies there.
    for props in _iter_property_blocks(schema):
        for pschema in props.values():
            if not isinstance(pschema, dict):
                continue
            for node in (pschema, pschema.get("items")):
                if isinstance(node, dict) and "anyOf" in node:
                    node.pop("type", None)

    # (i) Open value sets: an enum annotated `exhaustive: false` documents its known
    # values without closing the set (custom labels are allowed by the field's own
    # documentation). Strip the JSON-Schema `enum` constraint from its $def so such
    # values stay valid; the $def keeps its title/description/`type: string`.
    defs = schema.get("$defs")
    if isinstance(defs, dict):
        for ename, edef in sv.all_enums().items():
            ann = (edef.annotations or {})
            a = ann.get("exhaustive") if hasattr(ann, "get") else getattr(ann, "exhaustive", None)
            if a is not None and a.value in (False, "false"):
                d = defs.get(str(ename))
                if isinstance(d, dict):
                    d.pop("enum", None)

    # (j) Custom columns: a family annotated `custom_columns: true` lets a dataset add
    # columns of its own to any table, each named by CUSTOM_COLUMN_PATTERN. Every class
    # keeps `additionalProperties: false`, so any other undefined column is still refused.
    # The tree_root is the container of the tables, not a table, and is left as it is.
    if isinstance(defs, dict) and _schema_annotation_json(sv, "custom_columns") is True:
        for cname in sv.all_classes():
            d = defs.get(str(cname))
            if isinstance(d, dict) and (tree_root is None or str(cname) != str(tree_root.name)):
                d["patternProperties"] = {CUSTOM_COLUMN_PATTERN: {}}

    # (k) Custom keys: a family annotated `custom_keys: true` describes one document, not a
    # set of tables, and lets it add keys of its own in every mapping, the root included,
    # each named by CUSTOM_COLUMN_PATTERN. Every closed class gets the pattern; the root,
    # which LinkML leaves open, is closed the same way, so any other undefined key is refused.
    if isinstance(defs, dict) and _schema_annotation_json(sv, "custom_keys") is True:
        for d in defs.values():
            if isinstance(d, dict) and d.get("additionalProperties") is False:
                d["patternProperties"] = {CUSTOM_COLUMN_PATTERN: {}}
        schema["additionalProperties"] = False
        schema["patternProperties"] = {CUSTOM_COLUMN_PATTERN: {}}

    # (m) Prefixed custom keys: a family annotated `custom_keys_prefixed: true` lets a program
    # add keys of its own, named by CUSTOM_KEY_PATTERN, to each class that carries the same
    # annotation (the event family's three maps of `bdm:` keys). The class stays closed, so a
    # `bdm:` key it does not declare, and a key with neither prefix, are refused.
    if isinstance(defs, dict) and _schema_annotation_json(sv, "custom_keys_prefixed") is True:
        for cname, cdef in sv.all_classes().items():
            ann = cdef.annotations or {}
            a = ann.get("custom_keys_prefixed") if hasattr(ann, "get") else getattr(ann, "custom_keys_prefixed", None)
            d = defs.get(str(cname))
            if a is not None and a.value in (True, "true") and isinstance(d, dict):
                d["patternProperties"] = {CUSTOM_KEY_PATTERN: {}}
                d["additionalProperties"] = False

    # (l) The instrument family's shapes that LinkML does not emit (see _instrument_shapes).
    if str(sv.schema.name) == "instrument" and isinstance(defs, dict):
        _instrument_shapes(schema)

    # (f) Per-property titles on every `properties` block (top-level + $defs).
    for props in _iter_property_blocks(schema):
        for pname, pschema in props.items():
            if pname.startswith("@"):
                continue
            if isinstance(pschema, dict) and "title" not in pschema:
                pschema["title"] = _title_case(pname)

    # (b) @type const for the tree_root class, in the published `schema:` form.
    # Skipped for an abstract tree_root: an abstract umbrella (e.g. event's
    # EventDocument = Event | EventBatch) is not itself a concrete node type, so a
    # single top-level @type const would be wrong. Concrete roots are unchanged.
    if tree_root is not None and not tree_root.abstract:
        class_uri = sv.get_uri(tree_root, expand=False)  # e.g. sdo:DataCatalog
        const = _to_published_curie(class_uri)
        # Inject into the top-level (root) properties block only.
        props = schema.get("properties")
        if isinstance(props, dict):
            type_entry = {
                "const": const,
                "title": "Type",
                "description": (
                    "JSON-LD node type (rdf:type) for schema.org / "
                    "Google Dataset Search discoverability."
                ),
            }
            # Place @type first for readability.
            schema["properties"] = {"@type": type_entry, **props}

    # (h) Abstract tree_root -> root `oneOf` over its concrete descendants.
    # gen-json-schema emits a bare permissive `type: object` root for an abstract
    # tree_root; replace its validation with a oneOf of the non-abstract descendant
    # `$defs` (e.g. Event, EventBatch), preserving $defs/$schema/$id/title/version.
    if tree_root is not None and tree_root.abstract:
        _abstract_root_to_oneof(schema, sv, tree_root)

    # (a) Normalize any lingering `sdo:` CURIE strings (e.g. const values) to `schema:`.
    _normalize_sdo_in_place(schema)

    return schema


# A language tag, as the dataset card writes one.
LANGUAGE_TAG_PATTERN = "^[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*$"

# The seven exit conditions, the six kinds of trial event and the three control items.
_EXIT_KEYS = ["trial_count", "success_count", "failure_count",
              "consecutive_failure_count", "completed_trial_count", "window_duration", "when"]
_EXIT_COUNTS = ["trial_count", "success_count", "failure_count", "consecutive_failure_count",
                "completed_trial_count"]
_EVENT_KINDS = ["instruction", "stimulus", "options", "response", "outcome", "feedback"]
_CONTROL_KEYS = ["repeat", "parallel", "if"]


def _required_one(keys):
    return [{"required": [k]} for k in keys]


def _none_of(keys):
    return {"not": {"anyOf": _required_one(keys)}}


# The event keys that only some kinds of event take (the released `depends_on`, `via`, and
# `discloses` stay allowed on every kind).
_EVENT_KEY_KINDS = {
    "stochastic": ["instruction", "stimulus", "options", "outcome", "feedback"],
    "distribution": ["instruction", "stimulus", "options", "outcome", "feedback"],
    "veridical": ["stimulus", "feedback", "outcome"],
    "visible_at_response": ["stimulus"],
    "components": ["options"],
    "task_spec": ["response"],
    "confidence_scale": ["response"],
}
# A key an event may carry beyond the schema's own: a `custom_` key, or a column of the trial
# family, which scripts/check_instrument.py checks by name and value.
_EVENT_EXTRA_KEY_PATTERN = "^[a-z][a-z0-9_]*$"


def _trial_item_shapes(item: Dict[str, Any]) -> None:
    """An event of exactly one kind, or a control item with exactly one control key."""
    props = item["properties"]
    nonempty = {"type": "string", "minLength": 1}
    items = {"type": "array", "minItems": 1, "items": {"$ref": "#/$defs/TrialItem"}}
    props["repeat"] = {"description": props["repeat"].get("description", ""), "oneOf": [
        {"type": "integer", "minimum": 1},
        nonempty,
        {"type": "object", "required": ["until"], "additionalProperties": False,
         "properties": {"until": nonempty}, "patternProperties": {CUSTOM_COLUMN_PATTERN: {}}},
    ]}
    props["parallel"] = {"description": props["parallel"].get("description", ""),
                         "type": "array", "minItems": 2,
                         "items": {"type": "array", "minItems": 1,
                                   "items": {"$ref": "#/$defs/TrialItem"}}}
    props["if"] = {"description": props["if"].get("description", ""), **nonempty}
    props["task_spec"] = {"description": props["task_spec"].get("description", ""), **nonempty}
    # A confidence scale: its levels in order, two words or more, or its two ends, as numbers.
    # No level twice, and two different ends; the first end may be the larger number.
    props["confidence_scale"] = {"description": props["confidence_scale"].get("description", ""), "oneOf": [
        {"type": "array", "minItems": 2, "uniqueItems": True, "items": nonempty},
        {"type": "array", "minItems": 2, "maxItems": 2, "uniqueItems": True, "items": {"type": "number"}},
    ]}
    props["do"] = {"description": props["do"].get("description", ""), **items}
    # Open to the columns of the trial family, which the schema cannot list; every key is
    # lowercase, and the checker refuses one that is neither a column nor `custom_`.
    item["additionalProperties"] = True
    item.pop("patternProperties", None)
    item["propertyNames"] = {"pattern": _EVENT_EXTRA_KEY_PATTERN}
    control_names = _CONTROL_KEYS + ["do"]
    event = {**_none_of(control_names), "allOf": [
        {"if": {"required": [key]}, "then": {"anyOf": _required_one(kinds)}}
        for key, kinds in _EVENT_KEY_KINDS.items()] + [
        {"if": {"required": ["distribution"]},
         "then": {"required": ["stochastic"], "properties": {"stochastic": {"const": True}}}}]}
    control = {
        **_none_of(_EVENT_KINDS),
        "oneOf": _required_one(_CONTROL_KEYS),
        "propertyNames": {"anyOf": [{"enum": control_names}, {"pattern": CUSTOM_COLUMN_PATTERN}]},
        "allOf": [
            {"if": {"anyOf": _required_one(["repeat", "if"])}, "then": {"required": ["do"]}},
            {"if": {"required": ["parallel"]}, "then": _none_of(["do"])},
        ],
    }
    item["oneOf"] = [{"required": [k], **event} for k in _EVENT_KINDS] + [control]


def _task_spec_shapes(schema: Dict[str, Any]) -> None:
    """The shapes of a task spec's entry and of the contrasts."""
    defs = schema["$defs"]
    ref = lambda name: {"$ref": f"#/$defs/{name}"}

    def _replace(props: Dict[str, Any], name: str, shape: Dict[str, Any]) -> None:
        props[name] = {"description": props[name].get("description", ""), **shape}

    _replace(defs["TaskSpec"]["properties"], "parameters",
             {"type": "object", "additionalProperties": ref("ParameterDeclaration")})
    for cls in ("TaskSpec", "TrialTemplate", "Subtrial"):
        for key in ("name", "trial_template"):
            if key in defs[cls]["properties"]:
                defs[cls]["properties"][key]["minLength"] = 1
    levels = {"type": "object", "minProperties": 1, "additionalProperties": {"type": "number"}}
    contrasts = {"type": "object", "additionalProperties": {
        "type": "object", "minProperties": 1, "additionalProperties": levels}}
    for props in (schema["properties"], defs["Instrument"]["properties"]):
        _replace(props, "contrasts", contrasts)


def _instrument_shapes(schema: Dict[str, Any]) -> None:
    """Give the instrument family's schema.json the shapes LinkML 1.8 does not emit.

    gen-json-schema ignores a class's `exactly_one_of`, has no exclusive minimum, and emits
    a dict-inlined class (`content`) in its long form as well as its list form. These are
    the rules of the instrument file that need them; the rest is in the LinkML source.
    """
    defs = schema["$defs"]
    tag = {"pattern": LANGUAGE_TAG_PATTERN}

    def _replace(props: Dict[str, Any], name: str, shape: Dict[str, Any]) -> None:
        props[name] = {"description": props[name].get("description", ""), **shape}

    # `linkml:Any` leaves lists out; a parameter's value may be one.
    defs["Anything"].pop("type", None)

    # Mappings: `fallback` from a tag to a list of tags; `parameters` and `produces` from a
    # name to any value.
    for props in (schema["properties"], defs["Instrument"]["properties"]):
        _replace(props, "fallback", {
            "type": ["object", "null"], "propertyNames": tag,
            "additionalProperties": {"type": "array", "items": {"type": "string", **tag}}})
        _replace(props, "parameters", {"type": ["object", "null"]})
    _replace(defs["Block"]["properties"], "parameters", {"type": ["object", "null"]})
    ref = lambda name: {"$ref": f"#/$defs/{name}"}
    names = {"type": "object", "additionalProperties": {"type": "string", "minLength": 1}}
    for g in ("Generator", "Generator__identifier_optional"):
        gp = defs[g]["properties"]
        _replace(gp, "produces", {"type": "object", "additionalProperties": ref("ProducedValue")})
        for key in ("parameters", "adds"):
            _replace(gp, key, {"type": "object", "additionalProperties": ref("ParameterDeclaration")})
        _replace(gp, "inputs", {"type": "object", "additionalProperties": ref("GeneratorInput")})
        _replace(gp, "delegates", names)
    for key in ("inputs", "outputs"):
        _replace(defs["GeneratorWiring"]["properties"], key, names)
    bp = defs["Block"]["properties"]
    _replace(bp, "task_spec", {"oneOf": [
        {"type": "string", "minLength": 1},
        {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1}}]})
    _replace(bp, "generators", {"type": "array", "items": {"oneOf": [
        {"type": "string"}, ref("GeneratorWiring")]}})
    bp["trial_template"]["minLength"] = 1
    defs["ExitCondition"]["properties"]["when"]["minLength"] = 1
    defs["ExitCondition"]["properties"]["task_spec"]["minLength"] = 1

    # `content`: a mapping from a tag to a non-empty list of versions, the list form only.
    _replace(defs["Message"]["properties"], "content", {
        "type": "object", "minProperties": 1, "propertyNames": tag,
        "additionalProperties": {"type": "array", "minItems": 1,
                                 "items": {"$ref": "#/$defs/Version"}}})
    defs.pop("LanguageContent", None)
    defs.pop("LanguageContent__identifier_optional", None)


    # An exit item: exactly one of the seven conditions; a window longer than zero; the task
    # spec only beside one of the five counts.
    defs["ExitCondition"]["oneOf"] = _required_one(_EXIT_KEYS)
    defs["ExitCondition"]["allOf"] = [{
        "if": {"required": ["task_spec"]},
        "then": {"anyOf": _required_one(_EXIT_COUNTS)}}]
    window = defs["ExitCondition"]["properties"]["window_duration"]
    window.pop("minimum", None)
    window["exclusiveMinimum"] = 0

    _trial_item_shapes(defs["TrialItem"])
    _task_spec_shapes(schema)

    # A version: one of four shapes, each refusing the keys of the others.
    version_keys = ["version", "text", "image", "video", "audio", "description",
                    "source_version", "status", "same_as_parent", "parent_version"]

    def _shape(required, allowed=(), **extra):
        others = [k for k in version_keys if k not in required and k not in allowed]
        return {"required": list(required), **_none_of(others), **extra}

    media = ["image", "video", "audio"]
    defs["Version"]["oneOf"] = [
        _shape(["version", "text"], ["source_version", "status"]),
        _shape(["version", "description"], media + ["source_version", "status"],
               oneOf=_required_one(media)),
        _shape(["same_as_parent", "parent_version"], ["status"],
               properties={"same_as_parent": {"const": True}}),
        _shape(["version"]),
    ]

    # An instruction block (with `screens`, `faces`, or `discloses`) has none of the keys of a
    # block of trials; a block of trials names its task specs or the trial they share, not both.
    defs["Block"]["allOf"] = [{
        "if": {"anyOf": _required_one(["screens", "faces", "discloses"])},
        "then": _none_of(["parameters", "feedback", "exit", "generators", "task_spec",
                          "trial_template", "block_multitask_type"]),
    }, {"not": {"required": ["task_spec", "trial_template"]}}]

    # A key with no value is left out: no property of the file accepts null.
    for props in _iter_property_blocks(schema):
        for prop in props.values():
            if not isinstance(prop, dict):
                continue
            # The property, and the entries of a mapping keyed by name (`task_specs`).
            for pschema in (prop, prop.get("additionalProperties")):
                if not isinstance(pschema, dict):
                    continue
                if isinstance(pschema.get("type"), list) and "null" in pschema["type"]:
                    kept = [t for t in pschema["type"] if t != "null"]
                    pschema["type"] = kept[0] if len(kept) == 1 else kept
                if "anyOf" in pschema:
                    kept = [b for b in pschema["anyOf"] if b != {"type": "null"}]
                    if len(kept) == 1:
                        del pschema["anyOf"]
                        pschema.update(kept[0])
                    else:
                        pschema["anyOf"] = kept


def _abstract_root_to_oneof(schema: Dict[str, Any], sv: SchemaView, tree_root) -> None:
    """Rewrite the root validation to a oneOf over the abstract tree_root's concrete descendants.

    Driven generically from SchemaView: the concrete (non-abstract) descendants of the
    abstract tree_root become the `oneOf` branches, ordered to match class definition
    order. The structural inventory ($defs, $schema, $id, title, version, description) is
    preserved; the loose root `properties`/`type`/`required`/`additionalProperties` that
    gen-json-schema emitted for the empty umbrella class are removed.
    """
    descendants = {tree_root.name, *sv.class_descendants(tree_root.name)}
    concrete = [
        cname for cname in sv.all_classes()
        if cname in descendants and cname != tree_root.name
        and not sv.get_class(cname).abstract
    ]
    if not concrete:
        return
    for key in ("properties", "type", "required", "additionalProperties"):
        schema.pop(key, None)
    schema["oneOf"] = [{"$ref": f"#/$defs/{cname}"} for cname in concrete]


def _uses_sdo(sv: SchemaView) -> bool:
    """True iff the LinkML source actually declares the internal `sdo` prefix.

    The `sdo`->`schema` normalization is a workaround for one specific collision and
    must be a no-op for schemas that never use `sdo` (e.g. event, whose published
    context legitimately carries `schema: http://schema.org/`).
    """
    return SDO_INTERNAL_PREFIX in sv.namespaces()


def postprocess_context(context_doc: Dict[str, Any], sv: SchemaView) -> Dict[str, Any]:
    """Apply context.jsonld transforms (a-prefix, c-container, d-selfref, e-mappings)."""
    ctx = context_doc.get("@context", {})

    # Drop the generator's `comments` block: it carries a wall-clock
    # `generation_date` that would make every regeneration differ, defeating the
    # --check drift guard. It is pure provenance (not in the baseline anyway).
    context_doc.pop("comments", None)

    # (a) Rename the `sdo` prefix entry -> `schema`, and rewrite every `sdo:` CURIE.
    # Only when the source actually uses `sdo`; otherwise leave the context alone so
    # a schema that publishes its own `schema:` prefix (e.g. event) is not clobbered.
    if _uses_sdo(sv):
        if SDO_INTERNAL_PREFIX in ctx:
            del ctx[SDO_INTERNAL_PREFIX]
        ctx[SDO_PUBLISHED_PREFIX] = SDO_NAMESPACE
        for key, val in list(ctx.items()):
            if isinstance(val, str):
                ctx[key] = _to_published_curie(val)
            elif isinstance(val, dict) and "@id" in val and isinstance(val["@id"], str):
                val["@id"] = _to_published_curie(val["@id"])

    # Build a name->slot lookup once (induced slots of every class, plus all slots). A slot
    # written under an alias (the event family's `bdm:` keys) does not own its bare name: the
    # key `bdm:description` must not give the attachment's `description` its meaning.
    def _owns_name(s):
        return not s.alias or s.alias == s.name
    slots_by_name = {s.name: s for s in sv.all_slots().values() if _owns_name(s)}
    for cls in sv.all_classes().values():
        for s in sv.class_induced_slots(cls.name):
            if _owns_name(s):
                slots_by_name.setdefault(s.name, s)

    for term, val in list(ctx.items()):
        if not isinstance(val, dict):
            continue
        slot = slots_by_name.get(term)

        # (d) Self-referential @id fix: LinkML emits `@id: <term>` for reserved
        # slots (e.g. `name`). Replace with the slot's published slot_uri.
        if val.get("@id") == term and slot is not None:
            pub = _slot_uri_published(sv, slot)
            if pub:
                val["@id"] = pub

        # (c) @container on multivalued slots: @list for numeric ranges, else @set.
        if slot is not None and slot.multivalued and "@container" not in val:
            val["@container"] = "@list" if slot.range in _NUMERIC_RANGES else "@set"

    # (e) Secondary mappings (exact_mappings) surfaced as additional context terms.
    _add_secondary_mappings(ctx, sv, slots_by_name)

    # (h) Deep-merge the schema-level `context_overrides` annotation (bespoke JSON-LD
    # constructs LinkML cannot generate from slots alone — e.g. type->@type,
    # @container:@list, extra prefixes, @type:@id terms). Applied last so it wins.
    overrides = _schema_annotation_json(sv, "context_overrides")
    if isinstance(overrides, dict):
        _deep_merge(ctx, overrides)

    context_doc["@context"] = ctx
    return context_doc


def _plain(obj):
    """Recursively convert LinkML/jsonasobj2 structures into plain dict/list/scalars."""
    # jsonasobj2 JsonObj exposes its items via _as_dict / iteration; detect by attr.
    if hasattr(obj, "_as_dict"):
        return {k: _plain(v) for k, v in obj._as_dict.items()}
    if isinstance(obj, dict):
        return {k: _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return obj


def _schema_annotation_json(sv: SchemaView, key: str):
    """Return a schema-level annotation's value as a plain JSON-compatible structure.

    LinkML may surface the value as a jsonasobj2 `JsonObj`, a plain dict/list, or a
    raw JSON string; all are normalized to plain Python here.
    """
    anns = sv.schema.annotations or {}
    a = anns.get(key)
    if a is None:
        return None
    val = a.value
    if isinstance(val, str):
        try:
            import json as _json
            return _json.loads(val)
        except (ValueError, TypeError):
            return None
    return _plain(val)


def _deep_merge(base: Dict[str, Any], overlay: Dict[str, Any]) -> None:
    """Recursively merge `overlay` into `base` in place (overlay wins on conflicts)."""
    for k, v in overlay.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_merge(base[k], v)
        else:
            base[k] = v


def _add_secondary_mappings(ctx, sv, slots_by_name) -> None:
    """Surface each slot's `exact_mappings` as an extra top-level context term.

    A JSON-LD term carries a single `@id`, so secondary IRIs cannot ride on the
    primary slot term. We instead (1) ensure the mapping's prefix is defined in
    the context (so the CURIE is resolvable) and (2) add a dedicated alias term
    so the secondary property is usable from instance documents. To avoid
    clobbering an existing prefix or slot term, the alias is keyed by the full
    CURIE (e.g. `dcterms:description`) when the bare local name collides; this is
    valid JSON-LD (the value is the same CURIE expanded), and otherwise by the
    bare local name.
    """
    ns = sv.namespaces()
    for slot in slots_by_name.values():
        for mapping in (slot.exact_mappings or []):
            mapping = _to_published_curie(mapping)
            if ":" not in mapping:
                continue
            prefix, local = mapping.split(":", 1)
            # (1) ensure the prefix is defined in the published context.
            if prefix not in ctx:
                expanded = str(ns.get(prefix)) if ns.get(prefix) else None
                if expanded:
                    ctx[prefix] = expanded
            # (2) add an alias term that does not collide with an existing
            #     prefix or slot/class term. Prefer the bare local name; fall
            #     back to the full CURIE key if it would clobber something.
            collides = (
                local in ctx  # existing term/prefix (e.g. `catalog` prefix)
                or local in slots_by_name  # existing slot term (e.g. `description`)
            )
            key = mapping if collides else local
            if key not in ctx:
                ctx[key] = {"@id": mapping}


def _tree_root_class(sv: SchemaView):
    for cls in sv.all_classes().values():
        if cls.tree_root:
            return cls
    return None


def _iter_property_blocks(schema: Dict[str, Any]):
    """Yield every `properties` dict in the schema (root + each $defs class)."""
    if isinstance(schema.get("properties"), dict):
        yield schema["properties"]
    for d in (schema.get("$defs") or {}).values():
        if isinstance(d, dict) and isinstance(d.get("properties"), dict):
            yield d["properties"]


def _normalize_sdo_in_place(obj: Any) -> None:
    """Rewrite any `sdo:...` string value to `schema:...` anywhere in the tree."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str):
                obj[k] = _to_published_curie(v)
            else:
                _normalize_sdo_in_place(v)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str):
                obj[i] = _to_published_curie(v)
            else:
                _normalize_sdo_in_place(v)
