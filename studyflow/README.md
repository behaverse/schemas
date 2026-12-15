# Studyflow schemas

**Namespaces:** `https://w3id.org/studyflow/<name>`, one per file
**Version:** the Studyflow release the files come from, such as `26.12.2`, the same in every file; each release published here is kept under [`versions/`](versions/)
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
└── versions/               # each release's files as published, never changed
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

For now this family is a mirror. Studyflow's schemas are in active development and not final, so they are kept where they change, in [behaverse/studyflow-modeler](https://github.com/behaverse/studyflow-modeler), and the files here are exact copies of a release's. Do not edit them here: propose a change there, as an issue or a pull request, and it arrives with the next release published here. A path in a file's comments, such as `plugins/SCHEMAS.md` or `plugins/reachy/local.py`, is a path in Studyflow's repository.

The Studyflow Modeler already reads the files on this repository's `main`, unless its settings name another source, and falls back on the copies packaged with it. An edit made here would therefore reach its users at once, and the next release would overwrite it. Once the schemas are final this turns around: they will be kept in this repository.

Studyflow and its schemas share one version, `YY.M.N`, which is not this repository's `YY.MMDD`. Each file's `version` is the release it comes from, and Studyflow's tag `v<version>` holds its source. A schema's own history is its file's history in Studyflow's repository.

A release is published here by a script in Studyflow's repository, `npm run release:schemas`, when its maintainers run it, so not every Studyflow release is here. The script reads the files from the release's tag and commits them alone, as `chore(studyflow): release <version>`: each at its place in [Files](#files), and all of them again under `versions/v<version>/`, in the root's layout (`studyflow.moddle.yaml` and `plugins/`). It tags the commit `studyflow-v<version>`. A snapshot is never changed after (see [`../VERSIONING.md`](../VERSIONING.md)).

`versions/` holds:

- `v26.0728`, `v26.0730` and `v26.0803`: the three releases of the LinkML schema this family published before, the last two with their `schema.json` and `field-definitions.json`.
- `v26.1210`: the eight moddle files as published on 2026-12-10, in the root's layout, copied by hand and named for that day. Each carries a version of its own, and all are identical to Studyflow's at [`86d07d5`](https://github.com/behaverse/studyflow-modeler/tree/86d07d58c753637ed2c7c6b043abf28505b73d4a/plugins). On 2026-12-10 they were published as `studyflow.<name>.moddle.yaml` in the family's root: `studyflow.core.moddle.yaml` is now `studyflow.moddle.yaml`, and each other `studyflow.<name>.moddle.yaml` is `plugins/<name>.moddle.yaml`.
- `v26.12.2`: the first set published from a Studyflow release, and named for it. Every later one is too.

They stay as published.
