#!/usr/bin/env python3
"""Check instrument files, instruments/<instrument_id>.yaml, for what their schema cannot check.

Each file is validated against instrument/schema.json first; then:

  - `instrument_id` equals the file's name without `.yaml`;
  - block names are unique, and so are message ids;
  - every message a screen shows is held under `instructions`;
  - every generator a block names is defined under `generators`;
  - every tag of `fallback` is one of `languages`, when the file lists its languages;
  - a parameter named as a column of the trial family's Response table holds a value that
    column accepts (trial/schema.json);
  - every condition (`if`, `repeat: {until: ...}`, an `exit` item's `when`) can be read:
    names and `<name> is <value>`, joined by `not`, `and`, `or`, and parentheses; the value
    compared with a parameter is one of its levels, where its declarations list them;
  - every name a reference uses (`depends_on`, `discloses`, `veridical`, a condition, a
    wiring's inputs) refers to something in its scope, and `previous.`, `history.`,
    `output_index` and `repeat_index` stand only where they may; in a trial that several tasks
    share, `job`, `expectation` and `evaluation` take the name of one of its task specs in front;
  - a key of an event that is neither its own nor `custom_` is a column of the trial family's
    Response, Stimulus or Option table, and holds a value that column accepts; a key YAML read
    as a boolean or a number is reported with the advice to quote it;
  - the names of the task specs are unique, and so are those of the trials; a block and a task
    spec have different names;
  - `task_spec`, `trial_template`, `requires_generator`, `selects_among`, `delegates` and `of`
    name what exists; a task spec names a trial in which it is alone, and a block a trial that
    several tasks share, or task specs that are each alone in a trial; a block of trials names
    one or the other when `task_specs` has two entries or more; a wiring's inputs and outputs
    are the generator's;
  - in a trial that several tasks share, every response names a task spec, two task specs or
    more are named, the trial states its `timebin_multitask_type`, and no parameter is declared
    by two of its task specs; a trial with one task states no timing;
  - a stage listed under `subtrials` is a response of each trial its task is in;
  - `block_multitask_type` stands on a block that lists several task specs; a count of
    successes or failures names its `task_spec` in a block whose trial several tasks share,
    and the task spec it names is one the block presents;
  - a block's generators produce every trial parameter of its task spec, and what its
    within-trial generators read, wired inputs included; in a file with `task_specs`, a block
    wires every input of each generator it lists; every value a generator produces is declared;
  - `counterbalanced`, `levels` and `contrasts` name declared parameters and levels, and a
    `counterbalanced` or `levels` value has no key but its own form's, `custom_` keys aside;
  - a key written twice in one mapping, of which YAML keeps only the last, is reported;
  - a language tag that YAML read as a boolean or a number (`no`), or an instrument `version`
    it read as a boolean or a decimal number (`1.10`), is reported with the advice to quote
    it, in place of the schema's error at that place.

A file written in a form an earlier version had (`task_specs` as a mapping, a `trial` at the top
level or in a task spec, a list under `job`, `sampling`) gets one finding, which names what
replaces each form, and nothing else is checked.

Usage:
    python scripts/check_instrument.py FILE...

Prints one line per finding, `<file>: <location>: <message>`, and exits 1 if there is any.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
INSTRUMENT_SCHEMA = ROOT / "instrument" / "schema.json"
TRIAL_SCHEMA = ROOT / "trial" / "schema.json"


def _loc(path) -> str:
    return "/" + "/".join(str(p) for p in path)


def _list(value) -> list:
    """The value if it is a list, else an empty list (the schema reports the wrong type)."""
    return value if isinstance(value, list) else []


def _dict(value) -> dict:
    """The value if it is a mapping, else an empty mapping (the schema reports the wrong type)."""
    return value if isinstance(value, dict) else {}


def _hashable(value) -> bool:
    try:
        hash(value)
    except TypeError:
        return False
    return True


class _Loader(yaml.SafeLoader):
    """PyYAML's safe loader, noting each key written twice in one mapping (YAML keeps the last)."""

    def __init__(self, stream):
        super().__init__(stream)
        self.duplicates: list[tuple[int, object]] = []

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if _hashable(key):
                if key in seen:
                    self.duplicates.append((key_node.start_mark.line + 1, key))
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _misread(value) -> bool:
    """A value YAML 1.1 read as a boolean or a number where a text was meant."""
    return isinstance(value, (bool, float, int))


def _tag_places(doc):
    """Every place that holds a language tag, as (path, value)."""
    for i, tag in enumerate(_list(doc.get("languages"))):
        yield ("languages", i), tag
    for key, chain in _dict(doc.get("fallback")).items():
        yield ("fallback", key), key
        for i, tag in enumerate(_list(chain)):
            yield ("fallback", key, i), tag
    for m, msg in enumerate(_list(doc.get("instructions"))):
        if not isinstance(msg, dict):
            continue
        if "source_language" in msg:
            yield ("instructions", m, "source_language"), msg["source_language"]
        for key in _dict(msg.get("content")):
            yield ("instructions", m, "content", key), key


_TOKEN = re.compile(r"\s*(\(|\)|[^\s()]+)")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*$")
_KEYWORDS = {"and", "or", "not", "is"}


def parse_condition(text) -> list[str]:
    """The names a condition refers to, in order: each bare name, and the name before each `is`.
    Raises ValueError, with the reason, when the text cannot be read (see parse_comparisons)."""
    return [name for name, _ in parse_comparisons(text)]


def parse_comparisons(text) -> list[tuple[str, str | None]]:
    """The names a condition refers to, in order, each with the value it is compared with
    (`<name> is <value>`), or None for a bare name.

    The grammar: expr := term ("or" term)*; term := factor ("and" factor)*;
    factor := "not" factor | "(" expr ")" | NAME | NAME "is" VALUE. Raises ValueError, with
    the reason, when the text cannot be read.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("it is empty")
    tokens = []
    pos = 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or not m.group(1):
            break
        tokens.append(m.group(1))
        pos = m.end()
    names: list[list] = []
    i = 0

    def peek():
        return tokens[i] if i < len(tokens) else None

    def take():
        nonlocal i
        i += 1
        return tokens[i - 1]

    def expr():
        term()
        while peek() == "or":
            take()
            term()

    def term():
        factor()
        while peek() == "and":
            take()
            factor()

    def factor():
        tok = peek()
        if tok is None:
            raise ValueError("it ends where a name was expected")
        if tok == "not":
            take()
            factor()
        elif tok == "(":
            take()
            expr()
            if peek() != ")":
                raise ValueError("a parenthesis is left open")
            take()
        elif tok in _KEYWORDS or not _NAME.match(tok):
            raise ValueError(f"{tok!r} stands where a name was expected")
        else:
            names.append([take(), None])
            if peek() == "is":
                take()
                value = peek()
                if value is None or value in _KEYWORDS or value in "()":
                    raise ValueError(f"no value follows {names[-1][0]} is")
                names[-1][1] = take()

    expr()
    if i < len(tokens):
        raise ValueError(f"{tokens[i]!r} follows a complete condition")
    return [(name, value) for name, value in names]


def _conditions(items, where):
    """Every condition in a list of trial items, nested ones included, as (path, text)."""
    for k, item in enumerate(_list(items)):
        item = _dict(item)
        if "if" in item:
            yield (*where, k, "if"), item["if"]
        repeat = item.get("repeat")
        if isinstance(repeat, dict) and "until" in repeat:
            yield (*where, k, "repeat", "until"), repeat["until"]
        yield from _conditions(item.get("do"), (*where, k, "do"))
        for g, group in enumerate(_list(item.get("parallel"))):
            yield from _conditions(group, (*where, k, "parallel", g))


def _screens(block):
    """Every screen of a block, as (path within the block, screen)."""
    for s, screen in enumerate(_list(block.get("screens"))):
        yield ("screens", s), screen
    for form, face in _dict(block.get("faces")).items():
        for s, screen in enumerate(_list(_dict(face).get("screens"))):
            yield ("faces", form, "screens", s), screen


def check(path: Path) -> list[str]:
    """Return the findings for one instrument file, each `<file>: <location>: <message>`."""
    path = Path(path)
    findings: list[str] = []

    def report(where, message: str) -> None:
        findings.append(f"{path}: {_loc(where)}: {message}")

    try:
        loader = _Loader(path.read_text())
        try:
            doc = loader.get_single_data()
        finally:
            loader.dispose()
    except (OSError, UnicodeDecodeError) as exc:
        report((), f"not readable: {exc}")
        return findings
    except yaml.YAMLError as exc:
        report((), f"not readable as YAML: {exc}")
        return findings
    for line, key in loader.duplicates:
        findings.append(f"{path}: line {line}: the key {key!r} is written twice in one mapping; YAML keeps only the last")
    if not isinstance(doc, dict):
        report((), "the file is not a mapping")
        return findings
    forms = _released_forms(doc)
    if forms:
        report((), "the file is written in a form of an earlier version: " + "; ".join(forms))
        return findings

    # Values YAML read as another type than the one meant.
    misread = set()
    for where, tag in _tag_places(doc):
        if _misread(tag):
            misread.add(where)
            report(where, f"a language tag YAML read as {tag!r}; quote it")
    if isinstance(doc.get("version"), (bool, float)):
        misread.add(("version",))
        report(("version",), f"a version YAML read as {doc['version']!r}; quote it")

    # The schema, except where a misread value is already reported.
    schema = json.loads(INSTRUMENT_SCHEMA.read_text())
    for err in jsonschema.Draft201909Validator(schema).iter_errors(doc):
        if tuple(err.absolute_path) not in misread:
            report(err.absolute_path, err.message)

    if doc.get("instrument_id") != path.stem:
        report(("instrument_id",), f"{doc.get('instrument_id')!r} differs from the file's name without .yaml, {path.stem!r}")

    # Indexes kept as written, so a location points at the item in the file.
    messages = [(i, m) for i, m in enumerate(_list(doc.get("instructions"))) if isinstance(m, dict)]
    blocks = [(i, b) for i, b in enumerate(_list(doc.get("blocks"))) if isinstance(b, dict)]
    generators = _dict(doc.get("generators"))

    def duplicates(items, key, where):
        seen = set()
        for i, item in items:
            value = item.get(key)
            if value is None or not _hashable(value):
                continue
            if value in seen:
                report((where, i, key), f"{value!r} is used twice")
            seen.add(value)

    duplicates(messages, "id", "instructions")
    duplicates(blocks, "name", "blocks")
    for key in ("task_specs", "trial_templates"):
        duplicates([(i, e) for i, e in enumerate(_list(doc.get(key))) if isinstance(e, dict)], "name", key)

    message_ids = {m.get("id") for _, m in messages if _hashable(m.get("id"))}
    for b, block in blocks:
        for where, screen in _screens(block):
            for k, shown in enumerate(_list(_dict(screen).get("messages"))):
                shown_id = _dict(shown).get("id")
                if shown_id is not None and _hashable(shown_id) and shown_id not in message_ids:
                    report(("blocks", b, *where, "messages", k, "id"),
                           f"{shown_id!r} is not a message under instructions")
        for g, used in enumerate(_list(block.get("generators"))):
            where, name = ("blocks", b, "generators", g), used
            if isinstance(used, dict):
                where, name = (*where, "name"), used.get("name")
            if _hashable(name) and name is not None and name not in generators:
                report(where, f"{name!r} is not defined under generators")

    # Conditions.
    places = [c for where, items in _trials(doc) for c in _conditions(items, where)]
    for b, block in blocks:
        for e, item in enumerate(_list(block.get("exit"))):
            if isinstance(item, dict) and "when" in item:
                places.append((("blocks", b, "exit", e, "when"), item["when"]))
    for where, text in places:
        try:
            parse_condition(text)
        except ValueError as exc:
            report(where, f"the condition cannot be read: {exc}")

    languages = _list(doc.get("languages"))
    if languages:
        for where, tag in _tag_places({"fallback": doc.get("fallback")}):
            if where not in misread and tag not in languages:
                report(where, f"{tag!r} is not one of languages")

    # Parameters named as Response columns.
    trial = json.loads(TRIAL_SCHEMA.read_text())
    columns = trial["$defs"]["Response"]["properties"]
    places = [(("parameters",), doc.get("parameters"))]
    places += [(("blocks", b, "parameters"), block.get("parameters")) for b, block in blocks]
    for where, params in places:
        for name, value in _dict(params).items():
            if name in columns:
                column = {"$schema": trial["$schema"], "$defs": trial["$defs"], **columns[name]}
                for err in jsonschema.Draft201909Validator(column).iter_errors(value):
                    report((*where, name), f"the Response column {name} refuses this value: {err.message}")

    _check_references(doc, blocks, report, trial)
    for b, block in blocks:
        for where, message in admissible(doc, block):
            report(("blocks", b, *where), message)
    _check_produced(doc, report)
    _check_value_forms(doc, blocks, report)
    return findings


# --- The task specs, the trials, and what a block presents --------------------------------

def _named(doc, key) -> dict:
    """The entries of a list of named entries (`task_specs`, `trial_templates`), by name, each
    as (index, entry); of two entries with one name, the first."""
    out = {}
    for i, entry in enumerate(_list(doc.get(key))):
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            out.setdefault(entry["name"], (i, entry))
    return out


def _spec_entries(doc) -> dict:
    """The task specs, by name."""
    return {name: entry for name, (_, entry) in _named(doc, "task_specs").items()}


def _template_entries(doc) -> dict:
    """The trials of `trial_templates`, by name."""
    return {name: entry for name, (_, entry) in _named(doc, "trial_templates").items()}


def _trials(doc):
    """Every trial of the file, as (path, items)."""
    for i, entry in enumerate(_list(doc.get("trial_templates"))):
        yield ("trial_templates", i, "trial"), _dict(entry).get("trial")


def _responses(items, where=()):
    """Every response event of a trial, nested ones included, as (path, item)."""
    for path, item, _ in _trial_items(items, where):
        if "response" in item:
            yield path, item


def _trial_tasks(template) -> list:
    """The task specs that the response events of a trial name, in order, each once."""
    tasks = []
    for _, item in _responses(_dict(template).get("trial")):
        name = item.get("task_spec")
        if isinstance(name, str) and name not in tasks:
            tasks.append(name)
    return tasks


def _is_shared(template) -> bool:
    """Whether a trial is written as one that several tasks share: one of its response events
    names a task spec. That its responses name two task specs or more is tested apart."""
    return any("task_spec" in item for _, item in _responses(_dict(template).get("trial")))


def _spec_trials(doc, spec) -> list:
    """The trials a task spec is in, by name: the trial in which it is alone, which its entry
    names, and each trial it shares, whose response events name it."""
    templates = _template_entries(doc)
    alone = _dict(_spec_entries(doc).get(spec)).get("trial_template")
    names = [alone] if isinstance(alone, str) and alone in templates and not _is_shared(templates[alone]) else []
    names += [t for t, template in templates.items() if spec in _trial_tasks(template) and t not in names]
    return names


def _response_names(template, spec=None) -> set:
    """The names of the response events of a trial; with `spec`, in a trial that several tasks
    share, those that name that task spec."""
    shared = _is_shared(template)
    return {item["response"] for _, item in _responses(_dict(template).get("trial"))
            if _hashable(item["response"]) and (spec is None or not shared or item.get("task_spec") == spec)}


def _block_shared_tasks(doc, block):
    """The task specs of the trial a block names under `trial_template`, or None for a block
    that names no trial, or one that does not exist."""
    named = block.get("trial_template")
    templates = _template_entries(doc)
    if not isinstance(named, str) or named not in templates:
        return None
    return _trial_tasks(templates[named])


def _block_specs(doc, block) -> list:
    """The task specs a block of trials presents, by name: its `task_spec`, the task specs of
    the trial it names under `trial_template`, or the one entry of `task_specs`."""
    named = block.get("task_spec")
    if isinstance(named, str):
        return [named]
    if isinstance(named, list):
        return [n for n in named if isinstance(n, str)]
    if "trial_template" in block:
        return _block_shared_tasks(doc, block) or []
    specs = _spec_entries(doc)
    return list(specs) if len(specs) == 1 else []


def _released_forms(doc) -> list:
    """What replaces each form of an earlier version that the file still holds."""
    forms = []
    specs = doc.get("task_specs")
    if isinstance(specs, dict):
        forms.append("`task_specs` is a list, and each entry has a `name`")
    entries = list(specs.values()) if isinstance(specs, dict) else _list(specs)
    if "trial" in doc or any("trial" in _dict(e) for e in entries):
        forms.append("every trial is an entry of `trial_templates`, which a task spec names under `trial_template`")
    if any(isinstance(_dict(e).get("job"), list) for e in entries):
        forms.append("`job` is one mapping: jobs that are judged apart are task specs that share a trial, "
                     "and responses that are judged together are stages under `subtrials`")
    if any("sampling" in _dict(value) for gen in _dict(doc.get("generators")).values()
           for value in _dict(_dict(gen).get("produces")).values()):
        forms.append("`chosen_by` replaces `sampling`")
    return forms


# --- References ---------------------------------------------------------------------------

# Names every task spec may use, besides what it declares: the scoring, and the other agent of
# a task with several agents.
_TASK_NAMES = ("job", "expectation", "evaluation")
_SPECIAL_NAMES = {*_TASK_NAMES, "other_agent"}
_HISTORY = ("previous.", "history.")
# Places a reference stands in, and what each allows: only an across-trials generator, and a
# block's wiring of one, read earlier trials (`previous.`, `history.`, `output_index`).
_READS_HISTORY = {"across_trials", "wiring"}
_EVENT_KINDS = ("instruction", "stimulus", "options", "response", "outcome", "feedback")
_EXIT_COUNTS_OF_A_TASK = ("success_count", "failure_count", "consecutive_failure_count")


def _event_names(items) -> set:
    """The names of the events of a trial, nested ones included."""
    names = set()
    for item in _list(items):
        item = _dict(item)
        for kind in _EVENT_KINDS:
            if _hashable(item.get(kind)) and item.get(kind) is not None:
                names.add(item[kind])
        names |= _event_names(item.get("do"))
        for group in _list(item.get("parallel")):
            names |= _event_names(group)
    return names


def _trial_items(items, where, in_repeat=False):
    """Every item of a trial, nested ones included, as (path, item, inside a repeat)."""
    for k, item in enumerate(_list(items)):
        if not isinstance(item, dict):
            continue
        yield (*where, k), item, in_repeat
        yield from _trial_items(item.get("do"), (*where, k, "do"), in_repeat or "repeat" in item)
        for g, group in enumerate(_list(item.get("parallel"))):
            yield from _trial_items(group, (*where, k, "parallel", g), in_repeat)


def _is_trial_block(block) -> bool:
    return not any(key in block for key in ("screens", "faces", "discloses"))


def _block_generator_names(block) -> list:
    names = []
    for used in _list(block.get("generators")):
        name = used.get("name") if isinstance(used, dict) else used
        if isinstance(name, str):
            names.append(name)
    return names


def names_in_scope(doc, spec):
    """The names a reference may take within one task spec: what it declares, the events of the
    trials it is in, what the other task specs of a trial it shares declare, the scoring, and
    what the generators of its blocks produce, declare, and add. None for a task spec that is in
    no trial, whose names cannot be read."""
    specs = _spec_entries(doc)
    trials = _spec_trials(doc, spec) if spec in specs else []
    if not trials:
        return None
    templates = _template_entries(doc)
    names = set(_dict(specs[spec].get("parameters"))) | _SPECIAL_NAMES
    for tname in trials:
        names |= _event_names(templates[tname].get("trial"))
        for other in _trial_tasks(templates[tname]):
            names |= set(_dict(_dict(specs.get(other)).get("parameters")))
    generators = _dict(doc.get("generators"))
    for gname in _generators_of(doc, spec):
        gen = _dict(generators.get(gname))
        for key in ("produces", "parameters", "adds"):
            names |= set(_dict(gen.get(key)))
    return names


def _trial_readers(doc, tname) -> list:
    """The task specs in which the names of a trial are read: every task spec of a trial that
    several tasks share, and each task spec that names a trial in which a task is alone."""
    template = _template_entries(doc).get(tname)
    specs = _spec_entries(doc)
    if _is_shared(template):
        return [s for s in _trial_tasks(template) if s in specs]
    return [s for s, entry in specs.items() if entry.get("trial_template") == tname]


def _trial_scope(doc, tname):
    """The names a reference may take within one trial, or None where no task spec reads it. In
    a trial that several tasks share a name is read in every one of them, so it may be declared
    by any; in a trial that several task specs name, each alone, it is read in each, so each
    declares it."""
    scopes = [s for s in (names_in_scope(doc, r) for r in _trial_readers(doc, tname)) if s is not None]
    if not scopes:
        return None
    if _is_shared(_template_entries(doc).get(tname)):
        return set().union(*scopes)
    return set.intersection(*scopes)


def _declared_levels(doc, spec_names) -> dict:
    """For each name declared in the task specs or their generators, the level lists of its
    declarations, None for a declaration that lists none. A produced value counts only where its
    entry declares it (`type`, `levels`, `unit`, `description`)."""
    specs = _spec_entries(doc)
    generators = _dict(doc.get("generators"))
    groups = []
    for s in spec_names:
        groups.append(_dict(_dict(specs.get(s)).get("parameters")))
        for gname in _generators_of(doc, s):
            gen = _dict(generators.get(gname))
            groups += [_dict(gen.get("parameters")), _dict(gen.get("adds"))]
            groups.append({v: d for v, d in _dict(gen.get("produces")).items()
                           if any(k in _dict(d) for k in _DECLARATION_KEYS)})
    declared = {}
    for group in groups:
        for name, decl in group.items():
            levels = _dict(decl).get("levels")
            declared.setdefault(name, []).append(levels if isinstance(levels, list) else None)
    return declared


def _level_text(level) -> str:
    """A level as a condition writes it: `true` and `false` for booleans, else its text."""
    return str(level).lower() if isinstance(level, bool) else str(level)


def _generators_of(doc, spec) -> set:
    """The generators that blocks presenting a task spec use, with those a selector delegates to."""
    generators = _dict(doc.get("generators"))
    used = set()
    for block in _list(doc.get("blocks")):
        block = _dict(block)
        if _is_trial_block(block) and spec in _block_specs(doc, block):
            used |= set(_block_generator_names(block))
    for gname in list(used):
        delegate = _dict(_dict(generators.get(gname)).get("delegates")).get(spec)
        if isinstance(delegate, str):
            used.add(delegate)
    return used


def check_reference(name, scope, place, in_repeat=False, blocks=(), tasks=None, specs=()):
    """The finding for one reference, or None. `scope` is the set of names in scope, or None to
    check the forms only; `place` is one of event, entry, declaration, within_trial,
    across_trials, wiring; `tasks` lists the task specs of the trial that several tasks share,
    where the reference is read in one, and is None elsewhere."""
    if not isinstance(name, str):
        return None
    if name.startswith(_HISTORY):
        if place not in _READS_HISTORY:
            return f"{name}: an earlier trial is read only in what an across-trials generator produces, and in a block's wiring of one"
        name = name.split(".", 1)[1]
    elif name == "output_index":
        if place not in _READS_HISTORY:
            return "output_index is read only in what an across-trials generator produces, and in a block's wiring of one"
        return None
    elif name == "trial_index":
        return "trial_index is replaced by output_index, the generator's own count of its outputs"
    elif name == "repeat_index":
        return None if in_repeat else "repeat_index is read only inside a repeat"
    if "." in name:
        first, rest = name.split(".", 1)
        if first in blocks:
            return None
        if tasks is not None and first in tasks:
            if rest in _TASK_NAMES:
                return None
            return f"{name}: only job, expectation, and evaluation take a task spec's name in front"
        if tasks is None:
            if first in specs:
                return f"{name}: a task spec's name stands in front only where several tasks share the trial"
            return f"{name}: {first!r} is not the name of a block"
        if first in specs:
            return f"{name}: {first!r} is not a task spec of the trial that the tasks share"
        return f"{name}: {first!r} is neither the name of a block nor a task spec of the trial"
    if tasks is not None and name in _TASK_NAMES:
        example = f" ({tasks[-1]}.{name})" if tasks else ""
        return f"{name!r} takes a task spec's name in front where several tasks share the trial{example}"
    if scope is not None and name not in scope:
        return f"{name!r} refers to nothing the task spec declares, produces, or presents"
    return None


def _check_references(doc, blocks, report, trial_schema) -> None:
    specs = _spec_entries(doc)
    spec_index = {name: i for name, (i, _) in _named(doc, "task_specs").items()}
    templates = _template_entries(doc)
    template_index = {name: i for name, (i, _) in _named(doc, "trial_templates").items()}
    generators = _dict(doc.get("generators"))
    block_names = {blk.get("name") for _, blk in blocks if _hashable(blk.get("name"))}
    item_keys = set(json.loads(INSTRUMENT_SCHEMA.read_text())["$defs"]["TrialItem"]["properties"])
    tables = [(t, trial_schema["$defs"][t]["properties"]) for t in ("Response", "Stimulus", "Option")]

    def reference(name, scope, place, in_repeat=False, tasks=None):
        return check_reference(name, scope, place, in_repeat, block_names, tasks, specs)

    def refs(names, where, scope, place, in_repeat=False, tasks=None):
        for i, name in enumerate(_list(names)):
            message = reference(name, scope, place, in_repeat, tasks)
            if message:
                report((*where, i), message)

    def condition(text, where, scope, place, in_repeat=False, levels=None, tasks=None):
        try:
            comparisons = parse_comparisons(text)
        except ValueError:
            return  # reported with the conditions
        for name, value in comparisons:
            message = reference(name, scope, place, in_repeat, tasks)
            if message:
                report(where, message)
                continue
            # The value compared with a parameter is one of its levels, where its
            # declarations list them.
            base = name.split(".", 1)[1] if name.startswith("previous.") else name
            lists = (levels or {}).get(base)
            if value is None or not lists or None in lists:
                continue
            if value not in {_level_text(lv) for lst in lists for lv in lst}:
                report(where, f"{value!r} is not a level of {base}")

    def trial(items, where, scope, levels=None, tasks=None):
        for path, item, in_repeat in _trial_items(items, where):
            inside = in_repeat or "repeat" in item
            refs(item.get("depends_on"), (*path, "depends_on"), scope, "event", in_repeat, tasks)
            refs(item.get("discloses"), (*path, "discloses"), scope, "event", in_repeat, tasks)
            if isinstance(item.get("veridical"), str):
                message = reference(item["veridical"], scope, "event", in_repeat, tasks)
                if message:
                    report((*path, "veridical"), message)
            if "if" in item:
                condition(item["if"], (*path, "if"), scope, "event", in_repeat, levels, tasks)
            if isinstance(item.get("repeat"), dict):
                condition(item["repeat"].get("until"), (*path, "repeat", "until"), scope, "event", inside, levels, tasks)
            for key, value in item.items():
                if not isinstance(key, str):
                    report((*path, key), f"a key YAML read as {key!r}; quote it")
                    continue
                if key in item_keys or key.startswith("custom_"):
                    continue
                table = next((t for t, cols in tables if key in cols), None)
                if table is None:
                    report((*path, key), f"{key!r} is neither a key of a trial item nor a column "
                                         f"of the trial family's Response, Stimulus, or Option table")
                    continue
                cols = dict(tables)[table]
                column = {"$schema": trial_schema["$schema"], "$defs": trial_schema["$defs"], **cols[key]}
                for err in jsonschema.Draft201909Validator(column).iter_errors(value):
                    report((*path, key), f"the {table} column {key} refuses this value: {err.message}")

    def declarations(decls, where, scope, events, tasks=None):
        for pname, decl in _dict(decls).items():
            decl = _dict(decl)
            refs(decl.get("depends_on"), (*where, pname, "depends_on"), scope, "declaration", tasks=tasks)
            if events is not None and isinstance(decl.get("of"), str) and decl["of"] not in events:
                report((*where, pname, "of"), f"{decl['of']!r} is not an event of the trial")

    # The trials. In a trial that several tasks share, every response names its task spec, and
    # the trial states its timing; a trial with one task states none.
    for tname, template in templates.items():
        where = ("trial_templates", template_index[tname])
        shared = _is_shared(template)
        tasks = _trial_tasks(template)
        readers = _trial_readers(doc, tname)
        trial(template.get("trial"), (*where, "trial"), _trial_scope(doc, tname),
              _declared_levels(doc, readers), tasks if shared else None)
        whole = True  # every response names a task spec that exists
        for path, item in _responses(template.get("trial"), (*where, "trial")):
            named = item.get("task_spec")
            if shared and "task_spec" not in item:
                whole = False
                report(path, "a response of a trial that several tasks share names its task_spec")
            elif isinstance(named, str) and named not in specs:
                whole = False
                report((*path, "task_spec"), f"{named!r} is not a task spec under task_specs")
        if whole and len(tasks) >= 2 and "timebin_multitask_type" not in template:
            report(where, "a trial whose responses name two task specs or more states its timebin_multitask_type")
        if whole and shared and len(tasks) == 1:
            report(where, f"the responses of the trial name one task spec, {tasks[0]!r}: in a trial with one task no "
                          f"response names a task spec, and the task spec names the trial under trial_template")
        elif whole and len(tasks) < 2 and "timebin_multitask_type" in template:
            report((*where, "timebin_multitask_type"), "timebin_multitask_type stands on a trial whose "
                                                       "responses name two task specs or more")
        # A parameter of a trial that several tasks share is declared by one of them.
        declared = {}
        for sname in tasks if shared else []:
            for pname in _dict(_dict(specs.get(sname)).get("parameters")):
                if pname in declared:
                    report(("task_specs", spec_index[sname], "parameters", pname),
                           f"{pname!r} is also declared by {declared[pname]}, which shares the trial {tname}; "
                           f"one of the task specs of a trial declares a parameter")
                declared.setdefault(pname, sname)

    # The task specs.
    for sname, entry in specs.items():
        scope = names_in_scope(doc, sname)
        where = ("task_specs", spec_index[sname])
        named = entry.get("trial_template")
        if isinstance(named, str) and named not in templates:
            report((*where, "trial_template"), f"{named!r} is not a trial under trial_templates")
        elif isinstance(named, str) and _is_shared(templates[named]):
            report((*where, "trial_template"), f"{named!r} is a trial that several tasks share: a task spec names "
                                               f"the trial in which it is alone, and a block names this one")
        trials = _spec_trials(doc, sname)
        events = set().union(*(_event_names(templates[t].get("trial")) for t in trials)) if trials else None
        declarations(entry.get("parameters"), (*where, "parameters"), scope, events)
        for key in ("expectation", "evaluation"):
            refs(_dict(entry.get(key)).get("depends_on"), (*where, key, "depends_on"), scope, "entry")
        # A stage is a response of each trial the task is in.
        for k, stage in enumerate(_list(entry.get("subtrials"))):
            stage = _dict(stage)
            for key in ("expectation", "evaluation"):
                refs(_dict(stage.get(key)).get("depends_on"), (*where, "subtrials", k, key, "depends_on"), scope, "entry")
            if not isinstance(stage.get("name"), str):
                continue  # the schema reports it
            for tname in trials:
                if stage["name"] not in _response_names(templates[tname], sname):
                    report((*where, "subtrials", k, "name"),
                           f"{stage['name']!r} is not a response of {sname} in the trial {tname!r}")
        needed = entry.get("requires_generator")
        if isinstance(needed, str) and needed not in generators:
            report((*where, "requires_generator"), f"{needed!r} is not defined under generators")

    # A trial that nobody names. In a file with task specs, each trial is named by a task spec or
    # by a block. A name that is not a trial is reported above; which trial it meant is unknown.
    if specs:
        named = [e.get("trial_template") for e in specs.values()] + [blk.get("trial_template") for _, blk in blocks]
        named = [n for n in named if isinstance(n, str)]
        if all(n in templates for n in named):
            for tname in templates:
                if tname not in named:
                    report(("trial_templates", template_index[tname]),
                           f"the trial {tname!r} is named by no task spec and no block")

    # Generators: their entries read the names of every task spec whose blocks use them.
    trial_blocks = [(b, blk) for b, blk in blocks if _is_trial_block(blk)]
    for gname, gen in generators.items():
        gen = _dict(gen)
        users = [s for s in specs if gname in _generators_of(doc, s)] or list(specs)
        scope = None
        if specs:
            scope = set(_dict(gen.get("inputs")))
            for key in ("produces", "parameters", "adds"):
                scope |= set(_dict(gen.get(key)))
            for s in users:
                # A task spec that is in no trial still declares its parameters.
                scope |= names_in_scope(doc, s) or set(_dict(specs[s].get("parameters")))
        # Where every block that uses the generator names a trial that several tasks share, the
        # scoring is read under a task spec's name.
        using = [blk for _, blk in trial_blocks if gname in _block_generator_names(blk)]
        shared = [_block_shared_tasks(doc, blk) for blk in using]
        tasks = [t for ts in shared for t in ts] if using and all(ts is not None for ts in shared) else None
        place = "within_trial" if gen.get("applies") == "within_trial" else "across_trials"
        for vname, value in _dict(gen.get("produces")).items():
            refs(_dict(value).get("depends_on"), ("generators", gname, "produces", vname, "depends_on"), scope, place, tasks=tasks)
        declarations(gen.get("parameters"), ("generators", gname, "parameters"), scope, None, tasks)
        declarations(gen.get("adds"), ("generators", gname, "adds"), scope, None)
        for k, name in enumerate(_list(gen.get("selects_among"))):
            if isinstance(name, str) and name not in specs:
                what = "is a trial: a selector lists task specs" if name in templates else "is not a task spec under task_specs"
                report(("generators", gname, "selects_among", k), f"{name!r} {what}")
        for sname, delegate in _dict(gen.get("delegates")).items():
            if sname not in specs:
                report(("generators", gname, "delegates", sname), f"{sname!r} is not a task spec under task_specs")
            elif isinstance(delegate, str) and delegate not in generators:
                report(("generators", gname, "delegates", sname), f"{delegate!r} is not defined under generators")

    # Blocks: what each presents, the wiring of its generators, its exit conditions, and what an
    # instruction block discloses.
    for b, block in blocks:
        where = ("blocks", b)
        if _hashable(block.get("name")) and block.get("name") in specs:
            report((*where, "name"), f"{block['name']!r} is also the name of a task spec; a block and a task "
                                     f"spec have different names, since both stand in front of a name")
        if not _is_trial_block(block):
            continue
        named = block.get("task_spec")
        for k, sname in enumerate([named] if isinstance(named, str) else _list(named)):
            if not isinstance(sname, str):
                continue
            path = (*where, "task_spec") if isinstance(named, str) else (*where, "task_spec", k)
            if sname not in specs:
                report(path, f"{sname!r} is not a task spec under task_specs")
            elif not isinstance(specs[sname].get("trial_template"), str) and any(
                    sname in _trial_tasks(template) for template in templates.values() if _is_shared(template)):
                # A task spec described without its trial is presented by its name; one that is only
                # in a trial that several tasks share is presented through that trial.
                report(path, f"{sname!r} is alone in no trial (it names no trial_template): a block presents it "
                             f"through the trial it shares, under trial_template")
        shared = block.get("trial_template")
        if isinstance(shared, str) and shared not in templates:
            report((*where, "trial_template"), f"{shared!r} is not a trial under trial_templates")
        elif isinstance(shared, str) and not _is_shared(templates[shared]):
            report((*where, "trial_template"), f"{shared!r} is a trial with one task: a block names the task under "
                                               f"task_spec, and under trial_template a trial that several tasks share")
        if named is None and shared is None and len(specs) > 1:
            report(where, "a block of trials names its task_spec or its trial_template when task_specs has two entries or more")
        if "block_multitask_type" in block and not (isinstance(named, list) and len(named) > 1):
            report((*where, "block_multitask_type"), "block_multitask_type stands on a block that lists several "
                                                     "task specs under task_spec")
        if isinstance(shared, str) and (shared not in templates or not _is_shared(templates[shared])):
            continue  # what the block presents is unknown
        tasks = _block_shared_tasks(doc, block)
        presented = [s for s in _block_specs(doc, block) if s in specs]
        scopes = [s for s in (names_in_scope(doc, p) for p in presented) if s is not None]
        scope = set().union(*scopes) if scopes else None
        if any(g not in generators for g in _block_generator_names(block)):
            scope = None  # an undefined generator is reported above; what it produces is unknown
        for e, item in enumerate(_list(block.get("exit"))):
            if not isinstance(item, dict):
                continue
            if "when" in item:
                condition(item["when"], (*where, "exit", e, "when"), scope, "event",
                          levels=_declared_levels(doc, presented), tasks=tasks)
            counted = item.get("task_spec")
            if isinstance(counted, str) and presented and counted not in presented:
                report((*where, "exit", e, "task_spec"), f"{counted!r} is not a task spec the block presents")
            elif "task_spec" not in item and tasks:
                for key in _EXIT_COUNTS_OF_A_TASK:
                    if key in item:
                        report((*where, "exit", e), f"{key} names its task_spec in a block whose trial several tasks share")
        for g, used in enumerate(_list(block.get("generators"))):
            if not isinstance(used, dict) or not isinstance(used.get("name"), str) \
                    or used["name"] not in generators:
                continue
            gen = _dict(generators[used["name"]])
            path = (*where, "generators", g)
            for iname, read in _dict(used.get("inputs")).items():
                if iname not in _dict(gen.get("inputs")):
                    report((*path, "inputs", iname), f"{iname!r} is not an input of {used['name']}")
                else:
                    place = "wiring" if gen.get("applies") == "across_trials" else "within_trial"
                    message = reference(read, scope, place, False, tasks)
                    if message:
                        report((*path, "inputs", iname), message)
            for oname, target in _dict(used.get("outputs")).items():
                if oname not in _dict(gen.get("produces")):
                    report((*path, "outputs", oname), f"{used['name']} does not produce {oname!r}")
                elif presented and isinstance(target, str) and \
                        not any(target in _dict(specs[s].get("parameters")) for s in presented):
                    report((*path, "outputs", oname), f"{target!r} is not a parameter the task spec declares")

    for b, block in blocks:
        if _is_trial_block(block) or not block.get("discloses") or not specs:
            continue
        later = [blk for i, blk in trial_blocks if i > b]
        earlier = [blk for i, blk in trial_blocks if i < b]
        neighbor = (later[:1] or earlier[-1:])
        presented = [s for s in (_block_specs(doc, neighbor[0]) if neighbor else []) if s in specs]
        if not presented:
            continue
        # An instruction block discloses `job` or parameters: those the task specs declare, and
        # those their generators declare or add.
        scope = {"job"}
        for s in presented:
            scope |= set(_dict(specs[s].get("parameters")))
            for gname in _generators_of(doc, s):
                gen = _dict(generators.get(gname))
                scope |= set(_dict(gen.get("parameters"))) | set(_dict(gen.get("adds")))
        # Before a block whose trial several tasks share, the job of one of its tasks is
        # disclosed under the task spec's name (`recall.job`); `job` alone is the jobs of all.
        tasks = _block_shared_tasks(doc, neighbor[0])
        for i, name in enumerate(_list(block.get("discloses"))):
            if not isinstance(name, str) or name in scope:
                continue
            first, _, rest = name.partition(".")
            if tasks is not None and rest == "job" and first in tasks:
                continue
            if tasks is not None and rest == "job" and first in specs:
                report(("blocks", b, "discloses", i), f"{name}: {first!r} is not a task spec of the trial that the tasks share")
            else:
                report(("blocks", b, "discloses", i), f"{name!r} is neither job nor a parameter the "
                                                      f"task spec or its generators declare")


# --- Generators against task specs, and the forms of value -------------------------------

_DECLARATION_KEYS = ("type", "levels", "unit", "description")


def _produced_by(gen, wirings) -> set:
    """What a generator fills: the names it produces, and the parameters its outputs map to."""
    names = set(_dict(gen.get("produces")))
    for wiring in wirings:
        names |= {t for t in _dict(wiring.get("outputs")).values() if isinstance(t, str)}
    return names


def admissible(doc, block) -> list:
    """The findings of one block of trials against its task specs: every `scope: trial`
    parameter is produced by a generator of the block, fixed by the block, or derived from the
    trial's own values; every value a within-trial generator reads, in what it produces or
    through a wired input, is produced by another generator of the block, fixed by the block, a
    constant, a block or derived parameter, or one of the generator's own parameters (or, in what
    it produces, its inputs); and every input of a generator the block lists is wired."""
    specs = _spec_entries(doc)
    generators = _dict(doc.get("generators"))
    if not _is_trial_block(block):
        return []
    presented = _block_specs(doc, block)
    names = _block_generator_names(block)
    if not presented or any(s not in specs for s in presented) or any(g not in generators for g in names):
        return []
    wirings = {}
    for used in _list(block.get("generators")):
        if isinstance(used, dict) and isinstance(used.get("name"), str):
            wirings.setdefault(used["name"], []).append(used)
    declared = set()
    for sname in presented:
        declared |= set(_dict(_dict(specs[sname]).get("parameters")))
    for gname, ws in wirings.items():
        produced = set(_dict(_dict(generators[gname]).get("produces")))
        for wiring in ws:
            outputs = _dict(wiring.get("outputs"))
            targets = list(outputs.values())
            if not all(isinstance(t, str) for t in targets) or set(outputs) - produced or set(targets) - declared:
                return []  # a wiring that does not fit is reported with the references
    used = set(names)
    for gname in names:
        used |= {d for d in _dict(_dict(generators[gname]).get("delegates")).values()
                 if isinstance(d, str) and d in generators}
    filled = {}
    for gname in used:
        gen = _dict(generators[gname])
        for name in _produced_by(gen, wirings.get(gname, [])) | set(_dict(gen.get("adds"))):
            filled.setdefault(name, set()).add(gname)
    fixed = set(_dict(block.get("parameters")))
    findings = []
    for sname in presented:
        for pname, decl in _dict(_dict(specs[sname]).get("parameters")).items():
            decl = _dict(decl)
            if decl.get("scope") != "trial" or pname in fixed or pname in filled:
                continue
            own = not any(isinstance(d, str) and d.startswith(_HISTORY) for d in _list(decl.get("depends_on")))
            if decl.get("origin") == "derived" and own:
                continue
            findings.append((("generators",), f"{pname!r}, a trial parameter of {sname}, is produced by "
                                              f"no generator of the block and not fixed by it"))
    allowed = set(fixed)
    for sname in presented:
        for pname, decl in _dict(_dict(specs[sname]).get("parameters")).items():
            decl = _dict(decl)
            if decl.get("scope") in ("constant", "block") or decl.get("origin") == "derived":
                allowed.add(pname)
    for gname in sorted(used):
        gen = _dict(generators[gname])
        if gen.get("applies") != "within_trial":
            continue
        own = set(_dict(gen.get("parameters"))) | set(_dict(gen.get("inputs")))
        others = {n for n, by in filled.items() if by - {gname}}
        for vname, value in _dict(gen.get("produces")).items():
            for read in _list(_dict(value).get("depends_on")):
                if isinstance(read, str) and read.startswith((*_HISTORY, "trial_index")):
                    continue  # reported with the references
                if isinstance(read, str) and read not in own | allowed | others:
                    findings.append((("generators",), f"{gname} reads {read!r}, which within a trial "
                                                      f"is produced by no other generator of the block, "
                                                      f"fixed by it, or a constant"))
        # What a block wires into its inputs comes under the same rule.
        for wiring in wirings.get(gname, []):
            for iname, read in _dict(wiring.get("inputs")).items():
                if isinstance(read, str) and not read.startswith((*_HISTORY, "trial_index")) \
                        and read not in set(_dict(gen.get("parameters"))) | allowed | others:
                    findings.append((("generators",), f"{gname} reads {read!r} through its input "
                                                      f"{iname}, which within a trial is produced by no "
                                                      f"other generator of the block, fixed by it, or a constant"))
    # Every input of a generator the block lists is connected by a wiring of the block.
    for gname in names:
        wired = set()
        for wiring in wirings.get(gname, []):
            wired |= set(_dict(wiring.get("inputs")))
        for iname in _dict(_dict(generators[gname]).get("inputs")):
            if iname not in wired:
                findings.append((("generators",), f"the input {iname!r} of {gname} is connected by no "
                                                  f"wiring of the block"))
    return findings


def _check_produced(doc, report) -> None:
    """Every value a generator produces is declared: by a task spec whose blocks use it, by a
    selector's `adds`, in its own entry, or as a wired output that a block maps to a parameter."""
    specs = _spec_entries(doc)
    generators = _dict(doc.get("generators"))
    if not specs:
        return
    mapped = {}
    unfit = set()
    for block in _list(doc.get("blocks")):
        for used in _list(_dict(block).get("generators")):
            if isinstance(used, dict):
                if not isinstance(used.get("name"), str) or used["name"] not in generators:
                    return  # an undefined generator is reported with the references
                outputs = set(_dict(used.get("outputs")))
                mapped.setdefault(used.get("name"), set()).update(outputs)
                if outputs - set(_dict(_dict(generators[used["name"]]).get("produces"))):
                    unfit.add(used["name"])  # reported with the references
    added = set()
    for gen in generators.values():
        added |= set(_dict(_dict(gen).get("adds")))
    for gname, gen in generators.items():
        gen = _dict(gen)
        if gname in unfit:
            continue
        users = [s for s in specs if gname in _generators_of(doc, s)] or list(specs)
        declared = added | mapped.get(gname, set())
        for s in users:
            declared |= set(_dict(_dict(specs[s]).get("parameters")))
        for vname, value in _dict(gen.get("produces")).items():
            if vname in declared or any(k in _dict(value) for k in _DECLARATION_KEYS):
                continue
            report(("generators", gname, "produces", vname),
                   f"{vname!r} is declared by no task spec that uses {gname}, and its entry declares it not")


def _check_value_forms(doc, blocks, report) -> None:
    """The two forms of value (`counterbalanced`, `levels`) and the contrasts, against every
    declaration of the parameter: in a task spec, in a generator's `parameters` or `adds`."""
    declared = {}  # a parameter's name -> the level lists of its declarations (None: no levels)
    decls = [_dict(e.get("parameters")) for e in _spec_entries(doc).values()]
    for gen in _dict(doc.get("generators")).values():
        decls += [_dict(_dict(gen).get("parameters")), _dict(_dict(gen).get("adds"))]
    for group in decls:
        for pname, decl in group.items():
            levels = _dict(decl).get("levels")
            declared.setdefault(pname, []).append(levels if isinstance(levels, list) else None)

    def levels_of(pname):
        """The levels the declarations list, or None where one of them lists none."""
        lists = declared.get(pname, [None])
        return None if None in lists else [lv for lst in lists for lv in lst]

    places = [(("parameters",), doc.get("parameters"))]
    places += [(("blocks", b, "parameters"), blk.get("parameters")) for b, blk in blocks]
    for where, params in places:
        for pname, value in _dict(params).items():
            if not isinstance(value, dict) or not ({"counterbalanced", "levels"} & set(value)):
                continue
            path = (*where, pname)
            if pname not in declared:
                report(path, f"{pname!r} is a parameter no task spec or generator declares")
                continue
            levels = levels_of(pname)
            form = "counterbalanced" if "counterbalanced" in value else "levels"
            keys = {"counterbalanced"} if form == "counterbalanced" else {"levels", "measurement", "reference", "coding"}
            for key in value:
                if key not in keys and not (isinstance(key, str) and key.startswith("custom_")):
                    report((*path, key), f"{key!r} is not a key of a {form} value")
            if form == "levels" and not isinstance(value["levels"], list):
                report((*path, "levels"), "levels lists the levels presented")
            if form == "levels" and "measurement" in value and not isinstance(value["measurement"], str):
                report((*path, "measurement"), "measurement is a text")
            if form == "counterbalanced":
                versions = _list(value["counterbalanced"])
                if len(versions) < 2:
                    report((*path, "counterbalanced"), "a counterbalanced constant lists two values or more")
                for k, version in enumerate(versions):
                    if levels is not None and version not in levels:
                        report((*path, "counterbalanced", k), f"{version!r} is not a level of {pname}")
            else:
                presented = _list(value["levels"])
                for k, level in enumerate(presented):
                    if levels is not None and level not in levels:
                        report((*path, "levels", k), f"{level!r} is not a level the task spec declares for {pname}")
                if "reference" in value and value["reference"] not in presented:
                    report((*path, "reference"), f"{value['reference']!r} is not one of the levels presented")
                if "coding" in value:
                    coding = value["coding"]
                    if not isinstance(coding, list) or len(coding) != len(presented) or not all(
                            isinstance(c, (int, float)) and not isinstance(c, bool) for c in coding):
                        report((*path, "coding"), "coding lists one number for each level presented")
    for cname, contrast in _dict(doc.get("contrasts")).items():
        for pname, weights in _dict(contrast).items():
            if pname not in declared:
                report(("contrasts", cname, pname), f"{pname!r} is a parameter no task spec or generator declares")
                continue
            levels = levels_of(pname)
            for level in _dict(weights):
                if levels is not None and level not in levels:
                    report(("contrasts", cname, pname, level), f"{level!r} is not a level of {pname}")


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python scripts/check_instrument.py FILE...", file=sys.stderr)
        return 2
    findings = [line for arg in argv for line in check(Path(arg))]
    for line in findings:
        print(line)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
