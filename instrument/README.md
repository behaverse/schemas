# Behaverse Instrument Schema

**Version:** v26.1217
**Namespace:** `https://behaverse.org/schemas/instrument#`
**Source of truth:** [`schema.linkml.yaml`](schema.linkml.yaml). Edit it, then run `python scripts/generate.py`.

## Overview

The instrument schema specifies `instruments/<instrument_id>.yaml`, the file a BDM dataset holds for each instrument it used. The file describes the instrument, the same for every agent: its identity, the languages it is available in, every instruction message with its texts and their versions, and its blocks in order, with their parameters, instruction screens, and exit conditions. What each agent did and saw is recorded in the run's tables of the [`trial`](../trial/) family; a row names the instrument by its `instrument_id`, and an instruction message shown in a run by its `id` and version (`Stimulus.object_id`, `Stimulus.object_version`).

The file is one document, not a set of tables. Every mapping whose keys the schema defines (the root, a message, a version, a block, a screen, and an exit item among them) accepts keys of its own named `custom_` followed by a name that follows BDM's naming conventions (`custom_engine`), and refuses any other key the schema does not define. The custom pattern is `^custom_[a-z][a-z0-9_]*$`, the one the tables use for custom columns. A key with no value is left out: no key the schema defines accepts null. A `custom_` key, a parameter, a value under `produces`, and an unchecked key of the outline accept any value. The `custom_` rule does not apply to the mappings keyed by a language tag or a name: `content` and `fallback` accept only language tags, and `parameters` and `generators` accept any name. The outline of `trial` and `generators` accepts other keys unchecked.

This first version specifies the file in full except for `trial` and `generators`, which it checks in outline only (see [The trial and its generators](#the-trial-and-its-generators)).

## An example

Abridged from [`examples/XCIT_MOT_02.yaml`](examples/XCIT_MOT_02.yaml):

```yaml
instrument_id: "XCIT_MOT_02"
name: "Multiple object tracking, pick every target"
task_family: "MOT"
version: "1"
expected_duration: 660
languages: ["en", "fr", "fr-x-informal"]
fallback:
  fr-x-informal: ["fr", "en"]
continues: ["XCIT_MOT_01"]
blocks:
  - name: "practice_intro"
    type: "instruction"
    faces:
      standalone:
        screens:
          - messages:
              - {id: "msg_lets_do_a_few_practice_trials", roles: ["purpose"]}
          - messages:
              - {id: "msg_few_errors", roles: ["objective"]}
          - messages:
              - {id: "msg_ready_for_practice_press_ok", roles: ["get_ready"]}
      continued:
        screens:
          - messages:
              - {id: "msg_ready_for_practice_press_ok", roles: ["get_ready"]}
  - name: "practice"
    type: "practice"
    feedback: true
    parameters:
      target_count: 2
      item_count: 16
      tracking_duration: 6.0
      dot_speed: 14.0272
    exit:
      - trial_count: 3
    # (a custom key)
  # (the main block)
# (trial and generators)
instructions:
  # (two more messages)
  - id: "msg_ready_for_practice_press_ok"
    roles: ["get_ready"]
    source_language: "en"
    content:
      en:
        - {version: 1, text: "You are now ready for practice. Press {ok_button_label} to start."}
      fr:
        - {version: 1, text: "Vous êtes maintenant prêt(e) pour l'entraînement. Appuyez sur {ok_button_label} pour commencer.", source_version: 1, status: "validated"}
      fr-x-informal:
        - {same_as_parent: true, parent_version: 1, status: "validated", custom_checked_by: "translator_2"}
custom_engine: "mot"
# (another custom key)
```

## The keys

### Top level

| Key | Required | Holds |
|---|---|---|
| `instrument_id` | yes | The configured instrument, as every `instrument_id` column of the dataset writes it. It equals the file's name without `.yaml`. A change an agent can see, other than a new version of a message, makes a new instrument. |
| `name` | yes | The instrument's name for people; neither the task nor the program that plays it. |
| `task_family` | no | The task's identifier, as its battery or laboratory gives it (`MOT`). Absent for an instrument that holds only instructions, such as a study-level instruction. |
| `version` | no | The revision of the instrument's definition: a revision that changes nothing an agent sees. An integer or a text. |
| `description` | no | What the instrument is, in words. |
| `link` | no | Where more about the instrument is published (a URI). |
| `expected_duration` | no | How long the instrument is expected to take one agent, in seconds. |
| `languages` | no | The language tags the instrument is available in, written as the dataset card writes a tag (`en`, `fr`, `fr-x-informal`). |
| `fallback` | no | The fallback chains the study declared: a mapping from a requested tag to the tags read in order when a text is missing under it. Without a chain for a tag, a variant tag's missing text is read under its parent tag (a variant, such as `fr-x-informal`, extends its parent, `fr`). |
| `continues` | no | The instruments this one can follow in its `continued` form (see [Two forms](#two-forms)). |
| `instructions` | no | The instruction messages (see [Messages](#messages)). |
| `blocks` | no | The blocks, in the order the instrument presents them (see [Blocks](#blocks)). Left out by an instrument described only by its messages, such as a study-level instruction; when present, it lists at least one block. |
| `parameters` | no | Values that apply to every block of trials unless a block gives its own (see [Parameters](#parameters)). |
| `trial`, `generators` | no | The trial and how its values are generated, in outline (see [The trial and its generators](#the-trial-and-its-generators)). |

### Messages

Each item of `instructions` is one message the instrument can present, written once, with its versions by language tag:

- `id` (required): the message's identifier, unique in the file, as a `Stimulus` row's `object_id` names it.
- `roles` (required): the roles the message has in the instrument, a non-empty list. The values are the message roles of the trial family's `StimulusRoleEnum` (`progression` to `thank_you`, such as `job`, `objective`, `get_ready`); the list is not closed, so another label is accepted, as the `Stimulus` table accepts it.
- `source_language` (required): the tag of the language the other texts are translated from.
- `content` (required): a mapping from a language tag to the message's versions under that tag, a non-empty list, oldest first.

A version takes one of four shapes:

| Shape | Keys | Meaning |
|---|---|---|
| A text | `version`, `text`; optionally `source_version`, `status` | The message's text. Braces mark a placeholder the program fills at run time (`{ok_button_label}`). |
| An image, a video, or an audio recording | `version`, one of `image`, `video`, `audio` (a path within the dataset), and `description` (the item described in words); optionally `source_version`, `status` | A message shown as an image, a video, or an audio recording. |
| A marker | `same_as_parent: true`, `parent_version`; optionally `status` | The tag, a variant, shows its parent's text rather than a text of its own; `status` says whether this was checked. |
| A lost text | `version`, and no other key of a version | A version a run showed whose text is no longer held. |

`version` is an integer that moves by one when the text changes, or a text; a `Stimulus` row's `object_version` names it. `source_version` is the version of the text in the source language that this one was translated from. `status` says whether the translation, or a marker, was checked, as the program names it (`draft`, `validated`); the list is not closed.

### Blocks

Every block has a `name`, unique among the instrument's blocks, as the `Response` rows' `block_name` writes it, and a `type`, from the trial family's block types (`tutorial`, `practice`, `test`, `instruction`). That list is not closed either, so the keys, not the type, decide what a block is:

- **An instruction block** has `screens` (or, where its screens differ between the two forms, `faces`; see [Two forms](#two-forms)): `screens` is a non-empty list of screens, each a mapping with `messages`, a non-empty list of `{id, roles}`. The `id` names a message of `instructions`; `roles` lists the roles the message plays on that screen. An instruction block refuses `parameters`, `feedback`, `exit`, and `generators`, which belong to a block of trials.
- **A block of trials** has neither `screens` nor `faces`, and optionally `parameters`, `feedback` (whether the agent is told after each trial how the response was judged), `exit`, and `generators` (the names of entries under the top-level `generators` that the block uses).

`exit` lists the conditions that end the block, checked in order after each trial; the first one met ends it. Each item holds exactly one of these six keys, besides any `custom_` keys:

| Key | The block ends after |
|---|---|
| `trial_count` | this many trials |
| `success_count` | this many trials whose response was judged a success |
| `failure_count` | this many trials whose response was judged a failure |
| `consecutive_failure_count` | this many failures in a row |
| `completed_trial_count` | this many trials in which every response was given; a trial with a missed response is recorded and not counted |
| `window_duration` | this many seconds, counted from the block's start |

The counts are integers of at least one; the duration is a number greater than zero. A block of trials without `exit` ends when its trials run out.

### Two forms

An instrument can be presented in two forms: `standalone`, when it runs alone, and `continued`, right after one of the instruments it lists under `continues`. A run that comes right after a run of one of them in the same session is presented in the `continued` form.

- An instruction block whose screens differ between the two forms gives each form's screens under `faces`, in place of `screens`: `faces: {standalone: {screens: [...]}, continued: {screens: [...]}}`; both forms are required. A block gives `screens` or `faces`, not both, and a block shown in one form only gives `screens`.
- A block presented only when the instrument runs alone carries `standalone_only: true`, a block of trials and an instruction block alike, and keeps its own keys.

### Parameters

`parameters`, at the top level or on a block of trials, is a mapping from a parameter's name to its value: a number, a text, a boolean, or a list or mapping of them. A block's value replaces the top-level value of the same name for that block. A parameter that sets a value BDM records takes the name of that column of the `Response` table and holds a value the column accepts (`response_window_duration`, in seconds). A task's own parameters are named by its battery, never with a column's name in another meaning. A limit that does not apply is left out, not written as a large number.

### The trial and its generators

This version checks `trial` and `generators` in outline only; their full form will follow in a later version.

- `trial` is a list of events and control items. An event has exactly one of the keys `instruction`, `stimulus`, `options`, `response`, `outcome`, `feedback`, whose value is the event's name, and optionally `depends_on`, `via`, and `discloses`; it may carry other keys, unchecked. A control item has `repeat`, `parallel`, or `if`, and its content is accepted unchecked.
- `generators` is a mapping from a generator's name to its entry: `applies` (`within_trial` or `across_trials`) and `produces` (a mapping), both required, and other keys, unchecked.

## Checking a file

`schema.json` is a JSON Schema; any validator that reads YAML into JSON can check a file against it. Some rules need more than one place of the file, the file's name, or another family, and the schema cannot check them; two more concern how YAML reads the file. [`scripts/check_instrument.py`](../scripts/check_instrument.py) checks a file against the schema and then:

- `instrument_id` equals the file's name without `.yaml`;
- block names are unique, and so are message ids;
- every message a screen shows is held under `instructions`;
- every generator a block names is defined under `generators`;
- every tag of `fallback` is one of `languages`, when the file lists its languages;
- a parameter named as a `Response` column holds a value that column accepts;
- a key written twice in one mapping is reported, since YAML keeps only the last of the two;
- a language tag that YAML reads as a boolean or a number, or an instrument `version` it reads as a boolean or a decimal number, is reported, with the advice to quote it: a YAML 1.1 reader, such as PyYAML, reads `no` (Norwegian) as false and `1.10` as the number 1.1.

```bash
python scripts/check_instrument.py path/to/dataset/instruments/*.yaml
```

Run from this repository, it prints one line per finding, `<file>: <location>: <message>`, and exits with status 1 if there is any.

## Artifacts

| File | Purpose |
|------|---------|
| [`schema.linkml.yaml`](schema.linkml.yaml) | Source of truth (LinkML). |
| [`schema.json`](schema.json) | JSON Schema validation contract for an instrument file, generated from the source. |
| [`examples/`](examples/) | Three instrument files: [`XCIT_MOT_02.yaml`](examples/XCIT_MOT_02.yaml) (two forms, the outline of a trial and a generator), [`XCIT_BCS_03.yaml`](examples/XCIT_BCS_03.yaml) (blocks presented only alone), and [`welcome.yaml`](examples/welcome.yaml) (a study-level instruction, with an image and a lost text). |
| [`conformance/`](conformance/) | Files the schema must accept or refuse, and files the checker must report. |

## Versioning

CalVer `vYY.MMDD`. See the repo-wide [`VERSIONING.md`](../VERSIONING.md). The published schema is at `https://behaverse.org/schemas/instrument/schema.json`; pin a `versions/v<VERSION>/` URL for production use.
