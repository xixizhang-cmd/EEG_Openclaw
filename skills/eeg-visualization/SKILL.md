---
name: eeg-visualization
description: Produces standard EEG result figures (time series, PSD, time-frequency, topomaps, ERP averages, connectivity circle) via unified plotting tools. Use when the user needs static images from Raw or Epochs files after preprocessing or segmentation.
---

# EEG Visualization

## Purpose

将脑电处理结果导出为常见静态图（PNG/SVG 等），供报告或对话中引用路径。底层使用 MNE + Matplotlib（Agg 后端），适合无显示环境。

## Tools（按用途）

| 工具 | 输入数据 | 用途 |
|------|----------|------|
| `plot_eeg_timeseries` | Raw 或 `-epo.fif` | 多通道时域波形（叠放） |
| `plot_eeg_psd` | Raw 或 Epochs | 功率谱密度（Welch） |
| `plot_eeg_time_frequency` | **仅 Epochs** | Morlet 时频（单通道） |
| `plot_eeg_topomap` | Raw 或 Epochs | 频段功率地形 / 时刻电位地形 / ERP 时刻地形 |
| `plot_eeg_erp` | **仅 Epochs** | 叠加平均 ERP（蝴蝶图 + GFP） |
| `plot_eeg_connectivity` | **仅 Epochs** | 频带内通道 Pearson 相关圆图 |

## 调用顺序建议

1. 未知文件结构时先 `inspect_eeg_file`。
2. 需要 Epochs 类图（时频、ERP、连接性）时，确保已有 `-epo.fif` / `_epo.fif`（先 `segment_by_events` 或 `segment_by_windows`）。
3. 拓扑图无电极坐标时，对 Raw/Epochs 设置 `standard_montage`（默认尝试 `standard_1020`）。

## 各工具关键 payload

### 共有

- `input_file`：绝对或相对路径
- `output_dir`：图像输出目录（需可写）
- `output_basename`：可选，文件名前缀（默认取自输入文件名）
- `image_format`：默认 `png`
- `dpi`：默认 `150`

### `plot_eeg_timeseries`

- Raw：`tmin_sec`、`tmax_sec`（默认约 10s 窗）、`channel_names` 可选
- Epochs：`epoch_idx`（默认 0）、`tmin_sec`/`tmax_sec` 可选（在 epoch 内裁剪）

### `plot_eeg_psd`

- `fmin_hz`、`fmax_hz`（默认 1–45）
- `channel_names` 可选

### `plot_eeg_time_frequency`

- `pick_channel`：单通道名（可选，默认保留的第一个 EEG 通道）
- `freqs_hz`：频率序列，默认 2:2:38
- `n_cycles`：与 `freqs_hz` 同形状，或标量扩展
- `baseline`：如 `(tmin, tmax)`，与 `baseline_mode`（有 baseline 时默认 `logratio`，无 baseline 时默认 `mean`）
- `decim`：降采样因子

### `plot_eeg_topomap`

- Raw：**二选一** — `band_fmin_hz` + `band_fmax_hz`（频段平均功率），或 `time_sec` + 可选 `window_sec`（瞬时平均）
- Epochs：仅 `time_sec`（相对 epoch 时间，对叠加平均 ERP 取最近采样时刻）
- `standard_montage`：默认 `standard_1020`；设为 `null` 或 `""` 可跳过自动 montage

### `plot_eeg_erp`

- `channel_names` 可选

### `plot_eeg_connectivity`

- `fmin_hz`、`fmax_hz`：先带通再算相关（默认 8–13）
- `n_lines`：圆图上强调的连接边数上限
- `use_absolute_correlation`：默认 `true`（|r|）

## Rules

- 输出路径写入 `data.figure_path`，向用户展示时给出该路径。
- 拓扑图依赖电极位置；自动 montage 无法匹配时应在风险说明中写明「空间结果仅供参考」。
- 时频、ERP、连接性对试次与事件对齐敏感，需与分段配置一致。
- 不在此 skill 中把单次可视化结果夸大为统计结论。

