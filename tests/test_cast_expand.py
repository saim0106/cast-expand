#!/usr/bin/env python3
"""Unit tests for cast_expand.py (plain asserts; run: python3 tests/test_cast_expand.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from cast_expand import expand, load_cast

CAST = """
aria:
  name: "Aria the knight"
  look: "silver hair, long straight hair, blue eyes, white and gold armor, blue cape"
  height: 4
mio:
  name: "Mio the mage"
  look: "brown hair, shoulder-length wavy hair, green eyes, cream robe, wooden staff"
  height: 2
sana:
  name: "Sana the shrine maiden"
  look: "black hair, hime cut, red eyes, white and red shrine maiden outfit, long sleeves"
  height: 3
"""

cast = load_cast(CAST)

# 1. {pos.cast} expands to "On the <pos>, <name>, <look>."
out = expand("@left = aria\n@right = mio\n\n{left.cast}\n{right.cast}", cast)
assert out == ("On the left, Aria the knight, silver hair, long straight hair, blue eyes, "
               "white and gold armor, blue cape.\n"
               "On the right, Mio the mage, brown hair, shoulder-length wavy hair, green eyes, "
               "cream robe, wooden staff."), out

# 2. Field references.
out = expand("@left = aria\n{left.name} wears: {left.look}", cast)
assert out == "Aria the knight wears: silver hair, long straight hair, blue eyes, white and gold armor, blue cape", out

# 3. Distinct random draws across positions.
for seed in range(50):
    out = expand("@left = random(all)\n@right = random(all)\n{left.name} / {right.name}", cast, seed=seed)
    a, b = out.split(" / ")
    assert a != b, (seed, out)

# 4. Random from an explicit pool.
out = expand("@left = random(aria, mio)\n{left.name}", cast, seed=1)
assert out in ("Aria the knight", "Mio the mage"), out

# 5. Height conditionals with @else.
tmpl = ("@left = aria\n@right = mio\n"
        "@if left.height > right.height\nTALLER\n@else\nNOT\n@endif")
assert expand(tmpl, cast) == "TALLER"
tmpl = ("@left = mio\n@right = aria\n"
        "@if left.height > right.height\nTALLER\n@else\nNOT\n@endif")
assert expand(tmpl, cast) == "NOT"

# 6. Dynamic-prompts syntax passes through untouched.
out = expand("@left = aria\n{left.cast} {red|blue} __outfit__", cast)
assert "{red|blue}" in out and "__outfit__" in out, out

# 7. Errors are raised, not silently ignored.
for bad in ("@left = nobody\n{left.cast}",
            "@middle = aria\n{middle.cast}",
            "@left = aria\n@else\nx",
            "@left = aria\n@if left.height > right.height\nx"):
    try:
        expand(bad, cast)
    except ValueError:
        pass
    else:
        raise AssertionError(f"expected ValueError for {bad!r}")

# 8. Regression cases for the pre-release review fixes.
def expect_error(tmpl, cast_obj=None):
    try:
        expand(tmpl, cast_obj or cast)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError for {tmpl!r}")

# Blank lines inside the assignment header are allowed.
out = expand("@left = aria\n\n@right = mio\n{left.name} / {right.name}", cast)
assert out == "Aria the knight / Mio the mage", out
# An assignment after body content is an error, not a leaked literal.
expect_error("{left.name}\n@right = mio")
# Malformed @if and doubled @else are errors.
expect_error("@left = aria\n@right = mio\n@if left.height => right.height\nx\n@endif")
expect_error("@left = aria\n@right = mio\n@if left.height > right.height\na\n@else\nb\n@else\nc\n@endif")
# A position assigned twice is an error.
expect_error("@left = aria\n@left = mio\n{left.name}")
# Random draws never duplicate a fixed assignment.
for seed in range(30):
    out = expand("@left = random(aria, mio)\n@right = aria\n{left.name}", cast, seed=seed)
    assert out == "Mio the mage", (seed, out)
# A solvable pool succeeds even when an early draw could take the only option.
out = expand("@left = random(aria, mio)\n@right = random(mio)\n{left.name} / {right.name}", cast, seed=0)
assert out == "Aria the knight / Mio the mage", out
# Pool hygiene: repeated ids are deduplicated; empty tokens are errors.
out = expand("@left = random(aria, aria, mio)\n{left.name}", cast, seed=3)
assert out in ("Aria the knight", "Mio the mage"), out
expect_error("@left = random(aria,, mio)\n{left.name}")
# An @if inside an inactive branch is not evaluated (unknown field inside is fine).
tmpl = ("@left = aria\n@right = mio\n"
        "@if left.height < right.height\n"
        "@if left.bogus > right.height\nX\n@endif\n"
        "@endif\n"
        "done")
assert expand(tmpl, cast) == "done"
# Cast-file validation.
for bad_cast in ("aria:\n  name: \"A\"\n  look: \"x\"\n  height: 1\naria:\n  name: \"B\"\n  look: \"y\"\n  height: 2\n",
                 "aria:\n  name: \"A\"\n  look: \"x\"\n  height: tall\n"):
    try:
        load_cast(bad_cast)
    except ValueError:
        pass
    else:
        raise AssertionError(f"expected ValueError for cast {bad_cast!r}")
# A UTF-8 BOM is accepted.
bom_cast = load_cast("\ufeff" + CAST)
assert bom_cast["aria"]["height"] == 4

# 9. Round-3 regressions.
# Malformed assignment lookalikes are errors, not leaked literals.
expect_error("@left =\n{left.name}")
expect_error("@left aria\n{left.name}")
# @else / @endif with trailing junk are errors.
expect_error("@left = aria\n@right = mio\n@if left.height > right.height\na\n@else typo\nb\n@endif")
expect_error("@left = aria\n@right = mio\n@if left.height > right.height\na\n@endif typo")
# An unclosed @if names its opening line.
try:
    expand("@left = aria\n@right = mio\n@if left.height > right.height\nx", cast)
except ValueError as e:
    assert "line 3" in str(e), e
else:
    raise AssertionError("expected ValueError for unclosed @if")
# String ordering comparisons work (Python semantics); mixed-type ordering errors cleanly.
tmpl = "@left = aria\n@right = mio\n@if left.name < right.name\nLESS\n@else\nNOT\n@endif"
assert expand(tmpl, cast) == "LESS"  # "Aria the knight" < "Mio the mage"
expect_error("@left = aria\n@right = mio\n@if left.height < right.name\nx\n@endif")
# The constrained-pool case succeeds for every seed (backtracking solver).
for seed in range(50):
    out = expand("@left = random(aria, mio)\n@right = random(mio)\n{left.name} / {right.name}",
                 cast, seed=seed)
    assert out == "Aria the knight / Mio the mage", (seed, out)
# Parity: the shipped expander copies are byte-identical (when run in the repo).
_here = os.path.dirname(os.path.abspath(__file__))
_copies = [os.path.join(_here, "..", "comfyui", "cast_prompt_node", "cast_expand.py"),
           os.path.join(_here, "..", "forge-neo", "cast_expand.py")]
if all(os.path.exists(p) for p in _copies):
    import hashlib
    def _h(p):
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    assert _h(os.path.join(_here, "..", "cast_expand.py")) == _h(_copies[0]) == _h(_copies[1])

print("all tests passed")
