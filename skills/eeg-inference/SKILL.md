---
name: eeg-inference
description: Runs EEG prediction using saved model metadata, validates compatibility, and reuses the training-time preprocessing and feature configuration. Use when applying an existing EEG model to new data.
---

# EEG Inference

## Purpose

对新脑电数据执行与训练阶段一致的推理流程。

## Tool Order

1. `validate_model_compatibility`
2. `preprocess_eeg_signal`
3. `segment_by_events` 或 `segment_by_windows`
4. `transform_features` 或 `extract_features`
5. `predict_with_model`

## Shortcut

- 若模型包信息完整，优先使用 `run_full_inference_pipeline`

## Hard Rules

- 没有模型元数据时，不进入正式推理
- 需要拟合的特征变换器不得在预测数据上重拟合
- 配置不兼容时，先返回不匹配项，再决定是否继续
