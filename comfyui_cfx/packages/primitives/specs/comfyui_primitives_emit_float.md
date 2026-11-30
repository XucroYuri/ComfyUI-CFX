---
id: comfyui_primitives_emit_float
display_name: "ComfyUI-Primitives · Emit Float"
category: "ComfyUI-Primitives/Math"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces: ["Float (comfyui-logic)"]
---

## 接口与执行

唯一必填输入 `value` 为 `FLOAT`，默认 `0`，步进 `0.01`。输出槽 0 名称和类型均为 `FLOAT`。单个控件保存为 `[value]`；迁移可原样保留旧文件中的 `["0.55"]`。控件沿用前端隐含的上下界，后端未指定上下界。节点直接返回输入，使用普通节点缓存。步进只控制编辑，执行时保留输入精度和符号。

## 官方映射边界

`PrimitiveFloat` 对范围内的既定后端数值可作等值替换。其 `0.1` 步进和显式 `[-sys.maxsize, sys.maxsize]` 改变编辑精度、控件范围及校验。需要保留旧行为时使用本节点。

## 验收

`tests/test_primitives_logic_compat.py` 覆盖控件签名、百分位、超过步进精度的值、负零和大于官方上界的值。ComfyUI 校验会将数值字符串转成 `float`。
