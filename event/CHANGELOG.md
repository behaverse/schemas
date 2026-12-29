# Changelog — Behaverse Event Schema

All notable changes to the event schema are documented here. CalVer `vYY.MMDD`.

## [26.1229] - 2026-12-29

### Added

- `bdm:response_confidence`, in `result.extensions` of `bdm:trial_ended`: the value of the
  trial family's `response_confidence` column, the confidence the agent gave together
  with the response, rescaled from 0 to 1. The schema declares 57 `bdm:` keys.

## [26.1217] - 2026-12-17

### Breaking

An event valid against `26.1215` is refused: it has no `id`, its actor and object name
their type `objectType`, and its maps of keys are no longer open.

- **Every event has an `id`**, a UUID (RFC 9562) assigned once by the program that writes
  it. A store that receives an older event without one assigns it.
- **The object** names its type `type`, where it said `objectType`, and gains `subtype`,
  the kind of thing within its type (on the presentation of an instruction screen, a
  game-rules panel, a hint, or one of their messages, the `Response` row's
  `stimulus_type`), and `extensions`, the keys that describe it. Its `name` is removed
  and written `bdm:name` in `extensions`. **The actor** names its type `type` too.
- **The keys are declared.** `context.extensions`, `result.extensions`, and
  `object.extensions` each declare their `bdm:` keys, each with its type: 56 keys in
  all, `bdm:language` in two maps. Each map refuses a `bdm:` key it does not declare and
  a key with neither prefix; a program's own key is written `custom:<name>`, the name in
  lowercase letters, digits, and underscores, beginning with a letter. The keys that the
  texts of `26.1215` named or its examples wrote, without a type, are declared, each key
  that mirrors a trial column with that column's type.
- **Renamed:** `bdm:RuntimeInstance` → `bdm:Run`; `bdm:runtime_id` → `bdm:run_id`;
  `bdm:session_id` → `bdm:session_uuid`;
  `bdm:key` → `bdm:key_name`, which holds the key's position as the W3C UI Events code
  values name it (`KeyJ`, `Space`), as `Input.key_name` does; `bdm:feedback_kind`, in
  `result.extensions`, → `bdm:feedback_description`, a list of the trial family's
  `FeedbackTypeEnum` values, in `object.extensions`; on a
  `bdm:LocaleSwitch`, `bdm:previous_locale` → `bdm:previous_language` and
  `bdm:current_locale` → `bdm:language`.
- **`bdm:response_id` moves** to `context.extensions`, on every event of a `Response`
  row; `bdm:trial_ended` no longer carries it in `result.extensions`. An event that is
  part of no row's presentation or response carries the row of the task's open trial,
  otherwise the most recently begun row.
- **Refused:** `bdm:locale` (a change of the run's language is recorded on the
  `bdm:LocaleSwitch`) and `bdm:option_index`, which BDM does not define.
- **The lists of values** move from the family's top-level `vocabularies` onto each
  field of `field-definitions.json`: `verb`, `actor.type`, and `object.type` carry
  `values`, and each verb its `layer` and `object_types`. Each key has an entry of its
  own, with the map it goes in and the events it goes on.
- **The JSON-LD context** maps `@type` from `type`, gives the attachment's `type` a term
  of its own, and gains terms for `subtype`, `cause`, and each `bdm:` key.

### Added

- **`cause`**, optional: the `id` of the earlier event of the same run that caused this
  one, first used on the presentation of a hint.
- **`bdm:Outcome`**, an object type, which `bdm:presented` takes: the observable
  consequence of a response, shown to the agent (points won, a state reached, a box found
  empty). A score shown is an outcome, no longer feedback.
- **`bdm:declined`**, a verb on a `bdm:Consent`, beside `bdm:consented`;
  `bdm:consent_declined` is not a BDM verb.
- **Keys of this release:** `bdm:study_id`; `bdm:run_seed` and `bdm:run_seed_source` on
  `bdm:initialized`; `bdm:option_id`, the options an option belongs to, as
  `Response.option_id`; `bdm:timebin_index`, as the trial column `timebin_index`; and the
  keys of a message's object, `bdm:description`,
  `bdm:description_en`, `bdm:language`, `bdm:role`, `bdm:version`, and
  `bdm:index_in_trial`, with `bdm:modality` and `bdm:volume_db` on a presentation.

### Changed

- **`bdm:Feedback`** is "A presentation, seen or heard, that tells the agent how the
  response was judged (correctness, the expected response, an explanation, a band
  label)."
- **The actor** of an action an agent performs in another agent's place is the performing
  agent, by its `agent_id`, as `executed_by` names it.
- "Runtime" leaves every text: `bdm:Engine` is "The software playing the activity,
  acting on its own"; `bdm:Window` and `bdm:got_focus` name "the engine's window or
  browser tab"; `bdm:Orchestrator` "mints runs"; and the scoping hierarchy reads
  "session→activity→run→block→trial".
- The examples follow every change above.

## [26.1215] - 2026-12-15

### Added

- **`bdm:key_pressed` and `bdm:key_released` may be on a `bdm:Option`**: on an option, the
  key chose that option. Where a button leaves an instruction screen, a key that leaves the
  screen is a press on that button (e.g., `next`), as a click on it is.
- **`bdm:abandoned` may carry `bdm:abandon_description`**, the specific cause in the
  program's own words, as `abandon_description` in the trial family's `StudyflowLog` table.

### Changed

- **`bdm:Option` includes buttons.** A control is a `bdm:Option` when it is one of the
  choices the trial offers, such as the button that leaves an instruction screen; any other
  control is a `bdm:UIComponent`. The description of `bdm:UIComponent` says so too.
- **`bdm:trial_index` and `bdm:block_index` on `bdm:trial_started`** are the numbers
  `trial_index` and `block_index` of the trial family's `Response` table.
- `bdm:Screen` says "instruction screen", as the trial and vocabulary families do, where it
  said "instructions screen".
- No document valid against `26.0811` is refused: `schema.json` does not check which object
  types a verb takes, and the other changes are texts.

### Fixed

- The kitchensink example's `bdm:abandon_reason` is `withdrew`, the trial family's value,
  where it was `participant_withdrew`.
- `README.md` states the family's version, which had stayed at `v26.0721`.

## [26.0811] - 2026-08-11

### Added

- **`bdm:released`** (interaction layer, on `bdm:Option`/`bdm:UIComponent`): a pointer
  button released after `bdm:clicked`, mirroring the `bdm:key_pressed`/`bdm:key_released`
  pair — press duration is derivable, and drag, press-and-hold, and slider interactions
  get their release moment as an event.
- **`bdm:presented` documents the `bdm:image_missing` extension** (a list of unresolvable
  media keys), carried when a presentation rendered with media missing — so the record
  does not claim the content was shown as authored.

## [26.0808] - 2026-08-08

### Changed

- The divergent `behaverse:` prefix (bound per family to that family's own namespace, and unused here) is removed from the source and the published `context.jsonld`. No term URIs changed; `event:` and `bdm:` remain.

## [26.0805] - 2026-08-05

### Changed

- Prose sweep: `finalised` corrected to `finalized` in a verb description (US spelling, the corpus-wide convention).

## [26.0721] - 2026-07-21

### Breaking

- **`Attachment` formalized** (was an unconstrained `linkml:Any`): each attachment now requires `type` (a `bdm:` term such as `bdm:Timeseries`), `contentType` (MIME), and `url`, with optional `sha256` (SHA-256, validated pattern), `length` (bytes), and `description`. Addressing rule: `url` is a relative path resolved against the location of the file containing the reference, or an absolute URL. Field names follow xAPI's attachment conventions where a standard name exists (`contentType`, `length`). Documents with previously arbitrary attachment shapes no longer validate.
- **`bdm:` prefix rebound** to `https://behaverse.org/schemas/vocabulary/` (was `https://behaverse.org/data-model/vocab/`), unifying the ecosystem on one resolvable vocabulary namespace (see vocabulary v26.0721). Compact JSON forms (`"bdm:key_pressed"`, extension keys) are unchanged; only JSON-LD-expanded RDF IRIs move.

### Added

- The kitchensink example's mouse `bdm:recording_ended` event now carries an `attachments` entry demonstrating the formalized shape (pointing at a timeseries sidecar file).
- README: attachment addressing rule and the clock-mapping note (`timestamp = anchor_datetime + t`; optional `bdm:t` context extension), referencing the vocabulary `time` scheme.

## [26.0720] - 2026-07-20

### Added

- **`bdm:key_released`** interaction verb (objects: `bdm:UIComponent`, `bdm:Stimulus`) — the release counterpart to `bdm:key_pressed`, so a pure event stream can express a key release (press duration derives from the paired press/release timestamps). The trial `Input` table already modeled releases (`key-release` in `input_action_type`, press duration in `duration`); the event vocabulary could not. 25 verbs total.

### Fixed

- `kitchensink_event_batch.json` used `bdm:sha256` where the `bdm:recording_ended` verb documents `bdm:recording_sha256`; the example now matches the documented key. The kitchensink also gains a `bdm:key_released` event, keeping its all-verbs coverage.

### Documentation

- **Events-at-rest decision recorded** (README "Storage" section): the canonical at-rest representation of the events layer in a BDM dataset is **NDJSON** — one `Event` object per line, UTF-8, append-only, `events_<attempt>.ndjson[.gz]` in the dataset's activity folder beside the trial tables. `EventBatch` is the interchange shape, not the at-rest format; derived copies (e.g. Parquet) are permitted; engines with private compact recording formats must document a lossless mapping to canonical `Event` objects. Added `examples/events.ndjson` (every line schema-validated). No schema change — this is a storage convention over the existing `Event` model.

## [26.0615] - 2026-06-15

### Changed

- **Source of truth switched to LinkML** (`schema.linkml.yaml`). `schema.json`, `context.jsonld`, and `field-definitions.json` are now generated from this single source via `scripts/generate.py`, matching the catalog/dataset/trial pipeline.
- **`schema.json` redesigned** as an abstract root `EventDocument = Event | EventBatch` (a root `oneOf` over the two concrete subclasses), replacing the hand-crafted `oneOf`. `Event` is a single event/statement; `EventBatch` is `{batch_id?, events: [Event]}` — mirroring an API (GET /id → one Event, GET collection → a batch).
- The canonical `bdm:` vocabulary and the JSON-LD `@context` are now LinkML-sourced (carried as schema-level `vocabularies` and `context_overrides` annotations) rather than hand-maintained.

### Added

- **Enum validation** for `verb` (`VerbEnum`), `actor.objectType` (`ActorTypeEnum`), and `object.objectType` (`ObjectTypeEnum`), drawn from the canonical vocabulary.

## [26.0608] - 2026-06-08

### Added

- Initial event schema in `behaverse/schemas`: an xAPI-style envelope (`actor`/`verb`/`object`) plus the canonical `bdm:` vocabulary — 24 verbs, 15 object types, 5 actor types.
- `field-definitions.yaml` (source: 11 envelope fields + the vocabulary) and generated `field-definitions.json` (the render contract).
- `schema.json` (JSON Schema Draft 2020-12, Event / EventBatch), `context.jsonld`, and `examples/` (minimal event + PHQ-9 / N-back / kitchensink batches).
- `scripts/generate.py` to regenerate `field-definitions.json`.

### Changed

- Relocated from the Behaverse questionnaire project (`schemas/events` v26.0605) and **canonicalized to `event` (singular)**: `$id` and namespace rewritten from `…/schemas/events/v26.0605` to `…/schemas/event/v26.0608`.
- Field named `actor` (not `agent`) from the outset — BDM deviation D5.

### Fixed

- Added the top-level `version` field (`"26.0608"`) to `schema.json`; it was missing, so the value now matches the `$id` and the convention used by bcsv/catalog/dataset.

### Notes

- Realizes BDM deviations D4 (canonical events vocabulary), D5 (`agent` → `actor`), D6 (scoping hierarchy).
- The ~50 `bdm:*` extension keys' per-key shape contracts (from the source design note) are a follow-up to relocate here.
