import asyncio
import importlib.util
import json
import math
from pathlib import Path

import pytest
import torch

# The Primitives registry also imports ComfyUI image operations. Load this pure module
# on its own so the contract and behavior tests also run in the ComfyUI-free CI job.
source = Path(__file__).resolve().parents[1] / "comfyui_cfx/packages/primitives/nodes/logic.py"
spec = importlib.util.spec_from_file_location("comfyui_cfx.packages.primitives.nodes.logic", source)
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)
NODE_CLASS_MAPPINGS = logic.NODE_CLASS_MAPPINGS

INT = "comfyui_primitives_emit_int"
FLOAT = "comfyui_primitives_emit_float"
COMPARE = "comfyui_primitives_compare_values"
SELECT = "comfyui_primitives_select_value"
PRINT = "comfyui_primitives_print_value"
OPERATIONS = ["a == b", "a != b", "a < b", "a > b", "a <= b", "a >= b"]


def run(node_id, *args):
    node = NODE_CLASS_MAPPINGS[node_id]()
    return getattr(node, node.FUNCTION)(*args)


@pytest.mark.parametrize(("node_id", "inputs", "outputs", "names"), [
    (INT, {"value": ["INT", {"default": 0}]}, ["INT"], ["INT"]),
    (FLOAT, {"value": ["FLOAT", {"default": 0, "step": 0.01}]}, ["FLOAT"], ["FLOAT"]),
    (COMPARE, {
        "a": ["*", {"default": 0}], "b": ["*", {"default": 0}],
        "comparison": [OPERATIONS, {"default": "a == b"}],
    }, ["BOOLEAN"], ["B"]),
    (SELECT, {"ANY": ["*"], "IF_TRUE": ["*"], "IF_FALSE": ["*"]}, ["*"], ["?"]),
    (PRINT, {"ANY": ["{}"]}, [], []),
])
def test_public_ports_and_widget_options(node_id, inputs, outputs, names):
    node = NODE_CLASS_MAPPINGS[node_id]
    # Compare the JSON the frontend receives. Python wildcard equality hides type mistakes.
    schema = json.loads(json.dumps(node.INPUT_TYPES()))
    assert schema == {"required": inputs}
    assert list(schema["required"]) == list(inputs)
    assert json.loads(json.dumps(node.RETURN_TYPES)) == outputs
    assert json.loads(json.dumps(getattr(node, "RETURN_NAMES", node.RETURN_TYPES))) == names
    assert getattr(node, "OUTPUT_NODE", False) == (node_id == PRINT)


@pytest.mark.parametrize(("node_id", "value"), [
    (INT, 0), (INT, -11), (INT, 2**100),
    (FLOAT, 0.55), (FLOAT, -0.0), (FLOAT, 1.23456789), (FLOAT, 1e100),
])
def test_numeric_value_passes_through(node_id, value):
    assert run(node_id, value)[0] is value


@pytest.mark.parametrize(("a", "b", "results"), [
    (1, 2, [False, True, True, False, True, False]),
    (2, 2.0, [True, False, False, False, True, True]),
    ("9", "12", [False, True, False, True, False, True]),
    (math.nan, math.nan, [False, True, False, False, False, False]),
])
def test_comparison_uses_python_operators(a, b, results):
    for op, expected in zip(OPERATIONS, results):
        assert run(COMPARE, a, b, op)[0] is expected


def test_comparison_supports_objects_and_preserves_errors():
    assert run(COMPARE, {"x": [1]}, {"x": [1]}, "a == b") == (True,)
    with pytest.raises(TypeError):
        run(COMPARE, "1", 1, "a < b")
    with pytest.raises(KeyError):
        run(COMPARE, 1, 1, "==")


def test_tensor_comparison_result_and_ambiguous_condition():
    value, = run(COMPARE, torch.tensor([1, 3]), 2, "a > b")
    assert torch.equal(value, torch.tensor([False, True]))
    with pytest.raises(RuntimeError, match="ambiguous"):
        run(SELECT, value, "yes", "no")
    assert run(SELECT, torch.tensor(0), "yes", "no") == ("no",)


@pytest.mark.parametrize(("condition", "truthy"), [
    (None, False), (0.0, False), ([], False), ({}, False), ("", False),
    ("False", True), (-1, True), ([False], True), (math.nan, True),
])
def test_selection_returns_branch_by_identity(condition, truthy):
    a, b = {"samples": object()}, []
    assert run(SELECT, condition, a, b)[0] is (a if truthy else b)


def test_connected_none_can_be_selected():
    assert run(SELECT, True, None, "unused") == (None,)
    assert run(SELECT, False, "unused", None) == (None,)


@pytest.mark.parametrize(("value", "written"), [
    ("  第一行\n第二行  ", "  第一行\n第二行  \n"), ({"猫": 1}, "{'猫': 1}\n"), (None, "None\n"),
])
def test_print_writes_exactly_once_without_ui(value, written, capsys):
    assert run(PRINT, value) == {}
    assert capsys.readouterr() == (written, "")


@pytest.fixture
def validate(monkeypatch):
    pytest.importorskip("comfy.utils")
    from comfy.cli_args import args

    # Import the ComfyUI executor on CPU-only test machines as well as GPU hosts.
    monkeypatch.setattr(args, "cpu", True)
    import execution
    import nodes

    from comfyui_cfx.packages.primitives import NODE_CLASS_MAPPINGS as registered

    for node_id in (INT, FLOAT, COMPARE, SELECT, PRINT):
        monkeypatch.setitem(nodes.NODE_CLASS_MAPPINGS, node_id, registered[node_id])

    def validate_node(prompt, node_id):
        valid, errors, _ = asyncio.run(execution.validate_inputs("logic-compat", prompt, node_id, {}))
        return valid, [error["type"] for error in errors]

    return validate_node


@pytest.mark.parametrize(("node_id", "raw", "expected"), [
    (FLOAT, "0.55", 0.55), (FLOAT, "1.00", 1.0), (INT, str(2**80), 2**80), (FLOAT, "1e100", 1e100),
])
def test_comfy_validates_saved_numeric_values_and_typed_links(validate, node_id, raw, expected):
    prompt = {
        "1": {"class_type": node_id, "inputs": {"value": raw}},
        "2": {"class_type": COMPARE, "inputs": {"a": ["1", 0], "b": ["1", 0], "comparison": "a == b"}},
        "3": {"class_type": SELECT, "inputs": {"ANY": ["2", 0], "IF_TRUE": ["1", 0], "IF_FALSE": ["2", 0]}},
        "4": {"class_type": PRINT, "inputs": {"ANY": ["3", 0]}},
        "5": {"class_type": PRINT, "inputs": {"ANY": ["1", 0]}},
    }
    assert validate(prompt, "4") == (True, [])
    assert validate(prompt, "5") == (True, [])
    value = prompt["1"]["inputs"]["value"]
    assert type(value) is type(expected)
    assert run(node_id, value) == (expected,)


@pytest.mark.parametrize(("inputs", "error"), [
    ({"ANY": "text"}, "invalid_input_type"), ({"ANY": 0}, "value_not_in_list"), ({}, "required_input_missing"),
])
def test_legacy_wildcard_expects_a_link_in_prompt(validate, inputs, error):
    assert validate({"1": {"class_type": PRINT, "inputs": inputs}}, "1") == (False, [error])


@pytest.mark.parametrize(("cls_name", "node_id", "socket", "default", "value"), [
    ("Boolean", "PrimitiveBoolean", "BOOLEAN", False, True),
    ("String", "PrimitiveString", "STRING", "", "  中文\n{a|b}  "),
])
def test_official_single_widget_replacements(cls_name, node_id, socket, default, value):
    primitives = pytest.importorskip("comfy_extras.nodes_primitive")
    node = getattr(primitives, cls_name)
    info = node.GET_NODE_INFO_V1()
    assert info["name"] == node_id
    required = info["input"]["required"]
    assert list(required) == ["value"]
    input_type, options = required["value"]
    assert input_type == socket
    assert options.get("default", default) == default
    assert not any(options.get(key) for key in ("multiline", "dynamicPrompts", "control_after_generate"))
    assert list(info["output"]) == list(info["output_name"]) == [socket]
    assert node.execute(value).result == (value,)


def test_comfy_schedules_both_connected_branches(validate):
    from comfy_execution.graph import DynamicPrompt, TopologicalSort

    prompt = {
        "1": {"class_type": INT, "inputs": {"value": 0}},
        "2": {"class_type": INT, "inputs": {"value": 1}},
        "3": {"class_type": FLOAT, "inputs": {"value": 0.55}},
        "4": {"class_type": SELECT, "inputs": {"ANY": ["1", 0], "IF_TRUE": ["2", 0], "IF_FALSE": ["3", 0]}},
    }
    assert validate(prompt, "4") == (True, [])
    plan = TopologicalSort(DynamicPrompt(prompt))
    plan.add_node("4")
    assert set(plan.get_ready_nodes()) == {"1", "2", "3"}
