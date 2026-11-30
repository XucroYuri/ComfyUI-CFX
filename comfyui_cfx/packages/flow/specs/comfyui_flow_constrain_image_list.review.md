# Adversarial Review · comfyui_flow_constrain_image_list

reviewer: Adversary
date: 2026-11-30
verdict: PASS

## 接口与许可

- 与本机 `comfyui-custom-scripts/py/constrain_image.py` 对照。必填输入的名称、顺序、类型、默认值与选项，以及输出名称、列表标记和执行方法一致。CFX 使用自己的 ID、显示名与分类。
- 从 CFX 总注册表取到新节点。发布过的 `CFXConstrainImage` 类与基线 AST 相同，原有四项行为测试通过。
- 源文件的完整 MIT 声明与上游 `LICENSE` 逐行一致，版权为 `Copyright (c) 2023 pythongosssss`。

## 可复验结果

- 使用本机 PyTorch `2.10.0+cu130`、NumPy `2.5.4`、Pillow `13.0.0`。原版源码 SHA-256 为 `13654ae2d619780313bd0d50eba44def034c4731fb253743fbe2edfa1cac03f9`。
- `tests/test_flow_constrain_image_list.py` 在旁装上游时对 7 组几何、RGB/RGBA、四种输入 dtype、`yes`/`no` 和 CPU/CUDA 输入做差分。224 次调用各给三帧，672 个输出的尺寸、设备、dtype 与像素字节全部一致。
- 固定随机种子额外抽取 512 组宽高和上下限，每组试两种裁剪方式。920 次成功的双帧输出逐字节一致，另有 72 次 `ZeroDivisionError` 和 32 次 `ValueError`，异常类型与消息一致。
- 比较空 batch、非连续输入、双通道、单通道、bfloat16 和带梯度输入，逐项匹配输出或原版异常。在 `7×5` 上测试了零宽裁剪能返回空 RGB 帧的分支。
- 通过本机 ComfyUI `execution.get_output_data` 分别执行两组不同宽高比的 batch（2 帧与 3 帧）。下游原生 `ImageInvert` 收到五个独立 IMAGE，顺序、尺寸和最终像素字节与原版一致。
