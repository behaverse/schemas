#!/usr/bin/env python3
"""Validate the JSON-Schema-based schemas and their bundled examples.

Five check families, all run by CI (validate-schemas.yml):

1. Schemas + examples — assert every `schema.json` is a well-formed schema (draft
   chosen from its `$schema`), then validate every `examples/*.json` against it
   (trial has no examples, so only well-formedness is checked). Custom annotation
   keywords (e.g. `equivalentProperty`) are ignored by the validator, as are string
   formats (uri/date/email) — we check structure, matching `ajv --strict=false`.
2. bcsv conformance fixtures — every positive fixture's metadata.json must validate
   against bcsv/schema.json; negative fixtures' metadata must match what their
   expected.json implies (schema-invalid for SCHEMA_VIOLATION-class fixtures,
   schema-valid for data-stage fixtures); embedded file_hash values must (mis)match
   data.csv as the fixture intends.
3. JSON-LD contexts — every context.jsonld (and vocabulary/terms.jsonld) must expand
   cleanly with pyld, with remote fetches forbidden; each example must survive
   expansion against its schema's local context.
4. LinkML enum consistency — on every enum-ranged slot in */schema.linkml.yaml, the
   slot's examples and `ifabsent: string(...)` default must be permissible values
   (the metamodel lint does not enforce either).
5. Version strings — every source's `version` must be a quoted CalVer string. An unquoted
   CalVer is read by YAML as a float, and `26.0100` silently becomes `26.01`.

Exit non-zero listing every problem found. studyflow has no schema.json (LinkML,
consumed directly) so only checks 4 covers it.

Usage:  python scripts/validate_schemas.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from families import (CONTEXTS as CONTEXT_SCHEMAS, CUSTOM_COLUMNS, CUSTOM_KEYS,  # noqa: E402
                      CUSTOM_KEYS_PREFIXED,
                      NAMES as ALL_FAMILIES,
                      SCHEMA_JSON as SCHEMAS)


def _validator_cls(schema: dict):
    """Pick the JSON Schema draft validator from the schema's `$schema` (default Draft-07)."""
    s = schema.get("$schema", "")
    if "2020-12" in s:
        return jsonschema.Draft202012Validator
    if "2019-09" in s:
        return jsonschema.Draft201909Validator
    return jsonschema.Draft7Validator


def _load_document(path: Path):
    """A JSON or YAML document, by its extension."""
    if path.suffix in (".yaml", ".yml"):
        import yaml
        return yaml.safe_load(path.read_text())
    return json.loads(path.read_text())


def check_instrument_conformance(failures: list[str]) -> None:
    """The instrument family accepts every file of conformance/positive and refuses every file of
    conformance/negative, each of which departs from positive/base.yaml by one change."""
    conf = ROOT / "instrument" / "conformance"
    schema_path = ROOT / "instrument" / "schema.json"
    if not schema_path.exists():
        failures.append("instrument/schema.json not found")
        return
    schema = json.loads(schema_path.read_text())
    validator = _validator_cls(schema)(schema)
    for path in sorted((conf / "positive").glob("*.yaml")):
        for err in validator.iter_errors(_load_document(path)):
            loc = "/".join(map(str, err.path)) or "<root>"
            failures.append(f"{path.relative_to(ROOT)}: {loc}: {err.message}")
    for path in sorted((conf / "negative").glob("*.yaml")):
        if validator.is_valid(_load_document(path)):
            failures.append(f"{path.relative_to(ROOT)}: accepted, and should be refused")


def check_event_conformance(failures: list[str]) -> None:
    """The event family refuses every file of conformance/negative, each of which departs from
    examples/minimal_event.json by one change."""
    schema_path = ROOT / "event" / "schema.json"
    if not schema_path.exists():
        failures.append("event/schema.json not found")
        return
    schema = json.loads(schema_path.read_text())
    validator = _validator_cls(schema)(schema)
    for path in sorted((ROOT / "event" / "conformance" / "negative").glob("*.json")):
        if validator.is_valid(_load_document(path)):
            failures.append(f"{path.relative_to(ROOT)}: accepted, and should be refused")


def check_instrument_files(failures: list[str]) -> None:
    """scripts/check_instrument.py finds nothing in the instrument examples, and exactly one
    finding in each file of conformance/negative-crossfile."""
    from check_instrument import check
    for path in sorted((ROOT / "instrument" / "examples").glob("*.yaml")):
        failures.extend(check(path))
    for path in sorted((ROOT / "instrument" / "conformance" / "negative-crossfile").glob("*.yaml")):
        found = check(path)
        if len(found) != 1:
            failures.append(f"{path.relative_to(ROOT)}: {len(found)} findings, and should have one: {found}")
    missing = ROOT / "instrument" / "conformance" / "no-such-file.yaml"
    if len(check(missing)) != 1:
        failures.append("check_instrument.py: a missing file should give one finding")


def check_bcsv_conformance(failures: list[str]) -> None:
    """Assert the conformance fixtures agree with bcsv/schema.json and their own expected.json."""
    schema = json.loads((ROOT / "bcsv" / "schema.json").read_text())
    validator = _validator_cls(schema)(schema)
    conf = ROOT / "bcsv" / "conformance"

    for fixture in sorted(p for kind in ("positive", "negative") for p in (conf / kind).iterdir() if p.is_dir()):
        rel = fixture.relative_to(ROOT)
        expected_path = fixture / "expected.json"
        if not expected_path.exists():
            failures.append(f"{rel}: missing expected.json")
            continue
        expected = json.loads(expected_path.read_text())
        codes = {e["code"] for e in expected.get("errors", [])}
        check_schema = expected.get("validate_with", {}).get("check_schema", True)

        meta_path = fixture / "metadata.json"
        meta = None
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text())
            except json.JSONDecodeError:
                if "METADATA_INVALID_JSON" not in codes:
                    failures.append(f"{rel}: metadata.json is unparseable but expected.json "
                                    f"does not declare METADATA_INVALID_JSON")
                continue
        if "METADATA_INVALID_JSON" in codes:
            failures.append(f"{rel}: expected METADATA_INVALID_JSON but metadata.json parsed cleanly")
            continue
        if meta is None:
            continue  # fixture without metadata (nothing schema-level to assert)

        schema_errors = list(validator.iter_errors(meta))
        if "SCHEMA_VIOLATION" in codes:
            if not schema_errors:
                failures.append(f"{rel}: expected a schema violation but metadata.json validates")
        elif check_schema and schema_errors:
            failures.append(f"{rel}: metadata.json unexpectedly fails schema validation: "
                            f"{schema_errors[0].message}")

        # file_hash integrity: must match data.csv unless the fixture tests a mismatch.
        data_path = fixture / "data.csv"
        if "file_hash" in meta and data_path.exists():
            actual = hashlib.sha256(data_path.read_bytes()).hexdigest()
            if "HASH_MISMATCH" in codes:
                if meta["file_hash"] == actual:
                    failures.append(f"{rel}: HASH_MISMATCH fixture's file_hash matches data.csv")
            elif meta["file_hash"] != actual:
                failures.append(f"{rel}: file_hash does not match sha256(data.csv)")


def check_jsonld_contexts(failures: list[str]) -> None:
    """Expand every JSON-LD context (and each example against it) with pyld; no network."""
    from pyld import jsonld

    def _no_network(url, options=None):  # any remote fetch is a bug: contexts must be self-contained
        raise jsonld.JsonLdError(f"remote context fetch attempted: {url}", "loadDocument")

    jsonld.set_document_loader(_no_network)

    for name in CONTEXT_SCHEMAS:
        ctx_doc = json.loads((ROOT / name / "context.jsonld").read_text())
        context = ctx_doc.get("@context")
        if context is None:
            failures.append(f"{name}/context.jsonld: no top-level @context key")
            continue
        probes = [(f"{name}/context.jsonld (minimal probe)", {"@context": context})]
        for example in sorted((ROOT / name / "examples").glob("*.json")):
            doc = json.loads(example.read_text())
            doc["@context"] = context  # replace the remote URL with the local context
            probes.append((str(example.relative_to(ROOT)), doc))
        for label, doc in probes:
            try:
                expanded = jsonld.expand(doc)
            except Exception as e:  # noqa: BLE001 — report any expansion failure
                failures.append(f"{label}: JSON-LD expansion failed: {e}")
                continue
            if "examples" in label and not expanded:
                failures.append(f"{label}: JSON-LD expansion produced no output "
                                f"(no term in the example is mapped by the context)")
        print(f"✓ {name}/context.jsonld expands (with {len(probes) - 1} example(s))")

    terms = json.loads((ROOT / "vocabulary" / "terms.jsonld").read_text())
    try:
        if not jsonld.expand(terms):
            failures.append("vocabulary/terms.jsonld: expansion produced no output")
        else:
            print("✓ vocabulary/terms.jsonld expands")
    except Exception as e:  # noqa: BLE001
        failures.append(f"vocabulary/terms.jsonld: JSON-LD expansion failed: {e}")


def check_linkml_enum_consistency(failures: list[str]) -> None:
    """Enum-ranged slots: examples and ifabsent defaults must be permissible values."""
    from linkml_runtime.utils.schemaview import SchemaView

    ifabsent_re = re.compile(r"^string\((.+)\)$")
    for path in sorted(ROOT.glob("*/schema.linkml.yaml")):
        sv = SchemaView(str(path))
        enums = sv.all_enums()
        rel = path.relative_to(ROOT)
        for slot in sv.all_slots().values():
            if slot.range not in enums:
                continue
            allowed = set(enums[slot.range].permissible_values.keys())
            for ex in slot.examples or []:
                val = getattr(ex, "value", None)
                if val is not None and val not in allowed:
                    failures.append(f"{rel}: slot '{slot.name}' example {val!r} is not a "
                                    f"permissible value of enum {slot.range}")
            if slot.ifabsent:
                m = ifabsent_re.match(str(slot.ifabsent))
                if m and m.group(1) not in allowed:
                    failures.append(f"{rel}: slot '{slot.name}' default {m.group(1)!r} is not a "
                                    f"permissible value of enum {slot.range}")


def check_family_manifest(failures: list[str]) -> None:
    """The deploy workflow's SCHEMA_DIRS must list exactly the families in the manifest.

    The workflow is YAML and cannot import Python, so its list is checked rather than
    derived. Without this, a family can be deployed but never validated (or the reverse)
    and nothing notices.
    """
    wf = ROOT / ".github" / "workflows" / "build-deploy-pages.yml"
    if not wf.exists():
        failures.append("build-deploy-pages.yml not found")
        return
    m = re.search(r"^\s*SCHEMA_DIRS:\s*(.+)$", wf.read_text(), re.M)
    if not m:
        failures.append("build-deploy-pages.yml: no SCHEMA_DIRS declared")
        return
    listed = sorted(m.group(1).split())
    expected = sorted(ALL_FAMILIES)
    if listed != expected:
        missing = sorted(set(expected) - set(listed))
        extra = sorted(set(listed) - set(expected))
        failures.append(
            f"build-deploy-pages.yml SCHEMA_DIRS disagrees with scripts/families.py"
            + (f"; not deployed: {missing}" if missing else "")
            + (f"; deployed but not in the manifest: {extra}" if extra else ""))


def check_version_strings(failures: list[str]) -> None:
    """Every source's `version` must be a CalVer STRING, never a bare YAML number.

    YAML coerces an unquoted CalVer to a float, and the failure can be silent:
    `version: 26.0728` parses as 26.0728 (loud — linkml-lint rejects a non-string), but
    `version: 26.0100` parses as 26.01, dropping the trailing zeros with no error anywhere,
    which would publish a truncated version into `$id` and every snapshot path. Quoting is
    the fix; this check enforces it, including for the sources linkml-lint never sees
    (vocabulary/terms.yaml) and where a bare value would still be a valid string
    (studyflow's historical `25.1217.dev2`).
    """
    import yaml

    calver = re.compile(r"^\d{2}\.\d{4}(\.[A-Za-z0-9]+)?$")

    sources: list[tuple[Path, str]] = [(p, "version") for p in sorted(ROOT.glob("*/schema.linkml.yaml"))]
    terms = ROOT / "vocabulary" / "terms.yaml"
    if terms.exists():
        sources.append((terms, "vocabulary_metadata.version"))

    for path, key in sources:
        doc = yaml.safe_load(path.read_text())
        node = doc.get("vocabulary_metadata", {}) if key.startswith("vocabulary_metadata") else doc
        value = node.get(key.rsplit(".", 1)[-1])
        rel = path.relative_to(ROOT)
        if value is None:
            failures.append(f"{rel}: no `version` declared")
        elif not isinstance(value, str):
            failures.append(f"{rel}: `version` is {type(value).__name__} {value!r}, not a string — "
                            f"quote it (an unquoted CalVer is read as a number, and trailing "
                            f"zeros are silently lost)")
        elif not calver.match(value):
            failures.append(f"{rel}: `version` {value!r} is not CalVer `YY.MMDD[.suffix]`")

    # bcsv is hand-maintained JSON, where a version is always a string; check the format only.
    bcsv = ROOT / "bcsv" / "schema.json"
    if bcsv.exists():
        v = json.loads(bcsv.read_text()).get("version")
        if not isinstance(v, str) or not calver.match(v):
            failures.append(f"bcsv/schema.json: `version` {v!r} is not a CalVer string")


def check_moddle_files(failures: list[str]) -> None:
    """The core must be `studyflow/studyflow.moddle.yaml`, a plugin's `plugins/<name>.moddle.yaml`.

    The files are moddle packages copied from Studyflow's repository, which owns their
    content and their versions (its own scheme, not CalVer). So this checks only what can
    go wrong here: a file that does not parse, declares no `name`, `prefix`, `uri` or quoted
    `version`, is not named for its namespace (`https://w3id.org/studyflow/<name>`; the
    core's is `…/core`), or shares its prefix with another.
    """
    import yaml

    files = sorted((ROOT / "studyflow").glob("*.moddle.yaml"))
    files += sorted((ROOT / "studyflow" / "plugins").glob("*.moddle.yaml"))
    if not (ROOT / "studyflow" / "studyflow.moddle.yaml").exists():
        failures.append("studyflow: no studyflow.moddle.yaml (the core) found")
    named = re.compile(r"^studyflow/(?:studyflow|plugins/([a-z0-9-]+))\.moddle\.yaml$")
    prefixes: dict[str, Path] = {}
    for path in files:
        rel = path.relative_to(ROOT)
        m = named.match(rel.as_posix())
        if not m:
            failures.append(f"{rel}: not `studyflow/studyflow.moddle.yaml` or "
                            f"`studyflow/plugins/<name>.moddle.yaml`")
            continue
        try:
            doc = yaml.safe_load(path.read_text())
        except yaml.YAMLError as e:
            failures.append(f"{rel}: not valid YAML: {' '.join(str(e).split())}")
            continue
        if not isinstance(doc, dict):
            failures.append(f"{rel}: not a moddle package (no top-level mapping)")
            continue
        for key in ("name", "prefix", "uri", "version"):
            value = doc.get(key)
            if value is None:
                failures.append(f"{rel}: no `{key}` declared")
            elif not isinstance(value, str):
                failures.append(f"{rel}: `{key}` is {type(value).__name__} {value!r}, not a "
                                f"string — quote it")
        expected = f"https://w3id.org/studyflow/{m.group(1) or 'core'}"
        if isinstance(doc.get("uri"), str) and doc["uri"] != expected:
            failures.append(f"{rel}: `uri` is {doc['uri']!r}, but the file is named for "
                            f"{expected!r}")
        prefix = doc.get("prefix")
        if isinstance(prefix, str):
            if prefix in prefixes:
                failures.append(f"{rel}: prefix {prefix!r} is also "
                                f"{prefixes[prefix].relative_to(ROOT)}'s")
            prefixes[prefix] = path


def check_custom_columns(failures: list[str]) -> None:
    """A family that opts in accepts `custom_` columns on every table, and nothing else new.

    A family opts in in two places: the schema-level annotation `custom_columns: true` in its
    LinkML source, which the generator reads to add `patternProperties` beside each table's
    `additionalProperties: false`, and `custom_columns` on its entry in `scripts/families.py`.
    Four things are checked: the two places agree, an opted-in family carries the pattern on
    every table, a family that did not opt in carries it on none, and no family defines a
    column of its own under the `custom_` prefix, which is reserved for datasets.
    The pattern's behavior is then checked on each family that opts in, with rows it must
    accept and refuse.
    """
    import yaml

    from linkml_postprocess import CUSTOM_COLUMN_PATTERN, CUSTOM_KEY_PATTERN

    expected = {CUSTOM_COLUMN_PATTERN: {}}
    for name in SCHEMAS:
        source = ROOT / name / "schema.linkml.yaml"
        if not source.exists():
            continue
        doc = yaml.safe_load(source.read_text())
        annotated = (doc.get("annotations") or {}).get("custom_columns") is True
        opted_in = name in CUSTOM_COLUMNS
        if annotated != opted_in:
            failures.append(f"{name}: the source's `custom_columns` annotation is "
                            f"{str(annotated).lower()}, but scripts/families.py declares "
                            f"{str(opted_in).lower()}")
        keys_annotated = (doc.get("annotations") or {}).get("custom_keys") is True
        keys_opted_in = name in CUSTOM_KEYS
        if keys_annotated != keys_opted_in:
            failures.append(f"{name}: the source's `custom_keys` annotation is "
                            f"{str(keys_annotated).lower()}, but scripts/families.py declares "
                            f"{str(keys_opted_in).lower()}")
        prefixed_annotated = (doc.get("annotations") or {}).get("custom_keys_prefixed") is True
        prefixed_opted_in = name in CUSTOM_KEYS_PREFIXED
        if prefixed_annotated != prefixed_opted_in:
            failures.append(f"{name}: the source's `custom_keys_prefixed` annotation is "
                            f"{str(prefixed_annotated).lower()}, but scripts/families.py declares "
                            f"{str(prefixed_opted_in).lower()}")
        if keys_opted_in:
            full = json.loads((ROOT / name / "schema.json").read_text())
            blocks = {"<root>": full, **full.get("$defs", {})}
            for cls, d in blocks.items():
                if not isinstance(d.get("properties"), dict):
                    continue
                for prop in d["properties"]:
                    if prop.startswith("custom_"):
                        failures.append(f"{name}: {cls}.{prop}: the `custom_` prefix is reserved "
                                        f"for keys a document defines")
                if d.get("additionalProperties") is False and d.get("patternProperties") != expected:
                    failures.append(f"{name}: {cls}: closed to undefined keys, but "
                                    f"`patternProperties` is {d.get('patternProperties')!r}, "
                                    f"not {expected!r}")
            continue
        roots = {c for c, d in (doc.get("classes") or {}).items() if (d or {}).get("tree_root")}
        defs = json.loads((ROOT / name / "schema.json").read_text()).get("$defs", {})
        for cls, d in defs.items():
            props = d.get("properties")
            if not isinstance(props, dict):
                continue
            for prop in props:
                if prop.startswith("custom_"):
                    failures.append(f"{name}: {cls}.{prop}: the `custom_` prefix is reserved "
                                    f"for columns a dataset defines")
            if cls in roots:
                continue
            if opted_in:
                if d.get("additionalProperties") is not False:
                    failures.append(f"{name}: {cls}: `additionalProperties` is not false, so "
                                    f"any undefined column is accepted")
                if d.get("patternProperties") != expected:
                    failures.append(f"{name}: {cls}: `patternProperties` is "
                                    f"{d.get('patternProperties')!r}, not {expected!r}")
            elif name in CUSTOM_KEYS_PREFIXED and ((doc.get("classes") or {}).get(cls) or {}).get(
                    "annotations", {}).get("custom_keys_prefixed") is True:
                # A map of `bdm:` keys: closed, and open to `custom:<name>` keys only.
                if d.get("additionalProperties") is not False or \
                        d.get("patternProperties") != {CUSTOM_KEY_PATTERN: {}}:
                    failures.append(f"{name}: {cls}: a map of `bdm:` keys must be closed and accept "
                                    f"only {CUSTOM_KEY_PATTERN!r} beside its declared keys")
            elif "patternProperties" in d and name not in CUSTOM_KEYS:
                failures.append(f"{name}: {cls}: has `patternProperties`, but "
                                f"scripts/families.py does not declare `custom_columns`")

    # One table and one valid row of it per family that opts in.
    rows = {"agents": ("Agent", {"agent_id": "a1", "agent_index": "agent_001"}),
            "devices": ("Device", {"device_id": "d1"}),
            "trial": ("Instrument", {"instrument_id": "i1", "timeline_id": "t1",
                                     "block_id": "b1", "name": "n"})}
    accepted = [{"custom_handedness": "left"}, {"custom_x1_y": 3}, {"custom_note": None}]
    refused = [{"handedness": "left"}, {"agent_typ": "human"}, {"custom_Handedness": "left"},
               {"custom_": 1}, {"custom_1st": 1}, {"Custom_x": 1},
               {"custom_xY": 1}, {"custom_x-y": 1}, {"my_custom_x": 1}]
    # A family that opts in to custom keys is tested on its root, from its valid base document.
    for name in CUSTOM_KEYS:
        base_path = ROOT / name / "conformance" / "positive" / "base.yaml"
        if not base_path.exists():
            failures.append(f"{name}: opts in to custom keys, but has no "
                            f"conformance/positive/base.yaml to test the pattern on")
            continue
        base = _load_document(base_path)
        schema = json.loads((ROOT / name / "schema.json").read_text())
        validator = _validator_cls(schema)(schema)
        for extra, want in [(e, True) for e in accepted] + [(e, False) for e in refused]:
            if extra.keys() & {"handedness", "agent_typ"}:
                extra = {"engine": 1}
            valid = validator.is_valid({**base, **extra})
            if valid != want:
                failures.append(f"{name}: a document with the key {next(iter(extra))!r} is "
                                f"{'accepted' if valid else 'refused'}, and should be "
                                f"{'accepted' if want else 'refused'}")

    for name in CUSTOM_COLUMNS:
        if name not in rows:
            failures.append(f"{name}: opts in to custom columns, but `check_custom_columns` "
                            f"has no row to test the pattern on")
            continue
        table, base = rows[name]
        schema = json.loads((ROOT / name / "schema.json").read_text())
        validator = _validator_cls(schema)(schema)
        if not validator.is_valid({table: [base]}):
            failures.append(f"{name}: the row the pattern is tested on is not valid")
        for extra, want in [(e, True) for e in accepted] + [(e, False) for e in refused]:
            valid = validator.is_valid({table: [{**base, **extra}]})
            if valid != want:
                failures.append(f"{name}: a row with the column {next(iter(extra))!r} is "
                                f"{'accepted' if valid else 'refused'}, and should be "
                                f"{'accepted' if want else 'refused'}")


def main() -> int:
    failures: list[str] = []

    for name in SCHEMAS:
        sdir = ROOT / name
        schema_path = sdir / "schema.json"
        if not schema_path.exists():
            failures.append(f"{name}: schema.json not found")
            continue

        schema = json.loads(schema_path.read_text())
        vcls = _validator_cls(schema)
        try:
            vcls.check_schema(schema)
            print(f"✓ {name}/schema.json is a well-formed schema ({vcls.__name__})")
        except jsonschema.exceptions.SchemaError as e:
            failures.append(f"{name}/schema.json is not well-formed: {e.message}")
            continue

        validator = vcls(schema)
        examples = sorted((sdir / "examples").glob("*.json")) + sorted((sdir / "examples").glob("*.yaml"))
        for example in examples:
            errors = sorted(validator.iter_errors(_load_document(example)), key=lambda e: e.path)
            rel = example.relative_to(ROOT)
            if errors:
                for err in errors:
                    loc = "/".join(map(str, err.path)) or "<root>"
                    failures.append(f"{rel}: {loc}: {err.message}")
            else:
                print(f"✓ {rel} validates")

    for check, label in [
        (check_bcsv_conformance, "bcsv conformance fixtures agree with schema.json + expected.json"),
        (check_instrument_conformance, "instrument conformance fixtures are accepted or refused"),
        (check_event_conformance, "event conformance fixtures are refused"),
        (check_instrument_files, "check_instrument.py passes the examples and reports each cross-file fixture once"),
        (check_jsonld_contexts, "JSON-LD contexts expand"),
        (check_linkml_enum_consistency, "LinkML enum examples/defaults are permissible values"),
        (check_version_strings, "every source versioned here declares a CalVer version string"),
        (check_moddle_files, "Studyflow's moddle files are named for their namespaces"),
        (check_custom_columns, "custom columns are accepted only where a family opts in, "
                               "and only by the pattern"),
        (check_family_manifest, "the deploy list matches the family manifest"),
    ]:
        before = len(failures)
        check(failures)
        if len(failures) == before:
            print(f"✓ {label}")

    if failures:
        print("\n✗ validation failed:", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return 1

    print("\n✓ all schemas well-formed; examples, conformance fixtures, JSON-LD contexts, "
          "and LinkML enum usage all valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
