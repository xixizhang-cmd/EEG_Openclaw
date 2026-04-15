---
name: eeg-modeling
description: Trains EEG classification, regression, or detection models and saves reusable metadata for later inference. Use when building EEG models from extracted features.
---

# EEG Modeling

## Purpose

训练脑电模型，并保存后续推理所需的全部元数据。

## Supported Modes

- `classification`
- `regression`
- `detection`

## Supported Models

- 分类: `lda` `svm` `logreg` `rf`
- 回归: `ridge` `svr` `rf_regressor`
- 检测: `threshold` `one_class_svm` `isolation_forest`

## Tool Order

1. `cross_validate_model`
2. `train_model`

## Hard Rules

- 训练时要保存 `task_spec`
- 训练时要保存 `preprocess_spec`
- 训练时要保存 `segment_spec`
- 训练时要保存 `feature_spec`
- 训练结果不能只报训练集效果，优先给交叉验证结果
