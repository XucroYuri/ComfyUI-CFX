"""Fit a batch of images and optional masks to an aligned pixel budget."""

import math
from importlib import import_module

import numpy as np
import torch
from PIL import Image

RESAMPLING = {
    "lanczos": Image.Resampling.LANCZOS,
    "bilinear": Image.Resampling.BILINEAR,
    "bicubic": Image.Resampling.BICUBIC,
    "nearest": Image.Resampling.NEAREST,
}


def _target_size(width, height, desired_width, desired_height, divisor):
    aspect = width / height
    if desired_width == desired_height == 0:
        raise ValueError("desired_width et desired_height ne peuvent PAS être tous les deux à 0.")
    if desired_width == 0:
        desired_width = int(desired_height * aspect)
    elif desired_height == 0:
        desired_height = int(desired_width / aspect)

    target_height = math.sqrt(desired_width * desired_height * height / width)
    return tuple(max(divisor, round(edge / divisor) * divisor) for edge in (aspect * target_height, target_height))


def _pad_rgb(color):
    digits = color.lstrip("#")
    if len(digits) != 6:
        return (0, 0, 0)
    return tuple(int(digits[i:i + 2], 16) for i in range(0, 6, 2))


def _fit_frame(frame, size, mode, resampling, pad_color):
    width, height = size
    if mode == "none" or (frame.width >= width and frame.height >= height):
        return frame.resize(size, resampling)

    if mode == "crop":
        aspect = frame.width / frame.height
        if aspect > width / height:
            cover = (int(height * aspect), height)
        else:
            cover = (width, int(width / aspect))
        left, top = (cover[0] - width) // 2, (cover[1] - height) // 2
        return frame.resize(cover, resampling).crop((left, top, left + width, top + height))

    if mode == "pad":
        if frame.mode == "L":  # Masks always use a black canvas and nearest-neighbor thumbnails.
            frame.thumbnail(size, Image.Resampling.NEAREST)
            canvas = Image.new("L", size, 0)
        else:
            frame.thumbnail(size, resampling)
            canvas = Image.new("RGB", size, _pad_rgb(pad_color))
        canvas.paste(frame, ((width - frame.width) // 2, (height - frame.height) // 2))
        return canvas

    return frame


class CFXFitResolution:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "desired_width": ("INT", {"default": 0, "min": 0, "max": 8192, "step": 1}),
                "desired_height": ("INT", {"default": 0, "min": 0, "max": 8192, "step": 1}),
                "divisible_by": ("INT", {"default": 16, "min": 1, "max": 128, "step": 1}),
            },
            "optional": {
                "mask": ("MASK",),
                "upscale": ("BOOLEAN", {"default": False}),
                "upscale_method": (list(RESAMPLING), {"default": "lanczos"}),
                "small_image_mode": (["none", "crop", "pad"], {"default": "none"}),
                "pad_color": ("STRING", {"default": "#000000"}),
            },
            "hidden": {"unique_id": "UNIQUE_ID"},
        }

    RETURN_TYPES = ("INT", "INT", "IMAGE", "MASK", "STRING")
    RETURN_NAMES = ("width", "height", "IMAGE", "mask_output", "resolution_info")
    FUNCTION = "calculate"
    CATEGORY = "ComfyUI-Resolve/Scale"

    def calculate(
        self, image, desired_width, desired_height, divisible_by, mask=None, upscale=False,
        upscale_method="lanczos", small_image_mode="none", pad_color="#000000", unique_id=None,
    ):
        _, source_height, source_width, _ = image.shape
        size = _target_size(source_width, source_height, desired_width, desired_height, divisible_by)
        width, height = size
        resize = upscale or (width <= source_width and height <= source_height)
        resampling = RESAMPLING.get(upscale_method, Image.Resampling.LANCZOS)

        def render(batch, pil_mode=None):
            frames = []
            for frame in batch:
                # The uint8 round-trip also applies when upscaling is disabled.
                pixels = (frame.cpu().numpy() * 255).astype(np.uint8)
                item = Image.fromarray(pixels, mode=pil_mode)
                if resize:
                    item = _fit_frame(item, size, small_image_mode, resampling, pad_color)
                frames.append(np.asarray(item, dtype=np.float32) / 255.0)
            return torch.from_numpy(np.stack(frames)).to(image.device)

        image_out = render(image)
        mask_out = None if mask is None else render(mask, "L")
        pixels = width * height
        info = f"{width}x{height} | {pixels * 3 / 2**20:.2f}MB | {pixels:,} pixels"
        if unique_id:
            memory = image_out.numel() * image_out.element_size() / 2**20
            text = f"<tr><td>Output: </td><td><b>{width}</b> x <b>{height}</b> | {memory:.2f}MB | {pixels:,} pixels</td></tr>"
            try:
                import_module("server").PromptServer.instance.send_progress_text(text, unique_id)
            except Exception:
                pass  # A disconnected or absent UI must not invalidate the pixel results.
        return int(width), int(height), image_out, mask_out, info


NODE_CLASS_MAPPINGS = {"comfyui_resolve_fit_resolution": CFXFitResolution}
NODE_DISPLAY_NAME_MAPPINGS = {"comfyui_resolve_fit_resolution": "ComfyUI-Resolve · Fit Resolution"}
