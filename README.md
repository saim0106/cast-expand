# Cast Expand

Character-record substitution for multi-character image prompts — for
**ComfyUI** and **Forge Neo** (Stable Diffusion WebUI Forge - Neo).

Write your characters once as records, then write short templates:

```
@left = random(all)
@right = random(all)
{left.cast} {right.cast} headpat. The girl on the left raises her right arm and rests her open palm flat on top of the head of the girl on the right, ...
```

The template is expanded **before** generation into a full, explicit prompt —
the model only ever sees the expanded text. Short on the authoring side,
explicit on the model side. Lines other than the directives below pass
through unchanged, except that line endings are normalized to LF, runs of
3+ blank lines collapse to one, and the result is trimmed.

## Why

Multi-character prompts fail mostly by *binding*: traits, items and actions
attach to the wrong person. Existing dynamic-prompt tools offer variants and
wildcards, but no character records with field-level references, no
distinct-draw guarantee for random casting, and no conditionals over record
fields. Cast Expand adds exactly that layer — and stays out of the way of
everything else: `{a|b}` variants and `__wildcards__` pass through untouched
and are resolved by sd-dynamic-prompts afterwards, when that extension is
installed and enabled.

The expansion rules in this repo follow a writing style verified over 700+
test generations (Nova Anime AM / Anima): see
[docs/manual_ja.md](docs/manual_ja.md) (Japanese) for the full manual with
measured results.

## Features

- **Character records** (`cast.yaml`): `name`, `look` (tag cluster), `height`
  (relative size as an integer, larger = taller) per character id. One file shared by both apps.
  The format is a restricted YAML subset: no inline comments, anchors or
  escape sequences; ids and values may be quoted (the quotes are stripped). The id `all` is reserved as the
  `random(all)` shorthand.
- **Positions**: `left` / `right` / `center`, fixed or `random(all)` /
  `random(id, id, ...)` — random draws are **distinct**: they never repeat
  a fixed assignment or another draw, and a distinct assignment is always
  found when one exists. (Assigning the same character to two positions
  *explicitly* is allowed — the author asked for it.)
- **References**: `{left.cast}` → `On the left, <name>, <look>.`,
  plus `{left.name}` and `{left.look}`.
- **Conditionals** (line-oriented; operands are record fields, compared
  with Python semantics — order comparisons need comparable types):

  ```
  @if left.height > right.height
  The taller girl bends down slightly.
  @else
  The girls stand eye to eye.
  @endif
  ```

- **Zero dependencies**: a single stdlib-only Python module.
- Expansion errors (unknown id, no distinct assignment, unclosed `@if`)
  raise loudly instead of silently generating from a raw template.

## Cast file

One flat record per character — `name`, `look`, `height` (only used by
`@if` comparisons). This is the bundled `examples/cast.yaml`:

```yaml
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
```

Field notes: `look` is pasted verbatim into the cast sentence. `height` is
a **relative height on an arbitrary integer scale** (larger = taller). It
is never written into the prompt — it exists only so `@if` can compare two
characters, e.g. `@if left.height > right.height` adds a "bends down to
reach" sentence only when the actor is taller. Any consistent scale works;
the sample uses 2–4.

## Examples

Generated with the bundled sample cast (`examples/cast.yaml`: Aria the
knight, height 4; Mio the mage, height 2) on Nova Anime AM v8, through the
Cast Expand node itself.

Template (fixed-casting variant of `examples/headpat.tmpl`):

```
@left = aria
@right = mio
masterpiece, best quality, score_7, safe, {left.cast} {right.cast} headpat. The girl on the left raises her right arm and rests her open palm flat on top of the head of the girl on the right, her fingers spread over the hair, patting it in a gentle rhythm.
@if left.height > right.height
The taller girl on the left bends slightly at the waist to reach down to the shorter girl's head.
@endif
The girl on the right flinches, her eyes wide and her mouth open in surprise, looking up at the hand above her.
```

Expands to (note the `@if` branch is included because Aria is taller):

```
masterpiece, best quality, score_7, safe, On the left, Aria the knight, silver hair, long straight hair, blue eyes, white and gold armor, blue cape. On the right, Mio the mage, brown hair, shoulder-length wavy hair, green eyes, cream robe, wooden staff. headpat. The girl on the left raises her right arm and rests her open palm flat on top of the head of the girl on the right, her fingers spread over the hair, patting it in a gentle rhythm.
The taller girl on the left bends slightly at the waist to reach down to the shorter girl's head.
The girl on the right flinches, her eyes wide and her mouth open in surprise, looking up at the hand above her.
```

![Headpat example](examples/example_headpat.png)

A three-person scene with `examples/chain.tmpl`: the knight pats the
mage's head, the mage flinches in surprise, and the shrine maiden on the
right laughs behind her hand. Each reaction lives in that person's own
sentence, and `center` works exactly like `left` / `right`:

![Three-person head-pat chain](examples/example_chain.png)

And a feeding scene (the cone stays in the actor's hand because the template
specifies her hand, arm and tilt — see the manual's body-mechanics rule):

![Feeding example](examples/example_feeding.png)

## Install

### ComfyUI
Copy `comfyui/cast_prompt_node/` into your `custom_nodes/` folder and restart
ComfyUI. Add the **Cast Expand** node, write a template, and connect its
output to your text encode node (if the text field shows as a widget instead
of a socket, right-click the CLIP Text Encode node and convert the text
widget to an input). The default cast file is the `cast.yaml` bundled next to
the node; point `cast_path` anywhere you like. The node re-reads the file
whenever it changes, so edits take effect without a restart.

### Forge Neo
Copy the three files from `forge-neo/` (`cast_expand_script.py`,
`cast_expand.py`, `cast.yaml`) into your `scripts/` folder and restart.
Select **Cast Expand** in the Script dropdown and write the template in the
prompt field. The default cast file is the `cast.yaml` next to the script;
it can be changed in the script's UI. To share one cast file between both
apps, point both `cast_path` / Cast file fields at the same file.
Because expansion runs before `process_images()`, it composes with
sd-dynamic-prompts (when installed and enabled): variants and wildcards in
the template — or even inside a record's `look` — are resolved afterwards,
per image. (In plain ComfyUI, wildcards need a dynamic-prompts node
downstream; the Cast Expand node itself outputs a plain string.)

## Quick start

1. Edit the **installed** `cast.yaml` (the one next to the node / script)
   with your characters — `examples/cast.yaml` is the reference; editing it
   after copying has no effect on the installed copies.
2. Copy a template from `examples/` (`headpat.tmpl`, `piggyback.tmpl`,
   `feeding.tmpl`, `chain.tmpl`) into the prompt / node.
3. Generate. Expansion happens once per generation call — once per input
   image in Forge Neo's img2img batch mode — and one call shares one
   casting across its images, while dynamic-prompts draws still vary per
   image. When the Cast seed is -1 and the generation seed is random, the
   cast seed falls back to 42.

## Writing tips (verified, short version)

- Cast block: one sentence per person — position + name + appearance tags.
  Names belong here only; action sentences take **position subjects**
  ("The girl on the left ..."), never names, never the receiver first.
- Anchor canonical poses with a tag (`piggyback ride, carrying a person on
  back`), then describe actions in natural language **with body mechanics**:
  which hand, the contact point, the posture. That level of detail is what
  keeps items in the right person's hands.
- Expressions go inside that person's reaction sentence — not in tags, not
  in the cast block (both measurably break the casting).
- Keep scene/composition sentences last; never bury the action sentences at
  the end.
- Natural-language sentences should be in English (Japanese prompts were
  tested and lose most detail on Anima-class models).

## Tests

```
python3 tests/test_cast_expand.py
py tests/test_cast_expand.py   # Windows
```

## License

MIT — see [LICENSE](LICENSE).
