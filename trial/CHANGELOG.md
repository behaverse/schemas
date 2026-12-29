# Changelog — Behaverse Trial Schema

All notable changes to the trial schema are documented here. CalVer `vYY.MMDD`.

## [26.1229] - 2026-12-29

### Breaking

A dataset valid against `26.1217` is refused as soon as it has a row of `Response`: a
required column is renamed, eight columns become required and three required columns
are added, and a value of `job_repeat` is replaced.

- **`multitask_type` is renamed `timebin_multitask_type`**, and it states whether the
  tasks of the row's time bin overlap in time: `none` when the time bin has one task or
  none, `parallel` when at least two of its tasks overlap, and `serial` when it has
  several and none overlap. The values `concurrent` and `compound` are removed, and the
  column is no longer left blank. The list of values is closed, where the list of
  `multitask_type` was not exhaustive: `schema.json` refuses any other value,
  `concurrent`, `compound`, and an empty text included.
- **Three required columns are added to `Response`:** `timebin_task_count`, the number
  of tasks of the row's time bin, and `block_multitask_type` and `block_task_count`, the
  timing and the number of the tasks of its block. The counts are the tasks the
  instrument asks for; the reading task is not counted. The rows of the task in a run
  with a single task have `none` and 1 in both pairs, and the rows of an instruction
  block have `none` and 0.
- **`job_repeat` takes the values `first`, `repeat`, and `switch`;** `new` is removed.
  The value is read within the block, against the time bin before: `first` in the first
  time bin of a block, `repeat` when the trial's task was done in the time bin before,
  and `switch` when it was not. Rows of the reading task hold no value and are set aside
  when the time bin before is looked for, so a hint between two trials of one task
  leaves the second at `repeat`.
- **`task_index` is required** in the six tables that have it (`Response`, `Option`,
  `Subtrial`, `TrialParameter`, `TaskParameter`, `TrialMeasure`). It numbers the tasks
  of a run: it is the place of the task's entry in `task_specs` of the instrument's
  file, counted from 1, so it is 1 in a run with a single task and no longer blank.
  Tasks that alternate from one time bin to the next, as in task switching, are separate
  tasks. It stays 0 for the reading task, the rows in which the agent reads messages. In
  `TaskParameter`, a parameter of a generator that serves several tasks has a row for
  each of them. In `TrialParameter`, a parameter of a trial of the instrument's file
  that several tasks share has the `task_index` of the task whose entry declares it.
- **`trial_index` counts the trials of one task,** which one `job_description` names. In
  a dataset that numbered the trials of alternating tasks in one count, the numbers
  change.
- **`timebin_index` is required on `Response`** and is counted within the run, from 1. A
  time bin is the time of one pass through a trial of the instrument's file. Two time
  bins can overlap in time, as when the response to one item may come after the next
  item has appeared; `26.1217` said that they could not. A row that is alone in its time
  bin holds the number of that time bin; a row of the reading task has a time bin of its
  own, unless the message was read during a trial that went on.
- **`job_description` is required on `Response`:** every row has a job. A row of the
  reading task has `read` in `job_type` and `read-message` in `job_description`.

### Added

- **`Response.about_response_id`,** the `response_id` of the row that a trial's response
  is about, such as the choice that a rating of confidence given at a prompt of its own
  rates.
- **`Response.response_confidence`,** the confidence that the agent gave together with
  the response, rescaled from 0, the least the instrument's scale allows, to 1, the
  most. A rating given at a prompt of its own is a row of its own and leaves the column
  empty.
- **Five columns in `Subtrial`:** `job_type` and `job_description`, for a trial whose
  stages have different jobs; `response_structure` and `response_count`, for a stage
  whose response has several components; and `response_confidence`, for a confidence
  that the agent gave together with the response of a stage. The row of `Response` of a
  trial in stages leaves its own `response_confidence` empty. **`Input.subtrial_index`**
  names the stage in which an input was given.
- **The `GeneratorOutput` table** (7 fields): one row for each generator of the
  instrument's file that filled each row of `Response`, with the run of the generator
  (`generator_index`), the place of the output in that run (`output_index`), and the
  seed of that run of the generator (`generator_seed`). The key is (`run_id`,
  `response_id`, `generator_name`).

### Changed

- **The description of `Response`** says what a row is: one trial of one task. Responses
  that the task judges each on its own are a row each and share a `timebin_index`;
  responses that it judges together are one row with a row for each in `Subtrial`; the
  components of one response are rows of `Input`.
- **The description of `Subtrial`** says that the row of `Response` for a trial in
  stages holds a summary of the trial that the task defines, and not the last stage
  only.
- **`job_type` and `job_description`:** `job_type` is the operation with what specifies
  it and without what it is performed on, and `job_description` adds the nouns. A row
  whose stages have different jobs holds the job of the whole trial.
- **`Stimulus.presentation_id`** no longer says that the rows of one stimulus have
  different `trial_index` values, since `trial_index` counts within a task.
- **New notes** say where a row begins and which of two rows that begin together has the
  smaller `response_id`; which stimuli each row lists; that a trial may ask for no
  response; that a task whose situation carries on can be written with a row or a stage
  for each step; and that a response changed on a later visit to an item is a new row,
  while a later visit that changes nothing writes none.
- **Texts that the changes above made false are corrected,** with no change of column,
  type, or value. `Response.response_count` no longer says that a trial has one
  response: the responses of a trial in stages are counted by stage. The components of a
  response are the rows of `Input` that have a `response_element_index` (the description
  of `Response`, and `Subtrial.response_count`). A value of `TaskParameter` applies to
  the trials of the row's task, and the two parameter tables are joined on `run_id` and
  `task_index`. `response_index` counts the agent's responses over the whole study, and
  `timebin_index` the time bins of one run. `Stimulus.trial_index` is the `trial_index`
  of the row of `Response` that `response_id` names. `Option.subtrial_index` is empty
  for a trial without stages. Three notes say "components" where they said "pieces".

## [26.1217] - 2026-12-17

### Breaking

A dataset valid against `26.1216` can be refused: columns are renamed or removed, nine
columns become lists, and `Response.language` takes a pattern.

- **`runtime_id` is renamed `run_id`** in every table, the name the events give the
  identifier of a run.
- **`episode_index` is renamed `timebin_index`** in `Response`: the number of a time
  bin, a bin of time that does not overlap another.
- **`instrument_id` names the configured instrument** the agent did (e.g.,
  `XCIT_MOT_02`), described by the instrument's file,
  `instruments/<instrument_id>.yaml`. `timeline_id` and `timeline_repetition` are
  removed from `StudyflowLog` and `Response`. In a dataset that fills `timeline_id`, the
  old `timeline_id` becomes `instrument_id`, and the old `instrument_id` becomes the
  task family, the `task_family` of the instrument's file. The old `timeline_repetition`
  becomes `instrument_repetition`, and the `instrument_id` of `TaskParameter` and
  `Score` takes the value of the run's row in the run log. A dataset that fills
  `instrument_id` but not `timeline_id` must be rebuilt from its source. The texts that
  spoke of timelines speak of the instrument.
- **The `Instrument` table is removed.** What it held is in the instrument's file.
- **`response_mapping` is no longer one of the roles**, as `26.1216` announced: a
  stimulus that says which input gives which response takes `response`. The list of
  roles is not exhaustive, so a file that still writes `response_mapping` is not
  refused, and the value is read as a custom label.
- **Six columns that already joined several values with `;` are lists:** `stimulus_id`
  and `feedback_description` in `Response` and `Subtrial`, `Response.stimulus_role`, and
  `Stimulus.role`. In a CSV file the entries are separated by `;`; in JSON a single
  value is written as a list of one.
- **`expected_response_option_index`** (`Response` and `Subtrial`) and
  **`Response.expected_response_description`** are lists, so that a trial with several
  correct responses lists them all; `correct` says whether the response matches one of
  them. In a CSV file their entries are separated by `;`.
- **`Response.language`** takes the language-tag pattern of `Stimulus.language`, so a
  value such as `en_US` is refused.

### Added

- **`StudyflowLog.engine_platform`**, the platform the engine ran on (`web`, `windows`,
  `macos`, `linux`, `android`, `ios`; the list is not exhaustive). It is not the
  device's operating system, which the `Device` table records in `os_name`.
- **`StudyflowLog.screen_distance_run_id`**, the run in which the row's
  `screen_distance` was obtained, or empty when it was not obtained in a run of the
  dataset.

### Changed

- **`response_id`** is assigned when the row begins, so the rows of a run are numbered
  in the order in which they begin.
- **`engine_name`** is the name the engine is published under (e.g.,
  `assessment-unity`); `instrument_id` states which test was run.
- "Activity run" becomes "run" in every text.

## [26.1216] - 2026-12-16

### Changed

Only descriptions and notes change. No column changes its range, and nothing valid
against `26.1215` is refused.

- **`response` is also a role of a stimulus in a trial of a task.** A stimulus shown
  during a trial that says which input gives which response, such as a reminder of the
  keys, takes the role `response`, the role of a message that says how to respond. Its
  description now names that case. The roles are of two kinds, those of a stimulus in a
  trial of a task and those of a message (until now called two groups); the description
  of `StimulusRoleEnum` and the notes of `Stimulus.role` and `Response.stimulus_role`
  say that `response` is of both kinds, and every other role is of one.
- **`response_mapping` is replaced by `response`.** Its description says so; the value
  is removed in a later breaking release.
- **`Response.language`** is the language the row's stimuli were presented in, not the
  language of the whole task: the tag its stimuli that have a language have in common,
  or the requested tag (the language the run was started in, or the language that a part
  of the run, such as a question of a questionnaire, names for itself) when they differ
  only by variant. A stimulus with no language (e.g., a dot) is left out, so a trial
  that shows a dot and a reminder of the keys in French has `fr`. A row whose stimuli
  are in different languages by design, or none of whose stimuli has a language, has the
  language the run was started in, so a trial of a cognitive test that shows no text
  keeps the value it had. A screen that fell back to English in a French run has `en`,
  as the Instructions page of the data model says.
- **`pause`** takes the serial comma of the Instructions page, whose role descriptions
  the message roles copy.

## [26.1215] - 2026-12-15

### Added

- **Two optional columns in `OptionComponent`:** `outcome_numeric`, the amount one
  possible outcome of the option would give, and `outcome_probability`, its chance,
  from 0 to 1, both as stated to the agent. Each possible outcome is one row. A hidden
  amount or chance, or one that differs from what the agent was shown, goes in
  `TrialParameter` when it varies from trial to trial and in `TaskParameter` when it
  is fixed for a block or for the run. On a row that is an outcome and is not displayed,
  `index` only numbers the row.
- **One optional column in `Input`:** `key_name`, the key pressed, named by its
  position as the W3C UI Events `KeyboardEvent.code` values name it (e.g., `KeyJ`,
  `Space`), whatever the keyboard's layout.
- **One optional column in `Option`:** `task_index`, as in `Response`. With
  `trial_index`, it says which of the run's `trial_index` counters an option's row
  belongs to.
- **Custom columns.** Every table accepts a column a dataset adds, when its name matches
  `^custom_[a-z][a-z0-9_]*$` (e.g., `custom_horizon`). Any other column the schema does
  not define is still refused, and each custom column is described in the codebook of the
  dataset card. The README states the rule under Conventions.

### Changed

No column changes its range, and nothing valid against `26.1214` is refused.

- **A key press is a row of `Input`**, as a click is. `object_type` and `object_name`
  are no longer required: they stay empty for a key press, as do the position columns.
  `onset`, `duration`, `response_element_index` and `option_id` cover a press of a
  mouse button or of a key. The table records clicks and key presses; other inputs are
  not yet recorded in it.
- **Source tables.** The README gains a section "Source tables": the features of the
  stimuli or options of one source, in `stimuli/<source>.csv` or `options/<source>.csv`
  beside the run's `stimulus.csv` and `option.csv`, and the listing of a set in the
  instrument's folder. `stimulus_source`, `option_source` and the `source` columns of
  `Stimulus` and `Option` point to the source table. `stimulus_index_in_source`,
  `Stimulus.index_in_source` and `Option.index_in_source` give the member's `index` in
  the listing of its set, and are empty for a stimulus or option generated on the
  trial.
- **`TaskParameter`** gains a note on a hidden value fixed for one block, a row that
  applies to the trials of that block rather than to the whole run; the description of
  `TaskParameter` and a note of `TrialParameter` say so. **`parameter`** in
  `TaskParameter` and `TrialParameter` gains a note on how parameters are named.

## [26.1214] - 2026-12-14

### Added

- **Seven optional columns in `Response`:**
  - `study_id`: the `id` of the study in its studyflow file, as in `StudyflowLog`.
  - `response_window_duration`: the time the agent had to complete the response, in
    seconds. `timed_out` is TRUE exactly when no response was completed within it.
  - `stimulus_duration`: from the appearance of the trial's stimulus to its
    disappearance, in seconds; with several stimuli, from the first appearance to the
    last disappearance.
  - `feedback_presented_option_index` and `feedback_presented_description`: the answer
    the feedback presented as the correct one, true or not.
  - `current_state_index` and `next_state_index`: the state of the task in which the
    trial starts and the state its last response leads to, numbered from 1 in the
    dataset's list of the task's states.
- **Five optional columns in `Subtrial`:** `current_state_index`, `next_state_index`,
  `feedback_description`, `feedback_presented_option_index` and
  `feedback_presented_description`, for one stage.
- **Two optional columns in `Stimulus`:** `language`, a BCP 47 tag checked against the
  pattern of the dataset card's `language`, and `object_version`, the version of the
  stimulus that was shown (an integer or a text).
- **One optional column in `Option`:** `subtrial_index`, the stage at which the option
  was offered.
- **`StimulusTypeEnum`:** `game_rules`, the task's instructions re-opened during a run,
  and `hint`, a message shown to help an agent who is stuck. `message` is any other
  message.

### Changed

No column changes type, and nothing valid against `26.1213` is refused.

- **Counting.** `activity_index` counts within the session. `trial_index` counts
  within the run, and within its task when there are several. `block_index` counts
  within the run, and a replayed block takes the next `block_index`.
- **`task_index`** is 0 on a row in which the agent reads messages (an instruction
  screen, the game rules re-opened, a hint); such rows have a `trial_index` counter
  of their own. `task_index` in `Subtrial`, `TrialParameter`, `TaskParameter` and
  `TrialMeasure` takes the same 0.
- **`stimulus_id`** in `Response` and `Subtrial` names the stimulus presented, the
  `object_id` of its row in `Stimulus`; it is not the key of a row of `Stimulus`. `+`
  joins the parts of one stimulus and `;` several stimuli, in the order shown.
  **`option_id`** in `Response` names the options offered (e.g., `agreement_5`); it is
  not the key of a row of `Option`. The keys of both tables and the README's
  convention on `_id` name these exceptions, and **`Stimulus.object_id`** says that
  it is the name carried in `stimulus_id`.
- **`stimulus_role`** and **`Stimulus.role`** gain notes on the two groups of roles and
  on joining several roles with `;`. **`stimulus_description`** gains a note for
  instruction messages (the text in English, with its values filled in).
- **`language`** in `Response` is a BCP 47 tag, of which a two-letter code is the
  common case. It is not checked against a pattern in this release.
- **`session_uuid`** is assigned once by whatever starts the session.
- **The outcome columns** record only what the agent could observe; the value counted,
  shown or not, goes in `score`.
- **`decided_by`** and **`executed_by`** cover an agent that answers in this agent's
  place.
- **A stage's cycle** reads "stimulus → options → response → outcome → feedback, of
  which a stage uses a part", in `Subtrial` and in `subtrial_count`.
- **`stimulus_onset`** and **`Stimulus.index_in_trial`** gain one sentence each, for
  trials with several stimuli.

## [26.1213] - 2026-12-13

### Added

- **Four optional columns in `StudyflowLog`** (the run log):
  - `study_id`: the `id` of the study in its studyflow file, written unchanged.
  - `run_seed`: the seed the run used, an integer or a string.
  - `run_seed_source`: who chose the seed's value, `study`, `instrument` or `random`. The
    list is closed.
  - `abandon_description`: the specific cause of an abandonment, in the program's own
    words (e.g., `audio: required, but the sound is muted`).
- **A list of values for `abandon_reason`**: `withdrew`, `timed_out`, `interrupted`,
  `technical_failure` and `requirement_not_met`. The list is open and the column still
  accepts any text, so a value in existing data (`timeout`) stays valid.
- **`StimulusRoleEnum`**: `response_mapping`, a stimulus showing which input gives which
  response, and the 26 roles of a message (`progression` to `thank_you`), which state what
  a message of the instructions is for. The enum's description names the two groups.
- **`ScreenDistanceMethodEnum`**: `selfreport`, for a distance the participant stated or
  one derived from it, and `did_not_know`, for a participant who was asked and answered
  that they did not know.
- **`InputInterfaceTypeEnum`**: `physical-keyboard`, for an answer on the keys of a
  physical keyboard with nothing displayed on the screen to answer on. `keyboard` keeps
  its meaning, a keyboard displayed on the screen.

### Changed

- **`engine_version`** is the release of the engine, the program that produced the run,
  as the program publishes it (`26.10.1`), and nothing else. It was described as free-form, with the example
  `1.4.0 (godot 4.7-stable)`. Values in existing data stay valid.
- **A run the program refuses before any content is shown** is recorded as `abandoned`,
  with an empty `start_datetime`. The description of `abandoned` in `RunStatusEnum` says
  that a run may be abandoned before any content is shown, and the note of `StudyflowLog`
  on runs with no rows in the other tables names such a run and its empty
  `start_datetime`.

## [26.0811] - 2026-08-11

### Added

- **The `TrialMeasure` table**: task-specific per-trial measures — named quantities a
  paradigm derives per response that have no shared `Response` column (a realized SOA, an
  endpoint error in stage units, an attributed error type, a per-trial partial-credit
  score). Long format, one row per measure value, mirroring `TrialParameter`'s shape
  (identity keys; `measure`; `measure_dimensions`/`measure_index` for vector values;
  the `value_numeric`/`value_description` pairing) plus an optional `unit`. These are
  derived *outputs* of the trial — the mirror image of `TrialParameter`'s generative
  inputs; summaries of a whole activity run belong in `Score`, as before.

## [26.0810] - 2026-08-10

### Added

- **`StudyflowLog` display-geometry context** (all optional): `device_id` (resolves in the
  new `devices` family), `screen_distance` (centimetres; per run — posture is a property of
  the sitting, not the hardware) with `screen_distance_method` (open enum: `blindspot` ·
  `webcam` · `arms_length` · `height_devicetype` · `assumed` · `declined`) and
  `screen_distance_uncertainty`, plus the frame declaration `screen_origin` (two keywords
  from `top`/`bottom`/`left`/`right`/`center`) and `y_sign` (`-1`/`1`) governing the
  recorded pixel pairs. Existing data is `top`,`left` with `y_sign` `-1`.
- **`x_stage`/`y_stage`** on all five coordinate-carrying tables (`Stimulus`, `Option`,
  `Input`, `StimulusComponent`, `OptionComponent`): the analysis frame — center origin,
  y up, both axes in percent of content height, so the pair is isotropic and Euclidean
  quantities are valid. Derivable from the viewport pair and the run's geometry.

### Breaking

- **`x_viewport`/`y_viewport` are redefined** on all five coordinate tables: previously a
  fraction of screen width (x) and height (y) — two axes in *different units*, so any
  Euclidean operation on the pair was silently wrong — they are now the *measured* pair:
  device pixels in the viewport frame (top-left of the drawable area, directions per the
  new declaration). Old fractional values do not validate the same way; datasets pinned to
  earlier snapshots are unaffected.
- **`x_screen`/`y_screen` are redefined as derived display-frame positions**: device pixels
  on the physical display the window occupied (equal to the viewport pair plus the window
  origin; identical under fullscreen), unclamped across spanned displays, and omitted —
  never approximated — where the platform cannot supply window placement (e.g., a browser
  tab). Previously their definitions promised the display while practice recorded the
  window; definition and practice now match, without a rename.

## [26.0809] - 2026-08-09

### Added

- **`StudyflowLog.engine_name` / `engine_version`** (optional): provenance of the recording
  software itself — which engine produced the run — distinct from the instrument
  (`Instrument.version` states which test was run). Prompted by the task_builder exchange:
  its acquisition-side `identity.json` had no BDM home for the engine block; the run log is
  that home on the dataset side.

## [26.0808] - 2026-08-08

### Changed

- The divergent `behaverse:` prefix (bound per family to that family's own namespace, and unused here) is removed from the source and the published `context.jsonld`. No term URIs changed; `trial:` and `bdm:` remain.

## [26.0807] - 2026-08-07

### Added

- **`Response.decided_by` / `Response.executed_by`, mirrored on `Subtrial`**: who *decided*
  an action vs who *executed* it. One shared value set — the reserved strings `self` ·
  `task` · `other_agent`, or an `agent_id` resolving in the `agents` family's `Agent`
  table. Both optional; absent means an ordinary free response (`self`/`self`), so existing
  datasets remain valid unchanged. Covers instructed/forced trials, task-executed
  observation, replay/yoked designs, and confederate execution. Omissions and timeouts are
  not agency facts and stay with `response_skipped`/`timed_out`. The value rules are
  recorded in the `Response` table notes; `self` is relative to the row's own `agent_id`.

## [26.0806] - 2026-08-06

### Changed

- The last seven cross-reference `range` fragments that still described scope in folder
  terms ("of the same agent/session/activity") or hedged with "corresponding" now state
  the join identity the self-scoping design settled on: "within the same `runtime_id`".
  With this, every cross-table reference in the family uses one wording. No structural
  changes; the schema-wide self-scoping pass (runtime_id on every Tier B table) had
  already shipped in v26.0727–v26.0801.

## [26.0804] - 2026-08-04

### Changed

- The `agent_id` descriptions in `Response` and `StudyflowLog` no longer point at a
  nonexistent table: they now resolve in the `Agent` table of the new `agents` family
  (`agents.csv` at the dataset root), released as agents v26.0804 alongside this version.

## [26.0803] - 2026-08-03

### Changed

- **The prose-only enums are now real LinkML enums with machine-readable value sets.** 25
  slots across 6 tables previously carried their value set as a prose enumeration in
  `range` (up to 173 words rendered inside a table cell downstream); each now ranges over
  a named enum with per-value `description`s, and `field-definitions.json` publishes the
  set as a new per-field key:
  - `values`: a list of `{value, description?}` objects (description omitted where the
    source never had one, e.g. the bare `input_action_type` items);
  - `values_exhaustive`: `false` when the documentation itself says the list is open
    ("non-exhaustive", "some possible roles", "commonly used", custom labels allowed) —
    10 of the 16 new enums; `true` otherwise.
  The prose `range` is gone from every migrated field; `range` is once again a short
  constraint fragment or absent. The already-real enums (`status` ×2, `response_type`)
  publish `values` the same way.
- **Value sets shared by several fields are defined once.** `StimulusRoleEnum` serves
  `Response.stimulus_role` and `Stimulus.role` (their two copies had drifted in wording
  and quoting; the fuller wording won). `SourceTypeEnum` serves the four
  `*source_type` fields, `MeasurementLevelEnum` serves `option_data_type` and
  `measurement_type`, `EvaluationLabelEnum` serves `Response` and `Subtrial`,
  `SymbolLayoutEnum`/`OrientationEnum` serve both component tables.
  `Response.option_source_type`, `Subtrial.evaluation_label`, and
  `OptionComponent.orientation`, which described a value set but never listed it, now
  reference the shared definitions.
- The 13 field descriptions that ended with a colon leading into the `range` cell are
  rewritten as complete sentences; the value details live on the values themselves.
- Not migrated (no defined value set to publish): `Response.adaptive_method_name` and
  `Input.object_type` remain free strings.

### Breaking

- **Closed value sets now validate.** Fields whose documentation states a complete set —
  `stimulus_type`, `stimulus_structure`, `stimulus_structure_source_type`, the four
  `source_type` fields, `option_data_type`, `measurement_type`, `job_repeat`,
  `response_structure` — are enum-constrained in `schema.json`; instances carrying other
  values no longer validate. Open sets (`stimulus_role`/`role`, `evaluation_label`,
  `block_type`, `multitask_type`, `input_*_type`, `feedback_description`,
  `additional_measures`, `symbol_layout`, `orientation`) stay `type: string` in
  `schema.json` — their `values` are documentation, not a constraint.

## [26.0802] - 2026-08-02

### Changed

- **Prose sweep of every published string, prompted by a `behaverse/data-model` review of the
  rendered spec pages.** Content only — no field was added, removed, renamed, or retyped.
  - Rhetorical ALL-CAPS emphasis (24 instances: `NOT` ×7, `ONE` ×3, `GENERATIVE`,
    `ILLEGITIMATE`, `OR` ×2 each, and 8 singletons) replaced with italics or a rewritten
    sentence. Acronyms and literal values (`NA`, `UUID`, `RFC`, …) are untouched. The
    `ResponseTypeEnum` mode labels (`SELECT`/`GENERATE`/`FORM`) got the same treatment ahead
    of the enum migration, which will publish them.
  - Grammar and mechanics: "a agent"/"a option" → "an …" (×5); the seven notes and one
    description that began lowercase now start with a capital (identifiers moved out of
    sentence-initial position); one spelling per word — `parameterization` (was also
    `parameterisation`, `parametrization`) and `summarize*` (was `summarise*` on `Score`),
    following the corpus's US-spelling majority; a stray trailing quote removed from
    `Response.transformation_name`.
  - `range` fragments now follow one convention — lowercase, no terminal period (`0-based`,
    `seconds`, `pixels`); `In seconds` → `seconds` (×7). Alongside: the two
    `adaptive_parameter_value*` ranges lose a stray `)`; `Response.instrument_id`'s range
    names the real key (`instrument_id`, not `id`); scalar index fields say `1-based index`,
    reserving `1-based indices` for the multivalued coordinate fields
    (`parameter_index`, `score_index`).
  - Redundant table notes cut or sharpened: `Stimulus` (first sentence restated the
    description), `Instrument` (rewritten to carry only the parameterization point),
    `Response` (the vague "should be sufficient for most analyses" note removed).
  - Shared conventions are now stated once: the no-surrogate-primary-key rule moved into the
    schema description, so the `TrialParameter`/`TaskParameter`/`Score` notes state only
    their natural key; the ground-truth-parameters warning lives on `TrialParameter`
    (rewritten without capitals), with `TaskParameter` referencing it.
  - Deliberately left: 13 field descriptions still end with a colon leading into a prose
    value list in `range`. Those value sets become machine-readable in the next,
    separately-versioned change (the enum migration), which will restructure both sides of
    that colon.

## [26.0801] - 2026-08-01

### Changed

- **BDM deviation D2 is narrowed to activity-run scoring, and closed on that basis.** `Score` (v26.0731) requires both `runtime_id` and `instrument_id`, so it cannot express a composite spanning several runs or instruments within a session — which D2's wording, though not its motivating example (a PHQ-9 total, administered as one activity run), also asked for. `behaverse/data-model` was right to decline to record D2 as resolved while that gap was unstated. Rather than relax the scope keys, the boundary is now documented in the table itself: a session-spanning composite has a *different grain*, and mixing grains in one table is precisely what the `TrialParameter`/`TaskParameter` split exists to prevent. If a concrete cross-instrument case appears, it warrants its own table.

### Fixed

- **`StimulusComponent.stimulus_id` was left string-only** while the key it references — `Stimulus.stimulus_id` — and every other reference to it (`Response`, `Input`, `Subtrial`) accept a string or an integer. A dataset using integer stimulus ids validated against four tables and then failed on the fifth, which is precisely the join that could not be expressed. This is the same defect v26.0730 set out to remove, relocated rather than fixed. Reported by `behaverse/data-model`, which audited the published artifact rather than trusting the release note.
  - Root cause worth recording: the v26.0730 sweep selected slots by their `bdm_type` annotation (`id` / `PRIMARY KEY`), and this slot's annotation was null, so it fell through — the same way two `Response` slots annotated `integer` did. The family is now checked exhaustively: every `*_id` / `*_index` slot has one type across all tables that use it.
- **The dataset-card link no longer depends on a compatibility alias.** Field descriptions pointed at `…/spec/general/dataset-cards.html`, which resolves only because the docs site keeps an alias for the pre-redesign path; they now use the canonical `…/spec/dataset-cards.html`. Retiring that alias would have silently 404'd the field text.

## [26.0731] - 2026-07-31

### Added

- **`Score` table** (14 fields) — scores that summarise a whole activity run: questionnaire subscale totals, span thresholds, d-prime, staircase estimates. Long format, one row per score, so a scoring method that emits several scores writes several rows (the four BIS/BAS subscales share `method: sum`). Resolves BDM deviation **D2**, the last open one.
  - Until now such values had nowhere to go: they were recomputed by each analyst (silently divergent when the recipe is not public), forced into `Response.score` on an arbitrary row (corrupting per-trial semantics), or kept outside BDM entirely.
  - **Some of these scores cannot be recomputed from the trial tables at all.** An adaptive threshold is produced by the estimator built into the instrument, not by a formula over the recorded trials, so without this table those datasets are not reusable.
  - `method` records *how* a value was produced and `method_version` its parameterisation (`1up-2down`), so a raw total and a fitted estimate are distinguishable rather than both being "a number".
  - `classification` records the band a value falls into (`below_average`, `clinical`) and `classification_reference` the norms that produced it. The reference is what makes the band meaningful: two datasets applying different cutoffs would otherwise be indistinguishable.
  - `score_dimensions` / `score_index` reuse the parameter tables' mechanism, so a per-block score needs no name mangling (`accuracy_block2`).
  - Scoping note: this sits one level above `Response.accuracy`/`score`/`evaluation_label`, which remain per-response. It is deliberately *not* deferred to a future models layer — models means specifications, fits, and their provenance, which a subscale total is not.

## [26.0730] - 2026-07-30

### Breaking

- **`Studyflow` table renamed to `StudyflowLog`**, and its file from `studyflow.csv` to `studyflow_log.csv`. "Studyflow" denoted two different things — the study *design* (the BPMN diagram in the `studyflow` schema family, saved as `studyflow.xml`) and this *run log* — and the downstream documentation project independently reported the collision as confusing. The stem is kept so the relationship to `studyflow.xml` stays obvious: `studyflow.xml` is the plan, `studyflow_log.csv` is what happened.
- **Identifier slots accept a string or an integer** (`anyOf`), across all 31 primary- and foreign-key slots. This fixes a real defect rather than merely relaxing a type: `Response.stimulus_id` was typed `integer` while the primary key it references, `Stimulus.stimulus_id`, was a string — **a conforming document could not join them**. The same held for `option_id`. Datasets legitimately use both integer and string identifiers (and CSV erases the distinction entirely), so every key slot now accepts both and every foreign key agrees with its primary key. Resolves issue #10, which asked only for `Response.stimulus_id`; fixing that alone would have left the family half-typed.

### Added

- **`context.jsonld` is now published** for the trial family — the last generated family without one. Every field gets a stable, resolvable URI under the trial namespace (via `@vocab`) and typed literals are declared (`xsd:float`, `xsd:dateTime`, …), which is what the repo's stability promise ("property URIs remain stable across versions") had been asserting for trial without an artifact to back it. `language` is aligned to `schema:inLanguage`, matching the dataset family's precedent.
  - Alignment to external vocabularies beyond that is deliberately *not* guessed at here: mapping behavioural-science fields to outside ontologies is a vocabulary exercise, and a wrong `slot_uri` is worse than none because it silently asserts an equivalence that is not true.

### Fixed

- The generator emitted a redundant `type` beside `anyOf` for union-ranged slots. JSON Schema applies both, so `type: string` + `anyOf: [string, integer]` silently meant "string only" and the union never took effect; `scripts/linkml_postprocess.py` now drops the sibling.

## [26.0729] - 2026-07-29

*(Dated 26.0729 because the 26.0728 slot was already published and snapshots are immutable.)*

### Added

- **Every table now publishes its documentation `slug` and `docs_url`** in `field-definitions.json`. Downstream renderers previously each reimplemented the CamelCase→kebab-case slug rule to build "Full reference →" links; the two copies (in `behaverse/data-model`'s `build_spec.py` and this repo's docs generator) were character-identical by luck, and a change to the URL scheme here would have 404'd every outbound link silently. The answer is now published rather than guessed.

### Changed

- **`Studyflow` is now the first table.** It is the run log every other table references through `runtime_id`, so it reads first — outermost scope inward — and no table is introduced before the entity it points at. Consumers render tables in the order this file lists them.

## [26.0728] - 2026-07-28

*(Dated 26.0728 because the 26.0727 slot was published and snapshotted the same day, and
snapshots are immutable.)*

### Added

- **Questionnaire guidance moved into the schema**, migrated from the `behaverse/data-model`
  questionnaire guide where it had been maintained separately (and had drifted — that page
  documented a `trial_id` column that does not exist here). Field notes added to
  `Response.stimulus_index`, `stimulus_description`, `stimulus_onset`, `option_id`,
  `option_source`, `response_description`, `response_option_index`, `response_numeric`,
  `score`, and `Option.onset`. Because the guidance is a property of the fields rather than of
  the task of building a dataset, it now travels with the field definitions and appears on both
  documentation sites automatically.
  - The `option_onset` guidance from that guide was reattached to **`Option.onset`**: there is
    no `option_onset` field in `Response`, so the note had no valid home as written.
  - **The `response_numeric` / `score` distinction is now stated on both fields, as a
    `.warning`** — the single most consequential item in that guide, and previously recorded
    only on the data-model site. `response_numeric` is the raw answer, independent of the
    question; `score` is the value the experimenter assigns to it in context. Collapsing them
    into one column leaves a reader unable to distinguish raw answers, option positions, and
    reverse-coded values.
- **Note severity convention** (`.warning` / `.important` / `.tip` markers at the start of a
  note) documented in `CONTRIBUTING.md` and used here for the first time in this family. Kept
  as a string prefix rather than a structured field so that the shape of
  `field-definitions.json` — consumed by another repository's generator — stays unchanged.

### Fixed

- Four field descriptions linked to `/spec/general/2-dataset-cards.qmd`, a legacy site path the
  data-model site had been rewriting at build time as a stopgap; they now point at the
  published dataset-card page.

## [26.0727] - 2026-07-27

### Breaking

- **Every table now carries `runtime_id`** (required), identifying the activity run — one execution of one activity by one agent, with restarts counted separately. Until now a table's identity depended on the folder it sat in: `response_id` was unique only within a file, so concatenating all `stimulus.csv` files in a dataset silently mixed agents. The dataset-wide key is now the pair (`runtime_id`, `response_id`) — and correspondingly (`runtime_id`, `stimulus_id`), (`runtime_id`, `option_id`), etc. Every affected `range_description` was reworded from "of the same agent/session/activity/attempt" to "within the same `runtime_id`". Folder layout is unchanged, but it is no longer load-bearing: it becomes an export view of data that carries its own scope.
- **`TaskParameter` renamed to `TrialParameter`**, and its payload restructured (below). The name `TaskParameter` is now used for a different, coarser-grained table (also below).
- **Parameter payload restructured** in both parameter tables: `index_1` / `index_2` / `value` are replaced by `parameter_dimensions` (semicolon-separated axis names, e.g. `state;action`), `parameter_index` (the matching coordinates, e.g. `1;2`), `value_numeric`, and `value_description`. Three fixes in one: values are no longer an untyped `any` (the `*_numeric` / `*_description` pairing already used for responses and outcomes keeps CSV columns typed); the arbitrary two-dimension cap is gone, so a transition tensor indexed by state, action, and next state is now expressible; and the index is self-describing, where previously nothing recorded that `index_1` meant "state".

### Added

- **`Studyflow` table** (15 fields) — the run log, shipped as `studyflow.csv` in the agent's folder, with one row per activity run: `runtime_id` (PK), the full scope (`agent_id`, `session_index`, `session_uuid`, `activity_index`, `instrument_id`, `timeline_id`, `attempt`, the two repetition counts), `status`, `abandon_reason`, `start_datetime`, `end_datetime`, and `anchor_datetime`. It resolves the schema's long-standing dangling reference to a "`Studyflow` table" and gives `studyflow.csv` a schema for the first time. It is the **realized run log**, distinct from the study-level BPMN plan modeled by the `studyflow` schema family.
  - **`RunStatusEnum`** (`initialized` · `in_progress` · `completed` · `abandoned`), derived from the event layer's lifecycle verbs. This makes "the last complete attempt" a filter plus a join instead of a reconstruction, and — decisively — makes a run that was abandoned before any trial finished representable at all: such a run produces no rows in any other table, so its `Studyflow` row is the only record that it happened.
- **`TaskParameter` table** (10 fields), rebuilt at the **activity-run** grain — values constant across one run but varying between runs and agents (a per-agent reward mapping, a per-group volatility level). Carries `runtime_id` plus `agent_id`, `session_index`, and `instrument_id` so the file names the activity it is about without a join. Joining it with `TrialParameter` on `runtime_id` reconstructs the full generative state in effect on any trial.
- **`Response.attempt`** (required) — the 1-based ordinal of the activity run within the session, which identifies a session that was interrupted and restarted. Files are no longer split by attempt, so this column is what separates several runs now sharing one file.
- **`Response.status`** (optional) — a copy of the run's status so trials from abandoned runs can be filtered without a join. `Studyflow` is authoritative; disagreement is a dataset error.
- **`TrialParameter.subtrial_index`** (optional) — for parameters realized at a specific stage of a staged trial.

### Changed

- `instrument_repetition` now states explicitly that it counts **this agent's own** prior completions across sessions — never completions across participants — and is distinct from `attempt`, which counts restarts within a session.

## [26.0722] - 2026-07-22

### Changed

- Field-description prose now says **agent(s)** wherever it said subject(s)/participant(s) (75 replacements across all tables), aligning the schema's wording with BDM naming Rule 6 ("use 'agent' to refer to the entity generating the response data"). Also reworded the `stop_signal` stimulus-role description to gender-neutral phrasing. No structural changes — field names, types, requirements, and ranges are untouched.

## [26.0721] - 2026-07-21

### Added

- **`Subtrial` table** (19 fields) — per-stage detail for trials composed of successive dependent stages, each with its own stimulus → response → outcome cycle (e.g. the two-step task). The trial row in `Response` remains THE unit and carries the trial-level (aggregate or final) response and evaluation; each `Subtrial` row is a miniature trial anatomy (`subtrial_index`, stimulus reference, response, response_time, evaluation, outcome), keyed by the parent trial, with optional `task_index` so the same mechanism serves compound/concurrent multitasking.
- **`TaskParameter` table** (6 fields) — per-trial ground-truth generative task parameters in long format (`trial_index` | `task_index` | `parameter` | `index_1` | `index_2` | `value`); serves simulation, parameter recovery, and engine calibration. Doctrine noted in-schema: generative state is not behavior, and must not be consumed as a predictor of the responses it generated.
- **`Response.subtrial_count`** (optional integer, derived) — number of stages; 1 for simple trials. Documented contrast: digit-span "3-5-7" = 1 subtrial with `response_count` 3; the two-step = 2 subtrials. `response_count` keeps its existing meaning.
- **`Response.response_type`** (optional enum — the schema's first structured LinkML enum): the form of the response act — `choice` · `rating` · `ranking` (select mode) · `production` · `motor` (generate mode). Orthogonal to `job_type` (membership test: varies while the job is fixed AND recurs across jobs; "recall" is a job, never a response_type). Declared even where derivable; the derivations serve as validation checks.

## [26.0720] - 2026-07-20

### Added

- **`Response.response_index`** (optional integer) — the 1-based ordinal position of the response within the subject's participation in the study, nested within subjects and never reset across sessions or activities (per the BDM indexing conventions). Distinct from `response_id` (table-scoped identifier in temporal order) and from `response_option_index` (which option was chosen). Optional: existing datasets can derive it; new pipelines should populate it.
- **`Response.session_uuid`** (optional string) — a globally unique identifier (UUID, RFC 9562) for the session, assigned by the recording engine. Complements `session_index` (a per-subject ordinal) and closes the second half of known issue D3. Deviation from D3's wording: the field is named `session_uuid`, **not** a re-typed `session_id` — reusing `session_id` with a new type and meaning immediately after the v26.0703 rename would silently break existing consumers. Event streams' `bdm:session_id` extension corresponds to this value.

### Fixed

- Notes under `option_source`, `expected_response_option_index`, and `response_option_index` wrote `response_index`/`expected_response_index` where they meant the option indices (`response_option_index`/`expected_response_option_index`). Because `response_index` names a **different** BDM concept — the ordinal position of a response in the indexing hierarchy, not which option was chosen — the notes now spell out the full names, and a new note on `response_option_index` states the distinction explicitly. Also removed a confusing parenthetical ("there is no Response table") and fixed "occured" → "occurred" in `Input.onset`.

## [26.0703] - 2026-07-03

### Breaking

- `Response.session_id` renamed to **`session_index`** — the field holds the 1-based order of the session within a subject (its own description and range already said "index"), and the table's notes explicitly state `session_id` is not used in this table.
- `Stimulus.trial_id` renamed to **`trial_index`** — it refers to `trial_index` in the `Response` table; the `Option` table already used `trial_index` for the same reference, and the event schema's vocabulary also uses `bdm:trial_index`. One reference, one name.

### Fixed

- Signal-detection definitions in `evaluation_label`: a `miss` and a `fa` (false alarm) are now correctly described as **incorrect** responses (previously both said "correctly responded").
- `Input.response_id` description was a copy-paste of an index definition; it now describes the foreign-key reference to `Response.response_id`.
- `Response.trial_index` note said "BDM uses `trial_id` instead"; it now says `trial_index`, matching the actual field name.
- Typos: "auditoy-visual", "interger", "occured", "pojected_trial_index", "opiton_index_in_source", "DS_FOWARD_TEST", "more then one", "an trial", "multitasking_type" (for `multitask_type`), unbalanced parentheses in `session_index`/`activity_index` descriptions, and "the second session" in the `activity_index` description (now "the second activity").

## [26.0608] - 2026-06-08

### Added

- Initial relocation of the trial tables from `behaverse/data-model` into `behaverse/schemas`.
- `schema.linkml.yaml` (LinkML source of truth) and generated `field-definitions.json` for the 7 published tables — Response, Stimulus, Option, Input, StimulusComponent, OptionComponent, Instrument (161 fields total).
- `schema.json` — a generated JSON Schema (Draft-07) validation contract: one definition per table (columns → JSON types, `required` from each field's requirement) and a top-level object mapping each table to an array of its rows. Validates **types + required fields only** — enum values, numeric ranges, and cross-table foreign keys are not enforced (the source `type`/`range` are coarse / free-text prose).
- Both `field-definitions.json` and `schema.json` are regenerated from the LinkML source via the repo-wide `python scripts/generate.py`.

### Changed

- Re-keyed fields to the schemas-repo convention: `variable_name` → `name`, `data_type` → `type`, `required` (bool) → `requirement` (`required` / `optional`).
- Stripped Quarto/Bootstrap markup from descriptions and notes (table references such as the `Stimulus` table are now plain backticked names); dropped `.tip` / `.important` / `.warning` callout-level markers (text retained).

### Notes

- Published as-is; known data issues (D1 `stimulus_id` typing, D3 `session_id`/`session_index`, D5 `agent` → `actor`) are tracked as follow-ups, not applied in this relocation.
- No `context.jsonld` is emitted — the trial fields carry no semantic `mappings`.
