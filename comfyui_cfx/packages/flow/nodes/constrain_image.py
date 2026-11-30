"""Constrain image sizes for batch and per-frame list workflows."""

import comfy.utils
import numpy as np
import torch
from PIL import Image

from ....core.types import ensure_image


class CFXConstrainImage:
    """Fit an image inside a maximum box, optionally cropping to cover it exactly."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "max_width": ("INT", {"default": 1024, "min": 1, "max": 16384}),
                "max_height": ("INT", {"default": 1024, "min": 1, "max": 16384}),
                "crop_if_required": ("BOOLEAN", {"default": False}),
                "upscale_method": (["bicubic", "bilinear", "area", "nearest-exact", "lanczos"], {"default": "bicubic"}),
            },
        }

    RETURN_TYPES = ("IMAGE", "INT", "INT")
    RETURN_NAMES = ("image", "width", "height")
    FUNCTION = "run"
    CATEGORY = "ComfyUI-Flow/Image"

    def run(self, image, max_width, max_height, crop_if_required=False, upscale_method="bicubic"):
        img = ensure_image(image)
        _, height, width, _ = img.shape
        source = img.permute(0, 3, 1, 2)

        if crop_if_required:
            scale = max(max_width / width, max_height / height)
            scaled_w = max(1, int(round(width * scale)))
            scaled_h = max(1, int(round(height * scale)))
            resized = comfy.utils.common_upscale(source, scaled_w, scaled_h, upscale_method, "disabled")
            x0 = (scaled_w - max_width) // 2
            y0 = (scaled_h - max_height) // 2
            out = resized[:, :, y0:y0 + max_height, x0:x0 + max_width]
            out_w, out_h = max_width, max_height
        else:
            scale = min(1.0, max_width / width, max_height / height)
            out_w = max(1, int(round(width * scale)))
            out_h = max(1, int(round(height * scale)))
            if (out_w, out_h) == (width, height):
                out = source
            else:
                out = comfy.utils.common_upscale(source, out_w, out_h, upscale_method, "disabled")

        return (out.permute(0, 2, 3, 1).contiguous(), out_w, out_h)


# CFXConstrainImageList is adapted from ComfyUI-Custom-Scripts/py/constrain_image.py.
# MIT License
#
# Copyright (c) 2023 pythongosssss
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
class CFXConstrainImageList:
    """Return each constrained frame as a separate IMAGE for ComfyUI list processing."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "max_width": ("INT", {"default": 1024, "min": 0}),
                "max_height": ("INT", {"default": 1024, "min": 0}),
                "min_width": ("INT", {"default": 0, "min": 0}),
                "min_height": ("INT", {"default": 0, "min": 0}),
                "crop_if_required": (["yes", "no"], {"default": "no"}),
            },
        }

    RETURN_TYPES = ("IMAGE",)
    OUTPUT_IS_LIST = (True,)
    FUNCTION = "constrain_image"
    CATEGORY = "ComfyUI-Flow/Image"

    def constrain_image(self, images, max_width, max_height, min_width, min_height, crop_if_required):
        crop = crop_if_required == "yes"
        results = []
        for frame in images:
            pixels = 255.0 * frame.cpu().numpy()
            image = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8)).convert("RGB")
            width, height = image.size
            aspect_ratio = width / height
            resized_width = min(max(width, min_width), max_width)
            resized_height = min(max(height, min_height), max_height)

            if resized_width / resized_height > aspect_ratio:
                resized_width = max(int(resized_height * aspect_ratio), min_width)
                if crop:
                    resized_height = int(height / (width / resized_width))
            else:
                resized_height = max(int(resized_width / aspect_ratio), min_height)
                if crop:
                    resized_width = int(width / (height / resized_height))

            resized = image.resize((resized_width, resized_height), Image.LANCZOS)
            if crop and (resized_width > max_width or resized_height > max_height):
                left = max((resized_width - max_width) // 2, 0)
                top = max((resized_height - max_height) // 2, 0)
                right = min(resized_width, max_width) + left
                bottom = min(resized_height, max_height) + top
                resized = resized.crop((left, top, right, bottom))

            output = np.array(resized).astype(np.float32) / 255.0
            results.append(torch.from_numpy(output).unsqueeze(0))

        return (results,)


NODE_CLASS_MAPPINGS = {
    "comfyui_flow_constrain_image": CFXConstrainImage,
    "comfyui_flow_constrain_image_list": CFXConstrainImageList,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "comfyui_flow_constrain_image": "ComfyUI-Flow · Constrain Image",
    "comfyui_flow_constrain_image_list": "ComfyUI-Flow · Constrain Image List",
}
