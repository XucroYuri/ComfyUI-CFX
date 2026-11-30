# Adversarial Review · comfyui_primitives_emit_int

reviewer: logic-port
date: 2026-11-30
verdict: PASS

- `value` 是唯一保存的控件，默认 `0`，输出槽 0 仍为 `INT`。
- 原节点与 CFX 均接受超过 64 位的 API 整数。官方 `PrimitiveInt` 复现 `value_bigger_than_max`，并声明额外的生成后控件。
- 负数、零、超大整数、标准字符串转型和有类型连线在 ComfyUI 0.46.0 venv 对照通过。数值控件所用的 JavaScript 数值精度仍由前端决定。
