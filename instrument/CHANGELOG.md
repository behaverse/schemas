# Changelog — Behaverse Instrument Schema

All notable changes to the instrument schema are documented here. CalVer `vYY.MMDD`.

## [26.1217] - 2026-12-17

### Changed

- `instrument_id`: a new version of a message keeps the instrument, whether the message is a text or an image, a video, or an audio recording. The file records the new version under the message, and runs of both versions share the `instrument_id`; any other change an agent can see still makes a new instrument.

## [26.1215] - 2026-12-15

### Added

- The instrument family: `instruments/<instrument_id>.yaml`, the file a BDM dataset holds for each instrument it used. It holds the instrument's identity (`instrument_id`, `name`, `task_family`, `version`, `expected_duration` in seconds), the languages it is available in and their fallback chains, its instruction messages with their texts and versions by language tag, and its blocks in order, with their parameters, instruction screens, exit conditions, and the two forms of presentation (`faces`, `standalone_only`, `continues`).
- `custom_` keys in every mapping whose keys the schema defines, the root included; any other undefined key there is refused. No key the schema defines accepts null: a key with no value is left out.
- `trial` and `generators` in outline: an event's kind, `depends_on`, `via`, and `discloses`, and a generator's `applies` and `produces`. Other keys and the control items `repeat`, `parallel`, and `if` are accepted unchecked until their full form is specified.
- `scripts/check_instrument.py`, which checks what the schema cannot: message and generator references, unique names, `instrument_id` against the file name, fallback tags against `languages`, parameters named as `Response` columns, keys written twice in one mapping, and language tags and instrument versions that YAML reads as another type than the one meant.
- Three examples and conformance fixtures.
