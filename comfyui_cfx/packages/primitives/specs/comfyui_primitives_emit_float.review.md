# Adversarial Review · comfyui_primitives_emit_float

reviewer: logic-port
date: 2026-11-30
verdict: PASS

- 单控件 `value` 的默认值和 `0.01` 步进与原节点一致。官方 `PrimitiveFloat` 声明 `0.1` 步进和显式范围。
- 旧工作流中的 `"0.55"`、`"1.00"` 经 ComfyUI 校验后分别得到 `0.55`、`1.0`，输出槽位及类型保持一致。
- 负零、高精度值和区间外 `1e100` 原样返回。旧/新直接调用在 `nan` 和 `inf` 上也一致。
