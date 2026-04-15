---
name: self-improving-agent
description: 自我改进代理技能，能够持续学习和优化自身能力，主动发现并解决性能问题。
---

# 自我改进代理 (Self-Improving Agent)

这是一个能够持续学习和优化的智能代理技能，通过自我反思和改进来不断提升性能。

## 核心功能

### 🔄 **持续学习**
- **经验积累**: 记录每次交互的经验和教训
- **模式识别**: 识别成功和失败的模式
- **知识更新**: 自动更新和优化知识库

### 📊 **性能监控**
- **响应时间**: 监控任务执行效率
- **准确率**: 跟踪任务完成质量
- **资源使用**: 监控CPU、内存等资源消耗

### 💡 **自我反思**
- **定期回顾**: 定期分析历史交互记录
- **问题诊断**: 识别性能瓶颈和改进机会
- **策略优化**: 自动调整工作策略

### 🎯 **主动改进**
- **技能升级**: 自动识别并学习新技能
- **流程优化**: 优化任务执行流程
- **错误预防**: 预防常见错误的发生

## 使用方法

### 基础使用
```bash
# 启用自我改进模式
python3 scripts/enable_self_improvement.py

# 查看改进建议
python3 scripts/improvement_suggestions.py

# 执行自我评估
python3 scripts/self_assessment.py
```

### 高级配置
```bash
# 配置改进策略
python3 scripts/configure_improvement.py --strategy adaptive

# 设置学习目标
python3 scripts/set_learning_goals.py --goal efficiency --target 0.8

# 导出改进报告
python3 scripts/export_improvement_report.py --format json
```

## 配置选项

### 学习策略
- **adaptive**: 自适应学习（默认）
- **aggressive**: 积极改进模式
- **conservative**: 保守改进模式
- **balanced**: 平衡改进模式

### 监控指标
- **response_time**: 响应时间
- **accuracy**: 准确率
- **resource_usage**: 资源使用率
- **user_satisfaction**: 用户满意度

### 改进周期
- **daily**: 每日改进
- **weekly**: 每周改进
- **monthly**: 每月改进
- **adaptive**: 自适应周期

## 文件结构

```
self-improving-agent/
├── SKILL.md                 # 技能说明
├── scripts/                 # 脚本目录
│   ├── enable_self_improvement.py    # 启用自我改进
│   ├── improvement_suggestions.py    # 改进建议
│   ├── self_assessment.py           # 自我评估
│   ├── configure_improvement.py     # 配置改进策略
│   ├── set_learning_goals.py       # 设置学习目标
│   ├── export_improvement_report.py # 导出改进报告
│   └── performance_monitor.py       # 性能监控
├── data/                    # 数据目录
│   ├── experiences.json      # 经验记录
│   ├── performance_data.json # 性能数据
│   └── improvement_log.json  # 改进日志
└── config/                  # 配置目录
    ├── learning_strategy.yaml # 学习策略配置
    └── improvement_goals.yaml # 改进目标配置
```

## 示例输出

### 改进建议
```
=== 自我改进建议 ===

📈 性能改进:
1. 响应时间优化: 当前 2.3s → 目标 <1.5s
2. 内存使用优化: 当前 512MB → 目标 <256MB
3. 错误率降低: 当前 5% → 目标 <1%

🎯 学习目标:
1. 新增数据分析技能
2. 优化文件处理流程
3. 提升多语言处理能力

🔄 建议行动:
1. 启用性能监控
2. 设置定期评估
3. 建立反馈机制
```

### 自我评估报告
```
=== 自我评估报告 ===

📊 整体评分: 78/100

✅ 优势:
- 响应速度快 (85/100)
- 准确率高 (92/100)
- 资源使用合理 (76/100)

⚠️ 改进空间:
- 内存使用优化 (65/100)
- 错误处理 (70/100)
- 学习速度 (68/100)

📋 改进计划:
1. 优化内存管理 (优先级: 高)
2. 增强错误处理 (优先级: 中)
3. 加速学习过程 (优先级: 中)
```

## 技术特性

### 学习算法
- **强化学习**: 基于反馈调整行为
- **监督学习**: 从成功案例中学习
- **无监督学习**: 从数据中发现模式

### 反馈机制
- **即时反馈**: 实时调整策略
- **周期性反馈**: 定期回顾和优化
- **用户反馈**: 基于用户评价改进

### 预测能力
- **性能预测**: 预测任务执行时间
- **风险评估**: 评估任务失败风险
- **资源需求**: 预测资源需求

## 依赖要求

- Python 3.7+
- 基础数据处理库
- 配置文件解析库
- 日志记录系统

## 注意事项

1. **隐私保护**: 所有改进数据都经过匿名化处理
2. **性能影响**: 自我改进功能会增加少量资源消耗
3. **数据安全**: 改进数据存储在本地，不会上传到外部服务器
4. **用户控制**: 用户可以随时启用/禁用自我改进功能