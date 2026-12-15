#!/usr/bin/env python3
"""Check instrument files, instruments/<instrument_id>.yaml, for what their schema cannot check.

Each file is validated against instrument/schema.json first; then:

  - `instrument_id` equals the file's name without `.yaml`;
  - block names are unique, and so are message ids;
  - every message a screen shows is held under `instructions`;
  - every generator a block names is defined under `generators`;
  - every tag of `fallback` is one of `languages`, when the file lists its languages;
  - a parameter named as a column of the trial family's Response table holds a value that
    column accepts (trial/schema.json);
  - a language tag or a version that YAML read as a boolean or a number (`no`, `1.10`) is
    reported with the advice to quote it, in place of the schema's error at that place.

Usage:
    python scripts/check_instrument.py FILE...

Prints one line per finding, `<file>: <location>: <message>`, and exits 1 if there is any.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
INSTRUMENT_SCHEMA = ROOT / "instrument" / "schema.json"
TRIAL_SCHEMA = ROOT / "trial" / "schema.json"


def _loc(path) -> str:
    return "/" + "/".join(str(p) for p in path)


def _misread(value) -> bool:
    """A value YAML 1.1 read as a boolean or a number where a text was meant."""
    return isinstance(value, (bool, float, int))


def _tag_places(doc):
    """Every place that holds a language tag, as (path, value)."""
    for i, tag in enumerate(doc.get("languages") or []):
        yield ("languages", i), tag
    for key, chain in (doc.get("fallback") or {}).items():
        yield ("fallback", key), key
        for i, tag in enumerate(chain if isinstance(chain, list) else []):
            yield ("fallback", key, i), tag
    for m, msg in enumerate(doc.get("instructions") or []):
        if not isinstance(msg, dict):
            continue
        if "source_language" in msg:
            yield ("instructions", m, "source_language"), msg["source_language"]
        for key in (msg.get("content") or {}):
            yield ("instructions", m, "content", key), key


def _screens(block):
    """Every screen of a block, as (path within the block, screen)."""
    for s, screen in enumerate(block.get("screens") or []):
        yield ("screens", s), screen
    for form, face in (block.get("faces") or {}).items():
        for s, screen in enumerate((face or {}).get("screens") or []):
            yield ("faces", form, "screens", s), screen


def check(path: Path) -> list[str]:
    """Return the findings for one instrument file, each `<file>: <location>: <message>`."""
    path = Path(path)
    findings: list[str] = []

    def report(where, message: str) -> None:
        findings.append(f"{path}: {_loc(where)}: {message}")

    try:
        doc = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        report((), f"not readable as YAML: {exc}")
        return findings
    if not isinstance(doc, dict):
        report((), "the file is not a mapping")
        return findings

    # Values YAML read as another type than the one meant.
    misread = set()
    for where, tag in _tag_places(doc):
        if _misread(tag):
            misread.add(where)
            report(where, f"a language tag YAML read as {tag!r}; quote it")
    if _misread(doc.get("version")):
        misread.add(("version",))
        report(("version",), f"a version YAML read as {doc['version']!r}; quote it")

    # The schema, except where a misread value is already reported.
    schema = json.loads(INSTRUMENT_SCHEMA.read_text())
    for err in jsonschema.Draft201909Validator(schema).iter_errors(doc):
        if tuple(err.absolute_path) not in misread:
            report(err.absolute_path, err.message)

    if doc.get("instrument_id") != path.stem:
        report(("instrument_id",), f"{doc.get('instrument_id')!r} differs from the file's name without .yaml, {path.stem!r}")

    messages = [m for m in doc.get("instructions") or [] if isinstance(m, dict)]
    blocks = [b for b in doc.get("blocks") or [] if isinstance(b, dict)]
    generators = doc.get("generators") or {}

    def duplicates(items, key, where):
        seen = set()
        for i, item in enumerate(items):
            value = item.get(key)
            if value in seen:
                report((where, i, key), f"{value!r} is used twice")
            seen.add(value)

    duplicates(messages, "id", "instructions")
    duplicates(blocks, "name", "blocks")

    message_ids = {m.get("id") for m in messages}
    for b, block in enumerate(blocks):
        for where, screen in _screens(block):
            for k, shown in enumerate((screen or {}).get("messages") or []):
                if isinstance(shown, dict) and "id" in shown and shown["id"] not in message_ids:
                    report(("blocks", b, *where, "messages", k, "id"),
                           f"{shown['id']!r} is not a message under instructions")
        for g, name in enumerate(block.get("generators") or []):
            if name not in generators:
                report(("blocks", b, "generators", g), f"{name!r} is not defined under generators")

    languages = doc.get("languages")
    if languages:
        for where, tag in _tag_places({"fallback": doc.get("fallback")}):
            if where not in misread and tag not in languages:
                report(where, f"{tag!r} is not one of languages")

    # Parameters named as Response columns.
    trial = json.loads(TRIAL_SCHEMA.read_text())
    columns = trial["$defs"]["Response"]["properties"]
    places = [(("parameters",), doc.get("parameters"))]
    places += [(("blocks", b, "parameters"), block.get("parameters")) for b, block in enumerate(blocks)]
    for where, params in places:
        for name, value in (params or {}).items():
            if name in columns:
                column = {"$schema": trial["$schema"], "$defs": trial["$defs"], **columns[name]}
                for err in jsonschema.Draft201909Validator(column).iter_errors(value):
                    report((*where, name), f"the Response column {name} refuses this value: {err.message}")

    return findings


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python scripts/check_instrument.py FILE...", file=sys.stderr)
        return 2
    findings = [line for arg in argv for line in check(Path(arg))]
    for line in findings:
        print(line)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
