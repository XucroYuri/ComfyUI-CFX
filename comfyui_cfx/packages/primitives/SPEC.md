# ComfyUI-Primitives · SPEC

## 使命
唯一一套文本/数值/逻辑/图像/掩码/分辨率原语。

## 不负责
模型推理、连线与 UI（归 Flow/Vision/Segment）。

## 来源（仅行为参考）
WAS、Comfyroll（**无证**）、easy-use/tinyterra/wlsh（**GPL**）、mtb、various（**无证**）、
essentials、AGSoft、YCNodes（**无证**）、Jjk、controlaltai、image-saver、custom-scripts。

## 许可
MIT。**禁止复制** GPL/无证代码；`tools/license_gate.py` 强制。

## 依赖
`comfyui_cfx.core`；ComfyUI 自带（含 `scipy.ndimage`，用于掩码填洞）。

## 节点 ID 前缀
`comfyui_primitives_<verb>_<noun>` · 分类 `ComfyUI-Primitives/<Sub>`

## comfyui-logic 1.0.0 工作流映射

以下映射基于 ComfyUI 0.46.0 和前端 1.59.10。输入名、连线目标槽号、输出槽号和 `widgets_values` 可原样迁移。API 提示图改 `class_type`，画布节点改 `type`。CFX 节点均为 MIT 独立实现，原插件仅用于核对接口与行为。

| 旧 ID | 目标 ID | 保存的控件 | 兼容范围 |
|---|---|---|---|
| `Bool` | `PrimitiveBoolean` | `[value]` | 官方单个布尔控件，默认 `false`，输入 `value`、输出 `BOOLEAN`。 |
| `String` | `PrimitiveString` | `[value]` | 官方单行文本控件，默认空串，输入 `value`、输出 `STRING`。两者均未启用动态提示词。 |
| `Int` | `comfyui_primitives_emit_int` | `[value]` | 保留原数值控件和后端校验范围。官方 `PrimitiveInt` 增加 `control_after_generate`（`fixed`）。 |
| `Float` | `comfyui_primitives_emit_float` | `[value]` | 保留 `0.01` 步进和后端校验范围。官方 `PrimitiveFloat` 步进为 `0.1`。 |
| `Compare` | `comfyui_primitives_compare_values` | `[comparison]` | `a`、`b` 的原生富比较，槽 0 声明 `BOOLEAN`，当前前端的槽名为 `B`。 |
| `If ANY execute A else B` | `comfyui_primitives_select_value` | `[]` | `ANY`、`IF_TRUE`、`IF_FALSE` 必联、非惰性，槽 0 为 `?`。 |
| `DebugPrint` | `comfyui_primitives_print_value` | `[]` | 保留 `ANY` 的字面端口类型 `"{}"`、标准输出副作用和零返回槽。 |

`Bool`、`String` 的官方 schema 省略 `default`，前端分别取 `false` 和 `""`。内置文本和布尔节点在菜单中的位置和显示名随官方定义。第三方扩展若以节点 ID 匹配，应同步其 ID 引用。本机 Agent Panel 在工作流缺少显式应用配置时，会将 `PrimitiveString` 列为默认输入候选。可在应用配置中指定输入节点，以保留原有输入清单。

原 `Compare` 和 `If` 的 `/object_info.output_name` 误用了字符串。CFX 使用合规的单元素数组提供前端按索引得到的 `B` 和 `?`，输出类型和索引保持一致。`DebugPrint` 中的 `"{}"` 是类型字符串，后端可接收任意已连接的值。前端会对拖线检查该字面类型，实测从 `INT` 向旧、新 `"{}"` 拖线均被拒绝，从 `*` 输出可接入。数值节点没有显式上下界，当前前端在此情况下提供 `0..2048` 编辑范围，后端仍可接收区间外的合法值。

隔离前端载入包含七种节点的旧图与迁移图后，默认控件、端口、连线、编译得到的输入及保存后回读一致。示例中的 `["0.55"]` 可原样迁移，前端载入并再次保存时，旧、新节点均将其规范化为数值 `[0.55]`。
