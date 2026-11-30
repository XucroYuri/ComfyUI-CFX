---
id: comfyui_primitives_select_value
display_name: "ComfyUI-Primitives · Select Value"
category: "ComfyUI-Primitives/Logic"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces: ["If ANY execute A else B (comfyui-logic)"]
---

## 接口与执行

依次连接必填通配槽 `ANY`、`IF_TRUE`、`IF_FALSE`，三个槽在图中都是普通依赖。输出槽 0 为 `?`（`*`），`widgets_values` 为空。ComfyUI 调度两个分支后，节点依据 `ANY` 的 Python 真值返回选中的同一对象。分支可以异型，也可以返回 `None`。默认缓存可复用已求得的上游值。

空容器、零和 `None` 取假支，非空字符串（包括 `"False"`）取真支。多元素张量判真产生 Python/PyTorch 的原异常。任一必需上游求值失败都会阻止选择，包括未选中的分支。ComfyUI 0.46.0 对通配槽字面量沿用旧节点的校验行为。

## 边界与验收

官方 `ComfySwitchNode` 使用 `BOOLEAN` 条件、前端匹配的分支类型和惰性可选分支；`ComfySoftSwitchNode` 还会选择唯一接入的分支。已有 CFX `comfyui_primitives_switch` 使用索引或首个连接，且将 `None` 视为未连接。旧图使用本节点以保留两支的副作用、出错时机和判真语义。`tests/test_primitives_logic_compat.py` 覆盖槽顺序、普通依赖、真值边界和对象身份。
