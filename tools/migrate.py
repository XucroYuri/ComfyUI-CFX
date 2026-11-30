"""Migration tool: rewrite old node ids in a workflow JSON to cfx node ids."""

import argparse
import json
import sys
from copy import deepcopy

# The input names, widget order and output slots match on these replacements.
COMPATIBLE_MAPPING = {
    "ConstrainImage|pysssss": "comfyui_flow_constrain_image_list",
    "FindPerfectResolution": "comfyui_resolve_fit_resolution",
    "ImageDetailContrast": "comfyui_filter_adjust_detail_contrast",
    "If ANY execute A else B": "comfyui_primitives_select_value",
}

# Also list historical, approximate mappings for users who rewire the result manually.
MAPPING = {
    **COMPATIBLE_MAPPING,
    # primitives
    "Image Resize": "comfyui_primitives_image_resize",
    "ImageResize+": "comfyui_primitives_image_resize",
    "Image Crop Location": "comfyui_primitives_image_crop",
    "ImageCrop+": "comfyui_primitives_image_crop",
    "Image Stitch": "comfyui_primitives_image_stitch",
    "Image Input Switch": "comfyui_primitives_switch",
    "Text Concatenate": "comfyui_primitives_text",
    "MathExpression|pysssss": "comfyui_primitives_math",
    "SimpleMath+": "comfyui_primitives_math",
    "ImageBatchToImageList": "comfyui_primitives_image_split",
    "ImageBatchMultiple+": "comfyui_primitives_image_batch",
    "SDXLEmptyLatentSizePicker+": "comfyui_primitives_resolution",
    "MaskFix+": "comfyui_primitives_mask_ops",
    # flow
    "ShowText|pysssss": "comfyui_flow_show_text",
    "StringFunction|pysssss": "comfyui_flow_string_function",
    "LoadText|pysssss": "comfyui_flow_load_text",
    "SaveText|pysssss": "comfyui_flow_save_text",
    # vision
    "WD14Tagger|pysssss": "comfyui_vision_wd14_tagger",
    "Florence2Run": "comfyui_vision_florence2_run",
    "BLIP Model Loader": "comfyui_vision_blip_caption",
    "BLIP Analyze Image": "comfyui_vision_blip_caption",
}

# Nodes that the new libraries intentionally do not replace.
DEPRECATED = {
    "AILab_Florence2": "use comfyui_vision_florence2_run (rmbg's copy is GPL and duplicated)",
    "Qwen3VLCaptionBridge": "use the built-in TextGenerateV2 with a compatible CLIP encoder",
}


def migrate_workflow(workflow: dict, *, compatible_only: bool = False):
    """Return ``(migrated_workflow, report)``; input is not mutated."""
    report = {"mapped": {}, "deprecated": {}, "unknown": {}}
    migrated = deepcopy(workflow)
    mapping = COMPATIBLE_MAPPING if compatible_only else MAPPING

    for graph in (migrated, migrated.get("workflow")):
        if isinstance(graph, dict):
            for node in _canvas_nodes(graph):
                _migrate_node(node, report, mapping)

    for prompt in (migrated, migrated.get("prompt")):
        if isinstance(prompt, dict):
            for value in prompt.values():
                if isinstance(value, dict) and isinstance(value.get("class_type"), str):
                    new_type = _resolve(value["class_type"], report, mapping)
                    if new_type:
                        value["class_type"] = new_type

    return migrated, report


def _canvas_nodes(graph: dict):
    for node in graph.get("nodes") or []:
        if isinstance(node, dict):
            yield node
    for definition in (graph.get("definitions") or {}).get("subgraphs") or []:
        if isinstance(definition, dict):
            yield from _canvas_nodes(definition)
    groups = (graph.get("extra") or {}).get("groupNodes") or {}
    if isinstance(groups, dict):
        for group in groups.values():
            if isinstance(group, dict):
                yield from _canvas_nodes(group)


def _migrate_node(node: dict, report: dict, mapping: dict) -> None:
    class_type = node.get("type") or node.get("class_type")
    if not isinstance(class_type, str):
        return
    new_type = _resolve(class_type, report, mapping)
    if not new_type:
        return
    if "type" in node:
        node["type"] = new_type
    if "class_type" in node:
        node["class_type"] = new_type
    if class_type in COMPATIBLE_MAPPING:
        props = node.get("properties")
        if isinstance(props, dict):
            props.pop("cnr_id", None)
            props.pop("ver", None)
            props["aux_id"] = "XucroYuri/ComfyUI-CFX"


def _resolve(class_type: str, report: dict, mapping: dict):
    if class_type in mapping:
        report["mapped"][class_type] = mapping[class_type]
        return mapping[class_type]

    if class_type in DEPRECATED:
        report["deprecated"][class_type] = DEPRECATED[class_type]
        return None
    report["unknown"].setdefault(class_type, 0)
    report["unknown"][class_type] += 1
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Migrate old ComfyUI nodes to cfx node ids")
    parser.add_argument("workflow", help="workflow JSON path")
    parser.add_argument("-o", "--output", help="write migrated workflow here")
    parser.add_argument("--compatible-only", action="store_true", help="apply only mappings that preserve sockets and widgets")
    args = parser.parse_args(argv)

    with open(args.workflow, encoding="utf-8") as handle:
        workflow = json.load(handle)

    migrated, report = migrate_workflow(workflow, compatible_only=args.compatible_only)
    print("mapped:", json.dumps(report["mapped"], indent=2, ensure_ascii=False))
    print("deprecated:", json.dumps(report["deprecated"], indent=2, ensure_ascii=False))
    print("unmapped node types:", json.dumps(report["unknown"], indent=2, ensure_ascii=False))
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(migrated, handle, indent=2, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
