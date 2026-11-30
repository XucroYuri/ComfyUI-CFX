---
id: comfyui_flow_constrain_image_list
display_name: "ComfyUI-Flow · Constrain Image List"
category: "ComfyUI-Flow/Image"
version: 1.0.0
license: MIT
since: 2026-11-30
replaces:
  - "ConstrainImage|pysssss"
---

## 接口与工作流

按 `ConstrainImage|pysssss` 的顺序接受六个必填输入。前端使用 ComfyUI 原生控件。

| 顺序 | 输入名 | 类型 | 默认值与范围 |
|---|---|---|---|
| 1 | `images` | IMAGE | BHWC 张量 |
| 2 | `max_width` | INT | 1024，最小 0 |
| 3 | `max_height` | INT | 1024，最小 0 |
| 4 | `min_width` | INT | 0，最小 0 |
| 5 | `min_height` | INT | 0，最小 0 |
| 6 | `crop_if_required` | COMBO | 依次为 `yes`、`no`，默认 `no` |

`FUNCTION = "constrain_image"`，唯一输出为 `IMAGE`，`OUTPUT_IS_LIST = (True,)`。
每个输入帧产生一个 CPU float32 RGB 张量 `[1,H,W,3]`，列表保持帧序。空 batch 返回 `([],)`。
ComfyUI 将上游列表中的 batch 分次传入，随后合并逐帧输出，普通下游节点每次收到单帧。
保存的 UI 工作流以 `type`、API prompt 以 `class_type` 指定节点。端口与控件值可按原顺序复用。

## 尺寸、裁剪与像素

1. 每帧经 `.cpu().numpy()` 读取，以 `255.0` 相乘，截到 `[0,255]` 后转为 `uint8`。
   按 Pillow 的 `convert("RGB")` 转色，RGBA 的 alpha 被丢弃。原始 dtype 参与量化。
2. 原宽高为 `W,H`，`r = W/H`。分别以 `min(max(原尺寸, 下限), 上限)` 得到 `w,h`。
3. 若 `w/h > r`，取 `w = max(int(h*r), min_width)`。选择 `yes` 时再取 `h = int(H/(W/w))`。
   其余情况取 `h = max(int(w/r), min_height)`，选择 `yes` 时再取 `w = int(W/(H/h))`。
   保留浮点运算顺序和 `int` 截断，宽高相同或比例相同也执行这些步骤。
4. 对 RGB 图调用 Pillow `LANCZOS` 缩放到 `w,h`。选择 `yes` 且至少一边超上限时，
   各轴窗口长度取缩放尺寸与上限的较小值，起点取 `max((缩放尺寸 - 上限) // 2, 0)`。
   两侧相差一个像素时，右侧或下侧多裁一个像素。选择 `no` 时保留缩放后的尺寸。
5. 对结果执行 `astype(float32) / 255.0` 并加回长度为 1 的 batch 轴。即使等尺寸也会量化。
   计算是确定性的，逐帧使用 CPU 内存，无模型及文件读写。

## 执行边界与验收

- 源宽高比、互相冲突的上下限和截断共同决定结果，某条边可能超上限或小于预期下限。
- 上限允许填 0。例如 `7×5` 输入配上限 `0×5`、下限 `0×2` 和 `yes`，裁剪后得到 `[1,2,0,3]`。部分组合会发生零除或触发 Pillow 的零尺寸错误。张量转 NumPy 及 Pillow 转换过程中遇到的 dtype、形状或梯度错误也沿原处理路径传播。
- `tests/test_flow_constrain_image_list.py` 验证接口、列表顺序、像素量化、插值、取整、裁剪及错误。审查记录给出与本机上游实现的逐字节比对结果。
- 算法来源为 pythongosssss 的 `ComfyUI-Custom-Scripts/py/constrain_image.py`，完整 MIT 声明随类保存在 `nodes/constrain_image.py`。
