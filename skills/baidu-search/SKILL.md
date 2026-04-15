---
name: baidu-search
description: 使用百度AI进行智能搜索和知识查询。当用户需要：(1) 搜索中文网页内容，(2) 查询专业知识，(3) 获取中文语境下的信息，(4) 实时网络搜索时触发。支持脑电、医学、科技等各类专业领域知识搜索。
---

# 百度智能搜索

通过百度千帆AI Search API进行实时网页搜索，特别适合中文内容搜索。

## 功能

- **网页搜索**: 实时搜索百度网页结果
- **中文优化**: 针对中文内容优化，结果更准确
- **专业搜索**: 支持各类专业领域知识搜索

## 获取API Key

1. 登录 [百度智能云AppBuilder](https://console.bce.baidu.com/ai/app/)
2. 创建应用或使用已有应用
3. 获取 **AppBuilder API Key**

## 配置

```bash
export BAIDU_APPBUILDER_KEY="your_appbuilder_api_key"
```

## 使用方法

### 网页搜索

```bash
# 基本搜索
python3 scripts/baidu_web_search.py "脑电图的基本原理"

# 指定结果数量
python3 scripts/baidu_web_search.py "EEG应用" --top-k 5

# JSON格式输出
python3 scripts/baidu_web_search.py "α波的作用" --output json

# 简要输出（只显示标题和链接）
python3 scripts/baidu_web_search.py "脑电波类型" --output brief
```

### 千帆大模型对话（可选）

如果需要AI对话能力：

```bash
export QIANFAN_API_KEY="your_qianfan_api_key"
export QIANFAN_SECRET_KEY="your_qianfan_secret_key"

python3 scripts/baidu_qianfan.py "请解释脑电图的工作原理"
```

## 输出格式

| 格式 | 说明 |
|------|------|
| `text` | 详细格式，包含标题、链接、摘要 |
| `json` | 原始JSON响应 |
| `brief` | 简要格式，只显示标题和链接 |

## 示例查询

```bash
# 脑电知识搜索
python3 scripts/baidu_web_search.py "脑电波类型及其含义"
python3 scripts/baidu_web_search.py "EEG在医学诊断中的应用"
python3 scripts/baidu_web_search.py "脑电图检查注意事项"

# 专业领域搜索
python3 scripts/baidu_web_search.py "机器学习在脑电分析中的应用"
python3 scripts/baidu_web_search.py "最新脑机接口技术进展"
```
