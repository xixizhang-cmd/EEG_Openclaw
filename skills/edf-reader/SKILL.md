---
name: edf-reader
description: EDF (European Data Format) 文件读取和分析技能，专门用于处理脑电数据文件。
---

# EDF文件读取器

支持读取和分析EDF (European Data Format) 格式的脑电数据文件，提供完整的数据解析和可视化功能。

## 功能

- **文件头解析**: 读取EDF文件基本信息和元数据
- **信号分析**: 解析所有信号通道的详细信息
- **数据提取**: 提取原始数据并转换为物理量
- **格式转换**: 支持将EDF数据转换为其他格式

## 支持的文件格式

- `.edf` - European Data Format标准格式
- `.bdf` - Biosemi Data Format (EDF扩展格式)

## 使用方法

### 基础信息读取

```bash
# 读取EDF文件基本信息
python3 scripts/edf_reader.py <edf文件>

# 示例
python3 scripts/edf_reader.py brain_data.edf
```

### 完整数据分析

```bash
# 完整分析EDF文件结构
python3 scripts/edf_analyzer.py <edf文件>

# 示例
python3 scripts/edf_analyzer.py brain_data.edf
```

### 数据导出

```bash
# 导出为CSV格式
python3 scripts/edf_to_csv.py <edf文件> [输出目录]

# 示例
python3 scripts/edf_to_csv.py brain_data.edf ./output
```

## 输出信息

### 文件头信息
- 版本信息
- 患者信息
- 记录信息
- 开始日期和时间
- 信号数量和记录数

### 通道信息
- 信号标签
- 传感器类型
- 物理单位
- 量程范围
- 数字范围
- 预滤波信息

### 数据统计
- 每个通道的采样点数
- 数据范围
- 基本统计信息

## 示例输出

```
============================================================
EDF文件分析报告
============================================================
版本: 0.2.0
患者信息: Male, 25, Healthy
记录信息: Resting state EEG
开始日期: 19.03.2026
开始时间: 14:00:00
头部大小: 2048 字节
记录数量: 10
记录时长: 1.0 秒
信号数量: 19
总时长: 10.0 秒

通道 1: EEG Fp1
  传感器类型: Ag/AgCl electrode
  物理单位: uV
  量程: -500.0 - 500.0
  数字范围: -32768 - 32767
  预滤波: HP:0.1Hz LP:75Hz
```

## 技术规格

- **EDF版本**: 支持0.1-0.4版本
- **数据格式**: 16位整数
- **采样率**: 支持各种采样率
- **通道数**: 支持多通道记录
- **文件大小**: 支持大文件处理

## 依赖

- Python 3.6+
- 标准库: struct, datetime, os
- 可选: numpy, pandas (用于高级分析)