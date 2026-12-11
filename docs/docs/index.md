---
slug: /
---

<!-- THIS FILE IS MANUALLY EDITABLE -->

# Behaverse Schemas Documentation

Welcome to the Behaverse Schemas documentation.

This site provides comprehensive documentation for all schema properties, with auto-generated pages from the schema definitions.

## Available Schemas

### <img src={require('@site/static/assets/img/schema_B.png').default} height="40" style={{verticalAlign: 'middle'}} /> [bcsv](/bcsv)

Extension of W3C CSVW with support for R/Python data types including categorical and ordered factors, missing value codes, units of measurement, and file integrity verification.

**Key features:**
- `categorical` and `ordered` data types
- Rich metadata to describe tables and columns
- Missing value codes (NA strings)
- Units of measurement
- SHA-256 file hashing

### <img src={require('@site/static/assets/img/schema_C.png').default} height="40" style={{verticalAlign: 'middle'}} /> [catalog](/catalog)

Metadata schema for describing thematic catalogs of datasets that share specific characteristics or serve particular research applications.

**Key features:**
- Inclusion/exclusion criteria
- Dataset membership management

### <img src={require('@site/static/assets/img/schema_D.png').default} height="40" style={{verticalAlign: 'middle'}} /> [dataset](/dataset)

Comprehensive metadata for cognitive science datasets with coverage of participant demographics, measurement techniques, cognitive tasks, and data access information.

**Key features:**
- 40+ metadata properties
- Population demographics
- Measurement techniques (e.g., EEG, fMRI, eye tracking)
- Activities (e.g., cognitive tasks, questionnaires)
- Ethics

### <img src={require('@site/static/assets/img/schema_S.png').default} height="40" style={{verticalAlign: 'middle'}} /> [studyflow](https://github.com/behaverse/schemas/tree/main/studyflow)

Studyflow's own schemas for studyflow diagrams - sequences of activities and resources designed to facilitate experimental research and data analysis. They are kept in [Studyflow Modeler](https://github.com/behaverse/studyflow-modeler) and mirrored here, one file per plugin.

**Key features:**
- Activity sequences
- Resource management
- Visual modeling support

### [trial](/trial)

Tidy, multi-table schema describing trial-level behavioral data — the task-specific aggregates derived from raw events — for cognitive tests and questionnaires.

**Key features:**
- 9 related tables (Response, Stimulus, Option, Input, Subtrial, TaskParameter, …)
- One row per response, joined by `_id` foreign keys
- Per-stage subtrial detail and generative task parameters

### [event](/event)

Raw experimental events: an xAPI-style envelope (actor / verb / object) carrying the canonical Behaverse `bdm:` vocabulary, so one set of analytics tooling can process every domain.

**Key features:**
- 25 canonical verbs across 6 layers
- Continuous signals referenced via attachments, never inlined
- NDJSON at-rest storage convention

### [timeseries](/timeseries)

Sidecar metadata for continuous sampled signals (mouse trajectories, gaze, EEG): a small JSON document beside each payload file declaring its clock, sampling nature, and channels.

**Key features:**
- Channel-based — one shape for mouse, gaze, and EEG
- Monotonic-clock semantics with a wall-clock anchor
- Payload-format agnostic (NDJSON, CSV, EDF, Parquet)

### [vocabulary](/vocabulary)

Cross-cutting controlled terminology (SKOS concept schemes and concepts): general terms, demographics, clock/timing terms, and the suffix conventions used in variable names.

**Key features:**
- Stable term URIs under one `bdm:` namespace
- Clock terms (`engine_seconds`, `anchor_datetime`, `t`)
- Naming-suffix conventions (`*_index`, `*_id`, `*_count`, …)

## Quick Links

- [GitHub Repository](https://github.com/behaverse/schemas)
- [Behaverse Platform](https://behaverse.org)
- [License: CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Using This Documentation

Each schema has:

1. **Overview page** - Introduction and quick reference
2. **Property pages** - Detailed documentation for each property with:
   - Type information
   - Status (required/recommended/optional)
   - Namespace URIs
   - Mappings to standard vocabularies
   - Constraints and validation rules
   - Examples
3. **Example pages** - Real-world usage patterns

## Search

Use the search bar at the top to find specific properties or concepts across all schemas.

## Versioning

All schemas use **Calendar Versioning (CalVer)** with format: `vYY.MMDD`

Property URIs remain stable across versions, ensuring backward compatibility.

## Contributing

We welcome feedback and suggestions for improving these schemas!

If you have ideas for new properties, improvements to existing definitions, or have found issues, please:

1. [Open an issue](https://github.com/behaverse/schemas/issues) on GitHub describing your suggestion or concern
2. We will review and discuss the proposal
3. Approved changes will be implemented by the maintainers

**Note:** Please do not submit pull requests directly to the schema files. All contributions should begin with an issue for discussion.
