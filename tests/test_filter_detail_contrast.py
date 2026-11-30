import math
import sys
from types import ModuleType
from unittest.mock import Mock

import pytest
import torch

from comfyui_cfx.packages.filter import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
from comfyui_cfx.packages.filter.nodes import adjust_detail_contrast

NODE_ID = "comfyui_filter_adjust_detail_contrast"
node = adjust_detail_contrast.CFXAdjustDetailContrast()


@pytest.fixture
def compute_device(monkeypatch):
    module = ModuleType("comfyui_cfx.core.device")
    module.compute_device = Mock(return_value=torch.device("cpu"))
    monkeypatch.setitem(sys.modules, module.__name__, module)
    return module.compute_device


def test_registration_and_workflow_contract():
    assert NODE_CLASS_MAPPINGS[NODE_ID] is type(node)
    assert NODE_DISPLAY_NAME_MAPPINGS[NODE_ID] == "ComfyUI-Filter · Adjust Detail Contrast"
    assert node.CATEGORY == "ComfyUI-Filter/Image"
    assert node.FUNCTION == "apply"
    assert node.RETURN_TYPES == ("IMAGE",)
    inputs = node.INPUT_TYPES()
    assert list(inputs) == ["required"]
    required = inputs["required"]
    assert list(required) == ["image", "detail_contrast", "blur_radius", "blur_sigma", "temporal_mode", "chunk_size"]
    assert required["image"] == ("IMAGE",)
    assert required["temporal_mode"][0] == ["per_frame", "temporal_smooth"]
    for name, kind, values in (
        ("detail_contrast", "FLOAT", (0.0, -1.0, 2.0, 0.01)),
        ("blur_radius", "INT", (24, 1, 256, 1)),
        ("blur_sigma", "FLOAT", (8.0, 0.1, 128.0, 0.1)),
        ("chunk_size", "INT", (8, 1, 1024, 1)),
    ):
        input_kind, options = required[name]
        assert input_kind == kind
        assert tuple(options[key] for key in ("default", "min", "max", "step")) == values


def test_zero_contrast_returns_same_tensor_without_device_selection(compute_device):
    image = torch.linspace(0.0, 1.0, 24).reshape(1, 2, 4, 3).transpose(1, 2)
    (result,) = node.apply(image, 0.0, 24, 8.0, "temporal_smooth", 1)
    assert result is image
    compute_device.assert_not_called()


@pytest.mark.parametrize("radius,sigma", [(1, 0.7), (24, 8.0)])
@pytest.mark.parametrize("contrast", [-1.0, -0.25, 0.4, 2.0])
def test_replicated_edges_and_signed_contrast(compute_device, radius, sigma, contrast):
    image = torch.tensor([0.1, 0.9], dtype=torch.float64).reshape(1, 1, 2, 1)
    half_kernel_sum = sum(math.exp(-(offset**2) / (2 * sigma**2)) for offset in range(1, radius + 1))
    neighbor_weight = half_kernel_sum / (1 + 2 * half_kernel_sum)
    base = image * (1 - neighbor_weight) + image.flip(2) * neighbor_weight
    expected = (image + contrast * (image - base)).clamp(0.0, 1.0)

    (result,) = node.apply(image, contrast, radius, sigma, "per_frame", 1)

    torch.testing.assert_close(result, expected)
    compute_device.assert_called_once_with()


@pytest.mark.parametrize("chunk_size", [1, 2, 3, 8])
@pytest.mark.parametrize("mode", ["per_frame", "temporal_smooth"])
def test_temporal_order_and_chunk_boundaries(compute_device, chunk_size, mode):
    values = [0.0, 1.0, 0.0, 0.5, 0.25]
    image = torch.tensor(values).reshape(-1, 1, 1, 1).expand(-1, 2, 3, 3)
    if mode == "temporal_smooth":
        values = [0.25, 0.5, 0.375, 0.3125, 0.3125]
    expected = torch.tensor(values).reshape(-1, 1, 1, 1).expand_as(image)

    (result,) = node.apply(image, -1.0, 4, 2.0, mode, chunk_size)

    torch.testing.assert_close(result, expected)


@pytest.mark.parametrize("mode,batch_sizes", [("per_frame", [2, 2, 1]), ("temporal_smooth", [3, 4, 2])])
def test_processes_bounded_chunks_with_only_required_neighbors(compute_device, monkeypatch, mode, batch_sizes):
    image = torch.linspace(0.0, 1.0, 60).reshape(5, 2, 2, 3)
    blur = Mock(wraps=adjust_detail_contrast._gaussian_blur)
    monkeypatch.setattr(adjust_detail_contrast, "_gaussian_blur", blur)

    node.apply(image, 0.5, 2, 1.0, mode, 2)

    assert [call.args[0].shape[0] for call in blur.call_args_list] == batch_sizes


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA unavailable")
def test_cuda_compute_retains_input_device_dtype_and_values(compute_device, monkeypatch):
    image = torch.linspace(0.0, 1.0, 3 * 4 * 7 * 4, dtype=torch.float64).reshape(3, 4, 7, 4)
    (expected,) = node.apply(image, 0.8, 3, 1.4, "temporal_smooth", 2)
    compute_device.return_value = torch.device("cuda:0")
    blur = Mock(wraps=adjust_detail_contrast._gaussian_blur)
    monkeypatch.setattr(adjust_detail_contrast, "_gaussian_blur", blur)

    (result,) = node.apply(image, 0.8, 3, 1.4, "temporal_smooth", 2)

    assert [call.args[0].device for call in blur.call_args_list] == [torch.device("cuda:0")] * 2
    assert result.device == image.device
    torch.testing.assert_close(result, expected)
