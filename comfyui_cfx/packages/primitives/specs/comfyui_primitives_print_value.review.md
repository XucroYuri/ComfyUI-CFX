# Adversarial Review · comfyui_primitives_print_value

reviewer: logic-port
date: 2026-11-30
verdict: PASS

- 输出节点保留 `ANY` 的字面类型 `"{}"`，没有控件、输出槽或 UI payload。后端验证接受来自 `INT`、`FLOAT` 和 `*` 的连接。
- 空值、容器、张量和含换行的文本在旧、新节点上的 stdout 一致。直接执行返回空字典，提示图缓存命中时不重复打印。
- 前端限制与旧图一致。以普通类型直接重建连接时，可改用 `*` 输出接入，已有连线可原样迁移。
