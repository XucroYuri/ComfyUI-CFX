---
id: comfyui_primitives_compare_values
display_name: "ComfyUI-Primitives · Compare Values"
category: "ComfyUI-Primitives/Logic"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces: ["Compare (comfyui-logic)"]
---

## 接口与执行

必填输入依次为 `a`（`*`，元数据默认 `0`）、`b`（同前）、`comparison`（COMBO）。两个通配槽按普通依赖求值。下拉菜单的顺序为 `a == b`、`a != b`、`a < b`、`a > b`、`a <= b`、`a >= b`。默认第一项，持久化数组只含选项的完整字符串。槽 0 的类型为 `BOOLEAN`。旧节点把 `output_name` 写成字符串 `"BOOLEAN"`，前端按槽号访问得到 `B`；本节点通过规范的单元素数组提供该槽名。

对两个连接值执行对应的 Python 富比较，直接交付其结果。标量得到 `bool`，张量等重载类型可返回逐元素结果。字典相等和字符串大小比较遵循 Python 语义。异类排序等错误原样抛出；直接调用时未知运算符产生 `KeyError`。使用 ComfyUI 默认缓存与列表映射。

## 边界与验收

`ComfyMathExpression` 限定数值、布尔输入，其布尔结果在槽 2。`StringCompare` 的 `Equal` 可覆盖已知的字符串相等实例。CFX `comfyui_primitives_math` 仅输出数值。完整的旧图使用本节点并连接两个通配槽。ComfyUI 0.46.0 对旧节点的通配槽字面量会执行类型转换和 COMBO 校验，兼容实现保留该校验行为。`tests/test_primitives_logic_compat.py` 覆盖六个运算符、异常、张量结果、控件顺序和校验。
