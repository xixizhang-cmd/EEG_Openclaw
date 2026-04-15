---
name: eeg-intake
description: Inspects EEG files, extracts events or labels, and checks whether the data is usable for downstream EEG workflows. Use when starting any EEG task with raw files, unknown metadata, or uncertain label availability.
---

# EEG Intake

## Purpose

完成脑电数据接入前检查，确定数据是否可进入后续流程。

## Tool Order

1. `inspect_eeg_file`
2. `extract_event_table`
3. `extract_label_table`
4. `summarize_dataset`
5. `validate_dataset`

## Checkpoints

- 文件格式是否支持
- 采样率是否合理
- EEG 通道是否存在
- 事件是否可解析
- 标签是否存在且能对齐
- 数据更适合事件切分还是窗口切分

## Output

- 数据概览
- 事件/标签情况
- 是否可训练
- 是否可预测
- 下一步建议
