# Adversarial Review · comfyui_primitives_select_value

reviewer: logic-port
date: 2026-11-30
verdict: PASS

- 三个输入的名字、顺序、必填性及通配类型和原节点一致，槽 0 的名字为 `?`。
- 空容器、`None`、字符串 `"False"`、单元素及多元素张量的判真行为一致。选择结果保持对象身份，允许 `None`。
- 原生 PromptExecutor 对旧/新图均调度两个分支。未选分支的 `ValueError` 阻止两图继续；官方 `ComfySwitchNode` 跳过该分支。列表广播、缓存复用一致。
