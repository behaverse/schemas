# Studyflow Schema Changelog

All notable changes to the Studyflow schemas in this repository will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/). Releases up to
26.0803 used [Calendar Versioning](https://calver.org/) (YY.MMDD), and the two entries
before 26.12.2 are headed by their date. Since 26.12.2 the family holds the
schemas of a Studyflow release and takes its version (`YY.M.N`); each release published here
is kept under `versions/v<version>/` and tagged `studyflow-v<version>`. What changed inside a
schema is in Studyflow's repository.

## [26.12.2] - 2026-12-14

The schemas of [Studyflow 26.12.2](https://github.com/behaverse/studyflow-modeler/releases/tag/v26.12.2),
the first set published from a Studyflow release.

### Changed
- **One version for every file.** Each schema's `version` is now the Studyflow release's,
  `26.12.2`, in place of one of its own (`26.9.1`, `26.9.2` and `26.11.1` before).
- **Sets are named for the release they come from**, not for the day they are published:
  `versions/v26.12.2/`, tagged `studyflow-v26.12.2`. A script in Studyflow's repository copies
  the files from the release's tag, so each set can be checked against its source.
- Each schema but the provenance one has a new `description`, which opens with a few words on
  what the schema is for. No type, attribute or list value changed.

### Added
- **`versions/v26.12.2/`**: the eight files, in the root's layout.

## 2026-12-14

The family takes the layout it keeps from here on: Studyflow's core in the root, the schema
each plugin brings in `plugins/`, and each set of files it publishes under `versions/`. Each
file now has the name it has in Studyflow's repository. The files themselves are unchanged.

### Breaking
- **The files have moved.** `studyflow.core.moddle.yaml` is now `studyflow.moddle.yaml`, and
  each other `studyflow.<name>.moddle.yaml` is now `plugins/<name>.moddle.yaml`, the provenance
  schema's included (`plugins/prov.moddle.yaml`): it is a plugin's in Studyflow's repository,
  where it ships with the core in the `studyflow` plugin. The old names are no longer
  published at the family's unversioned URLs.

### Added
- **`versions/v26.1210/`**: the eight files as published on 2026-12-10, in the root's layout
  (`studyflow.moddle.yaml` and `plugins/`). A consumer of an old name can pin to it:
  `…/studyflow/versions/v26.1210/plugins/cognitive.moddle.yaml` is the file
  `…/studyflow/studyflow.cognitive.moddle.yaml` served. When it was first published, earlier
  on 2026-12-14, it held the files under their old names
  (`versions/v26.1210/studyflow.<name>.moddle.yaml`); those paths are no longer published.
- **The family snapshots its sets again**, which the 2026-12-10 entry had stopped: each set of
  files it publishes is kept under `versions/vYY.MMDD/`, named for the day it was published,
  in the root's layout. Each file still carries the version Studyflow gives it.

### Changed
- `scripts/validate_schemas.py` checks the layout: the core, `studyflow.moddle.yaml`, is the
  one schema in the root, and each other is `plugins/<name>.moddle.yaml`, defining
  `https://w3id.org/studyflow/<name>`.

## 2026-12-10

The family now holds Studyflow's own schemas, copied from its repository, in place of the
LinkML schema kept here since December 2025. For now it is a mirror: Studyflow's schemas are
in active development, so they are kept where they change. Once they are final they will be
kept here, and the Studyflow Modeler will read them from this repository.

### Breaking
- **`schema.linkml.yaml`, `schema.json` and `field-definitions.json` are removed.** The
  Studyflow Modeler read the LinkML schema when it was added here in December 2025, and has
  since moved to moddle files of its own, so the two had drifted apart: types and fields the
  LinkML defines (`CognitiveTest`, `behaverseTask`, `requiresConsent`, `bidsDataType`, …)
  are in no Studyflow schema today. The three releases stay under `versions/`, the last
  identical to the removed files, so a consumer pinned to `versions/v26.0803/` is
  unaffected. The unversioned `…/studyflow/schema.json` and
  `…/studyflow/field-definitions.json` are no longer published.
- **`BehaverseTaskEnum` is retired with them.** The family no longer keeps a list of the
  battery's tasks by hand: the one in it is `InstrumentEnum` in
  `studyflow.behaverse.moddle.yaml`, an exact copy of Studyflow's.
- **The family takes no CalVer version and adds no snapshot from here on.** Each file
  carries the version Studyflow gives it.

### Added
- **Eight moddle packages**, `studyflow.<name>.moddle.yaml`: Studyflow's core and provenance
  schemas, and the vocabularies of its cognitive, behaverse, eeg, agentic, reachy and
  reporting plugins. Each is an exact copy of its file in behaverse/studyflow-modeler, the
  source, and defines the namespace `https://w3id.org/studyflow/<name>`.
- `scripts/validate_schemas.py` checks each file's form: that it parses, declares its name,
  prefix, namespace and a quoted version, and is named for its namespace.

## [26.0803] - 2026-08-03

### Added
- `field-definitions.json` now publishes each enum-ranged field's value set as `values`
  (a list of `{value, description?}` objects) plus `values_exhaustive` — the
  artifact-shape addition introduced with trial v26.0803, applied uniformly to every
  family that ships `field-definitions.json`. Seven fields gain it (e.g.
  `CognitiveTest.behaverseTask`, `RandomGateway.algorithm`, `Dataset.bidsDataType`).
  `schema.json` validation is unchanged.
- Every field now publishes a non-null `type`, derived from its LinkML range (`enum`,
  `string`, `boolean`, `Checklist`, …) when no explicit `bdm_type` annotation exists.
  All 34 fields previously carried `type: null`, leaving the documentation site's Type
  column empty. Requested by `behaverse/data-model`.

## [26.0730] - 2026-07-30

### Added
- **The family publishes artifacts for the first time**: a generated `schema.json`
  (validation contract) and `field-definitions.json` (render contract). Until now this was
  the only LinkML family emitting nothing, so the documentation site had to describe the
  studyflow format by hand — prose that could drift from the schema with nothing to catch it.
  - This required the render emitter to read a class's *induced* slots rather than only its
    inline `attributes`: studyflow takes its fields from parents (`is_a`) and mixins
    throughout, so reading `attributes` alone published most classes as empty sections.

### Changed
- The run-log table in the `trial` schema was renamed `Studyflow` → **`StudyflowLog`**
  (trial v26.0730), and its file `studyflow.csv` → `studyflow_log.csv`, to end the collision
  with this family's name. The relationship is unchanged and now reads plainly:
  `studyflow.xml` is the plan, `studyflow_log.csv` is what happened.

## [26.0728] - 2026-07-28

**First tagged release.** The schema had been sitting at `25.1217.dev2` with no published
version, no snapshot, and no release entry; everything below had accumulated as
"Unreleased". It is now on the same CalVer + snapshot footing as the other families.
(Dated 26.0728 because the 26.0727 slot was already published and snapshots are immutable.)

### Changed
- Version `25.1217.dev2` → `26.0728`, the family's first stable release, archived under
  `versions/v26.0728/`.
- Removed a trailing block of commented-out placeholder classes (`DataCatalog`, `Tensor`,
  `Table`, `Snapshot`, `DataOperation`) left over from early drafting.
- README now states what this schema is *not*: it describes a studyflow **as designed** (the
  BPMN diagram authored in the Studyflow Modeler), whereas what an agent actually did is the
  `Studyflow` **run log** table in the `trial` schema (`studyflow.csv`, one row per activity
  run). The two are different levels and were easy to confuse once the run log was specified.

### Fixed
- `Dataset.bidsDataType` default was `trials`, which is not a member of `BIDSDataTypeEnum`; it is now `beh` (behavioral data).
- `RandomGateway.probabilityFunction` was a free-text `string`; it now ranges over the (previously unused) `ProbabilityDistributionEnum`, matching its `uniform` default.
- `Dataset.bdmDataLevel` description listed a `summary` level that `BDMDataLevelEnum` does not define; the description now matches the enum (events, trials, models).

### Added
- Initial studyflow schema structure (LinkML YAML format)
- Moddle JSON format for workflow modeling
- Templates for study workflows
