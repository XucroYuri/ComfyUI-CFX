# ComfyUI-Filter · 开发记录（DEVLOG）

> 建仓日期：2026-09-24 ｜ 维护：只追加 ｜ 伞仓记录：`../../../DEVLOG.md`

## 1. 使命与边界
- 使命：图像后期/滤镜统一入口。
- 不负责：基础几何原语。
- 来源插件：Image-Filters、was、RES4LYF、mixlab。
- 许可：**MIT**。

## 2. 状态看板
| 节点/模块 | SPEC | 实现 | 审查 | 验收 | 状态 |
|---|---|---|---|---|---|
| `comfyui_filter_high_pass` | specs/….md | nodes/high_pass.py | ….review.md | tests/test_filter_high_pass.py | VERIFY |
| `comfyui_filter_sharpen` | specs/….md | nodes/sharpen.py | ….review.md | tests/test_filter_sharpen.py | VERIFY |

## 3. 里程碑
- M1 — 高斯高通滤镜（确定性） | 状态：VERIFY
- M2 — 带阈值钝化掩蔽锐化（确定性） | 状态：VERIFY

## 4. 变更日志（追加）
- 2026-09-24 | Architect | 建立 Filter 包与开发记录 | SPEC.md | DONE
- 2026-09-24 | Implementer | 实现高斯高通滤镜（分离式高斯 + 钝化掩蔽） | nodes/high_pass.py | IMPL
- 2026-09-24 | Scribe | 补写契约与对抗性审查并注册节点 | specs/comfyui_filter_high_pass.md, specs/comfyui_filter_high_pass.review.md, nodes/__init__.py | REVIEW
- 2026-09-24 | Verifier | pytest + spec_lint + license_gate + ruff 全绿 | tests/test_filter_high_pass.py | VERIFY
- 2026-09-24 | Implementer | 实现带阈值钝化掩蔽锐化（复用 high_pass 分离式高斯） | nodes/sharpen.py | IMPL
- 2026-09-24 | Scribe | 补写契约与对抗性审查并注册节点 | specs/comfyui_filter_sharpen.md, specs/comfyui_filter_sharpen.review.md, nodes/__init__.py | REVIEW
- 2026-09-24 | Verifier | pytest + spec_lint + license_gate + ruff 全绿 | tests/test_filter_sharpen.py | VERIFY
- 2026-11-30 | Architect | 核对细节对比上游接口和计算规则 | specs/comfyui_filter_adjust_detail_contrast.md | SPEC
- 2026-11-30 | Implementer | 移植细节对比滤镜并保留上游 MIT 许可 | nodes/adjust_detail_contrast.py | IMPL
- 2026-11-30 | Verifier | 核对接口与原 MIT 声明，测试复制边缘、时间权重、设备和块大小 | specs/comfyui_filter_adjust_detail_contrast.review.md | REVIEW
- 2026-11-30 | Verifier | Filter 33 项测试通过，CPU 200 组与 CUDA 400 组对照原节点，逐元素误差为零 | tests/test_filter_detail_contrast.py | VERIFY
- 2026-11-30 | Verifier | 确认 Filter 节点注册、域内契约和审查齐全，Ruff 及许可检查通过 | nodes/adjust_detail_contrast.py | DONE
