# Changelog — Behaverse Instrument Schema

All notable changes to the instrument schema are documented here. CalVer `vYY.MMDD`.

## [26.1218] - 2026-12-18

### Breaking

- The items of `trial` and the entries of `generators` no longer accept other keys unchecked. A key that the schema does not define, that is not `custom_`, and that is not a column of the trial family on an event is refused or reported, so a file that wrote one, valid in 26.1215 and 26.1217, now fails. Other kinds of content, accepted unchecked in 26.1215 and 26.1217, now fail as well:
  - a value that does not fit the form of a key the schema now defines, such as a `produces` entry written as a text or `repeat: 0`;
  - a new key on a kind of event that does not take it, such as `stochastic` on a response;
  - an item whose keys do not go together, such as two control keys, an event with a control key, `parallel` with `do`, or `distribution` without `stochastic: true`;
  - what the checker now reads: a condition it cannot read, a reference out of place or to an unknown block, a column on an event with a value the column refuses, a `counterbalanced` or `levels` value whose parameter is not declared, whose levels its declarations do not list, or that holds a key of another form, a value a condition compares with a parameter that is not one of its levels, a key of a job-keyed `expectation` or `evaluation` that names no job, and an input of a generator that a block leaves unwired or wires to a value the trial does not provide.

### Added

- `task_specs`: the tasks whose trials the instrument presents, each a task spec with its `job`, the declarations of its `parameters`, its `trial`, its `expectation` and `evaluation`, and `requires_generator`. A block of trials names the entry it presents under `task_spec`, or lists several where its selector interleaves them. `task_spec` is required when `task_specs` has two entries or more, and refused in a file with a top-level `trial`.
- Parameter declarations, under `parameters` in an entry of `task_specs` or `generators`, and under a generator's `adds`: `scope` (required), `origin`, `configures`, `type`, `levels`, `unit`, `description`, `carries_over`, `of`, and, for a derived or calibrated parameter, `depends_on`, `via`, `stochastic`, and `distribution`.
- The trial in full. An event gains `stochastic`, `distribution`, `veridical`, `visible_at_response`, `in_blocks`, `components`, and the columns of the trial family's `Response`, `Stimulus`, and `Option` tables. The control items `repeat`, `parallel`, and `if` gain their form, with `do`.
- Conditions, which `if`, `repeat: {until: ...}`, and the new exit key `when` test.
- Generators in full. An entry of `produces` gains its form: `chosen_by`, `depends_on`, `via`, `stochastic`, `distribution`, `in_blocks`, and, for a value no task spec declares, `type`, `levels`, `unit`, and `description`. A generator gains `parameters`, `inputs`, `code`, `selects_among`, `delegates`, and `adds`. An item of a block's `generators` can be a mapping that wires a generator's `inputs` and `outputs`.
- `discloses` on an instruction block, which may then leave out `screens`.
- Two forms of a parameter's value, `{counterbalanced: [...]}` and `{levels, measurement, reference, coding}`, and the top-level `contrasts`.
- `scripts/check_instrument.py` checks conditions, references, the names `task_spec`, `requires_generator`, `selects_among`, `delegates`, and `of` give, the columns an event carries, the fit of a block's generators with its task specs, the declaration of every value a generator produces, the wiring of generators, which, in a file with `task_specs`, connects every input of a generator a block lists, the job names that key an `expectation` or `evaluation`, the value compared with a parameter in a condition, and the `counterbalanced`, `levels`, and `contrasts` values: their parameter is declared, their levels are declared levels where the declarations list them, a `counterbalanced` value lists two or more, `reference` is a level presented, `coding` has one number for each, each form takes no key but its own, `custom_` keys aside, `levels` is a list, and `measurement` is a text. A key of an event that YAML reads as a boolean or a number is reported with the advice to quote it.
- Three examples: two task specs in three blocks of trials, a generator that reads the previous trial, and blocks that end on a learning criterion; and conformance fixtures for the new rules.

### Changed

- The top-level `trial` is replaced by `task_specs`. It is still accepted until the next breaking release removes it, and its items are checked as an entry's are. No task spec declares the names it uses, so the checker tests only where `previous.`, `history.`, `trial_index`, and `repeat_index` stand, and that each `<block>.` prefix is a block of the file. A file gives `trial` or `task_specs`, not both.
- `sampling`, on an entry of `produces`, is replaced by `chosen_by`, and is removed in the next breaking release. An entry gives `sampling` or `chosen_by`, not both.
- `examples/XCIT_MOT_02.yaml` describes its task under `task_specs`, with declarations of the four parameters its trial names, and its staircase no longer writes `sampling`.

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
