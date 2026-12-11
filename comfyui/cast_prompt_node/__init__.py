"""Cast Expand - ComfyUI custom node.

Expands character-record substitution templates (see cast_expand.py) into a
plain prompt string. The cast file is a shared YAML-subset file also used by
the Forge Neo script of the Cast Expand project.
"""
import hashlib
import os

from .cast_expand import load_cast, expand

_DEFAULT_CAST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cast.yaml")


class CastExpand:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "template": ("STRING", {"multiline": True, "default": ""}),
                "cast_path": ("STRING", {"default": _DEFAULT_CAST}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFFFF}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "run"
    CATEGORY = "prompt"

    @classmethod
    def IS_CHANGED(cls, template, cast_path, seed):
        # The cast file's contents are an input too: hash them so editing the
        # file at the same path invalidates ComfyUI's cached output. Anything
        # unavailable (missing file, or a linked input ComfyUI has not
        # resolved to a path) returns NaN, which never equals itself and
        # forces a re-run; run() then raises the proper error if warranted.
        if not isinstance(cast_path, str) or not cast_path:
            return float("nan")
        try:
            with open(cast_path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
        except (OSError, TypeError, ValueError):
            return float("nan")
        return (digest, template, seed)

    def run(self, template, cast_path, seed):
        if not os.path.isfile(cast_path):
            raise FileNotFoundError(f"cast file not found: {cast_path}")
        with open(cast_path, encoding="utf-8-sig") as f:
            cast = load_cast(f.read())
        # Expansion errors (unknown id, bad @if, ...) propagate so ComfyUI
        # surfaces them instead of silently generating from a raw template.
        return (expand(template, cast, int(seed)),)


NODE_CLASS_MAPPINGS = {"CastExpand": CastExpand}
NODE_DISPLAY_NAME_MAPPINGS = {"CastExpand": "Cast Expand"}
