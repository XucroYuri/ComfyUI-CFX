# Adversarial Review · comfyui_resolve_fit_resolution

reviewer: Codex

date: 2026-11-30

verdict: PASS

## 参照与验收

参照安装版 `FindPerfectResolution`，其源文件与上游提交 `b8ee6c1872e796329bffbcbf53a5207aaf964bdb` 一致。`pyproject.toml` 声明 MIT。来源、署名与独立实现记录在节点规格中。[节点规格](comfyui_resolve_fit_resolution.md)

在 ComfyUI venv 的 Python 3.13.12、PyTorch 2.10.0+cu130、NumPy 2.5.4、Pillow 13.0.0 下，逐项比较了两套注册表的端口顺序、默认值与执行入口。以下 539 对调用全部通过。张量按类型、设备、dtype、形状及 `torch.equal` 判定。整数、`None`、字符串和捕获的通知按值精确匹配。

| 调用对数 | 输入与观测 |
|---:|---|
| 504 | 七组源尺寸/目标参数 × 三种小图模式 × 四种滤镜 × 两个放大开关 × 三种掩码（缺省、同尺寸、异尺寸异批量）。包含单像素、横竖图、灰度加 alpha、RGB、RGBA、自动推导一边与单轴放大。 |
| 8 | 缺省控件、空 ID、接口传入未知滤镜/模式、短背景色、二维 mask、非连续张量与双帧 640×480。 |
| 9 | 两边为零、除数为零、非法六位背景色、空批次、空空间维、单通道 IMAGE、错误 rank 等异常，类型和消息一致。 |
| 18 | RTX 5060 Ti 上组合 CPU/CUDA 的图像与掩码和三种模式、两个放大开关。输入图像 float16，掩码 float64，二者的输出都在图像设备上。 |

`tests/test_resolve_fit_resolution.py` 的 14 项固定反例可单独运行，覆盖图像量化、偶数舍入、裁切方向与偏移、掩码缩略滤镜、RGBA 补边、通知失败与五输出。连同现有 `test_resolve_scale.py` 和 `test_resolve_upscale.py`，共 27 项通过。

在独立进程中通过 ComfyUI 的 `nodes.load_custom_node` 加载两个插件。使用真实 `PromptServer.send_progress_text` 编码并在传输层截获消息，确认事件类型、节点 ID 和完整字节串一致。以双帧 32×16 RGBA、目标 256×128 且禁止放大为例，信息字符串报告 `0.09MB`，进度报告实际图像张量的 `0.02MB`，两处均显示 `32,768 pixels`。

在干净 CFX 基线 `0214df44` 叠加本次六个文件后，再次验证 ComfyUI 注册、27 项 Resolve 测试、`tools/spec_lint.py` 和 `tools/license_gate.py`，全部通过。
