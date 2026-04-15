---
name: eeg-tuning
description: Universal two-phase hyperparameter tuning for ALL EEG tasks. Auto-detects task type, selects appropriate parameter search space, and triggers tuning automatically for every supervised EEG processing pipeline. Use when processing any EEG data with labels.
---

# EEG Tuning — Universal Framework

## Core Design Principle

**Every supervised EEG processing task triggers automatic parameter tuning.**  
The tuning framework is task-aware: it detects the task type, selects the correct parameter space, and searches with a two-phase strategy.

## Architecture

```
EEG Data
    ↓
eeg-router (routes to appropriate flow)
    ↓
[Auto-triggered] eeg-tuning
    ├── Task detection: eeg-task-profiler
    ├── Search space: task-specific (see below)
    ├── Phase 1: Random search (80 trials)
    └── Phase 2: Fine search (50 trials)
    ↓
Best params → eeg-feature-strategy → eeg-modeling
```

## Task-Specific Tuning Spaces

### motor_imagery
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_low` | [0.5, 2, 4, 6, 8, 10] Hz | μ节律下界 |
| `bp_high` | [28, 32, 36, 40, 45, 50, 60] Hz | β节律上界 |
| `tmin` | [-1.5, -1.0, -0.5] s | Epoch起点 |
| `tmax` | [2.5, 3.0, 3.5, 4.0, 4.5] s | Epoch终点 |
| `csp_n` | [2, 4, 6, 8, 10] | CSP分量数 |
| `classifier` | [lda, svm_rbf, svm_linear] | 分类器 |

### ssvep
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_low` | [5, 8, 10] Hz | 刺激频段下界 |
| `bp_high` | [40, 50, 60, 80] Hz | 刺激频段上界 |
| `n_harmonics` | [1, 2, 3, 4, 5] | 谐波次数 |
| `cca_components` | [4, 6, 8, 10, 15] | CCA分量数 |
| `classifier` | [lda, svm_rbf] | 分类器 |

### erp / p300
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_low` | [0.1, 0.5, 1.0, 2.0] Hz | 低频滤波 |
| `bp_high` | [15, 20, 25, 30, 40] Hz | 高频滤波 |
| `tmin` | [-0.5, -0.2, 0.0] s | 分段起点 |
| `tmax` | [0.3, 0.5, 0.7, 1.0] s | 分段终点 |
| `baseline_window` | [(-0.2,0), (-0.1,0), (-0.5,0)] | 基线校正窗口 |
| `classifier` | [lda, svm_rbf, svm_linear] | 分类器 |

### sleep_staging
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_delta` | [0.5, 1.0, 2.0] Hz | Delta频段下界 |
| `bp_theta` | [4.0, 6.0, 8.0] Hz | Theta频段上界 |
| `bp_alpha` | [8.0, 10.0, 12.0] Hz | Alpha频段 |
| `bp_beta` | [13.0, 15.0, 20.0, 30.0] Hz | Beta频段 |
| `epoch_len` | [20, 30] s | 睡眠epoch长度 |
| `classifier` | [lda, svm_rbf, rf] | 分类器 |

### seizure_detection
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_low` | [0.5, 1.0, 2.0] Hz | 癫痫尖峰低频 |
| `bp_high` | [20, 30, 40, 50] Hz | 癫痫尖峰高频 |
| `window_len` | [1.0, 2.0, 5.0] s | 检测窗口 |
| `threshold` | [0.5, 1.0, 2.0, 3.0, 5.0] | 能量阈值倍数 |
| `detector` | [threshold, one_class_svm] | 检测方法 |

### emotion_stress / fatigue_detection
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_low` | [0.5, 2.0, 4.0] Hz | 低频特征 |
| `bp_high` | [30.0, 45.0, 50.0] Hz | 高频特征 |
| `band_features` | [delta, theta, alpha, beta] 组合 | 目标频段 |
| `classifier` | [lda, svm_rbf, rf] | 分类器 |

### resting_state
| 参数 | 搜索范围 | 说明 |
|------|---------|------|
| `bp_delta` | [0.5, 4.0] Hz | Delta功率 |
| `bp_theta` | [4.0, 8.0] Hz | Theta功率 |
| `bp_alpha` | [8.0, 13.0] Hz | Alpha功率 |
| `bp_beta` | [13.0, 30.0] Hz | Beta功率 |
| `epoch_len` | [2.0, 5.0, 10.0] s | 分析窗口 |
| `classifier` | [lda, svm_rbf] | 分类器 |

## Tool Order

1. `tune_eeg_pipeline` — 执行任务自识别 + 两阶段调优
2. `get_tuning_results` — 获取调优结果

## Tuning Flow (for each task)

```
1. 自动任务检测
   └── 调用 eeg-task-profiler 获取 task_type
           ↓
2. 选择参数空间
   └── 根据 task_type 查表选 search_space
           ↓
3. Phase 1 — 随机搜索 (默认80 trials)
   └── 宽范围随机采样，快速定位
           ↓
4. Phase 2 — 精细搜索 (默认50 trials)
   └── 在 Phase 1 最优附近小范围搜索
           ↓
5. 输出最优参数 → 注入后续 pipeline
```

## Auto-Trigger Rules

| 条件 | 行为 |
|------|------|
| 有标签 + 监督学习任务 | **自动触发**调优 |
| 无标签（聚类/无监督） | 跳过调优，提示用户 |
| 检测任务（seizure等） | 触发调优（阈值/参数） |
| resting_state（无标签） | 仅报告最优频段，不调分类器 |

## Output

- 每任务最优参数 (`best_params`)
- 总体交叉验证准确率 (`overall_accuracy`)
- 完整搜索历史 (`all_trials_phase1`, `all_trials_phase2`)
- 调优报告 (`tuning_results.json`)

## Integration with eeg-router

eeg-router 在检测到监督学习任务时，应自动：
1. 调用 `tune_eeg_pipeline`
2. 将返回的 `best_params` 注入后续 `extract_features` / `train_model` 步骤
3. 确保训练和推理使用同一套调优后的参数
