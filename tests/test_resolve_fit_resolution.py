"""Pixel and socket contracts for Fit Resolution, runnable without ComfyUI or the legacy plugin."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest
from PIL import Image

torch = pytest.importorskip("torch")

# The Resolve registry also imports the model upscaler, which requires ComfyUI.
path = Path(__file__).resolve().parents[1] / "comfyui_cfx/packages/resolve/nodes/fit_resolution.py"
spec = importlib.util.spec_from_file_location("fit_resolution", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
node_id = "comfyui_resolve_fit_resolution"
node = module.NODE_CLASS_MAPPINGS[node_id]()


def tensor(pixels):
    return torch.from_numpy(np.asarray(pixels, dtype=np.float32) / 255.0)


def pattern(*shape):
    return ((np.arange(np.prod(shape)) * 37) % 256).astype(np.uint8).reshape(shape)


def test_socket_and_widget_contract():
    inputs = node.INPUT_TYPES()
    size = ("INT", {"default": 0, "min": 0, "max": 8192, "step": 1})
    assert list(inputs["required"].items()) == [
        ("image", ("IMAGE",)), ("desired_width", size), ("desired_height", size),
        ("divisible_by", ("INT", {"default": 16, "min": 1, "max": 128, "step": 1})),
    ]
    assert list(inputs["optional"].items()) == [
        ("mask", ("MASK",)), ("upscale", ("BOOLEAN", {"default": False})),
        ("upscale_method", (["lanczos", "bilinear", "bicubic", "nearest"], {"default": "lanczos"})),
        ("small_image_mode", (["none", "crop", "pad"], {"default": "none"})),
        ("pad_color", ("STRING", {"default": "#000000"})),
    ]
    assert inputs["hidden"] == {"unique_id": "UNIQUE_ID"}
    assert node.RETURN_NAMES == ("width", "height", "IMAGE", "mask_output", "resolution_info")
    assert node.RETURN_TYPES == ("INT", "INT", "IMAGE", "MASK", "STRING")
    assert node.FUNCTION == "calculate"
    assert node.CATEGORY == "ComfyUI-Resolve/Scale"
    assert module.NODE_DISPLAY_NAME_MAPPINGS[node_id] == "ComfyUI-Resolve · Fit Resolution"


@pytest.mark.parametrize(("desired", "expected"), [((0, 9), (15, 9)), ((15, 0), (15, 9)), ((1, 0), (1, 1))])
def test_derive_missing_dimension_and_minimum(desired, expected):
    width, height, image, mask, _ = node.calculate(torch.ones(1, 3, 5, 3), *desired, 1, upscale=True)
    assert type(width) is int and type(height) is int
    assert (width, height) == expected
    assert image.shape == (1, height, width, 3)
    assert mask is None


def test_both_dimensions_zero_and_unsupported_image_shape():
    with pytest.raises(ValueError, match="desired_width et desired_height"):
        node.calculate(torch.ones(1, 3, 5, 3), 0, 0, 16)
    with pytest.raises(ValueError):
        node.calculate(torch.ones(3, 5, 3), 4, 4, 1)
    with pytest.raises(TypeError):
        node.calculate(torch.ones(1, 3, 5, 1), 4, 4, 1)


def test_no_upscale_quantizes_both_batches_but_reports_target():
    # 10/4 and 6/4 are ties. One target edge grows and the other shrinks.
    source = torch.tensor([0.5, -0.25, 1.25], dtype=torch.float64).expand(2, 6, 10, 3)
    mask = torch.full((3, 2, 7), 0.5, dtype=torch.float64)
    width, height, out, mask_out, info = node.calculate(source, 10, 6, 4, mask)
    assert (width, height, info) == (8, 8, "8x8 | 0.00MB | 64 pixels")
    assert out.dtype == mask_out.dtype == torch.float32
    assert torch.equal(out, tensor([127, 193, 62]).expand(2, 6, 10, 3))
    assert torch.equal(mask_out, tensor([127]).expand(3, 2, 7))


@pytest.mark.parametrize("method", ["lanczos", "bilinear", "bicubic", "nearest"])
def test_downscale_applies_selected_filter_to_rgba_and_mask(method):
    rgba = pattern(2, 6, 6, 4)
    mask = pattern(1, 8, 9)
    _, _, image, mask_out, _ = node.calculate(tensor(rgba), 4, 4, 1, tensor(mask), upscale_method=method, small_image_mode="pad")
    resampling = Image.Resampling[method.upper()]
    expected = [tensor(Image.fromarray(frame).resize((4, 4), resampling)) for frame in rgba]
    assert torch.equal(image, torch.stack(expected))
    assert torch.equal(mask_out[0], tensor(Image.fromarray(mask[0]).resize((4, 4), resampling)))


def test_crop_uses_each_frames_aspect_and_floors_odd_offsets():
    rgb = pattern(3, 5, 3)
    mask = pattern(5, 3)
    _, _, image, mask_out, _ = node.calculate(tensor(rgb)[None], 4, 4, 8, tensor(mask)[None], True, "bicubic", "crop")
    bicubic = Image.Resampling.BICUBIC
    expected_image = Image.fromarray(rgb).resize((13, 8), bicubic).crop((2, 0, 10, 8))
    expected_mask = Image.fromarray(mask).resize((8, 13), bicubic).crop((0, 2, 8, 10))
    assert torch.equal(image, tensor(expected_image)[None])
    assert torch.equal(mask_out, tensor(expected_mask)[None])


def test_pad_centers_rgb_and_uses_nearest_for_the_mask_thumbnail():
    rgba = pattern(3, 5, 4)
    rgba[..., 3] = 0
    mask = pattern(2, 16)
    _, _, image, mask_out, _ = node.calculate(tensor(rgba)[None], 4, 4, 8, tensor(mask)[None], True, "bilinear", "pad", "##1A2b3C")
    canvas = np.full((8, 8, 3), [26, 43, 60], dtype=np.uint8)
    canvas[2:5, 1:6] = rgba[..., :3]
    expected_mask = np.zeros((8, 8), dtype=np.uint8)
    expected_mask[3] = mask[1, 1::2]
    assert torch.equal(image, tensor(canvas)[None])
    assert torch.equal(mask_out, tensor(expected_mask)[None])


def test_pad_color_parsed_only_for_image_padding():
    image = torch.ones(1, 2, 2, 3)
    _, _, padded, _, _ = node.calculate(image, 4, 4, 1, upscale=True, small_image_mode="pad", pad_color="red")
    assert padded[0, 0, 0].tolist() == [0.0, 0.0, 0.0]
    with pytest.raises(ValueError):
        node.calculate(image, 4, 4, 1, upscale=True, small_image_mode="pad", pad_color="gggggg")
    _, _, _, mask, _ = node.calculate(image, 2, 2, 1, torch.ones(1, 1, 1), small_image_mode="pad", pad_color="gggggg")
    assert mask.tolist() == [[[1.0, 0.0], [0.0, 0.0]]]


def test_progress_reports_actual_image_memory_and_failure_preserves_results(monkeypatch):
    send = Mock()
    server = SimpleNamespace(PromptServer=SimpleNamespace(instance=SimpleNamespace(send_progress_text=send)))
    monkeypatch.setitem(sys.modules, "server", server)
    image = torch.full((2, 16, 32, 4), 0.5)
    baseline = node.calculate(image, 256, 128, 1)
    send.assert_not_called()
    result = node.calculate(image, 256, 128, 1, unique_id="41")
    assert result[4] == "256x128 | 0.09MB | 32,768 pixels"
    send.assert_called_once_with("<tr><td>Output: </td><td><b>256</b> x <b>128</b> | 0.02MB | 32,768 pixels</td></tr>", "41")
    send.side_effect = RuntimeError("disconnected")
    offline = node.calculate(image, 256, 128, 1, unique_id="42")
    assert offline[:2] == baseline[:2] and offline[3:] == baseline[3:]
    assert torch.equal(offline[2], baseline[2])
