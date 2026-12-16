# Behaverse Event Schema (WIP)

**Version:** v26.1215
**Namespace:** `https://behaverse.org/schemas/event#`
**Source of truth:** [`schema.linkml.yaml`](schema.linkml.yaml) (envelope + vocabulary) — run `python scripts/generate.py`. [`schema.json`](schema.json) is the validation contract.

## Overview

Raw experimental events for cognitive tests, questionnaires, and games. An xAPI-style envelope (**actor / verb / object**) carrying a single canonical `bdm:` vocabulary, so one set of analytics tooling can process every domain. Continuous signals (mouse, keyboard, EEG, …) are referenced via `attachments`, not inlined. It is the *Events* layer of the Behaverse Data Model (BDM); see **[behaverse.org/data-model](https://behaverse.org/data-model)**.

## Vocabulary at a glance

- **27 verbs** across 6 layers: Run lifecycle (7), presentation (1 polymorphic), agent interaction (13), system (3), recording (2), navigation (1).
- **16 object types:** Run, Screen, Panel, Stimulus, Option, Trial, UIComponent, Window, Feedback, Outcome, ConsentForm, Consent, Recording, Timer, Scorer, LocaleSwitch.
- **5 actor types:** Agent, Group, Engine, Orchestrator, Researcher.
- **56 `bdm:` keys**, each declared with its type in each map where it goes: `context.extensions` (the keys that place an event), `result.extensions` (what the event's action produced or carries), and `object.extensions` (what describes the object). Each map refuses a `bdm:` key it does not declare and a key with neither prefix. A program's own key is written `custom:<name>`, the name in lowercase letters, digits, and underscores, beginning with a letter, and described in the dataset card's codebook. The keys, their types, maps, and events are listed in [`field-definitions.json`](field-definitions.json).

## Scoping hierarchy

Events are positioned in a five-level hierarchy carried in `context.extensions`:
`session → activity → run → block → trial`. The Activity-vs-Run distinction separates *what was planned* from *a specific execution* (restarts produce distinct runs). Every event of a `Response` row also carries the row, `bdm:response_id`.

## Storage (events at rest)

**Decision (2026-07-20).** The canonical at-rest representation of the events layer in a BDM dataset is **NDJSON**: one canonical `Event` object per line, UTF-8, append-only — `events_<attempt>.ndjson` (optionally gzipped to `.ndjson.gz` once the recording closes), stored in the dataset's activity folder beside the trial tables: `data/agent_{x}/[session_{n}/]<activity>/events_1.ndjson`, partitioned by attempt like `response_1.csv`.

- **Why NDJSON:** events are nested and heterogeneous (per-verb `result`/`context` extensions), so they are not tabular — CSV would force JSON-in-cells or an unbounded sparse column set. NDJSON is crash-flushable (a session that dies mid-recording keeps every event written so far), streams without a whole-file parse, and every line validates against this schema's `Event` branch as-is.
- **`EventBatch` is the interchange shape** (API/LRS responses, exports) — not the at-rest format.
- **Derived copies** (e.g. Parquet for analytics) are permitted; the NDJSON stream remains the raw source of truth.
- Recording engines with private compact formats must document a **lossless mapping** from their rows to canonical `Event` objects.

See [`examples/events.ndjson`](examples/events.ndjson) for a worked stream.

**Attachments** are addressed by `url`: a relative path resolved against the location of the file containing the reference (for an at-rest events file, the activity folder), or an absolute URL. Each attachment carries `type` (a `bdm:` term, e.g. `bdm:Timeseries`), `contentType`, and `url`, plus optional `sha256`, `length`, `description`. Timeseries attachments point at the payload's sidecar metadata file (see the `timeseries` schema), which in turn references the payload.

**Clocks.** Engines record on a monotonic clock and map their compact rows to Events via the session's anchor: `timestamp = anchor_datetime + t` (see the vocabulary [`time` scheme](https://behaverse.org/schemas/vocabulary)). Events may carry the original monotonic sample time as an optional `bdm:t` context extension alongside the wall-clock `timestamp`.

## Artifacts

| File | Status | Purpose |
|------|--------|---------|
| [`schema.linkml.yaml`](schema.linkml.yaml) | ✅ | Source of truth (LinkML; envelope + vocabulary). Edit it, then run `python scripts/generate.py`. |
| [`field-definitions.json`](field-definitions.json) | ✅ generated | Render contract consumed by `behaverse/data-model` and the docs site. |
| [`schema.json`](schema.json) | ✅ generated | JSON Schema (Draft 2019-09) for validation: `EventDocument = Event \| EventBatch`, with `verb`/`actor.type`/`object.type` enum-validated against the canonical vocabulary and each map of keys closed to its declared `bdm:` keys and `custom:` keys. |
| [`context.jsonld`](context.jsonld) | ✅ generated | JSON-LD context (`bdm:`, `xapi:`, `schema:`, `as2:`). |
| [`examples/`](examples/) | ✅ | Minimal event + PHQ-9 / N-back / kitchensink event batches + an NDJSON at-rest stream. |
| [`conformance/`](conformance/) | ✅ | Events the schema must refuse, each one change from the minimal event. |

## Provenance & follow-ups

Relocated from the Behaverse questionnaire project (`schemas/events`, v26.0605), **canonicalized to `event` (singular)** to match `trial` and the BDM convention. Realizes BDM deviations **D4** (this vocabulary), **D5** (`agent` → `actor`, applied), and **D6** (the scoping hierarchy).

- The events a key goes on are stated in its description and not checked.

## Deviations from xAPI

The envelope departs from xAPI in other ways as well, such as a `verb` written as a string where xAPI writes an object; this section lists the names of the event's object and `cause`.

- **`type` and `extensions` on the object.** An event's object names its type `type` and what describes it `extensions`; xAPI names the kind of object `objectType` and puts an activity's type and extensions in its `definition` (`definition.type`, `definition.extensions`). The actor's type is `type` too.
- **`cause`.** An event may name the earlier event that caused it in a top-level `cause`, holding that event's `id`; xAPI's nearest place is `context.statement`.

## Versioning

CalVer `vYY.MMDD`. See the repo-wide [`VERSIONING.md`](../VERSIONING.md).

## Validating a document

`schema.json` is a standard JSON Schema; any validator works. From a repo checkout
(requires `pip install jsonschema`), validating the shipped example:

```bash
python3 -c "import json, jsonschema; jsonschema.validate(json.load(open('event/examples/minimal_event.json')), json.load(open('event/schema.json')))"
```

Substitute your own document for the example to validate real data. The published
schema is at `https://behaverse.org/schemas/event/schema.json` (pin a
`versions/v<VERSION>/` URL for production use — see [`../VERSIONING.md`](../VERSIONING.md)).
