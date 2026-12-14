# Studyflow schemas

**Namespaces:** `https://w3id.org/studyflow/<name>`, one per file
**Versions:** each file's own, as Studyflow sets it; each set published here is kept under [`versions/`](versions/)
**Status:** a mirror of the schemas in Studyflow's repository, for now (see [Source and versions](#source-and-versions))

## Overview

[Studyflow](https://behaverse.org/studyflow-modeler/docs) is a notation for experiments, built on BPMN 2.0. A studyflow is a diagram of the activities, events, gateways and data that make up a study, and its file is BPMN with Studyflow's own elements and attributes beside BPMN's.

This family holds the schemas that define those elements and attributes: Studyflow's own two (its core and its provenance timeline), and the vocabulary of each plugin that brings one.

> **The plan, not the run log.** These schemas describe a studyflow *as designed* — the diagram of activities, gateways, and resources authored in the Studyflow Modeler. What an agent **actually did** is recorded per dataset in `studyflow_log.csv`, whose columns are defined by the `StudyflowLog` table in the [`trial`](../trial/) schema (one row per activity run, with `attempt`, `status`, and timing). The two are different levels: design-time artifact here, realized run log there.

## Layout

```
studyflow/
├── studyflow.moddle.yaml   # Studyflow's core
├── plugins/                # the schema each plugin brings, one file each
│   ├── prov.moddle.yaml
│   ├── cognitive.moddle.yaml
│   └── …
└── versions/               # each set as it was published, never changed
```

The core is the one schema in the root: every study uses it. Every other schema is a plugin's, in `plugins/`. The provenance schema is one of them. In Studyflow's repository it ships beside the core, in the `studyflow` plugin, and like the core it says `required: true`, so it is always loaded.

## Files

| File | Prefix | What it defines | Its source in Studyflow's repository |
|---|---|---|---|
| [`studyflow.moddle.yaml`](studyflow.moddle.yaml) | `studyflow` | The building blocks every study uses: the study, its events, flows, activities and data elements, and what an engine needs to run them. | `plugins/studyflow/studyflow.moddle.yaml` |
| [`plugins/prov.moddle.yaml`](plugins/prov.moddle.yaml) | `prov` | The provenance timeline: who acted on a study, with what tool, and when. Studyflow's own vocabulary, not W3C PROV. | `plugins/studyflow/prov.moddle.yaml` |
| [`plugins/cognitive.moddle.yaml`](plugins/cognitive.moddle.yaml) | `cognitive` | Cognitive and behavioral research: tasks, questionnaires, instructions, rest periods, and screening and allocation gateways. | `plugins/cognitive/cognitive.moddle.yaml` |
| [`plugins/behaverse.moddle.yaml`](plugins/behaverse.moddle.yaml) | `behaverse` | The Behaverse assessment battery and the Behaverse Data Model. | `plugins/behaverse/behaverse.moddle.yaml` |
| [`plugins/eeg.moddle.yaml`](plugins/eeg.moddle.yaml) | `eeg` | EEG and biosignal acquisition: time series, event tables, BIDS datasets, sessions, recordings, and preprocessing presets. | `plugins/eeg/eeg.moddle.yaml` |
| [`plugins/agentic.moddle.yaml`](plugins/agentic.moddle.yaml) | `agentic` | Language models as actors in an experiment, with the request and response message flows, and a prompt template as data. | `plugins/agentic/agentic.moddle.yaml` |
| [`plugins/reachy.moddle.yaml`](plugins/reachy.moddle.yaml) | `reachy` | Human-robot interaction with the Reachy Mini: behaviors, dialogue, sensing, and interaction recordings. | `plugins/reachy/reachy.moddle.yaml` |
| [`plugins/reporting.moddle.yaml`](plugins/reporting.moddle.yaml) | `reporting` | The documents reporting guidelines ask of a study, drawn from its diagram: CONSORT's participant flow and SPIRIT's schedule. | `plugins/reporting-guidelines/reporting.moddle.yaml` |

Each file has the name it has in Studyflow's repository, `<prefix>.moddle.yaml`. A plugin's `plugins/<name>.moddle.yaml` defines `https://w3id.org/studyflow/<name>`, so `plugins/cognitive.moddle.yaml` defines `https://w3id.org/studyflow/cognitive`. The core, `studyflow.moddle.yaml`, defines `https://w3id.org/studyflow/core`. A studyflow names an element by its schema's prefix, as in `cognitive:Instruction`.

## Format

Each file is a [moddle](https://github.com/bpmn-io/moddle) package, the format bpmn-moddle reads BPMN itself from, written in YAML. It declares element types, their attributes, lists of values, and the templates the modeler offers. What each key means is in Studyflow's [`plugins/SCHEMAS.md`](https://github.com/behaverse/studyflow-modeler/blob/main/plugins/SCHEMAS.md).

## Plugins

Studyflow coordinates the tools a study uses (task engines, models, robots, scripts) and is built for none of them: each joins through a plugin, which brings its domain's vocabulary and the runners that speak to its tools. Only the vocabularies are here, in `plugins/`. A plugin's code stays in Studyflow's repository.

The Behaverse plugin is the one that knows the Behaverse battery and the Behaverse Data Model: the battery's tasks, a task's timeline, a BDM dataset and its data level are all in `plugins/behaverse.moddle.yaml`. No other file defines a type, an attribute or a list value for either. Its task builds on the generic one (`behaverse:Task` is a `cognitive:CognitiveTask`), which names no battery.

## Source and versions

For now this family is a mirror. Studyflow's schemas are in active development and not final, so they are kept where they change, in [behaverse/studyflow-modeler](https://github.com/behaverse/studyflow-modeler), and the files here are exact copies of them. Do not edit them here: change a schema there, then copy its file to its place in [Files](#files). A path in a file's comments, such as `plugins/SCHEMAS.md` or `plugins/reachy/local.py`, is a path in Studyflow's repository.

Once the schemas are final this turns around: they will be kept in this repository, and the Studyflow Modeler will read them from here.

Each file states its own `version`, as Studyflow sets it, and this repository changes none. What it versions is the set: each set of copies it publishes is kept under `versions/v<YY.MMDD>/` in the root's layout (`studyflow.moddle.yaml` and `plugins/`), named for the day it was published, and never changed after (see [`../VERSIONING.md`](../VERSIONING.md)). A schema's own history is its file's history in Studyflow's repository.

To publish a new set, copy each file from Studyflow's repository to its place in [Files](#files), copy `studyflow.moddle.yaml` and `plugins/` to `versions/v<YY.MMDD>/`, and add a changelog entry headed by the same day.

`versions/` holds:

- `v26.0728`, `v26.0730` and `v26.0803`: the three releases of the LinkML schema this family published before, the last two with their `schema.json` and `field-definitions.json`.
- `v26.1210`: the eight moddle files as published on 2026-12-10, in the root's layout; they are the files the root holds now. On 2026-12-10 they were published as `studyflow.<name>.moddle.yaml` in the family's root: `studyflow.core.moddle.yaml` is now `studyflow.moddle.yaml`, and each other `studyflow.<name>.moddle.yaml` is `plugins/<name>.moddle.yaml`.

They stay as published.
