---
name: eeg-preprocess
description: Applies reusable EEG preprocessing including channel selection, filtering, notch, resampling, referencing, bad-channel handling, and artifact cleanup. Use when preparing EEG data for segmentation, feature extraction, training, or inference.
---

# EEG Preprocess

## Purpose

对脑电数据执行统一、可复用的预处理，并保证训练和预测阶段配置一致。

## Default Tool Order

1. `detect_bad_channels`
2. `preprocess_eeg_signal`
3. `clean_artifacts` 按需调用

## Core Rules

- 预处理参数必须显式记录到 `preprocess_spec`
- 训练与预测必须使用同一套关键参数
- 插值、参考、滤波、重采样都要进入元数据
- 伪迹清理做不到高置信自动识别时，要保守处理

## Output

- 预处理后文件
- 最终采样率
- 保留通道
- 坏道和处理策略
- 风险提示
