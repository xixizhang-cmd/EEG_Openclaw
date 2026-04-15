---
name: eeg-reporter
description: Generates structured EEG processing reports that summarize dataset properties, preprocessing, segmentation, features, models, evaluation, and risks. Use when the user needs a reusable summary of an EEG workflow or result.
---

# EEG Reporter

## Purpose

汇总整个脑电处理流程的结构化结果。

## Tool Usage

- `generate_eeg_report`

## Report Sections

- 数据概览
- 预处理配置
- 切分配置
- 特征配置
- 模型信息
- 评估指标
- 风险和限制

## Rules

- 报告必须包含关键配置，保证结果可复现
- 不能把训练集效果表述成泛化能力
- 有假设时必须写入风险区
