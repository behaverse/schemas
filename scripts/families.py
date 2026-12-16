#!/usr/bin/env python3
"""The schema-family manifest — the single place that lists what this repo publishes.

Adding a family used to mean editing three lists that could silently disagree:
`scripts/generate.py`, `scripts/validate_schemas.py`, and `SCHEMA_DIRS` in
`.github/workflows/build-deploy-pages.yml`. The two Python scripts now import this
module, and `validate_schemas.py` checks the workflow's list against it, so a family
cannot be deployed-but-unvalidated (or validated-but-undeployed) by accident.

Per family:
  source                  'linkml' | 'json' | 'terms' | 'moddle' — where the source of truth lives
  emits_context           publishes context.jsonld
  emits_field_definitions publishes field-definitions.json (the docs render artifact)
  has_schema_json         publishes schema.json (so it can be JSON-Schema-validated)
  custom_columns          optional; true when its tables accept `custom_` columns. The source
                          sets the annotation `custom_columns: true` as well, and
                          `validate_schemas.py` checks that the two agree
  custom_keys             optional; true when every mapping of its documents, the root
                          included, accepts `custom_` keys. The source sets the annotation
                          `custom_keys: true` as well, checked the same way
  custom_keys_prefixed    optional; true when its maps of `bdm:` keys accept keys named
                          `custom:<name>`. The source sets the annotation
                          `custom_keys_prefixed: true` as well, checked the same way
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent

FAMILIES: List[Dict[str, Any]] = [
    # name          source     context  field_defs  schema.json
    {"name": "agents", "source": "linkml", "emits_context": False,
     "emits_field_definitions": True, "has_schema_json": True, "custom_columns": True},
    {"name": "devices", "source": "linkml", "emits_context": False,
     "emits_field_definitions": True, "has_schema_json": True, "custom_columns": True},
    {"name": "bcsv", "source": "json", "emits_context": True,
     "emits_field_definitions": False, "has_schema_json": True},
    {"name": "catalog", "source": "linkml", "emits_context": True,
     "emits_field_definitions": False, "has_schema_json": True},
    {"name": "dataset", "source": "linkml", "emits_context": True,
     "emits_field_definitions": False, "has_schema_json": True},
    {"name": "studyflow", "source": "moddle", "emits_context": False,
     "emits_field_definitions": False, "has_schema_json": False},
    {"name": "trial", "source": "linkml", "emits_context": True,
     "emits_field_definitions": True, "has_schema_json": True, "custom_columns": True},
    {"name": "event", "source": "linkml", "emits_context": True,
     "emits_field_definitions": True, "has_schema_json": True, "custom_keys_prefixed": True},
    {"name": "timeseries", "source": "linkml", "emits_context": False,
     "emits_field_definitions": True, "has_schema_json": True},
    {"name": "instrument", "source": "linkml", "emits_context": False,
     "emits_field_definitions": False, "has_schema_json": True, "custom_keys": True},
    {"name": "vocabulary", "source": "terms", "emits_context": False,
     "emits_field_definitions": False, "has_schema_json": False},
]

# `bcsv` is hand-maintained JSON and `vocabulary` is SKOS terms.yaml with its own generator,
# so neither is generated from LinkML here; both are still deployed, linted, and
# version-checked. Every LinkML family publishes a schema.json.
GENERATED = [f for f in FAMILIES if f["source"] == "linkml"]

NAMES = [f["name"] for f in FAMILIES]
SCHEMA_JSON = [f["name"] for f in FAMILIES if f["has_schema_json"]]
CONTEXTS = [f["name"] for f in FAMILIES if f["emits_context"]]
CUSTOM_COLUMNS = [f["name"] for f in FAMILIES if f.get("custom_columns")]
# A family whose documents accept `custom_` keys in every mapping, the root included (A file,
# not a set of tables: the instrument family).
CUSTOM_KEYS = [f["name"] for f in FAMILIES if f.get("custom_keys")]
# A family whose maps of `bdm:` keys accept keys named `custom:<name>` (the event family).
CUSTOM_KEYS_PREFIXED = [f["name"] for f in FAMILIES if f.get("custom_keys_prefixed")]
