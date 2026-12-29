# Behaverse Instrument Schema

**Version:** v26.1229
**Namespace:** `https://behaverse.org/schemas/instrument#`
**Source of truth:** [`schema.linkml.yaml`](schema.linkml.yaml). Edit it, then run `python scripts/generate.py`.

## Overview

The instrument schema specifies `instruments/<instrument_id>.yaml`, the file a BDM dataset holds for each instrument it used. The file describes the instrument: its identity; the languages it is available in; every instruction message, with its versions under each language tag; its blocks in order, with their parameters, instruction screens, and exit conditions; the tasks the blocks present, each described by a task spec; the trials in which the agent does those tasks; and the generators that produce the values of those trials. What each agent did and experienced is recorded in the run's tables of the [`trial`](../trial/) family; a `Response` row names the instrument by its `instrument_id`, and a `Stimulus` row names an instruction message shown in the run by its `id` and version (`object_id`, `object_version`).

The file is one document, not a set of tables. Every mapping whose keys the schema defines (the root, a message, a version, a block, a screen, and an exit item among them) accepts keys of its own named `custom_` followed by a name that follows BDM's naming conventions (`custom_engine`), and refuses any other key the schema does not define. The custom pattern is `^custom_[a-z][a-z0-9_]*$`, the one the tables use for custom columns. An event of a trial is the exception: the schema accepts any key on it written in lowercase, and `scripts/check_instrument.py` reports one that is neither the event's own, nor a `custom_` key, nor a column of the trial family's `Response`, `Stimulus`, or `Option` table (see [The trial](#the-trial)). A key the schema defines is left out when it has no value, since none of them accepts null. A `custom_` key and the value of a parameter accept any value. The `custom_` rule does not apply to the mappings keyed by a language tag or a name: `content` and `fallback` accept only language tags, and the mappings keyed by a name (`generators`, `parameters`, `contrasts`, and the others the sections below describe) take names, not `custom_` keys.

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
# (task_specs, trial_templates, and generators)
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
| `task_specs` | no | The tasks the blocks present, as a list with one task spec for each task (see [Task specs](#task-specs)). When present, it lists at least one task spec. |
| `trial_templates` | no | The trials of the file, as a list in which each trial has a name (see [The trial](#the-trial)). When present, it lists at least one trial. |
| `generators` | no | The generators that produce the values of the trials (see [Generators](#generators)). |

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

- **An instruction block** has `screens` (or, where its screens differ between the two forms, `faces`; see [Two forms](#two-forms)), `discloses`, or both. `screens` is a non-empty list of screens, each a mapping with `messages`, a non-empty list of `{id, roles}`. The `id` names a message of `instructions`; `roles` lists the roles the message plays on that screen. `discloses` lists what the block makes known to the agent: `job`, or parameters that a task spec declares (see [Task specs](#task-specs)) or that a generator the task spec uses declares under `parameters` or `adds` (see [Generators](#generators)), as in `discloses: [job, size_set, color_set, shape_set]`. An instruction block refuses `parameters`, `feedback`, `exit`, `generators`, `task_spec`, `trial_template`, and `block_multitask_type`, which belong to a block of trials.
- **A block of trials** has none of `screens`, `faces`, and `discloses`, and optionally `task_spec` or `trial_template`, `block_multitask_type`, `parameters`, `feedback` (whether the agent is told after each trial how the response was judged), `exit`, and `generators`.

A block of trials names the tasks it presents under `task_spec` or under `trial_template`, never both:

- `task_spec` names a task spec whose task is alone in its trial, or whose trial the file does not describe (see [Task specs](#task-specs)), or lists the names of several such task specs. The tasks of a list take turns, as when a selector of the block interleaves them (see [Generators](#generators)), unless the block has `block_multitask_type: parallel`. Their trials then overlap in time, as when a probe is answered during a trial of tracking.
- `trial_template` names a shared trial, in which the agent does several tasks (see [Shared trials](#shared-trials)). The block presents the tasks that the `response` events of that trial name.

One of the two keys is required on every block of trials when `task_specs` has two entries or more, and a block that has neither presents the one entry. The names an instruction block discloses are read in the task specs of the next block of trials, or of the previous one where no block of trials follows. A block's `generators` lists the generators it uses, each by its name under the top-level `generators` or by a mapping that also has `inputs`, `outputs`, or `continues: true` (see [Generators](#generators)).

`exit` lists the conditions that end the block, checked in order after each trial; the first one met ends it. Each item holds exactly one of these seven keys, besides any `custom_` keys and, with one of the five counts, `task_spec`. A pass is one presentation of a trial, from its first event to its last (see [The trial](#the-trial)). The keys are:

| Key | The block ends after |
|---|---|
| `trial_count` | this many passes through a trial |
| `success_count` | this many trials whose response was judged a success |
| `failure_count` | this many trials whose response was judged a failure |
| `consecutive_failure_count` | this many failures in a row |
| `completed_trial_count` | this many passes in which every response was given; a pass with a missed response is recorded and not counted |
| `window_duration` | this many seconds, counted from the block's start |
| `when` | the trial after which this condition holds (`criterion_reached`, a value one of the block's generators produces; see [Conditions](#conditions)) |

The counts are integers of at least one; the duration is a number greater than zero; the condition is a non-empty text. A block of trials without `exit` ends when its trials run out.

`trial_count` and `completed_trial_count` count the passes through a trial of the block: a pass counts once, however many tasks the agent does in it and however many rows of the `Response` table it produces. An item with one of the five counts may also have `task_spec`, the name of a task spec that the block presents. With `success_count`, `failure_count`, or `consecutive_failure_count`, it is the task spec whose evaluations are counted. `task_spec` is required with these three counts in a block that names a shared trial, since each task of the trial has an evaluation of its own. With `trial_count` or `completed_trial_count`, in a block that lists several task specs, `task_spec` restricts the count to the passes through the trial of that task spec: a block of tracking with probes can end after 20 trials of tracking, however many probes were answered. Without `task_spec`, a count runs over the trials of all the task specs of the block.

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

A **task spec** describes one task the instrument presents: what the agent should do, the task's parameters, the trial in which the task is alone, and what makes a response correct. A task is one thing the agent is asked to do, with what makes a response correct. The verification of equations and the recall of letters in the operation span are two tasks, since each has its own rule for what makes a response correct, and each task has its task spec. `task_specs` is a list of task specs. The place of a task spec in the list, counted from 1, is the task's `task_index` in the tables of the [`trial`](../trial/) family. A block of trials names the task specs it presents (see [Blocks](#blocks)). A task spec has a `name` (required), unique among the task specs and different from the name of every block, and these keys, all optional:

| Key | Holds |
|---|---|
| `job` | What the agent should do in a trial of the task: a mapping with `job_type` and `job_description`, as the trial family's columns of those names write them. |
| `parameters` | The declarations of the task's parameters (see [Parameter declarations](#parameter-declarations)). |
| `trial_template` | The trial in which the task is alone, by its name under `trial_templates` (see [The trial](#the-trial)). Two task specs whose trials have the same form name the same trial. A task spec whose task is alone in no trial, such as the two of the operation span under [Shared trials](#shared-trials), leaves it out. So does a task spec whose trial the file does not describe. |
| `expectation` | What the job defines as correct on a trial: a mapping with `depends_on` and `via`, as on an event (see [The trial](#the-trial)), and `accepts`, which says whether one response is correct (`one`, the default), any of several (`any_of`), or all of several (`all_of`). Left out where the task has none. |
| `evaluation` | How the response is judged: a mapping with `depends_on` and `via`. Left out where the task has none. |
| `subtrials` | The stages of the task, where the task judges several responses together: a non-empty list (see [Rows, stages, and components](#rows-stages-and-components)). |
| `requires_generator` | The name of an entry of `generators` that is part of the task itself rather than a choice of the instrument: the drift of the reward probabilities in the two-step task of [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml) (`two_step_drift`), where a staircase is the instrument's choice. |

The logical reasoning task of [`examples/logical_reasoning_jansen2021.yaml`](examples/logical_reasoning_jansen2021.yaml), abridged:

```yaml
  - name: logical_reasoning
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
    trial_template: logical_reasoning
    expectation:
      depends_on: [item, answer_key]
      via: "the answer choice that answer_key gives as the best answer to the problem"
    evaluation:
      depends_on: [answer, expectation]
      via: "correct when the chosen answer choice is the expected one"
```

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

A **trial** is a list of items in order, each an event or a control item. Items nest without limit. A **pass** is one presentation of a trial to the agent, from its first event to its last. Every trial of the file is the `trial` of an entry of `trial_templates`, which also has the trial's `name`, unique among the trials. A task spec names the trial in which its task is alone, under `trial_template`, and a block names a shared trial (see [Shared trials](#shared-trials)). The trial of the logical reasoning task, in [`examples/logical_reasoning_jansen2021.yaml`](examples/logical_reasoning_jansen2021.yaml):

```yaml
  - name: logical_reasoning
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
```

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
| `task_spec` | `response` | In a shared trial, the name of the task spec whose task the response belongs to (see [Shared trials](#shared-trials)). |
| `confidence_scale` | `response` | The scale of a confidence that the agent gives together with the response. |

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

A `response` with which the agent also gives a confidence, in the same act, has `confidence_scale`. Its value lists the levels of the scale in order, as two words or more (`[guess, probably, sure]`), or the least and the most of the scale, as two numbers (`[50, 100]`). The first number is the value of the least confidence and the second the value of the most: a scale on which 1 is the surest answer and 6 the least sure is `[6, 1]`. No level is listed twice, and the two numbers differ. The `response_confidence` column of the `Response` table, or of the `Subtrial` table when the response is a stage, holds the confidence rescaled from 0 to 1, and the scale converts it back: on a scale from 50 to 100, 0.6 is a confidence of 80. A confidence that the agent gives at a prompt of its own is the response of a second task, in a shared trial (see [Shared trials](#shared-trials)).

A **control item** governs other items. It has exactly one of three keys:

- `repeat` repeats the items of `do`: a whole number of times, at least one; the number a parameter gives (`repeat: set_size`); or until a condition holds (`repeat: {until: "choice is collect"}`; see [Conditions](#conditions)).
- `if` presents the items of `do` only when a condition holds (`if: "trial_type is stop"`).
- `parallel` presents groups of items at the same time: a list of two or more groups, each a non-empty list of items. It takes no `do`.

`do` is a non-empty list of items, required with `repeat` and `if`. The trial of the operation span, under [Shared trials](#shared-trials), repeats an equation, its verification, and a letter `set_size` times before the recall.

### Shared trials

A **shared trial** is a trial in which the agent does two tasks or more. In the operation span, the agent verifies equations and recalls letters, and each of the two tasks has its own evaluation. A shared trial differs from a trial with one task in five points:

1. Each `response` event of the trial has `task_spec`, the name of the task spec whose task the response belongs to.
2. The trial's entry in `trial_templates` has `timebin_multitask_type`. Its value is `parallel` when at least two of the tasks overlap in time, and `serial` when none do, as when a choice is followed by a rating of confidence at a prompt of its own. The value describes the passes through the trial in which the agent does several of its tasks; an `if` may leave one task in a pass.
3. A block presents the trial by naming it under `trial_template`. No task spec names it, since a task spec's `trial_template` names the trial in which its task is alone. A task can be in both kinds of trial: an instrument whose two tasks are done alone in some blocks and together in others has a trial for each task alone and a shared trial.
4. Each task has its `job`, `expectation`, and `evaluation` in its own task spec, and the shared trial has no evaluation of its own. In the trial, a reference to one of the three has the task spec's name in front (`recall.evaluation`; see [References](#references)).
5. Each parameter of the trial is declared by one of its task specs, and a reference in the trial is read in every task spec of the trial (see [References](#references)).

The operation span of [`conformance/positive/task-specs.yaml`](conformance/positive/task-specs.yaml) has the task specs `verification` and `recall`, abridged:

```yaml
- name: verification
  job:
    job_type: verify
    job_description: verify-equation
  # (parameters)
  expectation:
    depends_on: [equation]
    via: "true when the equation holds"
  evaluation:
    depends_on: [verification, expectation]
    via: "correct when the response equals the expectation"
- name: recall
  job:
    job_type: recall
    job_description: recall-letters-forward
  parameters:
    set_size:
      scope: trial
      configures: condition
      type: count
      levels: [3, 4, 5]
    letter_list:
      scope: trial
      configures: content
      type: list
      of: letter
  expectation:
    depends_on: [letter]
    via: "the letters in the order presented"
    accepts: one
  evaluation:
    depends_on: [recall, expectation]
    via: "the number of letters recalled in their place"
```

The trial of the operation span, in [the same file](conformance/positive/task-specs.yaml), repeats an equation, its verification, and a letter `set_size` times before the recall:

```yaml
- name: operation_span
  timebin_multitask_type: parallel
  trial:
  - repeat: set_size
    do:
    - stimulus: equation
    - options: true_false
    - response: verification
      task_spec: verification
    - stimulus: letter
      visible_at_response: false
  - options: letter_grid
  - response: recall
    task_spec: recall
```

The value of `timebin_multitask_type` is `parallel` because the recall begins with the first letter, and the later verifications are given before its response.

The block `span` of [the same file](conformance/positive/task-specs.yaml) presents the trial. Its staircase reads the evaluation of the recall of the pass before, and the block ends after twelve passes, when the staircase reaches its criterion, or after three recalls that were judged a failure:

```yaml
- name: span
  type: test
  trial_template: operation_span
  generators:
  - name: staircase
    inputs:
      correct: previous.recall.evaluation
    outputs:
      level: set_size
  - letters
  exit:
  - trial_count: 12
  - when: "criterion_reached"
  - failure_count: 3
    task_spec: recall
```

### Rows, stages, and components

What each agent did is recorded in the tables of the [`trial`](../trial/) family, and the instrument's file determines what a response to each `response` event becomes there. Each row of the `Response` table is one trial of one task. One pass through a trial of the file therefore produces one row or several, and the rows of one pass have the same `timebin_index`. Three rules apply:

- **A row.** A response to a `response` event is one row of the `Response` table, a trial of the event's task, unless one of the next two rules applies. A `response` under `repeat` produces a row at each repetition: a pass through the operation span with three equations produces three rows of `verification` and one row of `recall`.
- **A stage.** A **stage** is one of several responses that a task judges together. A `response` event is a stage when the task spec lists its name under `subtrials`. The stages of one pass are one row of the `Response` table, which holds the task's evaluation of the stages together, and each stage is a row of the trial family's `Subtrial` table. An entry of `subtrials` has the `name` of the `response` event and, where the stage has its own, a `job`, an `expectation`, and an `evaluation`, written as in a task spec. The `job`, `expectation`, and `evaluation` of the task spec then apply to the stages together.
- **A component.** A **component** of a response is one element of it, such as one click of several. A `response` under `repeat` whose `response_structure` is `set` or `sequence` is one response, and each repetition is one of its components. The response is one row of the `Response` table, whose `response_count` is the number of components, and the clicks and key presses that form the response are rows of the `Input` table.

A `response` to which the last two rules both apply is a stage with several components: it is one row of the `Subtrial` table, and its clicks and key presses are rows of the `Input` table.

The two choices of the two-step task, in [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml), are stages, so a pass produces one row of the `Response` table and two rows of the `Subtrial` table:

```yaml
    trial_template: two_step
    subtrials:
      - name: first_choice
      - name: second_choice
```

A stage may have a job of its own, as the second stage of the task `probe` has in [`conformance/positive/task-specs.yaml`](conformance/positive/task-specs.yaml):

```yaml
- name: probe
  job:
    job_type: detect-and-locate
    job_description: detect-flash-and-locate-flashed-dot
  trial_template: probe
  evaluation:
    depends_on: [flash, detection, location]
    via: "correct when the flash is detected and the dot picked is the one that flashed"
  subtrials:
  - name: detection
  - name: location
    job:
      job_type: locate
      job_description: locate-flashed-dot
    expectation:
      depends_on: [flash]
      via: "the dot that flashed"
    evaluation:
      depends_on: [location, expectation]
      via: "correct when the dot picked is the one that flashed"
```

The picks of the multiple object tracking task, in [`examples/XCIT_MOT_02.yaml`](examples/XCIT_MOT_02.yaml), are the components of one response, so a pass with three targets produces one row of the `Response` table whose `response_count` is 3:

```yaml
      - repeat: target_count
        do:
          - {response: pick, response_structure: set, via: "one click on a dot"}
```

### Conditions

A **condition** is a text that `if`, `repeat: {until: ...}`, and the exit key `when` test. Its smallest part is a name (see [References](#references)) whose value is true or false, such as a boolean parameter (`cued`), or a comparison, `<name> is <value>`. In a comparison, the value is one of the levels of the parameter the name refers to, or one the event it refers to can take (`choice is collect`). The parts combine with `not`, `and`, and `or`, in that order of precedence, and with parentheses: `cued and (choice is collect or not timed_out)`.

### References

A **reference** is a name in `depends_on`, an event's `discloses`, `veridical`, a condition, or the `inputs` of a block's wiring. The place of a reference determines the task specs in which it is read:

- a reference in a task spec is read in that task spec;
- a reference in a trial is read in each task spec that names the trial under `trial_template`, or, in a shared trial, in every task spec that the trial's `response` events name;
- a reference in a generator's entry is read in every task spec that uses the generator, or in every task spec of the file when none uses it;
- a reference in a block's wiring or its `exit` is read in the task specs the block presents.

A reference that is read in several task specs refers to something in at least one of them. The exception is a trial with one task that several task specs name: a reference in it refers to something in each of them. A task spec uses the generators its blocks list and the generator a selector of its blocks delegates it to (see [Generators](#generators)). Within a task spec, a reference refers to one of these:

- a parameter the task spec declares, or one that another task spec of a shared trial it is in declares;
- a value produced by, a parameter of, or an `adds` declaration of a generator the task spec uses;
- in a generator's entry, an input the generator declares, or a value it produces, a parameter of its own, or one of its `adds`;
- an event of a trial the task spec is in;
- `job`, `expectation`, or `evaluation`. In a shared trial each task has its own, so each of the three is written there with the task spec's name in front, `<task_spec>.<name>` (`recall.evaluation`). The same holds in the `exit` and the wiring of a block that names a shared trial, and, for a generator that only such blocks list, in what it produces and in the declarations of its `parameters`. An instruction block before a block that names a shared trial discloses the job of one task of the trial as `<task_spec>.job` (`discloses: [recall.job]`); `job` alone stands there for the jobs of all the tasks of the trial. Everywhere else, a task spec's own keys included, the three are written without a name in front. No other name takes a task spec's name in front;
- `previous.<name>`, the value of a name of the kinds above at the generator's output before; `history.<name>`, the list of its values at every earlier output; and `output_index`, the place of the output, counted from 1. All three range over the outputs of one run of the generator (see [Generators](#generators)): for a generator a selector delegates to, the trials of its task spec. A task spec's name follows the prefix (`previous.recall.evaluation`);
- `repeat_index`, inside a `repeat`, the number of repetitions completed;
- `<block>.<name>`, a value calibrated in an earlier block, where `<block>` is the name of one of the file's blocks; the checker tests only that it is. A block and a task spec have different names, since both stand in front of a name;
- `other_agent`, for a task with several agents.

A trial is a function of its own values, so only an `across_trials` generator reads earlier trials: `previous.`, `history.`, and `output_index` stand under its `produces` and in a block's wiring of it, and nowhere else. `of`, in a declaration, names an event of a trial the task spec is in. In a file without `task_specs`, a reference in a trial is read in no task spec, and a reference in a task spec that is in no trial may refer to an event that the file does not hold. In both places, the checker tests only the form of the reference: where `previous.`, `history.`, `output_index`, and `repeat_index` stand, and what stands in front of a name.

### Generators

A **generator** produces values of a trial's parameters, within one trial or across trials. A generator that interleaves the trials of several task specs is a **selector**. `generators` maps each generator's name to its entry, and a block of trials lists the generators it uses. A block starts a new **run** of each generator it lists, and of each generator that a selector it lists delegates to, unless the block continues the generator's latest run (`continues: true`, below). An **output** is one call of a generator, which fills the values it produces for one pass. An `across_trials` generator reads its earlier outputs within one run of the generator. An entry has these keys:

| Key | Holds |
|---|---|
| `applies` (required) | `within_trial` or `across_trials`. |
| `produces` (required) | A mapping from the name of each **produced value** to how it is produced: `chosen_by`, how the values are chosen over the trials of a run of the generator (`independent_draws`, each trial's value drawn anew; `exact_frequencies`, each value on an exact number of trials; `preset_list`, a list fixed in advance; `agent`, each value chosen by the agent), and `depends_on`, `via`, `stochastic`, `distribution`, and `in_blocks`, as on an event. A produced value that is declared neither by a task spec that uses the generator (see [References](#references)) or, for a generator no task spec uses, by any task spec of the file, nor by a selector's `adds`, nor by the `outputs` of a block's wiring (below) is declared in its own entry under `produces`, by one or more of `type`, `levels`, `unit`, and `description`. |
| `parameters` | The declarations of the generator's own parameters, with `scope: generator`. |
| `inputs` | The inputs of a generator written to be reused, under its own names, each with a `type` and a `description`. |
| `code` | The generator's code, as a text. |
| `generator_seed` | The seed of each run of the generator, an integer or a text, where the instrument fixes it. Where it is left out, the program derives a seed for each run. The trial family's `GeneratorOutput` table records the seed of a run in its `generator_seed` column. |
| `selects_among` | On a selector: the task specs it interleaves, by their names. A selector lists task specs, not trials. |
| `delegates` | On a selector: a mapping from each of those task specs to the generator that produces its trials. |
| `adds` | On a selector: the declarations of the trial parameters it produces itself (`selected_task`). |

`chosen_by` is optional. A produced value that adapts to the agent has none: its `depends_on` reads the agent's earlier responses or their evaluation (`previous.evaluation`). A produced value that the agent chooses, such as the task that comes next or a level of difficulty, has `chosen_by: agent`. The drift of the two-step task, in [`examples/two_step_kool2016.yaml`](examples/two_step_kool2016.yaml), abridged:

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

A block lists a generator by a mapping where the generator declares `inputs`, or where the block continues a run of the generator. The mapping is the block's **wiring** of the generator. It has the generator's `name` and these keys:

- `inputs` maps each input of the generator to the name it reads in the task (see [References](#references)).
- `outputs` maps values the generator produces to the parameters of the block's task specs that they fill.
- `continues: true` makes the block continue the generator's latest run in the same run of the instrument, as when a staircase goes on from a practice block into a test block.

The block `span` under [Shared trials](#shared-trials) has such a mapping for its staircase, with `inputs` and `outputs`. In [`conformance/positive/task-specs.yaml`](conformance/positive/task-specs.yaml), the block `tracking_with_probes` continues the run of `speed_choice` that the practice block before it started:

```yaml
  generators:
  - name: speed_choice
    continues: true
```

### A block's generators and its task specs

A block's generators fit its task specs when every trial gets its values: from the block's generators, from the block, or derived within the trial. Two rules say when they fit, and `scripts/check_instrument.py` tests them on every block of trials of a file with `task_specs`:

- Every `scope: trial` parameter of each task spec the block presents is produced by a generator of the block or by one its selector delegates to, fixed by the block's `parameters`, or `derived` from the trial's own values.
- Every value a `within_trial` generator reads, in what it produces or through an input that the block wires, is produced by another generator of the block, fixed by the block, a constant, a block parameter, or a `derived` parameter of those task specs, or one of the generator's own parameters; what it produces may also read its inputs.

The checker also tests every generator, whether a block uses it or not. Every value it produces is declared: by a task spec that uses it (by any task spec of the file, for a generator no task spec uses), in its own entry under `produces`, by a selector's `adds`, or by the `outputs` of a block's wiring, which map it onto a declared parameter.

## Checking a file

`schema.json` is a JSON Schema; any validator that reads YAML into JSON can check a file against it. Some rules need more than one place of the file, the file's name, or another family, and others concern a value the schema accepts in any form; the schema cannot check them. Two more concern how YAML reads the file. [`scripts/check_instrument.py`](../scripts/check_instrument.py) checks a file against the schema and then:

- `instrument_id` equals the file's name without `.yaml`;
- block names are unique, and so are message ids, the names of the task specs, and the names of the trials; a block and a task spec have different names;
- every message a screen shows is held under `instructions`;
- every generator a block names is defined under `generators`;
- every `task_spec`, `trial_template`, `requires_generator`, `selects_among`, and `delegates` names an entry that exists, and every `of` in a task spec's declarations names an event of a trial the task spec is in;
- a task spec's `trial_template` names a trial with one task, a block's `trial_template` names a shared trial, and a block's `task_spec` names no task spec that is only in a shared trial; every block of trials has one of the two keys when `task_specs` has two entries or more; in a file with `task_specs`, every trial is named by a task spec or by a block;
- in a shared trial, every `response` names its task spec, the responses name two task specs or more, and no two task specs of the trial declare the same parameter; a trial has `timebin_multitask_type` when it is a shared trial, and only then;
- every entry of `subtrials` names a `response` of its task, in each trial the task is in;
- `block_multitask_type` stands only on a block that lists several task specs; the `task_spec` of an exit item names a task spec the block presents, and a count of successes or failures has one in a block that names a shared trial;
- every condition can be read; every reference has a form that its place allows and, in a file with `task_specs`, refers to something in the task specs it is read in; and the value of a comparison is one of the levels of the parameter, where its declarations list them (see [Conditions](#conditions) and [References](#references));
- a key of an event that is neither one of its own nor a `custom_` key is a column of the trial family's `Response`, `Stimulus`, or `Option` table, and holds a value that column accepts; a key that YAML reads as a boolean or a number (`on`, `no`) is reported with the advice to quote it;
- a block's wiring of a generator names inputs the generator declares, each mapped to a reference (see [References](#references)), and maps values the generator produces onto parameters the block's task specs declare; in a file with `task_specs`, a block wires every input of each generator it lists;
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

A file written in a form of an earlier version gets one finding for its form, and the other checks do not run on it, except the one for a key written twice. The finding names what replaces each earlier form the file still has: `task_specs` written as a mapping, a `trial` at the top level or in a task spec, a list under `job`, and `sampling`. The reference `trial_index`, which `output_index` replaces, is not one of these forms: it is reported where it stands, in a file that has none of them.

## Artifacts

| File | Purpose |
|------|---------|
| [`schema.linkml.yaml`](schema.linkml.yaml) | Source of truth (LinkML). |
| [`schema.json`](schema.json) | JSON Schema validation contract for an instrument file, generated from the source. |
| [`examples/`](examples/) | Six instrument files: [`XCIT_MOT_02.yaml`](examples/XCIT_MOT_02.yaml) (two forms, one task spec, a staircase, and a response with several components), [`XCIT_BCS_03.yaml`](examples/XCIT_BCS_03.yaml) (blocks presented only alone), [`welcome.yaml`](examples/welcome.yaml) (a study-level instruction, with an image and a lost text), [`logical_reasoning_jansen2021.yaml`](examples/logical_reasoning_jansen2021.yaml) (two task specs in three blocks of trials), [`two_step_kool2016.yaml`](examples/two_step_kool2016.yaml) (a generator that reads the previous trial, random outcomes, and two stages), and [`shepard_category_learning_badham2017.yaml`](examples/shepard_category_learning_badham2017.yaml) (blocks that end on a learning criterion). |
| [`conformance/`](conformance/) | Files the schema must accept or refuse, and files the checker must report. |

## Versioning

CalVer `vYY.MMDD`. See the repo-wide [`VERSIONING.md`](../VERSIONING.md). The published schema is at `https://behaverse.org/schemas/instrument/schema.json`; pin a `versions/v<VERSION>/` URL for production use.
