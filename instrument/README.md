# Behaverse Instrument Schema

**Version:** v26.1218
**Namespace:** `https://behaverse.org/schemas/instrument#`
**Source of truth:** [`schema.linkml.yaml`](schema.linkml.yaml). Edit it, then run `python scripts/generate.py`.

## Overview

The instrument schema specifies `instruments/<instrument_id>.yaml`, the file a BDM dataset holds for each instrument it used. The file describes the instrument: its identity; the languages it is available in; every instruction message, with its versions under each language tag; its blocks in order, with their parameters, instruction screens, and exit conditions; the tasks whose trials the blocks present, each described by a task spec; and the generators that produce the values of those trials. What each agent did and experienced is recorded in the run's tables of the [`trial`](../trial/) family; a `Response` row names the instrument by its `instrument_id`, and a `Stimulus` row names an instruction message shown in the run by its `id` and version (`object_id`, `object_version`).

The file is one document, not a set of tables. Every mapping whose keys the schema defines (the root, a message, a version, a block, a screen, and an exit item among them) accepts keys of its own named `custom_` followed by a name that follows BDM's naming conventions (`custom_engine`), and refuses any other key the schema does not define. The custom pattern is `^custom_[a-z][a-z0-9_]*$`, the one the tables use for custom columns. An event of a trial is the exception: the schema accepts any key on it written in lowercase, and `scripts/check_instrument.py` reports one that is neither the event's own, nor a `custom_` key, nor a column of the trial family's `Response`, `Stimulus`, or `Option` table (see [The trial](#the-trial)). A key the schema defines is left out when it has no value, since none of them accepts null. A `custom_` key and the value of a parameter accept any value. The `custom_` rule does not apply to the mappings keyed by a language tag or a name: `content` and `fallback` accept only language tags, and the mappings keyed by a name (`task_specs`, `generators`, `parameters`, `contrasts`, and the others the sections below describe) take names, not `custom_` keys.

## An example

Abridged from [`examples/XCIT_MOT_02.yaml`](examples/XCIT_MOT_02.yaml):

```yaml
instrument_id: "XCIT_MOT_02"
name: "Multiple object tracking, pick every target"
task_family: "MOT"
version: 1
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
# (task_specs and generators)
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
| `task_family` | no | The identifier of the task family the instrument is a configuration of, as its battery or laboratory gives it (`MOT`). Absent for an instrument that holds only instructions, such as a study-level instruction, and for one whose task specs belong to different task families. |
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
| `contrasts` | no | Comparisons between the levels of a parameter (see [Parameters](#parameters)). |
| `task_specs` | no | The tasks whose trials the blocks present, each described by a task spec (see [Task specs](#task-specs)). |
| `generators` | no | The generators that produce the values of the trials (see [Generators](#generators)). |
| `trial` | no | Replaced by `task_specs`: the trial of a file that describes one task, as earlier versions wrote it (see [Task specs](#task-specs)). |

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

- **An instruction block** has `screens` (or, where its screens differ between the two forms, `faces`; see [Two forms](#two-forms)), `discloses`, or both. `screens` is a non-empty list of screens, each a mapping with `messages`, a non-empty list of `{id, roles}`. The `id` names a message of `instructions`; `roles` lists the roles the message plays on that screen. `discloses` lists what the block makes known to the agent: `job`, or parameters that a task spec declares (see [Task specs](#task-specs)) or that a generator the task spec uses declares under `parameters` or `adds` (see [Generators](#generators)), as in `discloses: [job, size_set, color_set, shape_set]`. An instruction block refuses `parameters`, `feedback`, `exit`, `generators`, and `task_spec`, which belong to a block of trials.
- **A block of trials** has none of `screens`, `faces`, and `discloses`, and optionally `task_spec`, `parameters`, `feedback` (whether the agent is told after each trial how the response was judged), `exit`, and `generators`.

`task_spec` names the entry of `task_specs` whose trials a block presents, or, on a block whose generator interleaves the trials of several task specs, lists their names. It is required on every block of trials when `task_specs` has two entries or more, and a block that leaves it out presents the one entry. The names an instruction block discloses are read in the task specs of the next block of trials, or of the previous one where no block of trials follows. A block's `generators` lists the generators it uses, each by its name under the top-level `generators` or by a mapping that wires a generator's inputs and outputs (see [Generators](#generators)).

`exit` lists the conditions that end the block, checked in order after each trial; the first one met ends it. Each item holds exactly one of these seven keys, besides any `custom_` keys:

| Key | The block ends after |
|---|---|
| `trial_count` | this many trials |
| `success_count` | this many trials whose response was judged a success |
| `failure_count` | this many trials whose response was judged a failure |
| `consecutive_failure_count` | this many failures in a row |
| `completed_trial_count` | this many trials in which every response was given; a trial with a missed response is recorded and not counted |
| `window_duration` | this many seconds, counted from the block's start |
| `when` | the trial after which this condition holds (`criterion_reached`, a value one of the block's generators produces; see [Conditions](#conditions)) |

The counts are integers of at least one; the duration is a number greater than zero; the condition is a non-empty text. A block of trials without `exit` ends when its trials run out.

### Two forms

An instrument can be presented in two forms: `standalone`, when it runs alone, and `continued`, right after one of the instruments it lists under `continues`. A run that comes right after a run of one of them in the same session is presented in the `continued` form.

- An instruction block whose screens differ between the two forms gives each form's screens under `faces`, in place of `screens`: `faces: {standalone: {screens: [...]}, continued: {screens: [...]}}`; both forms are required. A block gives `screens` or `faces`, not both, and a block shown in one form only gives `screens`.
- A block presented only when the instrument runs alone carries `standalone_only: true`, a block of trials and an instruction block alike, and keeps its own keys.

### Parameters

`parameters` holds values at the top level and on a block of trials, and declarations in an entry of `task_specs` or `generators` (see [Parameter declarations](#parameter-declarations)). As values, `parameters` is a mapping from a parameter's name to its value: a number, a text, a boolean, or a list or mapping of them. The top-level and block `parameters` give the values of the constants, the block parameters, and the generators' own parameters, each where its `origin` is `declared`; a block's `parameters` may also fix a trial parameter for every trial of the block. A block's value replaces the top-level value of the same name for that block. A parameter that sets a value BDM records takes the name of that column of the `Response` table and holds a value the column accepts (`response_window_duration`, in seconds). A task's own parameters are named by its battery, never with a column's name in another meaning. A limit that does not apply is left out, not written as a large number.

Two forms of a mapping value have a meaning of their own; the parameter is one a task spec declares, or a generator under `parameters` or `adds` (see [Generators](#generators)):

- `{counterbalanced: [...]}` lists two values or more of a constant, of which each run of the instrument gets one. Each value is one of the levels the parameter's declarations list, where they list them.
- `{levels: [...], measurement, reference, coding}` gives, for a categorical parameter, the levels the instrument presents and how an analysis treats them. `levels` is required and lists levels the parameter's declarations list, where they list them. `measurement` says, as a text, whether the levels are names, an order, or numbers (`nominal`). `reference` is one of the levels presented, and `coding` lists one number for each level presented.

`contrasts`, at the top level, holds comparisons between the levels of a parameter, each a quantity the instrument measures. It maps a contrast's name to a mapping from a parameter's name to the weight of each of its levels; the parameter is one a task spec declares, or a generator under `parameters` or `adds`, and each level is one of its levels, where its declarations list them. From [`conformance/positive/task-specs.yaml`](conformance/positive/task-specs.yaml):

```yaml
parameters:
  percentile_range: [0, 100]
  scale_direction:
    counterbalanced: [left_low, right_low]
  question:
    levels: [ability_percentile, score_estimate]
    measurement: nominal
    reference: ability_percentile
    coding: [1, 2]
contrasts:
  assessment_change:
    assessment_time:
      before_test: -1
      after_test: 1
```

### Task specs

A **task spec** describes one task whose trials the instrument presents: what the agent should do, the task's parameters, its trial, and what makes a response correct. `task_specs` maps each task spec's name to its entry, and a block of trials names, under `task_spec`, the entries it presents (see [Blocks](#blocks)). An entry has these keys, all optional:

| Key | Holds |
|---|---|
| `job` | What the agent should do: a mapping with `job_type` and `job_description`, as the trial family's columns of those names write them. A task with several jobs gives a list of such mappings, each with a `name`. |
| `parameters` | The declarations of the task's parameters (see [Parameter declarations](#parameter-declarations)). |
| `trial` | The trial, a list of items (see [The trial](#the-trial)). |
| `expectation` | What the job defines as correct on a trial: a mapping with `depends_on` and `via`, as on an event (see [The trial](#the-trial)), and `accepts`, which says whether one response is correct (`one`, the default), any of several (`any_of`), or all of several (`all_of`). Where `job` is a list, a mapping from a job's name to such a mapping. Left out where the task has none. |
| `evaluation` | How the response is judged: a mapping with `depends_on` and `via`, keyed by a job's name in the same way. Left out where the task has none. |
| `requires_generator` | The name of an entry of `generators` that is part of the task itself rather than a choice of the instrument: the drift of the reward probabilities in the two-step task of [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml) (`two_step_drift`), where a staircase is the instrument's choice. |

The logical reasoning task of [`examples/logical_reasoning_jansen2021.yaml`](examples/logical_reasoning_jansen2021.yaml), abridged:

```yaml
  logical_reasoning:
    job:
      job_type: choose
      job_description: choose-best-answer-choice
    parameters:
      item:
        scope: trial
        origin: declared
        configures: content
        type: string
        of: problem
        description: "which problem of item_set the trial presents."
      # (item_set and answer_key)
    trial:
      - stimulus: problem
        stimulus_structure: unitary
        depends_on: [item, item_set]
        discloses: [item]
      - options: answer_choices
        option_count: 5
        depends_on: [item, item_set]
      - response: answer
        response_type: choice
        response_structure: unitary
    expectation:
      depends_on: [item, answer_key]
      via: "the answer choice that answer_key gives as the best answer to the problem"
    evaluation:
      depends_on: [answer, expectation]
      via: "correct when the chosen answer choice is the expected one"
```

A file written for an earlier version describes its one task with a top-level `trial` in place of `task_specs`. The top-level `trial` is replaced: it is accepted until the next breaking release removes it, and its items are checked as an entry's are. No task spec declares the names it uses, so the checker tests only the references that [References](#references) lists for a top-level `trial`. A file gives `trial` or `task_specs`, not both, and a file with a top-level `trial` names no `task_spec` on its blocks.

### Parameter declarations

A **parameter declaration** says what a parameter is and where its value comes from. The instrument's or a block's `parameters` gives the value of a constant, a block parameter, or a generator's own parameter, each where its `origin` is `declared`; `origin` says where any other value comes from. A task spec and a generator each declare their own parameters under their `parameters`, a mapping from a parameter's name to its declaration, with these keys:

| Key | Holds |
|---|---|
| `scope` (required) | What the parameter belongs to: `trial` (a value on each trial), `block` (one value for a block), `constant` (one value for each run of the instrument), or `generator` (a parameter of a generator). |
| `origin` | Where its value comes from: `declared` (given by the instrument or produced by a generator; the default), `derived` (computed from other values), `state` (produced from its own previous value), or `calibrated` (set from the agent's data in earlier blocks). |
| `configures` | What it is about: `content` (the materials: words, colors, letter pools), `condition` (what the design manipulates, and in what proportions), `mechanics` (how the task works: a transition probability, a payoff table), `timing` (when and for how long), `layout` (where on the screen), or `schedule` (how many trials of what, in what order). |
| `type` | Its type, as a text (`string`, `count`, `continuous`, `boolean`, `range`, `list`); the list is not closed. |
| `levels` | The values it can take. |
| `unit` | The unit of its values, as a text. |
| `description` | What it is, in words. |
| `carries_over` | For a parameter with `origin: state`, true when it continues from the last trial of the previous block rather than starting anew. |
| `of` | The name of the event of the trial that the parameter configures. |
| `depends_on`, `via`, `stochastic`, `distribution` | For a `derived` or `calibrated` parameter, what it is computed from and how, as on an event (see [The trial](#the-trial)). |

The reward probability of the two-step task, in [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml), takes a value on each trial and is produced from its own previous value:

```yaml
      p_reward:
        scope: trial
        origin: state
        configures: mechanics
        type: probability
        description: "probability that a second-stage option is rewarded, for each state and option."
```

### The trial

A task spec's `trial` is a list of items in order, each an event or a control item. Items nest without limit.

An **event** is one thing that happens in the trial. It has exactly one of six kind keys, `instruction`, `stimulus`, `options`, `response`, `outcome`, and `feedback`, whose value is the event's name, and may have these keys:

| Key | On | Holds |
|---|---|---|
| `depends_on` | every kind | What the event's content is computed from, a list of names (see [References](#references)). |
| `via` | every kind | How the content is computed, in a few words. |
| `discloses` | every kind | What the event makes known to the agent: `job`, `expectation`, `evaluation`, or parameters. |
| `stochastic` | every kind but `response` | True when a random component remains in how the content is computed; false when left out. |
| `distribution` | every kind but `response` | The form of the random component (`bernoulli`, `gaussian`, `uniform`, `random_walk`), only with `stochastic: true`; the list is not closed. |
| `veridical` | `stimulus`, `feedback`, `outcome` | False when what the event presents differs from the true value, or the name of a boolean trial parameter that says so on each trial; true when left out. |
| `visible_at_response` | `stimulus` | False when the stimulus is gone before the agent can respond; true when left out. |
| `in_blocks` | every kind | The types of the blocks in which the event occurs, when not all (`[practice]`). |
| `components` | `options` | What is displayed about each option, by name (`[amount, probability]`). |

An event may also carry a column of the trial family's `Response`, `Stimulus`, or `Option` table, by the column's name, holding a value the column accepts (`option_count: 2`, `response_type: choice`). The trial of the two-step task, in [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml), has two random outcomes:

```yaml
    trial:
      - options: first_pair
        option_count: 2
      - response: first_choice
        response_type: choice
        response_structure: unitary
      - outcome: second_state
        depends_on: [first_choice, transition_common_p]
        stochastic: true
        distribution: bernoulli
      - options: second_pair
        option_count: 2
        depends_on: [second_state]
      - response: second_choice
        response_type: choice
        response_structure: unitary
      - outcome: reward
        depends_on: [second_choice, second_state, p_reward]
        stochastic: true
        distribution: bernoulli
```

A **control item** governs other items. It has exactly one of three keys:

- `repeat` repeats the items of `do`: a whole number of times, at least one; the number a parameter gives (`repeat: set_size`); or until a condition holds (`repeat: {until: "choice is collect"}`; see [Conditions](#conditions)).
- `if` presents the items of `do` only when a condition holds (`if: "trial_type is stop"`).
- `parallel` presents groups of items at the same time: a list of two or more groups, each a non-empty list of items. It takes no `do`.

`do` is a non-empty list of items, required with `repeat` and `if`. The operation span task of [`conformance/positive/task-specs.yaml`](conformance/positive/task-specs.yaml) repeats an equation, its verification, and a letter `set_size` times before the recall:

```yaml
    trial:
    - repeat: set_size
      do:
      - stimulus: equation
      - options: true_false
      - response: verification
      - stimulus: letter
        visible_at_response: false
    - options: letter_grid
    - response: recall
```

### Conditions

A **condition** is a text that `if`, `repeat: {until: ...}`, and the exit key `when` test. Its smallest part is a name (see [References](#references)) whose value is true or false, such as a boolean parameter (`cued`), or a comparison, `<name> is <value>`. In a comparison, the value is one of the levels of the parameter the name refers to, or one the event it refers to can take (`choice is collect`). The parts combine with `not`, `and`, and `or`, in that order of precedence, and with parentheses: `cued and (choice is collect or not timed_out)`.

### References

A name in `depends_on`, an event's `discloses`, `veridical`, a condition, or the `inputs` of a block's wiring is read in one or more task specs: in the task spec it stands in; for a generator's entry, in every task spec that uses the generator, or in every task spec of the file when none uses it; and for a block's wiring and its `exit`, in the task specs the block presents. A task spec uses the generators its blocks list and the generator a selector of its blocks delegates it to (see [Generators](#generators)). Within such a task spec, the name refers to one of these:

- a parameter the task spec declares, or a value produced by, a parameter of, or an `adds` declaration of a generator the task spec uses;
- in a generator's entry, an input the generator declares, or a value it produces, a parameter of its own, or one of its `adds`;
- an event of its trial, or the name of one of its jobs;
- `job`, `expectation`, or `evaluation`;
- `previous.<name>`, the value of a name of the kinds above on the trial before; `history.<name>`, the list of its values on every earlier trial of the block; and `trial_index`, the trial's place in the block. All three count only the trials the generator itself produced: for a generator a selector delegates to, the trials of its task spec;
- `repeat_index`, inside a `repeat`, the number of repetitions completed;
- `<block>.<name>`, a value calibrated in an earlier block, where `<block>` is the name of one of the file's blocks; the checker tests only that it is;
- `other_agent`, for a task with several agents.

A trial is a function of its own values, so only an `across_trials` generator reads earlier trials: `previous.`, `history.`, and `trial_index` stand under its `produces` and in a block's wiring of it, and nowhere else. `of`, in a declaration, names an event of the trial. In a top-level `trial`, whose names no task spec declares, the checker tests only where `previous.`, `history.`, `trial_index`, and `repeat_index` stand, and that each `<block>` is a block of the file.

### Generators

A **generator** produces values of a trial's parameters, within one trial or across the trials of a block. A generator that interleaves the trials of several task specs is a **selector**. `generators` maps each generator's name to its entry, and a block of trials lists the generators it uses. An entry has these keys:

| Key | Holds |
|---|---|
| `applies` (required) | `within_trial` or `across_trials`. |
| `produces` (required) | A mapping from the name of each **produced value** to how it is produced: `chosen_by`, how the values are chosen over the trials of a block (`independent_draws`, each trial's value drawn anew; `exact_frequencies`, each value on an exact number of trials; `preset_list`, a list fixed in advance), and `depends_on`, `via`, `stochastic`, `distribution`, and `in_blocks`, as on an event. A produced value that is declared neither by a task spec that uses the generator (see [References](#references)) or, for a generator no task spec uses, by any task spec of the file, nor by a selector's `adds`, nor as a wired output is declared in its own entry under `produces`, by one or more of `type`, `levels`, `unit`, and `description`. |
| `parameters` | The declarations of the generator's own parameters, with `scope: generator`. |
| `inputs` | The inputs of a generator written to be reused, under its own names, each with a `type` and a `description`. |
| `code` | The generator's code, as a text. |
| `selects_among` | On a selector: the task specs it interleaves, by their names under `task_specs`. |
| `delegates` | On a selector: a mapping from each of those task specs to the generator that produces its trials. |
| `adds` | On a selector: the declarations of the trial parameters it produces itself (`selected_task`). |

`chosen_by` is optional. A produced value that adapts to the agent has none: its `depends_on` reads the agent's earlier responses or their evaluation (`previous.evaluation`). A file written for an earlier version may give `sampling` in place of `chosen_by`. `sampling` is replaced: it is accepted until the next breaking release removes it, and a produced value gives `sampling` or `chosen_by`, not both. The drift of the two-step task, in [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml), abridged:

```yaml
generators:
  two_step_drift:
    applies: across_trials
    produces:
      p_reward:
        depends_on: [previous.p_reward, reward_drift_sd, reward_probability_range]
        stochastic: true
        distribution: random_walk
        via: "each probability moves by one Gaussian step per trial and is reflected at the bounds of the range"
    parameters:
      # (reward_drift_sd and reward_probability_range)
```

A block uses a generator that declares `inputs` through a mapping: its `name`; its `inputs`, each mapped to what it reads in the task; and its `outputs`, which map produced values to the parameters of the block's task specs they fill. From [`conformance/positive/task-specs.yaml`](conformance/positive/task-specs.yaml):

```yaml
  generators:
  - name: staircase
    inputs:
      correct: previous.evaluation
    outputs:
      level: set_size
  - letters
```

### A block's generators and its task specs

A block's generators fit its task specs when every trial gets its values: from the block's generators, from the block, or derived within the trial. Two rules say when they fit, and `scripts/check_instrument.py` tests them on every block of trials of a file with `task_specs`:

- Every `scope: trial` parameter of each task spec the block presents is produced by a generator of the block or by one its selector delegates to, fixed by the block's `parameters`, or `derived` from the trial's own values.
- Every value a `within_trial` generator reads, in what it produces or through an input that the block wires, is produced by another generator of the block, fixed by the block, a constant, a block parameter, or a `derived` parameter of those task specs, or one of the generator's own parameters; what it produces may also read its inputs.

The checker also tests every generator, whether a block uses it or not. Every value it produces is declared: by a task spec that uses it (by any task spec of the file, for a generator no task spec uses), in its own entry under `produces`, by a selector's `adds`, or as a wired output that a block maps onto a declared parameter.

## Checking a file

`schema.json` is a JSON Schema; any validator that reads YAML into JSON can check a file against it. Some rules need more than one place of the file, the file's name, or another family, and others concern a value the schema accepts in any form; the schema cannot check them. Two more concern how YAML reads the file. [`scripts/check_instrument.py`](../scripts/check_instrument.py) checks a file against the schema and then:

- `instrument_id` equals the file's name without `.yaml`;
- block names are unique, and so are message ids;
- every message a screen shows is held under `instructions`;
- every generator a block names is defined under `generators`;
- every `task_spec`, `requires_generator`, `selects_among`, and `delegates` names an entry that exists, and every `of` in a task spec's declarations names an event of its trial; every block of trials names its `task_spec` when `task_specs` has two entries or more, and none does in a file with a top-level `trial`;
- every condition can be read, and, in a file with `task_specs`, every reference names something in its scope, and the value of a comparison is one of the levels of the parameter, where its declarations list them (see [Conditions](#conditions) and [References](#references));
- a key of an event that is neither one of its own nor a `custom_` key is a column of the trial family's `Response`, `Stimulus`, or `Option` table, and holds a value that column accepts; a key that YAML reads as a boolean or a number (`on`, `no`) is reported with the advice to quote it;
- where `expectation` or `evaluation` is keyed by job, the task spec lists its jobs, and each key is the name of one of them;
- a block's wiring of a generator names inputs the generator declares, each reading a name in its scope, and maps values the generator produces onto parameters the block's task specs declare; in a file with `task_specs`, a block wires every input of each generator it lists;
- a block's generators fit its task specs, and every value a generator produces is declared (see [A block's generators and its task specs](#a-blocks-generators-and-its-task-specs));
- a `counterbalanced` value lists two values or more; the parameter of a `counterbalanced` or `levels` value, or of a contrast, is declared; and the values a `counterbalanced` value lists, the `levels` presented, and the levels of a contrast are levels the parameter's declarations list, where they list them; `reference` is one of the levels presented, and `coding` has one number for each; a `counterbalanced` value has no other key, and a `levels` value none besides `measurement`, `reference`, and `coding`, `custom_` keys aside; `levels` is a list, and `measurement` a text;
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
| [`examples/`](examples/) | Six instrument files: [`XCIT_MOT_02.yaml`](examples/XCIT_MOT_02.yaml) (two forms, one task spec, and a staircase), [`XCIT_BCS_03.yaml`](examples/XCIT_BCS_03.yaml) (blocks presented only alone), [`welcome.yaml`](examples/welcome.yaml) (a study-level instruction, with an image and a lost text), [`logical_reasoning_jansen2021.yaml`](examples/logical_reasoning_jansen2021.yaml) (two task specs in three blocks of trials), [`two_step_kool2016.yaml`](examples/two_step_kool2016.yaml) (a generator that reads the previous trial, and random outcomes), and [`shepard_category_learning_badham2017.yaml`](examples/shepard_category_learning_badham2017.yaml) (blocks that end on a learning criterion). |
| [`conformance/`](conformance/) | Files the schema must accept or refuse, and files the checker must report. |

## Versioning

CalVer `vYY.MMDD`. See the repo-wide [`VERSIONING.md`](../VERSIONING.md). The published schema is at `https://behaverse.org/schemas/instrument/schema.json`; pin a `versions/v<VERSION>/` URL for production use.
