"""Adjust local image and video detail contrast."""

# MIT License
#
# Copyright (c) 2026 D3voz
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from importlib import import_module

import torch
import torch.nn.functional as F


def _gaussian_blur(image: torch.Tensor, radius: int, sigma: float) -> torch.Tensor:
    coordinates = torch.arange(-radius, radius + 1, device=image.device, dtype=image.dtype)
    weights = torch.exp(-(coordinates * coordinates) / (2.0 * sigma * sigma))
    weights = weights / weights.sum()
    channels = image.shape[1]
    image = F.pad(image, (radius, radius, 0, 0), mode="replicate")
    image = F.conv2d(image, weights.view(1, 1, 1, -1).expand(channels, 1, 1, -1), groups=channels)
    image = F.pad(image, (0, 0, radius, radius), mode="replicate")
    return F.conv2d(image, weights.view(1, 1, -1, 1).expand(channels, 1, -1, 1), groups=channels)


class CFXAdjustDetailContrast:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "detail_contrast": ("FLOAT", {
                    "default": 0.0, "min": -1.0, "max": 2.0, "step": 0.01,
                    "tooltip": "Negative softens local detail contrast, positive boosts it.",
                }),
                "blur_radius": ("INT", {"default": 24, "min": 1, "max": 256, "step": 1}),
                "blur_sigma": ("FLOAT", {"default": 8.0, "min": 0.1, "max": 128.0, "step": 0.1}),
                "temporal_mode": (["per_frame", "temporal_smooth"], {
                    "tooltip": "temporal_smooth averages the blurred base over neighbouring frames to reduce flicker on video.",
                }),
                "chunk_size": ("INT", {"default": 8, "min": 1, "max": 1024, "step": 1}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "apply"
    CATEGORY = "ComfyUI-Filter/Image"

    def apply(self, image, detail_contrast, blur_radius, blur_sigma, temporal_mode, chunk_size):
        if detail_contrast == 0.0:
            return (image,)

        # Resolve the ComfyUI device at execution so the filter registry can load without ComfyUI.
        device = import_module("....core.device", __package__).compute_device()
        temporal = temporal_mode == "temporal_smooth"
        frames = image.shape[0]
        output = torch.empty_like(image)

        for start in range(0, frames, chunk_size):
            end = min(start + chunk_size, frames)
            # Include each available neighbor to keep temporal smoothing continuous across chunks.
            first = max(start - 1, 0) if temporal else start
            last = min(end + 1, frames) if temporal else end
            inputs = image[first:last].to(device).movedim(-1, 1)
            base = _gaussian_blur(inputs, blur_radius, blur_sigma)
            if temporal and base.shape[0] > 1:
                previous = torch.cat((base[:1], base[:-1]))
                following = torch.cat((base[1:], base[-1:]))
                base = 0.5 * base + 0.25 * (previous + following)

            chunk = slice(start - first, end - first)
            result = torch.lerp(base[chunk], inputs[chunk], 1.0 + detail_contrast).clamp_(0.0, 1.0)
            output[start:end] = result.movedim(1, -1).to(output.device)

        return (output,)


NODE_CLASS_MAPPINGS = {
    "comfyui_filter_adjust_detail_contrast": CFXAdjustDetailContrast,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "comfyui_filter_adjust_detail_contrast": "ComfyUI-Filter · Adjust Detail Contrast",
}
