---
name: eeg-task-profiler
description: Profiles EEG task type and recommends segmentation, frequency bands, feature methods, and model direction. Use when the user provides EEG data but the paradigm, target type, or downstream processing strategy is unclear.
---

# EEG Task Profiler

## Purpose

根据数据结构和任务描述，推断最可能的脑电任务类型，并给出推荐策略。

## Supported Task Types

- `motor_imagery`
- `motor_execution`
- `erp`
- `p300`
- `ssvep`
- `resting_state`
- `emotion_stress`
- `sleep_staging`
- `seizure_detection`
- `fatigue_detection`
- `continuous_regression`
- `generic_epoch_classification`
- `generic_window_classification`

## Profiling Logic

1. 有明确刺激事件且按试次组织，优先考虑 epoch 类任务
2. 有长时连续标注或固定窗标签，优先考虑 window 类任务
3. 没有标签时，只输出候选任务和风险，不直接假定监督目标

## Output

- `task_type`
- `task_mode`
- 推荐频段
- 推荐切分方式
- 推荐特征方法
- 推荐模型类型
- 风险和假设
