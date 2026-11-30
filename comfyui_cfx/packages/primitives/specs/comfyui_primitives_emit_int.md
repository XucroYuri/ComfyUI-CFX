---
id: comfyui_primitives_emit_int
display_name: "ComfyUI-Primitives · Emit Int"
category: "ComfyUI-Primitives/Math"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces: ["Int (comfyui-logic)"]
---

## 接口与执行

唯一必填输入 `value` 为 `INT`，默认 `0`。输出槽 0 名称和类型均为 `INT`。单个控件保存为 `[value]`。输入未指定上下界，前端沿用 ComfyUI 数值控件的默认配置。节点直接返回输入，保留引擎对字面量的标准整型校验以及连接值的传递行为。使用普通节点缓存。

## 官方映射边界

ComfyUI `PrimitiveInt` 能返回给定的范围内整数。它声明 `[-sys.maxsize, sys.maxsize]` 并带有默认 `fixed` 的生成后控制，影响工作流的第二个控件和后续排队。需要完整保留单控件、默认编辑范围及无后端上下界时，使用本节点。

## 验收

`tests/test_primitives_logic_compat.py` 覆盖端口与控件签名、负数、零及超过 64 位的整数。直接调用按原值返回，ComfyUI 校验时可将整数字符串转成 `int`。
