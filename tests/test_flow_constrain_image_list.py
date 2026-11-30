import importlib.util
from itertools import product
from pathlib import Path

import numpy as np
import pytest
import torch
from PIL import Image

comfy_utils = pytest.importorskip("comfy.utils")

from comfyui_cfx.packages import flow

NODE_ID = "comfyui_flow_constrain_image_list"
node = flow.NODE_CLASS_MAPPINGS[NODE_ID]()


def test_registered_workflow_contract():
    required = node.INPUT_TYPES()["required"]
    assert list(required.items()) == [
        ("images", ("IMAGE",)),
        ("max_width", ("INT", {"default": 1024, "min": 0})),
        ("max_height", ("INT", {"default": 1024, "min": 0})),
        ("min_width", ("INT", {"default": 0, "min": 0})),
        ("min_height", ("INT", {"default": 0, "min": 0})),
        ("crop_if_required", (["yes", "no"], {"default": "no"})),
    ]
    assert node.RETURN_TYPES == ("IMAGE",)
    assert node.OUTPUT_IS_LIST == (True,)
    assert not getattr(node, "INPUT_IS_LIST", False)
    assert node.FUNCTION == "constrain_image"
    assert flow.NODE_DISPLAY_NAME_MAPPINGS[NODE_ID] == "ComfyUI-Flow · Constrain Image List"
    assert flow.NODE_CLASS_MAPPINGS["comfyui_flow_constrain_image"].RETURN_TYPES == ("IMAGE", "INT", "INT")


@pytest.mark.parametrize("dtype, level", [(torch.float16, 1), (torch.float32, 1), (torch.float64, 0)])
def test_same_size_quantizes_in_source_dtype_and_emits_ordered_rgb_frames(dtype, level):
    below_one_level = np.nextafter(1.0 / 255.0, 0.0)
    images = torch.tensor([
        [[[below_one_level, 0.5, 1.5, 0], [-0.5, 0.999, 0, 1]]],
        [[[1, 0, 0.5, 0], [0.25, 0.75, 1, 0.5]]],
    ], dtype=dtype)
    expected = np.array([[[[level, 127, 255], [0, 254, 0]]], [[[255, 0, 127], [63, 191, 255]]]], np.float32) / 255.0
    result = node.constrain_image(images, 2, 1, 0, 0, "no")
    assert isinstance(result, tuple) and len(result) == 1
    frames, = result
    assert isinstance(frames, list) and len(frames) == 2
    for frame, pixels in zip(frames, expected):
        assert frame.shape == (1, 1, 2, 3)
        assert frame.dtype == torch.float32 and frame.device.type == "cpu"
        assert frame.numpy().tobytes() == pixels.tobytes()


@pytest.mark.parametrize("source, limits, crop, resized, box", [
    ((13, 7), (8, 8, 0, 0), "no", (8, 4), None),
    ((13, 7), (8, 8, 0, 0), "yes", (7, 4), None),
    ((7, 13), (8, 8, 0, 0), "yes", (4, 7), None),
    ((7, 3), (4, 5, 0, 5), "yes", (11, 5), (3, 0, 7, 5)),
    ((3, 7), (5, 4, 5, 0), "yes", (5, 11), (0, 3, 5, 7)),
    ((3, 5), (3, 3, 7, 7), "no", (7, 3), None),
    ((3, 5), (3, 3, 7, 7), "yes", (7, 11), (2, 4, 5, 7)),
    ((9, 9), (7, 7, 0, 0), "yes", (6, 7), None),
    ((5, 29), (5, 29, 0, 0), "yes", (4, 28), None),
])
def test_resize_and_crop_pixels(source, limits, crop, resized, box):
    width, height = source
    pixels = np.random.default_rng(37).integers(0, 256, (height, width, 3), dtype=np.uint8)
    images = torch.from_numpy(pixels.astype(np.float32) / 255.0).unsqueeze(0)
    expected = Image.fromarray(pixels).resize(resized, Image.LANCZOS)
    if box:
        expected = expected.crop(box)
    frame = node.constrain_image(images, *limits, crop)[0][0]
    assert frame.shape == (1, expected.height, expected.width, 3)
    assert frame.numpy().tobytes() == (np.asarray(expected, dtype=np.float32) / 255.0).tobytes()


@pytest.mark.parametrize("limits, crop, error", [
    ((5, 0, 0, 0), "no", ZeroDivisionError),
    ((0, 5, 0, 0), "no", ValueError),
    ((0, 5, 0, 0), "yes", ZeroDivisionError),
    ((1, 1, 0, 0), "no", ValueError),
])
def test_zero_and_truncated_dimensions_propagate_errors(limits, crop, error):
    with pytest.raises(error):
        node.constrain_image(torch.zeros(1, 2, 19, 3), *limits, crop)


def test_zero_width_crop_can_return_an_empty_rgb_frame():
    frames, = node.constrain_image(torch.zeros(1, 5, 7, 3), 0, 5, 0, 2, "yes")
    assert len(frames) == 1 and frames[0].shape == (1, 2, 0, 3)


def test_empty_batch():
    assert node.constrain_image(torch.empty(0, 5, 7, 3), 0, 0, 0, 0, "yes") == ([],)


@pytest.fixture(scope="module")
def upstream():
    path = Path(comfy_utils.__file__).resolve().parents[1] / "custom_nodes/comfyui-custom-scripts/py/constrain_image.py"
    if not path.is_file():
        pytest.skip("Optional differential check requires local ComfyUI-Custom-Scripts")
    spec = importlib.util.spec_from_file_location("pysssss_constrain_image", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.NODE_CLASS_MAPPINGS["ConstrainImage|pysssss"]()


@pytest.mark.parametrize("device", [
    "cpu", pytest.param("cuda", marks=pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA unavailable")),
])
def test_bitwise_against_installed_upstream(upstream, device):
    generator = torch.Generator().manual_seed(1117)
    geometries = [
        (15, 7, (8, 8, 0, 0)), (7, 15, (8, 8, 0, 0)), (11, 11, (11, 11, 0, 0)),
        (12, 5, (6, 7, 0, 7)), (5, 12, (7, 6, 7, 0)), (3, 5, (3, 3, 7, 7)), (1, 1, (8, 8, 0, 0)),
    ]
    dtypes = (torch.float16, torch.float32, torch.float64, torch.uint8)
    for (width, height, limits), channels, dtype, crop in product(geometries, (3, 4), dtypes, ("no", "yes")):
        images = torch.rand((3, height, width, channels), generator=generator, dtype=torch.float64) * 1.5 - 0.25
        batch = (images * 128 if dtype == torch.uint8 else images).to(device=device, dtype=dtype)
        expected, = upstream.constrain_image(batch, *limits, crop)
        actual, = node.constrain_image(batch, *limits, crop)
        assert isinstance(actual, list) and len(actual) == len(expected) == len(batch)
        for frame, reference in zip(actual, expected):
            assert frame.shape == reference.shape and frame.shape[0] == 1
            assert frame.dtype == reference.dtype == torch.float32
            assert frame.device == reference.device == torch.device("cpu")
            assert frame.numpy().tobytes() == reference.numpy().tobytes()
