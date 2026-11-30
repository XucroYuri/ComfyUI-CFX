"""Ensure shipped native blueprints keep their portable canvas boundaries."""

import json
from pathlib import Path

import pytest

SUBGRAPHS = Path(__file__).resolve().parents[1] / "subgraphs"


@pytest.mark.parametrize(
    "name,classes,inputs,outputs",
    [
        (
            "Image Resolution Cap",
            {"ComfyMathExpression", "GetImageSize", "ImageScale", "PrimitiveBoolean", "PrimitiveInt"},
            {"image", "resolution_cap", "downscale_method", "cap_longest_side"},
            1,
        ),
        (
            "SDXL Recommended Image Size",
            {"ComfyMathExpression", "CustomCombo"},
            {"choice", "choice_1"},
            2,
        ),
        (
            "CFX Join Nonempty Text",
            {"ComfyAndNode", "ComfySwitchNode", "PrimitiveString", "PrimitiveStringMultiline", "StringConcatenate"},
            {"text1", "text2", "text3", "text4", "text5", "separator"},
            1,
        ),
    ],
)
def test_shipped_native_blueprint(name, classes, inputs, outputs):
    graph = json.loads((SUBGRAPHS / f"{name}.json").read_text(encoding="utf-8"))
    assert len(graph["nodes"]) == 1
    assert len(graph["definitions"]["subgraphs"]) == 1
    definition = graph["definitions"]["subgraphs"][0]
    wrapper = graph["nodes"][0]
    assert wrapper["type"] == definition["id"]
    assert {node["type"] for node in definition["nodes"]} == classes
    assert {slot["name"] for slot in wrapper["inputs"]} == inputs
    assert len(wrapper["outputs"]) == outputs
    assert not graph.get("links")
    assert all(slot.get("link") is None for slot in wrapper["inputs"])
