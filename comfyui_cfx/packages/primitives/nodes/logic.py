"""Value, comparison, selection and stdout primitives for legacy logic workflows."""

import operator

from ....core.anytype import AnyType


class _LogicSocket(AnyType):
    # ComfyUI also uses equality to validate literals on the old link-only sockets.
    def __eq__(self, other):
        return True


_ANY = _LogicSocket("*")
_PRINT_INPUT = _LogicSocket("{}")
_COMPARISONS = {
    "a == b": operator.eq,
    "a != b": operator.ne,
    "a < b": operator.lt,
    "a > b": operator.gt,
    "a <= b": operator.le,
    "a >= b": operator.ge,
}


class _NumericValue:
    FUNCTION = "emit"
    CATEGORY = "ComfyUI-Primitives/Math"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"value": (cls.RETURN_TYPES[0], cls.VALUE_OPTIONS.copy())}}

    def emit(self, value):
        return (value,)


class CFXEmitInt(_NumericValue):
    RETURN_NAMES = RETURN_TYPES = ("INT",)
    VALUE_OPTIONS = {"default": 0}


class CFXEmitFloat(_NumericValue):
    RETURN_NAMES = RETURN_TYPES = ("FLOAT",)
    VALUE_OPTIONS = {"default": 0, "step": 0.01}


class CFXCompareValues:
    FUNCTION = "compare"
    CATEGORY = "ComfyUI-Primitives/Logic"
    RETURN_TYPES = ("BOOLEAN",)
    RETURN_NAMES = ("B",)  # The old frontend indexed a string ("BOOLEAN") for slot 0.

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "a": (_ANY, {"default": 0}),
            "b": (_ANY, {"default": 0}),
            "comparison": (list(_COMPARISONS), {"default": "a == b"}),
        }}

    def compare(self, a, b, comparison):
        return (_COMPARISONS[comparison](a, b),)


class CFXSelectValue:
    FUNCTION = "select"
    CATEGORY = "ComfyUI-Primitives/Logic"
    RETURN_TYPES = (_ANY,)
    RETURN_NAMES = ("?",)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"ANY": (_ANY,), "IF_TRUE": (_ANY,), "IF_FALSE": (_ANY,)}}

    def select(self, ANY, IF_TRUE, IF_FALSE):
        return (IF_TRUE if ANY else IF_FALSE,)


class CFXPrintValue:
    FUNCTION = "write"
    CATEGORY = "ComfyUI-Primitives/Logic"
    RETURN_TYPES = ()
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"ANY": (_PRINT_INPUT,)}}

    def write(self, ANY):
        print(ANY)
        return {}


NODE_CLASS_MAPPINGS = {
    "comfyui_primitives_emit_int": CFXEmitInt,
    "comfyui_primitives_emit_float": CFXEmitFloat,
    "comfyui_primitives_compare_values": CFXCompareValues,
    "comfyui_primitives_select_value": CFXSelectValue,
    "comfyui_primitives_print_value": CFXPrintValue,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "comfyui_primitives_emit_int": "ComfyUI-Primitives · Emit Int",
    "comfyui_primitives_emit_float": "ComfyUI-Primitives · Emit Float",
    "comfyui_primitives_compare_values": "ComfyUI-Primitives · Compare Values",
    "comfyui_primitives_select_value": "ComfyUI-Primitives · Select Value",
    "comfyui_primitives_print_value": "ComfyUI-Primitives · Print Value",
}
