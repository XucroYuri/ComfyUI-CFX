# Adversarial Review · comfyui_filter_adjust_detail_contrast

reviewer: Verifier
date: 2026-11-30
verdict: PASS

## 接口和许可

从 CFX 的顶层映射和上游的 `ImageDetailContrast` 映射分别实例化节点。两者的 `INPUT_TYPES()`（含提示文本和控件顺序）、`RETURN_TYPES`、`FUNCTION` 与 `apply` 参数签名一致。模块内的 MIT 声明逐行对应上游 LICENSE，署名为 `Copyright (c) 2026 D3voz`。[上游版本](https://github.com/D3voz/comfyui-image-detail-contrast/tree/485a5e246424ce012b998862b45f06d21e8d63b2)

## 独立验收

| 行为 | 检查 |
|---|---|
| 零增益 | 返回同一非连续张量，设备选择调用次数为零。 |
| 边缘与增益 | 在两个不同像素上按归一化高斯核权重独立计算预期结果，考察降对比、增对比、输出限幅和半径大于图像的情形。 |
| 时间平滑 | 五帧已知值逐帧验证两端复制和跨块加权，覆盖块长 1、2、3、8。 |
| 计算块大小 | 对五帧、块长 2 记录三次卷积输入帧数。逐帧模式为 2、2、1，时间平滑为 3、4、2。 |
| GPU | CPU 输入经 CUDA 计算后回到 CPU，数据类型、形状与像素值通过校验。 |

## 与上游对照

使用 PyTorch 2.10.0+cu130、ComfyUI 的 `--cpu` 及默认 CUDA 设备，在独立进程中比较上游与 CFX。CUDA 设备为 NVIDIA GeForce RTX 5060 Ti。

| 计算设备 | 输入设备 | 对照组数 | 最大逐元素绝对误差 |
|---|---|---|---|
| CPU | CPU | 200 | 0 |
| CUDA | CPU、CUDA | 400 | 0 |

样本包含单帧、空批次、非连续输入、1/3/4 通道和 float32/float64。每组样本组合五个对比度值（-1、-0.25、0、0.6、2）、两种时间模式及四种块长（1、2、8、1024）。空间参数含半径 256 和 sigma 128.0，也含半径 1 和 sigma 0.1。比对同时检查形状、步幅、数据类型、输出设备、输入内容和零增益时的对象身份。
