---
name: eeg-feature-strategy
description: Selects EEG feature methods by task type and ensures the same feature definition is reused in training and inference. Use when extracting or transforming EEG features for modeling.
---

# EEG Feature Strategy

## Purpose

根据任务类型选择合适的特征方案，并固定特征定义。

## Supported Methods

- `csp`
- `bandpower`
- `psd`
- `entropy`
- `hjorth`
- `raw_timeseries`

## Tool Usage

- 训练期拟合特征变换器：`extract_features`
- 推理期复用训练变换器：`transform_features`

## Task Hints

- MI 类优先 `csp` 或 `bandpower`
- ERP/P300 可先用 `raw_timeseries` 或时窗统计扩展
- SSVEP 优先 `psd` 或后续扩展频率方法
- 长时窗口任务优先 `bandpower`、`entropy`、`hjorth`

## Hard Rules

- 训练和预测必须使用同一个 `feature_spec`
- 需要拟合的特征变换器只能在训练集上拟合
- 任务不匹配时，不强行使用 CSP
