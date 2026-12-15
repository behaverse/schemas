# Conformance fixtures of the instrument family

`positive/` holds files that `instrument/schema.json` must accept; `negative/` holds files it must refuse. Each negative file departs from `positive/base.yaml` by one change, named in its first line, so a refusal can only come from that change. `scripts/validate_schemas.py` checks both.

`negative-crossfile/` holds files in which `scripts/check_instrument.py` must report exactly one finding, the one their first line names: what a schema cannot check, such as a screen that names a message the file does not hold, or a value YAML reads as another type than the one meant (`no` read as false). Each departs from `positive/base.yaml` by that change, and its `instrument_id` is its base name.
