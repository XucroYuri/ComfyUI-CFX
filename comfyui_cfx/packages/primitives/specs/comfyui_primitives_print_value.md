---
id: comfyui_primitives_print_value
display_name: "ComfyUI-Primitives · Print Value"
category: "ComfyUI-Primitives/Logic"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces: ["DebugPrint (comfyui-logic)"]
---

## 接口与执行

唯一必填输入 `ANY` 的类型在工作流和 `/object_info` 中序列化为字符串 `"{}"`。后端把此描述符当作通配类型接受连线。它没有控件和输出槽。`OUTPUT_NODE=True` 使节点可以作为提示图的终点。每次执行将该值按 Python `print` 的常规格式写到标准输出，末尾追加换行。返回空字典，沿用执行器的缓存策略。

## 边界与验收

`PreviewAny` 和 `comfyui_flow_show_text` 发送前端显示数据并提供字符串输出。完整迁移使用本节点，保留已有输入连线及 `"{}"` 套接字。新建常规类型的连线时，前端类型检查可能因字面类型 `"{}"` 拒绝拖线，可从 `*` 输出连接或使用 API 提交有类型的上游连接。直接向此端口填 API 字面量沿用旧节点在 ComfyUI 0.46.0 的校验限制。

`tests/test_primitives_logic_compat.py` 覆盖序列化类型、后端接线、空返回、标准输出和多个内嵌换行。
