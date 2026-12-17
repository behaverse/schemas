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
    `trial_index` and `repeat_index` stand only where they may;
  - a key of an event that is neither its own nor `custom_` is a column of the trial family's
    Response, Stimulus or Option table, and holds a value that column accepts; a key YAML read
    as a boolean or a number is reported with the advice to quote it;
  - an `expectation` or `evaluation` keyed by job names the task spec's jobs;
  - `task_spec`, `requires_generator`, `selects_among`, `delegates` and `of` name what exists;
    `task_spec` is given when `task_specs` has two entries or more, and not with a top-level
    `trial`; a wiring's inputs and outputs are the generator's;
  - a block's generators produce every trial parameter of its task spec, and what its
    within-trial generators read, wired inputs included; in a file with `task_specs`, a block
    wires every input of each generator it lists; every value a generator produces is declared;
  - `counterbalanced`, `levels` and `contrasts` name declared parameters and levels, and a
    `counterbalanced` or `levels` value has no key but its own form's, `custom_` keys aside;
  - a key written twice in one mapping, of which YAML keeps only the last, is reported;
  - a language tag that YAML read as a boolean or a number (`no`), or an instrument `version`
    it read as a boolean or a decimal number (`1.10`), is reported with the advice to quote
    it, in place of the schema's error at that place.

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


def _trials(doc):
    """Every trial of the file, as (path, items): the top-level one and each task spec's."""
    if "trial" in doc:
        yield ("trial",), doc.get("trial")
    for name, spec in _dict(doc.get("task_specs")).items():
        yield ("task_specs", name, "trial"), _dict(spec).get("trial")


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


# --- References ---------------------------------------------------------------------------

# Names every task spec may use, besides what it declares: the scoring, and the other agent of
# a task with several agents.
_SPECIAL_NAMES = {"job", "expectation", "evaluation", "other_agent"}
_HISTORY = ("previous.", "history.")
# Places a reference stands in, and what each allows: only an across-trials generator, and a
# block's wiring of one, read earlier trials (`previous.`, `history.`, `trial_index`).
_READS_HISTORY = {"across_trials", "wiring"}
_EVENT_KINDS = ("instruction", "stimulus", "options", "response", "outcome", "feedback")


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


def _block_specs(block, specs) -> list:
    """The task specs a block of trials presents, by name: its `task_spec`, or the one entry."""
    named = block.get("task_spec")
    if isinstance(named, str):
        return [named]
    if isinstance(named, list):
        return [n for n in named if isinstance(n, str)]
    return list(specs) if len(specs) == 1 else []


def _block_generator_names(block) -> list:
    names = []
    for used in _list(block.get("generators")):
        name = used.get("name") if isinstance(used, dict) else used
        if isinstance(name, str):
            names.append(name)
    return names


def names_in_scope(doc, spec):
    """The names a reference may take within one task spec: what it declares, the events of its
    trial, the names of its jobs, the scoring, and what the generators of its blocks produce,
    declare, and add. None for a file with a top-level `trial`, whose names are not declared."""
    specs = _dict(doc.get("task_specs"))
    if spec is None or spec not in specs:
        return None
    entry = _dict(specs[spec])
    names = set(_dict(entry.get("parameters"))) | _event_names(entry.get("trial")) | _SPECIAL_NAMES
    names |= {n for job in _list(entry.get("job")) if isinstance(n := _dict(job).get("name"), str)}
    generators = _dict(doc.get("generators"))
    for gname in _generators_of(doc, spec):
        gen = _dict(generators.get(gname))
        for key in ("produces", "parameters", "adds"):
            names |= set(_dict(gen.get(key)))
    return names


def _declared_levels(doc, spec_names) -> dict:
    """For each name declared in the task specs or their generators, the level lists of its
    declarations, None for a declaration that lists none. A produced value counts only where its
    entry declares it (`type`, `levels`, `unit`, `description`)."""
    specs = _dict(doc.get("task_specs"))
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
    specs = _dict(doc.get("task_specs"))
    generators = _dict(doc.get("generators"))
    used = set()
    for block in _list(doc.get("blocks")):
        block = _dict(block)
        if _is_trial_block(block) and spec in _block_specs(block, specs):
            used |= set(_block_generator_names(block))
    for gname in list(used):
        delegate = _dict(_dict(generators.get(gname)).get("delegates")).get(spec)
        if isinstance(delegate, str):
            used.add(delegate)
    return used


def check_reference(name, scope, place, in_repeat=False, blocks=()):
    """The finding for one reference, or None. `scope` is names_in_scope's set, or None to check
    the forms only; `place` is one of event, declaration, within_trial, across_trials, wiring."""
    if not isinstance(name, str):
        return None
    if name.startswith(_HISTORY):
        if place not in _READS_HISTORY:
            return f"{name}: an earlier trial is read only in what an across-trials generator produces, and in a block's wiring of one"
        name = name.split(".", 1)[1]
    elif name == "trial_index":
        if place not in _READS_HISTORY:
            return "trial_index is read only in what an across-trials generator produces, and in a block's wiring of one"
        return None
    elif name == "repeat_index":
        return None if in_repeat else "repeat_index is read only inside a repeat"
    elif "." in name:
        block = name.split(".", 1)[0]
        return None if block in blocks else f"{name}: {block!r} is not the name of a block"
    if scope is not None and name not in scope:
        return f"{name!r} refers to nothing the task spec declares, produces, or presents"
    return None


def _check_references(doc, blocks, report, trial_schema) -> None:
    specs = _dict(doc.get("task_specs"))
    generators = _dict(doc.get("generators"))
    block_names = {blk.get("name") for _, blk in blocks if _hashable(blk.get("name"))}
    item_keys = set(json.loads(INSTRUMENT_SCHEMA.read_text())["$defs"]["TrialItem"]["properties"])
    tables = [(t, trial_schema["$defs"][t]["properties"]) for t in ("Response", "Stimulus", "Option")]

    def refs(names, where, scope, place, in_repeat=False):
        for i, name in enumerate(_list(names)):
            message = check_reference(name, scope, place, in_repeat, block_names)
            if message:
                report((*where, i), message)

    def condition(text, where, scope, place, in_repeat=False, levels=None):
        try:
            comparisons = parse_comparisons(text)
        except ValueError:
            return  # reported with the conditions
        for name, value in comparisons:
            message = check_reference(name, scope, place, in_repeat, block_names)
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

    def trial(items, where, scope, levels=None):
        for path, item, in_repeat in _trial_items(items, where):
            inside = in_repeat or "repeat" in item
            refs(item.get("depends_on"), (*path, "depends_on"), scope, "event", in_repeat)
            refs(item.get("discloses"), (*path, "discloses"), scope, "event", in_repeat)
            if isinstance(item.get("veridical"), str):
                message = check_reference(item["veridical"], scope, "event", in_repeat, block_names)
                if message:
                    report((*path, "veridical"), message)
            if "if" in item:
                condition(item["if"], (*path, "if"), scope, "event", in_repeat, levels)
            if isinstance(item.get("repeat"), dict):
                condition(item["repeat"].get("until"), (*path, "repeat", "until"), scope, "event", inside, levels)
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

    def declarations(decls, where, scope, events):
        for pname, decl in _dict(decls).items():
            decl = _dict(decl)
            refs(decl.get("depends_on"), (*where, pname, "depends_on"), scope, "declaration")
            if events is not None and isinstance(decl.get("of"), str) and decl["of"] not in events:
                report((*where, pname, "of"), f"{decl['of']!r} is not an event of the trial")

    # The top-level trial, replaced: its names are not declared, so only their forms are checked.
    if "trial" in doc:
        trial(doc.get("trial"), ("trial",), None)

    for sname, entry in specs.items():
        entry = _dict(entry)
        scope = names_in_scope(doc, sname)
        where = ("task_specs", sname)
        trial(entry.get("trial"), (*where, "trial"), scope, _declared_levels(doc, [sname]))
        declarations(entry.get("parameters"), (*where, "parameters"), scope, _event_names(entry.get("trial")))
        jobs = entry.get("job")
        job_names = {n for job in _list(jobs) if isinstance(n := _dict(job).get("name"), str)}
        for key in ("expectation", "evaluation"):
            value = _dict(entry.get(key))
            keyed = value and not ({"depends_on", "via", "accepts"} & set(value))
            parts = value.items() if keyed else [(None, value)]
            if keyed and not isinstance(jobs, list):
                report((*where, key), f"{key} is keyed by the names of jobs, and the task spec lists no jobs")
                parts = []
            for job, part in parts:
                named = all(isinstance(_dict(j).get("name"), str) for j in _list(jobs))
                if keyed and named and job not in job_names:  # an unnamed job: the schema reports it
                    report((*where, key, job), f"{job!r} is not the name of one of the task spec's jobs")
                    continue
                path = (*where, key, job) if keyed else (*where, key)
                refs(_dict(part).get("depends_on"), (*path, "depends_on"), scope, "event")
        needed = entry.get("requires_generator")
        if isinstance(needed, str) and needed not in generators:
            report((*where, "requires_generator"), f"{needed!r} is not defined under generators")

    # Generators: their entries read the names of every task spec whose blocks use them.
    for gname, gen in generators.items():
        gen = _dict(gen)
        users = [s for s in specs if gname in _generators_of(doc, s)] or list(specs)
        scope = None
        if specs:
            scope = set(_dict(gen.get("inputs")))
            for key in ("produces", "parameters", "adds"):
                scope |= set(_dict(gen.get(key)))
            for s in users:
                scope |= names_in_scope(doc, s)
        place = "within_trial" if gen.get("applies") == "within_trial" else "across_trials"
        for vname, value in _dict(gen.get("produces")).items():
            refs(_dict(value).get("depends_on"), ("generators", gname, "produces", vname, "depends_on"), scope, place)
        for key in ("parameters", "adds"):
            declarations(gen.get(key), ("generators", gname, key), scope, None)
        for k, name in enumerate(_list(gen.get("selects_among"))):
            if isinstance(name, str) and name not in specs:
                report(("generators", gname, "selects_among", k), f"{name!r} is not a task spec under task_specs")
        for sname, delegate in _dict(gen.get("delegates")).items():
            if sname not in specs:
                report(("generators", gname, "delegates", sname), f"{sname!r} is not a task spec under task_specs")
            elif isinstance(delegate, str) and delegate not in generators:
                report(("generators", gname, "delegates", sname), f"{delegate!r} is not defined under generators")

    # Blocks: the task spec each presents, the wiring of its generators, its exit condition, and
    # what an instruction block discloses.
    trial_blocks = [(b, blk) for b, blk in blocks if _is_trial_block(blk)]
    for b, block in blocks:
        where = ("blocks", b)
        if not _is_trial_block(block):
            continue
        named = block.get("task_spec")
        if named is not None and "trial" in doc:
            report((*where, "task_spec"), "a file with a top-level trial names no task_spec")
            continue
        for k, sname in enumerate([named] if isinstance(named, str) else _list(named)):
            if isinstance(sname, str) and sname not in specs:
                path = (*where, "task_spec") if isinstance(named, str) else (*where, "task_spec", k)
                report(path, f"{sname!r} is not a task spec under task_specs")
        if named is None and len(specs) > 1:
            report(where, "a block of trials names its task_spec when task_specs has two entries or more")
        presented = [s for s in _block_specs(block, specs) if s in specs]
        scope = set().union(*(names_in_scope(doc, s) for s in presented)) if presented else None
        if any(g not in generators for g in _block_generator_names(block)):
            scope = None  # an undefined generator is reported above; what it produces is unknown
        for e, item in enumerate(_list(block.get("exit"))):
            if isinstance(item, dict) and "when" in item:
                condition(item["when"], (*where, "exit", e, "when"), scope, "event",
                          levels=_declared_levels(doc, presented))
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
                    message = check_reference(read, scope, place, False, block_names)
                    if message:
                        report((*path, "inputs", iname), message)
            for oname, target in _dict(used.get("outputs")).items():
                if oname not in _dict(gen.get("produces")):
                    report((*path, "outputs", oname), f"{used['name']} does not produce {oname!r}")
                elif presented and isinstance(target, str) and \
                        not any(target in _dict(_dict(specs[s]).get("parameters")) for s in presented):
                    report((*path, "outputs", oname), f"{target!r} is not a parameter the task spec declares")

    for b, block in blocks:
        if _is_trial_block(block) or not block.get("discloses") or not specs:
            continue
        later = [blk for i, blk in trial_blocks if i > b]
        earlier = [blk for i, blk in trial_blocks if i < b]
        neighbor = (later[:1] or earlier[-1:])
        presented = [s for s in (_block_specs(neighbor[0], specs) if neighbor else []) if s in specs]
        if not presented:
            continue
        # An instruction block discloses `job` or parameters: those the task specs declare, and
        # those their generators declare or add.
        scope = {"job"}
        for s in presented:
            scope |= set(_dict(_dict(specs[s]).get("parameters")))
            for gname in _generators_of(doc, s):
                gen = _dict(generators.get(gname))
                scope |= set(_dict(gen.get("parameters"))) | set(_dict(gen.get("adds")))
        for i, name in enumerate(_list(block.get("discloses"))):
            if isinstance(name, str) and name not in scope:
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
    specs = _dict(doc.get("task_specs"))
    generators = _dict(doc.get("generators"))
    if not _is_trial_block(block) or "trial" in doc:
        return []
    presented = _block_specs(block, specs)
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
    specs = _dict(doc.get("task_specs"))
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
    decls = [_dict(_dict(e).get("parameters")) for e in _dict(doc.get("task_specs")).values()]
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
