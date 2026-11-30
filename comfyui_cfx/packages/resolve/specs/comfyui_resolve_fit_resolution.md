---
id: comfyui_resolve_fit_resolution
display_name: "ComfyUI-Resolve · Fit Resolution"
category: "ComfyUI-Resolve/Scale"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces:
  - "FindPerfectResolution (comfyui-find-perfect-resolution)"
---

## 用途与接口

根据输入图像的宽高比和期望总像素计算对齐尺寸，同时处理图像和可选掩码。调用入口为 `calculate`。同组端口和控件按表中顺序声明。

| 输入组 | 名称 | 类型 | 默认值与范围 |
|---|---|---|---|
| required | image | IMAGE | BHWC |
| required | desired_width | INT | 0，0–8192，步长 1 |
| required | desired_height | INT | 0，0–8192，步长 1 |
| required | divisible_by | INT | 16，1–128，步长 1 |
| optional | mask | MASK | `None`，BHW |
| optional | upscale | BOOLEAN | `False` |
| optional | upscale_method | COMBO | `lanczos`、`bilinear`、`bicubic`、`nearest`，默认首项 |
| optional | small_image_mode | COMBO | `none`、`crop`、`pad`，默认首项 |
| optional | pad_color | STRING | `#000000` |
| hidden | unique_id | UNIQUE_ID | `None` |

五个输出依次为 `width` (INT)、`height` (INT)、`IMAGE` (IMAGE)、`mask_output` (MASK)、`resolution_info` (STRING)。未接掩码时第四项为 Python `None`。图像和掩码分别保留各自的批次长度，结果均为 float32 张量，位于输入图像的设备上。

## 尺寸与像素

- 源图宽高为 `W, H`。单个期望边为零时，按 `W/H` 推导缺边并取 `int`。两边同时为零触发 `ValueError`。
- 令 `h = sqrt(desired_width * desired_height * H / W)`。对 `(W/H * h, h)` 的每一边 `v` 取 `max(d, round(v / d) * d)`，其中 `d = divisible_by`，恰好半整数按 Python 的偶数舍入。
- 当任一目标边超过源图对应边且 `upscale=False`，图像和掩码均保持各自输入尺寸。宽高输出及信息字符串始终采用对齐后的目标尺寸。
- 每一帧在 CPU 上用 NumPy `* 255` 后转 uint8，经过 Pillow 后以 float32 除以 255。即使尺寸保持原样也执行此量化。有效图像包括 RGB 与 RGBA。
- 允许调整尺寸时，图像和掩码各自用自身尺寸判断小图。两边都足够或模式为 `none` 时，直接用选定滤镜缩至目标。`crop` 对小图按其宽高比放大至覆盖目标，推导出的中间边取 `int`，随后居中裁切。图像与掩码按相同规则采样。
- `pad` 对小图用 Pillow `thumbnail` 缩至画布内，居中粘贴，奇数空余像素留给右侧或下侧。图像画布为 RGB，背景取 `pad_color`。掩码使用最近邻缩略、L 模式画布和零填充。RGBA 贴入 RGB 画布时丢弃 alpha，其他模式保留原通道数。
- 背景色在图像真正补边时解析。移除开头的 `#` 后，六位字符按三对十六进制数读取，其他长度取黑色。六位中的非法字符触发 `ValueError`。

## 信息与进度

`resolution_info` 使用 `宽x高 | 0.00MB | 1,234 pixels` 格式。兆字节按目标宽 × 高 × 3 / 2²⁰ 计算并保留两位小数。给定真值 `unique_id` 时，向 `PromptServer.instance.send_progress_text` 发送含目标尺寸、实际整批 IMAGE 张量占用和目标像素数的原格式 HTML 行。通知服务不可用时仍返回五项结果。

## 验收与来源

`tests/test_resolve_fit_resolution.py` 覆盖接口顺序、量化、尺寸舍入、三种模式、掩码、通道和进度。在 ComfyUI venv 中还以已安装旧节点为参照，对比五个输出及通知，验证结果见同名 `.review.md`。

致谢 ashtar1984。上游源码署名 ashtar1984 + ChatGPT，README 感谢 Verole 提供分辨率计算思路。基准提交 `b8ee6c1872e796329bffbcbf53a5207aaf964bdb` 的 `pyproject.toml` 声明 MIT，该提交未附独立许可证或版权声明文件。CFX 依据节点行为独立实现，沿用本仓 MIT 许可。[上游仓库与版本](https://github.com/ashtar1984/comfyui-find-perfect-resolution/tree/b8ee6c1872e796329bffbcbf53a5207aaf964bdb)
