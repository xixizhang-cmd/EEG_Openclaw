---
name: long-task-executor
description: 长任务执行策略技能。当任务超过5分钟、涉及模型训练、数据批量处理或循环迭代等长任务时，主动使用 sessions_spawn 隔离执行，不阻塞主会话。默认1小时超时，结果通过 announce 推送到当前会话。
---

# Long Task Executor - 长任务执行策略

## 触发条件

满足任一即应使用子代理隔离执行：

| 条件 | 示例 |
|------|------|
| 任务超过5分钟 | 预处理、特征提取单个或批量文件 |
| 模型训练 | train_model、cross_validate_model、hyperparameter search |
| 数据批量处理 | 批量EDF文件、多被试pipeline |
| 循环迭代任务 | 嵌套交叉验证、多次实验循环 |
| 用户未明确要求同步等待 | 后台运行、异步处理 |

## 执行策略

### 核心调用方式

```python
sessions_spawn(
    task="<完整任务描述，含 task_type、路径、参数与上下文>",
    runtime="subagent",
    runTimeoutSeconds=3600,  # 默认1小时超时
    mode="run",
    delivery={
        "mode": "announce",  # 结果推送回当前会话
        "channel": "webchat"
    }
)
```

### 超时参考

| 任务类型 | 建议超时 |
|---------|----------|
| 脑电预处理（单/多文件） | 10–30 分钟 |
| 特征提取 + 单被试训练 | 15–45 分钟 |
| 批量被试或嵌套交叉验证 | 1–2 小时 |
| EDF 批量滤波/转码 | 5–15 分钟 |

## 决策流程

```
任务到达
    │
    ▼
┌─────────────────────────────┐
│ 满足长任务触发条件？          │
│ - 预计 > 5分钟               │
│ - 模型训练/批量处理/循环迭代  │
└─────────────────────────────┘
    │                    │
   是                   否
    ▼                    ▼
 sessions_spawn      同步执行
 (隔离 + announce)     (invoke_tool)
```

## Task 描述模板

```
## Task Type: <任务类型>
## Input: <输入路径/参数>
## Output: <预期输出>
## Context: <相关背景>

<完整执行步骤>
```

## 状态保持

长任务开始前，将任务概述写入：
- `memory/YYYY-MM-DD.md` - 任务日志
- `HEARTBEAT.md` - 进度检查点

便于子代理失败后主会话恢复上下文。

## 注意事项

- task 描述必须包含 **task_type** 与关键参数，避免子代理歧义
- 复杂任务分阶段 checkpoint
- 覆写、删除等敏感操作需在主会话确认
- 隔离环境继承父workspace，可访问相同工具和文件
