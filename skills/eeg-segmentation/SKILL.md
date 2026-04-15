---
name: eeg-segmentation
description: Segments EEG data into event-locked epochs or fixed/sliding windows for downstream modeling. Use when converting continuous EEG into trial-level or window-level samples.
---

# EEG Segmentation

## Purpose

把连续脑电信号切成可用于特征提取和建模的样本。

## Segmentation Modes

- `events`: 使用 `segment_by_events`
- `windows`: 使用 `segment_by_windows`

## Rules

- 事件切分前必须确认 `event_map`
- ERP、P300、MI、SSVEP 默认优先事件切分
- 睡眠、癫痫、疲劳检测默认优先窗口切分
- 时间窗、步长、基线都要显式记录到 `segment_spec`

## Output

- epochs 文件或 segments 文件
- 样本数量
- 类别统计
- 丢弃情况
