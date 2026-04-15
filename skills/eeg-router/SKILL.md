---
name: eeg-router
description: Routes EEG requests into inspect, preprocess, segment, feature extraction, train, predict, evaluate, report, or full pipeline flows. Use when the user asks to process EEG data, train a model, run inference, validate compatibility, or generate EEG analysis outputs.
---

# EEG Router

## Purpose

统一识别当前任务目标，并决定后续应调用哪些通用脑电工具。

## Flow Selection

- `inspect`: 只看文件和元数据
- `preprocess`: 只做预处理
- `segment`: 只做切分
- `feature_extract`: 只提特征
- `train`: 训练模型
- `predict`: 用已有模型预测
- `evaluate`: 用标签评估模型
- `report`: 只整理报告
- `visualize`: 只出图（时域、PSD、时频、拓扑、ERP、连接性圆图）
- `full_pipeline`: 从原始数据跑到结果

## Required Checks

1. 先确认输入数据路径
2. 判断是否有事件或标签
3. 判断是否已有模型和元数据
4. 判断当前是分类、回归还是检测
5. 缺参数时先停下并列出缺失项

## Default Tool Order

1. `inspect_eeg_file`
2. `extract_event_table` 或 `extract_label_table`
3. `summarize_dataset`
4. `validate_dataset`
5. 按目标继续调用预处理、切分、特征、训练、推理、评估、报告、可视化工具（见 `eeg-visualization`）

## Hard Rules

- 没有标签或事件时，不进入监督训练
- 没有模型时，不进入预测
- 模型预测前，先做 `validate_model_compatibility`
- 任务类型不明确时，优先走检查流程

