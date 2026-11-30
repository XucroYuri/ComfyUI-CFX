---
id: comfyui_filter_adjust_detail_contrast
display_name: "ComfyUI-Filter · Adjust Detail Contrast"
category: "ComfyUI-Filter/Image"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces:
  - "ImageDetailContrast (D3voz/comfyui-image-detail-contrast)"
---

## 目的

调低或提高单张图像和视频帧的局部细节对比。实现模块保留上游版权和完整 MIT 许可。[D3voz/comfyui-image-detail-contrast](https://github.com/D3voz/comfyui-image-detail-contrast/tree/485a5e246424ce012b998862b45f06d21e8d63b2)

## 接口

| 方向 | 名称 | 类型 | 默认 | 取值 |
|---|---|---|---|---|
| in | `image` | IMAGE | — | BHWC 图像或有序视频帧 |
| in | `detail_contrast` | FLOAT | 0.0 | -1.0 至 2.0，步长 0.01 |
| in | `blur_radius` | INT | 24 | 1 至 256，步长 1 |
| in | `blur_sigma` | FLOAT | 8.0 | 0.1 至 128.0，步长 0.1 |
| in | `temporal_mode` | COMBO | `per_frame` | `per_frame`、`temporal_smooth` |
| in | `chunk_size` | INT | 8 | 1 至 1024，步长 1 |
| out | 图像 | IMAGE | — | 与输入同形、同数据类型、同设备 |

输入与控件顺序和上游一致。ComfyUI 调用 `apply`。

## 行为

- `detail_contrast == 0` 时直接返回输入张量，跳过设备选择。
- 水平和垂直分别执行同一个归一化高斯核，各通道独立卷积。两轴都复制边界像素，可处理空间尺寸小于 `blur_radius` 的图像。
- `per_frame` 单独处理各帧。`temporal_smooth` 对模糊后的相邻三帧使用 0.25、0.5、0.25 权重。批次两端复制首尾帧，分块时补齐相邻帧，使时间平滑跨块连续。视频应按时间顺序传入。
- 以 `1 + detail_contrast` 为权重，在模糊底图和原图之间插值或外推，再将结果限制在 `[0, 1]`。

## 执行与验收

- 使用 `core.device.compute_device()` 选择计算设备。逐块传图并将结果写回与输入同设备的输出，时间平滑每块最多多处理两帧。设备或张量运算失败时向 ComfyUI 抛出异常。
- 使用 ComfyUI 默认缓存规则。运行依赖为 PyTorch 和宿主 ComfyUI。
- `tests/test_filter_detail_contrast.py` 验证注册、输入顺序与控件、零增益、复制边缘、分块连续性、帧独立性、值域和设备返回。按同一输入对照上游的 CPU/CUDA 输出。
