---
name: eeg-evaluation
description: Evaluates EEG model predictions with task-appropriate metrics for classification, regression, or detection. Use when the user needs quantitative assessment of EEG model outputs or datasets.
---

# EEG Evaluation

## Purpose

对脑电模型输出做统一评估。

## Tool Usage

- 已有预测结果时：`evaluate_predictions`
- 从原始数据直接评估时：`evaluate_model_on_dataset`

## Metrics

- 分类: `accuracy` `balanced_accuracy` `precision` `recall` `f1` `auc` `kappa`
- 回归: `mae` `rmse` `r2`
- 检测: `sensitivity` `specificity` `false_alarm_rate`

## Rules

- 指标要与 `task_mode` 一致
- 二分类且有置信分数时，优先补 `auc`
- 多分类时保留混淆矩阵和逐类指标
