from tools import migrate


def test_maps_type_in_nodes_list():
    workflow = {"nodes": [{"type": "Image Resize", "id": 1}]}
    migrated, report = migrate.migrate_workflow(workflow)
    assert migrated["nodes"][0]["type"] == "comfyui_primitives_image_resize"
    assert report["mapped"]["Image Resize"] == "comfyui_primitives_image_resize"


def test_maps_class_type_in_api_prompt():
    workflow = {"prompt": {"1": {"class_type": "StringFunction|pysssss", "inputs": {}}}}
    migrated, report = migrate.migrate_workflow(workflow)
    assert migrated["prompt"]["1"]["class_type"] == "comfyui_flow_string_function"


def test_deprecated_nodes_reported_but_unchanged():
    workflow = {"nodes": [{"type": "Qwen3VLCaptionBridge"}]}
    migrated, report = migrate.migrate_workflow(workflow)
    assert "Qwen3VLCaptionBridge" in report["deprecated"]
    assert migrated["nodes"][0]["type"] == "Qwen3VLCaptionBridge"


def test_unknown_nodes_counted():
    workflow = {"nodes": [{"type": "KSampler"}, {"type": "KSampler"}]}
    _, report = migrate.migrate_workflow(workflow)
    assert report["unknown"]["KSampler"] == 2


def test_input_workflow_is_not_mutated():
    workflow = {"nodes": [{"type": "Image Resize"}]}
    migrate.migrate_workflow(workflow)
    assert workflow["nodes"][0]["type"] == "Image Resize"


def test_compatible_mapping_preserves_nested_canvas_and_api_inputs():
    old_type = "ConstrainImage|pysssss"
    new_type = "comfyui_flow_constrain_image_list"
    node = {
        "id": 4,
        "type": old_type,
        "properties": {"Node name for S&R": old_type, "cnr_id": "old", "ver": "0.1"},
        "widgets_values": [512, 512, 0, 0, "no"],
    }
    workflow = {
        "workflow": {
            "nodes": [{"type": "Image Resize", "id": 1}],
            "definitions": {"subgraphs": [{"nodes": [node]}]},
            "extra": {"groupNodes": {"example": {"nodes": [node]}}},
        },
        "prompt": {"4": {"class_type": old_type, "inputs": {"images": ["3", 0]}}},
    }

    migrated, report = migrate.migrate_workflow(workflow, compatible_only=True)
    graph = migrated["workflow"]
    migrated_node = graph["definitions"]["subgraphs"][0]["nodes"][0]
    assert migrated_node == graph["extra"]["groupNodes"]["example"]["nodes"][0]
    assert migrated_node["type"] == new_type
    assert migrated_node["properties"] == {"Node name for S&R": old_type, "aux_id": "XucroYuri/ComfyUI-CFX"}
    assert migrated_node["widgets_values"] == node["widgets_values"]
    assert graph["nodes"][0]["type"] == "Image Resize"
    assert migrated["prompt"]["4"] == {"class_type": new_type, "inputs": {"images": ["3", 0]}}
    assert report["mapped"] == {old_type: new_type}


def test_compatible_mapping_supports_bare_api_prompts():
    prompt = {"7": {"class_type": "FindPerfectResolution", "inputs": {"image": ["4", 0]}}}
    migrated, _ = migrate.migrate_workflow(prompt, compatible_only=True)
    assert migrated["7"] == {"class_type": "comfyui_resolve_fit_resolution", "inputs": {"image": ["4", 0]}}
