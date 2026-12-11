"""Cast Expand - Forge Neo script.

Selectable script (Script dropdown -> "Cast Expand"). When selected, it
expands character-record substitution templates in the positive prompt
BEFORE process_images() runs, so sd-dynamic-prompts (an AlwaysOn script
whose hooks fire inside process_images, when installed and enabled) always
sees the expanded text: its {a|b} variants and __wildcards__ in the
template pass through the expander untouched and are resolved afterwards.

Template constructs (see cast_expand.py):
  @left = aria            assign a character record to a position
  @left = random(all)     distinct random draw (never duplicates fixed
                          assignments or other draws)
  {left.cast}             "On the left, <name>, <look>."
  {left.name} {left.look}
  @if left.height >= right.height ... @else ... @endif

The cast file is shared with the ComfyUI "Cast Expand" node. By default the
script uses cast.yaml / cast_expand.py placed next to this script; the cast
file path can be changed in the script's UI. Expansion happens once per
process_images() call (in img2img batch mode Neo calls it once per input
image, re-reading the original prompt each time): seed = the Cast seed
field, or the generation seed when the field is -1 (42 when the generation
seed is random). One call shares one cast assignment across its images;
dynamic-prompts variants and wildcards still vary per image. If the prompt
arrives as a list, every entry is expanded with the same cast seed.
"""
import importlib.util
import os

import gradio as gr

from modules import scripts
from modules.processing import process_images

_HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CAST_PATH = os.path.join(_HERE, "cast.yaml")
_EXPANDER_PATH = os.path.join(_HERE, "cast_expand.py")


def _load_expander():
    if not os.path.exists(_EXPANDER_PATH):
        raise FileNotFoundError(f"cast_expand.py not found next to the script: {_EXPANDER_PATH}")
    spec = importlib.util.spec_from_file_location("cast_expand_shared", _EXPANDER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Script(scripts.Script):
    def title(self):
        return "Cast Expand"

    def ui(self, is_img2img):
        cast_path = gr.Textbox(label="Cast file", value=DEFAULT_CAST_PATH,
                               info="Shared character-record file (YAML subset).")
        cast_seed = gr.Number(label="Cast seed (-1 = use generation seed)", value=-1,
                              precision=0,
                              info="Controls random() draws. -1 follows the generation seed "
                                   "(42 when the generation seed is random).")
        return [cast_path, cast_seed]

    def run(self, p, cast_path, cast_seed):
        expander = _load_expander()
        with open(cast_path, encoding="utf-8-sig") as f:
            cast = expander.load_cast(f.read())
        if cast_seed is None:
            cast_seed = -1
        seed = int(cast_seed)
        if seed < 0:
            gen_seed = getattr(p, "seed", -1)
            if gen_seed is None:
                gen_seed = -1
            seed = int(gen_seed) if int(gen_seed) >= 0 else 42
        original = p.prompt
        try:
            if isinstance(original, list):
                p.prompt = [expander.expand(t, cast, seed=seed) for t in original]
            else:
                p.prompt = expander.expand(original, cast, seed=seed)
            return process_images(p)
        finally:
            # Neo reuses the processing object across img2img batch inputs;
            # restoring the original prompt keeps the next input from being
            # expanded a second time (its directives are already gone).
            p.prompt = original
