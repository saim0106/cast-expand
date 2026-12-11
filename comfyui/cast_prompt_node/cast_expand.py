#!/usr/bin/env python3
"""cast_expand.py - character-record substitution expander for multi-person prompts.

Shared by ComfyUI (verification / one-offs) and Forge Neo (dynamic bulk runs).
Expands ONLY the constructs below. sd-dynamic-prompts variants {a|b} and
wildcards __x__ pass through untouched, so both environments process the
expanded text identically. Other lines pass through unchanged except that
runs of 3+ blank lines collapse to one blank line and the result is trimmed.

Constructs
  @left = aria                  assign a character record to a position
  @left = random(all)           random draw; draws never duplicate a fixed
                                assignment or another draw (see expand())
  @right = random(aria, mio)    random draw from an explicit pool
  {left.cast}                   "On the left, <name>, <look>."
  {left.name} / {left.look}     field references
  @if left.height >= right.height
  ...                            (operators: >= <= > < == != ; @else optional)
  @endif

Assignments form the template header: they must come before any other
content (blank lines in the header are allowed). Positions (v1):
left / right / center. Character records: restricted YAML subset
(see load_cast docstring). No dependencies.
"""
import random
import re

POSITION_PHRASE = {
    "left": "On the left",
    "right": "On the right",
    "center": "In the center",
}

_ASSIGN_RE = re.compile(r"^@(\w+)\s*=\s*(.+?)\s*$")
_RANDOM_RE = re.compile(r"^random\((.*)\)$")
_IF_RE = re.compile(r"^@if\s+(\w+)\.(\w+)\s*(>=|<=|==|!=|>|<)\s*(\w+)\.(\w+)\s*$")
_REF_RE = re.compile(r"\{(\w+)\.(cast|name|look)\}")
_OPS = {
    ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b, "<": lambda a, b: a < b,
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}


def load_cast(text):
    """Parse the restricted cast YAML subset:

        char_id:
          name: "..."      (quotes optional)
          look: "..."
          height: 3        (int; relative size, larger = taller)

    Returns {char_id: {"name": str, "look": str, "height": int}}.
    Duplicate ids/fields, empty values and non-integer heights are errors
    (with line numbers). A leading UTF-8 BOM is accepted.
    """
    if text.startswith("\ufeff"):
        text = text[1:]
    cast = {}
    record_lines = {}
    current = None
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if not raw.startswith((" ", "\t")) and raw.rstrip().endswith(":"):
            current = raw.strip()[:-1]
            if len(current) >= 2 and current[0] == current[-1] and current[0] in "\"'":
                current = current[1:-1]
            if current in cast:
                raise ValueError(f"cast file line {lineno}: duplicate character id {current!r}")
            cast[current] = {}
            record_lines[current] = lineno
            continue
        m = re.match(r"^\s+(\w+):\s*(.+?)\s*$", raw)
        if m and current is not None:
            key, val = m.group(1), m.group(2)
            if key in cast[current]:
                raise ValueError(
                    f"cast file line {lineno}: duplicate field {key!r} for {current!r}")
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            if not val.strip():
                raise ValueError(
                    f"cast file line {lineno}: empty value for {current!r}.{key}")
            if key == "height":
                try:
                    val = int(val)
                except ValueError:
                    raise ValueError(
                        f"cast file line {lineno}: height of {current!r} must be an integer, "
                        f"got {val!r}") from None
            cast[current][key] = val
            continue
        raise ValueError(f"cast file line {lineno}: cannot parse line: {raw!r}")
    for cid, rec in cast.items():
        for field in ("name", "look", "height"):
            if field not in rec:
                raise ValueError(f"cast file line {record_lines[cid]}: character {cid!r} "
                                 f"is missing field {field!r}")
    return cast


def _parse_pool(pool_arg, cast, lineno):
    if pool_arg == "all":
        return list(cast)
    pool = []
    for token in pool_arg.split(","):
        token = token.strip()
        if not token:
            raise ValueError(f"template line {lineno}: empty id in random() pool")
        if token not in cast:
            raise ValueError(f"template line {lineno}: unknown character id {token!r} in random pool")
        if token not in pool:
            pool.append(token)
    return pool


def expand(template, cast, seed=0):
    """Expand a template string against the cast records. Returns the prompt.

    Random draws are resolved after all assignments are known: fixed
    assignments reserve their character, and draws are searched by
    backtracking over rng-shuffled candidates, so a distinct assignment
    is always found when one exists. Explicitly assigning the same
    character to two positions is allowed (the author asked for it);
    only random draws guarantee distinctness.
    """
    rng = random.Random(seed)
    lines = template.splitlines()

    # Pass 1: collect the assignment header (blank lines allowed inside it).
    assignments = []  # (pos, kind, value, lineno); kind: "fixed" | "random"
    seen_positions = set()
    body_start = len(lines)
    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        m = _ASSIGN_RE.match(s)
        if not m:
            body_start = i
            break
        pos, rhs = m.group(1), m.group(2)
        lineno = i + 1
        if pos not in POSITION_PHRASE:
            raise ValueError(f"template line {lineno}: unknown position {pos!r} "
                             "(v1: left/right/center)")
        if pos in seen_positions:
            raise ValueError(f"template line {lineno}: position {pos!r} is assigned twice")
        seen_positions.add(pos)
        rm = _RANDOM_RE.match(rhs)
        if rm:
            pool = _parse_pool(rm.group(1).strip(), cast, lineno)
            assignments.append((pos, "random", pool, lineno))
        else:
            if rhs not in cast:
                raise ValueError(f"template line {lineno}: unknown character id {rhs!r}")
            assignments.append((pos, "fixed", rhs, lineno))
    else:
        body_start = len(lines)

    # Resolve assignments: fixed first (they reserve their character),
    # then random draws via backtracking over rng-shuffled candidates, so a
    # distinct assignment is always found when one exists.
    assigned = {}
    fixed_ids = set()
    for pos, kind, value, _ in assignments:
        if kind == "fixed":
            assigned[pos] = cast[value]
            fixed_ids.add(value)
    randoms = [(pos, pool) for pos, kind, pool, _ in assignments if kind == "random"]
    if randoms:
        drawn = {}

        def draw(i, used):
            if i == len(randoms):
                return True
            pos, pool = randoms[i]
            candidates = [c for c in pool if c not in used]
            rng.shuffle(candidates)
            for choice in candidates:
                drawn[pos] = choice
                used.add(choice)
                if draw(i + 1, used):
                    return True
                used.discard(choice)
                del drawn[pos]
            return False

        if not draw(0, set(fixed_ids)):
            raise ValueError("no distinct assignment exists for the random() pools "
                             "(draws never duplicate fixed assignments or each other)")
        for pos, cid in drawn.items():
            assigned[pos] = cast[cid]

    # Pass 2: conditionals + references, line by line.
    out = []
    cond_stack = []  # each: (parent_active, condition_value, in_else, seen_else, if_lineno)

    def active():
        if not cond_stack:
            return True
        parent, value, in_else, _, _ = cond_stack[-1]
        return parent and (not value if in_else else value)

    for idx in range(body_start, len(lines)):
        line = lines[idx]
        lineno = idx + 1
        s = line.strip()
        if _ASSIGN_RE.match(s):
            raise ValueError(f"template line {lineno}: assignments must be in the header, "
                             "before any other content")
        if re.match(r"@(left|right|center)\b", s):
            raise ValueError(f"template line {lineno}: looks like a malformed assignment: {s!r} "
                             "(assignments look like '@left = <id>' and belong in the header)")
        if s.startswith("@if") and (len(s) == 3 or s[3] in " \t"):
            m = _IF_RE.match(s)
            if not m:
                raise ValueError(f"template line {lineno}: malformed @if directive: {s!r}")
            parent = active()
            value = False
            if parent:
                p1, f1, op, p2, f2 = m.groups()
                vals = []
                for p, f in ((p1, f1), (p2, f2)):
                    if p not in assigned:
                        raise ValueError(
                            f"template line {lineno}: @if references unassigned position {p!r}")
                    rec = assigned[p]
                    if f not in rec:
                        raise ValueError(
                            f"template line {lineno}: @if references unknown field {f!r} "
                            f"(fields: {', '.join(sorted(rec))})")
                    vals.append(rec[f])
                try:
                    value = _OPS[op](vals[0], vals[1])
                except TypeError:
                    raise ValueError(
                        f"template line {lineno}: @if cannot compare {vals[0]!r} {op} "
                        f"{vals[1]!r} (operands must be comparable types)") from None
            cond_stack.append((parent, value, False, False, lineno))
            continue
        if s == "@else" or re.match(r"@else\b", s):
            if s != "@else":
                raise ValueError(f"template line {lineno}: malformed @else directive: {s!r}")
            if not cond_stack:
                raise ValueError(f"template line {lineno}: @else without @if")
            parent, value, _, seen_else, if_lineno = cond_stack[-1]
            if seen_else:
                raise ValueError(f"template line {lineno}: second @else in the same @if block")
            cond_stack[-1] = (parent, value, True, True, if_lineno)
            continue
        if s == "@endif" or re.match(r"@endif\b", s):
            if s != "@endif":
                raise ValueError(f"template line {lineno}: malformed @endif directive: {s!r}")
            if not cond_stack:
                raise ValueError(f"template line {lineno}: @endif without @if")
            cond_stack.pop()
            continue
        if not active():
            continue

        def sub(mo):
            pos, field = mo.group(1), mo.group(2)
            if pos not in assigned:
                raise ValueError(
                    f"template line {lineno}: reference to unassigned position {pos!r}")
            rec = assigned[pos]
            if field == "cast":
                return f"{POSITION_PHRASE[pos]}, {rec['name']}, {rec['look']}."
            return str(rec[field])

        out.append(_REF_RE.sub(sub, line))

    if cond_stack:
        raise ValueError(f"@if at template line {cond_stack[-1][4]} without @endif")
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("usage: cast_expand.py TEMPLATE_FILE CAST_FILE [SEED]")
        sys.exit(2)
    with open(sys.argv[1], encoding="utf-8-sig") as f:
        tmpl = f.read()
    with open(sys.argv[2], encoding="utf-8-sig") as f:
        cast = load_cast(f.read())
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    print(expand(tmpl, cast, seed))
