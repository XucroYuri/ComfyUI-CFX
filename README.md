# ComfyUI-CFX

[![ci](https://github.com/XucroYuri/ComfyUI-CFX/actions/workflows/ci.yml/badge.svg)](https://github.com/XucroYuri/ComfyUI-CFX/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![release](https://img.shields.io/github/v/release/XucroYuri/ComfyUI-CFX?include_prereleases)](https://github.com/XucroYuri/ComfyUI-CFX/releases)

Consolidated ComfyUI custom-node suite. One monorepo, **14 domain packages**, a single type
lattice, SPEC-driven development, MIT.

Replaces a pile of overlapping plugins with one dependency-clean suite: every node has a
contract (`specs/<id>.md`), an adversarial review (`specs/<id>.review.md`), unit tests, and an
append-only development record (`DEVLOG.md`).

## Status

| Metric | Value |
|---|---|
| Packages | 14 |
| Nodes | 75 |
| Tests in the ComfyUI environment | 515 passing |
| Real end-to-end verified | 15 nodes + 3 cross-node chains via the real ComfyUI engine |
| License | MIT (`packages/**` enforced MIT by `tools/license_gate.py`) |

See `docs/verification-matrix.md` for the node-by-node verification ledger.

## Packages

| Package | Nodes | Notes |
|---|---|---|
| `ComfyUI-Primitives` | 20 | text, numeric values, comparison and selection, debug output, image, mask, resolution, seed, save, JSON bbox |
| `ComfyUI-Flow` | 7 | string function, show text, batch and per-frame image constraints, repeater, load/save text |
| `ComfyUI-Vision` | 10 | Florence-2 load/run/region, WD14 tagger, BLIP, BLIP2, Qwen2.5/3-VL, CLIP interrogator, caption clean, tags filter |
| `ComfyUI-Segment` | 12 | annotations↔mask, mask↔bbox, GroundingDINO, text→mask, SAM2 load/mask/points/auto, SEGS compat, matting, face crop |
| `ComfyUI-Inpaint` | 4 | crop-by-mask, stitch, outpaint canvas, outpaint to ratio |
| `ComfyUI-ControlNet` | 4 | canny, lineart, normal-from-depth, [PoseWear reference picker](workflows/posewear/README.md) |
| `ComfyUI-Resolve` | 3 | scale to megapixels, tiled model upscale, aligned image and mask resizing |
| `ComfyUI-Depth3D` | 2 | normalize depth, colormap |
| `ComfyUI-Sampling` | 2 | split sigmas, sigma shift |
| `ComfyUI-Video` | 2 | frame range, pad frames |
| `ComfyUI-Flux` | 2 | conditioning blend, conditioning concat |
| `ComfyUI-Audio` | 2 | trim silence, normalize |
| `ComfyUI-Loaders` | 2 | GGUF header, safetensors info |
| `ComfyUI-Filter` | 3 | high pass, sharpen, detail contrast with optional temporal smoothing |

## Install

```bat
git clone https://github.com/XucroYuri/ComfyUI-CFX ComfyUI\custom_nodes\ComfyUI-CFX
pip install -r ComfyUI\custom_nodes\ComfyUI-CFX\requirements.txt
```

Or, to keep the repo outside `custom_nodes`, create a directory junction:

```bat
mklink /J "ComfyUI\custom_nodes\ComfyUI-CFX" "D:\path\to\ComfyUI-CFX"
```

Runtime extras (declared in `requirements.txt`): `rembg` (matting), `matplotlib` (depth
colormap), `opencv-python` (Canny / Lineart), `onnxruntime` (WD14 tagger — install
`onnxruntime-gpu` instead for CUDA).

### Optional backends (only if you use those nodes)

| Package | Needs |
|---|---|
| `ComfyUI-Vision` | [`comfyui-florence2`](https://github.com/kijai/ComfyUI-Florence2) for Florence-2 (path overridable with `CFX_FLORENCE2_DIR`) |
| `ComfyUI-Segment` | `ComfyUI-segment-anything-2` for SAM2 (`CFX_SAM2_DIR`), `ComfyUI-AutoCropFaces` for face crop (`CFX_FACECROP_DIR`) |
| `ComfyUI-Resolve` | any upscale model in `models/upscale_models` |

Model weights download on first use to the standard ComfyUI / HuggingFace cache locations.

## Conventions

- Node ids: `comfyui_<domain>_<verb>_<noun>`; display names `ComfyUI-<Domain> · <Name>`; categories `ComfyUI-<Domain>/<Sub>`.
- Types: the `core.types` lattice — `IMAGE` BHWC float32, `MASK` BHW, `LATENT` dict, real `BOOLEAN`.
- No `transformers` remote code. GPL-licensed plugins are **never copied**; they may only be
  used as behaviour references (see `AGENTS.md`).

## Develop

```bat
pip install -r requirements-dev.txt
pytest
python tools\spec_lint.py       # every node needs a spec + a review with verdict: PASS
python tools\license_gate.py    # packages/** must stay MIT
ruff check .
```

## Verify against real models

```bat
set COMFYUI_PATH=D:\path\to\ComfyUI
python tools\verify\florence2.py
python tools\verify\wd14.py
python tools\verify\blip.py
python tools\verify\vlm.py
python tools\verify\grounding_dino.py
python tools\verify\matting.py
python tools\verify\sam2.py
python tools\verify\facecrop.py
python tools\verify\resolve_upscale.py
python tools\verify\canvas_smoke.py   # requires a running ComfyUI on --port
```

## Native subgraphs

Search the ComfyUI subgraph blueprints for the following names, or open their JSON files as workflows. The blueprints were tested in ComfyUI 0.46.0 with frontend 1.59.10.

| Blueprint | Controls and output |
|---|---|
| [Image Resolution Cap](subgraphs/Image%20Resolution%20Cap.json) | Image, cap in pixels, interpolation and longest-edge selection. Returns the original image when the selected edge is within the cap. The board displays the legacy compatible range 16–16384 px. |
| [SDXL Recommended Image Size](subgraphs/SDXL%20Recommended%20Image%20Size.json) | Five preset resolutions and landscape or portrait orientation. Outputs width and height as integers. |
| [CFX Join Nonempty Text](subgraphs/CFX%20Join%20Nonempty%20Text.json) | Five text inputs and a literal separator. Joins occupied inputs in order and preserves whitespace within each input. |

[Workflow consolidation and verification](docs/workflow-consolidation.md)

## Migrate existing workflows

```bat
python tools\migrate.py my_workflow.json --compatible-only -o migrated.json
```

With `--compatible-only`, the tool preserves saved inputs, widgets and output slots while updating supported node types in canvases, nested subgraphs and API prompts. The broader mapping without that flag requires manual input and link review.

## License

MIT. See `LICENSE`. Third-party backends keep their own licenses (Apache-2.0 for SAM2 /
controlnet_aux, MIT for comfyui-florence2 / AutoCropFaces / rgthree).
