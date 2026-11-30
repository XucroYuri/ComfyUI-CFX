# Adversarial Review · comfyui_primitives_compare_values

reviewer: logic-port
date: 2026-11-30
verdict: PASS

- 核对了 `a`、`b`、`comparison` 的顺序以及六个保存字符串。当前前端把原 `output_name` 字符串索引为 `B`，CFX 发布 `["B"]`。
- 六个运算符的对照包含混合数值、大小写、字符串排序、字典、列表、张量和 `nan`。逐元素结果保留原类型，不可排序对象产生同样的 `TypeError`。
- 通配槽字面量在 ComfyUI 0.46.0 的旧/新校验结果一致，带类型的连接可通过，非法下拉值继续报错。
