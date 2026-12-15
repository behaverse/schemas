# Conformance fixtures of the instrument family

`positive/` holds files that `instrument/schema.json` must accept; `negative/` holds files it must refuse. Each negative file departs from `positive/base.yaml` by one change, named in its first line, so a refusal can only come from that change. `scripts/validate_schemas.py` checks both.

`negative-crossfile/` holds files the schema accepts and `scripts/check_instrument.py` must report, each with the one finding its first line names: what a schema cannot check, such as a screen that names a message the file does not hold.
