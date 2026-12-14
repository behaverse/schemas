# Behaverse Trial Schema (WIP)

**Version:** v26.1214
**Namespace:** `https://behaverse.org/schemas/trial#`
**Source of truth:** [`schema.linkml.yaml`](schema.linkml.yaml) — edit it, then run `python scripts/generate.py`

## Overview

The Behaverse Trial Schema defines a set of tidy tables describing **trial-level** behavioral data — the task-specific aggregates derived from raw events — for cognitive tests and questionnaires. It is the *Trials* layer of the Behaverse Data Model (BDM); see **[behaverse.org/data-model](https://behaverse.org/data-model)** for the human-facing guides, conventions, and explanations.

A trial is a single instance of a participant interacting with a task. Trial information is spread across several related tables, joined by `_id` foreign keys.

## Tables

| Table | Fields | Description |
|-------|-------:|-------------|
| **StudyflowLog** | 15 | The run log: one row per activity run (`studyflow_log.csv`). |
| **Response** | 82 | Main table; one row per response in a trial. |
| **Stimulus** | 20 | Each stimulus shown during a trial. |
| **Option** | 19 | Each option an agent could choose from. |
| **Input** | 16 | Detailed log of inputs/clicks during the trial. |
| **StimulusComponent** | 14 | Components that make up a stimulus. |
| **OptionComponent** | 15 | Components that make up an option. |
| **Instrument** | 7 | The instrument (and its parameterizations) used for acquisition. |
| **Subtrial** | 20 | Per-stage detail for staged trials (e.g. the two-step); the trial row stays the unit. |
| **TrialParameter** | 10 | Ground-truth generative parameters that vary trial to trial, long format. |
| **TaskParameter** | 10 | Ground-truth generative parameters constant across an activity run, long format. |
| **Score** | 14 | Scores summarising a whole activity run (subscale totals, thresholds), long format. |

## Conventions

- A trailing `_id` denotes a **foreign key** into the table of that name (e.g., `response_id` → the Response table). Two columns named after a table are exceptions: in the Response and Subtrial tables `stimulus_id` names the stimulus presented, and in the Response table `option_id` names the options offered; neither is the key of a row.
- When several entities occur in one trial (e.g. multiple stimuli), their ids/values are concatenated into a single string on CSV export.
- **Every table carries `runtime_id`**, identifying the activity run — one execution of one activity by one agent, with restarts counted separately. Local keys (`response_id`, `stimulus_id`, …) are unique *within a run*, so the dataset-wide key is the pair, e.g. (`runtime_id`, `response_id`). This is what lets files of the same type be concatenated across agents, sessions, and attempts without losing scope: a data file carries the information needed to interpret it, and the folder layout is a view rather than the source of truth.
- `runtime_id` is the same identifier the event layer carries as `bdm:runtime_id`, so events and trials join directly.
- A dataset may add columns of its own to any table of this schema, each named `custom_` followed by a name that follows BDM's naming conventions (e.g., `custom_horizon`), and describes them in the codebook of its dataset card. `schema.json` refuses a column the schema does not define unless its name matches `^custom_[a-z][a-z0-9_]*$`.

## The run log

`StudyflowLog` (shipped as `studyflow_log.csv` in the agent's folder) records what an agent **actually did** — one row per activity run, with its scope, `attempt`, `status`, timing, and the `anchor_datetime` that bridges the monotonic recording clock to wall-clock time. It is distinct from the study-level *plan*: the BPMN studyflow diagram described by the [`studyflow`](../studyflow/) schema family, which says what was designed to happen.

Because it exists per run rather than per trial, it can represent a run that was started and abandoned before any trial finished — such a run produces no rows in any other table. Selecting the last complete attempt is a filter plus a join: keep `status = completed`, take the largest `attempt` per (`agent_id`, `instrument_id`), then join `Response` on `runtime_id`.

## Source tables

A source table gives the features of the stimuli, or of the options, that come from one source, the generator or set named in the `source` column of the `Stimulus` or `Option` table. It is the dataset's own table rather than a table of this schema: `schema.json` does not validate it, and a dataset without source tables stays valid.

- **Name and place.** `stimuli/<source>.csv` for stimuli and `options/<source>.csv` for options, in the folder that holds the run's `stimulus.csv` and `option.csv`. `<source>` is the value of `source` in the `Stimulus` or `Option` table, which a `Response` row carries as `stimulus_source` or `option_source`.
- **Key.** A stimulus's table is keyed by `runtime_id` with `stimulus_id`, which holds the stimulus's name: the value a `Response` row carries in `stimulus_id` and a `Stimulus` row in `object_id`. An option's table is keyed by `runtime_id` with `object_id`, the option's `object_id` in the `Option` table; it is not keyed by `option_id`, which in the `Response` table names the options offered rather than one option, nor by the `option_id` of the `Option` table, which identifies one presentation of an option.
- **Rows.** One row per distinct stimulus or option of the run, whether it was drawn from a set or generated on the trial.
- **Features.** Every other column is a feature: a property of the stimulus or option itself, which it has whatever task uses it, such as how it looks or sounds, or what is known about it (a word's frequency). What the task does with it is not a feature: the correct answer stays in the `expected_response_…` columns of `Response`, and a hidden value in `TrialParameter` or `TaskParameter`. The dataset names the feature columns and describes them in its codebook. They take no `custom_` prefix, since the whole table is the dataset's, and their order is the order of the feature vector.

The Shepard task draws its stimuli from a set of eight shapes, `shj_shapes`. Two stimuli of a run, in `stimuli/shj_shapes.csv` (the `runtime_id` column left out):

| `stimulus_id` | `size` | `color` | `shape` |
|---|---|---|---|
| `big_black_triangle` | `big` | `black` | `triangle` |
| `small_white_square` | `small` | `white` | `square` |

A reader takes a `Response` row's `stimulus_source` and `stimulus_id`, and reads the row with the same `runtime_id` and that `stimulus_id` in `stimuli/<stimulus_source>.csv`.

**The listing of a set.** An instrument that draws from a set lists the whole set once, in a folder named as the instrument's file: `instruments/<instrument_id>/stimuli/<source>.csv` for stimuli and `instruments/<instrument_id>/options/<source>.csv` for options. Its key is `index`, counted from 1, which `index_in_source` (in `Response`, `stimulus_index_in_source`) points to; its feature columns are those of the run's source table, and the row of a member drawn in a run carries the feature values of its row in the listing. The listing describes the instrument: every member the task could show, shown or not. Reading a run's data does not need it. A set that two instruments use is listed under each. The instrument's folder and file are not yet specified by a schema family of this repository.

## Artifacts

| File | Status | Purpose |
|------|--------|---------|
| [`schema.linkml.yaml`](schema.linkml.yaml) | ✅ | Source of truth (LinkML). Edit it, then run `python scripts/generate.py`. |
| [`field-definitions.json`](field-definitions.json) | ✅ generated | Render contract consumed by `behaverse/data-model` and the docs site. |
| [`schema.json`](schema.json) | ✅ generated | JSON Schema (Draft-07): per-table definitions + a top-level table→rows object. Validates types + required fields (not enums/ranges/foreign keys — the source is coarse). |
| [`context.jsonld`](context.jsonld) | ✅ generated | JSON-LD context: every field gets a stable, resolvable URI under the trial namespace (`@vocab`), with typed literals declared. |

## Status & follow-ups

Relocated from `behaverse/data-model` (where it was generated from a Google Sheet). Published **as-is**; these known issues are tracked as follow-ups, not yet applied:

- **D1** — `Response.stimulus_id` typing (`integer` → `string | integer`) for compositional questionnaire stimuli.
- **D3** — **resolved**: renamed `session_id` → `session_index` (v26.0703) and added `session_uuid` (v26.0720). Deviation from the issue's wording: the UUID field is named `session_uuid`, not `session_id` — reusing `session_id` with a new type and meaning right after it had meant "integer index" would silently break existing consumers.
- **D5** — events `agent` → `actor` (applied in the `event` schema).
- Several `description`/`range` fields still mix prose with enum listings that could become structured `enum` constraints.

## Versioning

CalVer `vYY.MMDD`. See the repo-wide [`VERSIONING.md`](../VERSIONING.md).

## Validating a document

`schema.json` is a standard JSON Schema validating a JSON document mapping table names to arrays of row objects (e.g. `{"Response": [...]}`); any validator works
(requires `pip install jsonschema`):

```bash
python3 -c "import json, jsonschema; jsonschema.validate(json.load(open('YOUR_DOCUMENT.json')), json.load(open('trial/schema.json')))"
```

The published schema is at `https://behaverse.org/schemas/trial/schema.json` (pin a
`versions/v<VERSION>/` URL for production use — see [`../VERSIONING.md`](../VERSIONING.md)).
