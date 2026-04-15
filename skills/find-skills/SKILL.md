---
name: find-skills
description: 技能发现和搜索工具，帮助用户快速查找和发现可用的技能。
---

# 技能发现器 (Find Skills)

这是一个强大的技能发现和搜索工具，能够帮助用户快速查找、发现和管理可用的技能。

## 核心功能

### 🔍 **智能搜索**
- **关键词搜索**: 基于技能名称、描述搜索
- **分类浏览**: 按功能分类浏览技能
- **标签过滤**: 使用标签筛选技能
- **相关性排序**: 按相关性排序搜索结果

### 📊 **技能分析**
- **技能详情**: 显示技能的详细信息
- **依赖关系**: 分析技能间的依赖关系
- **兼容性**: 检查技能兼容性
- **性能评估**: 评估技能性能表现

### 🎯 **个性化推荐**
- **使用历史**: 基于使用历史推荐
- **兴趣匹配**: 根据兴趣推荐相关技能
- **技能组合**: 推荐技能组合使用
- **学习路径**: 推荐技能学习路径

### 📋 **技能管理**
- **技能安装**: 一键安装技能
- **技能更新**: 检查并更新技能
- **技能卸载**: 安全卸载技能
- **技能备份**: 备份技能配置

## 使用方法

### 基础搜索
```bash
# 搜索技能
python3 scripts/find_skills.py --search "数据分析"

# 按分类浏览
python3 scripts/find_skills.py --category "数据处理"

# 使用标签过滤
python3 scripts/find_skills.py --tags "python,api,web"
```

### 高级搜索
```bash
# 组合搜索
python3 scripts/find_skills.py --search "图像识别" --category "AI" --tags "computer_vision"

# 按评分筛选
python3 scripts/find_skills.py --min-rating 4.0

# 按安装时间排序
python3 scripts/find_skills.py --sort "install_date"
```

### 技能分析
```bash
# 分析技能详情
python3 scripts/find_skills.py --analyze "data-analysis"

# 检查依赖关系
python3 scripts/find_skills.py --dependencies "web-scraper"

# 评估兼容性
python3 scripts/find_skills.py --compatibility "all"
```

### 个性化推荐
```bash
# 获取推荐
python3 scripts/find_skills.py --recommend

# 基于兴趣推荐
python3 scripts/find_skills.py --recommend --interests "AI,机器学习"

# 技能组合推荐
python3 scripts/find_skills.py --combinations
```

## 配置选项

### 搜索配置
- **search_mode**: 搜索模式 (关键词/分类/标签)
- **max_results**: 最大结果数 (默认: 10)
- **sort_by**: 排序方式 (相关性/评分/安装时间)
- **filter_criteria**: 过滤条件

### 推荐配置
- **recommendation_algorithm**: 推荐算法 (协同过滤/内容过滤)
- **max_recommendations**: 最大推荐数 (默认: 5)
- **similarity_threshold**: 相似度阈值 (默认: 0.7)
- **update_frequency**: 更新频率 (默认: 每日)

### 管理配置
- **auto_update**: 自动更新 (默认: true)
- **backup_enabled**: 备份功能 (默认: true)
- **cleanup_old**: 清理旧版本 (默认: true)
- **verify_integrity**: 验证完整性 (默认: true)

## 文件结构

```
find-skills/
├── SKILL.md                 # 技能说明
├── scripts/                 # 脚本目录
│   ├── find_skills.py       # 主搜索脚本
│   ├── skill_analyzer.py    # 技能分析器
│   ├── skill_recommender.py # 技能推荐器
│   ├── skill_manager.py     # 技能管理器
│   ├── skill_browser.py     # 技能浏览器
│   └── skill_validator.py   # 技能验证器
├── data/                    # 数据目录
│   ├── skills_index.json    # 技能索引
│   ├── user_preferences.json # 用户偏好
│   └── recommendation_cache.json # 推荐缓存
├── config/                  # 配置目录
│   ├── search_config.yaml   # 搜索配置
│   ├── recommendation_config.yaml # 推荐配置
│   └── management_config.yaml # 管理配置
└── templates/               # 模板目录
    ├── skill_template.yaml  # 技能模板
    └── report_template.yaml # 报告模板
```

## 示例输出

### 技能搜索结果
```
=== 技能搜索结果 ===

🔍 搜索关键词: "数据分析"

找到 12 个相关技能:

1. 📊 data-analysis (评分: 4.8/5.0)
   描述: 强大的数据分析工具包
   分类: 数据处理
   标签: python, statistics, visualization
   安装次数: 1,234

2. 📈 ai-data-analysis (评分: 4.6/5.0)
   描述: AI增强的数据分析技能
   分类: AI/ML
   标签: machine_learning, AI, big_data
   安装次数: 856

3. 📋 data-analyst (评分: 4.4/5.0)
   描述: 专业的数据分析助手
   分类: 数据科学
   标签: analytics, reporting, business_intelligence
   安装次数: 642

...

💡 推荐操作:
   • 运行 'python3 scripts/find_skills.py --analyze data-analysis' 查看详情
   • 运行 'python3 scripts/find_skills.py --recommend' 获取个性化推荐
```

### 技能分析报告
```
=== 技能分析报告 ===

📊 技能: data-analysis

基本信息:
- 版本: 1.2.0
- 大小: 2.3 MB
- 安装时间: 2026-03-19 10:30:00
- 最后更新: 2026-03-18 15:45:00

依赖关系:
- 必需依赖: numpy, pandas, matplotlib
- 可选依赖: scipy, seaborn, plotly
- 冲突依赖: 无

性能评估:
- 启动时间: 1.2s
- 内存使用: 128MB
- CPU使用率: 5%
- 响应时间: 0.8s

兼容性:
- Python版本: 3.7+
- 操作系统: Windows, macOS, Linux
- OpenClaw版本: >=2.0

使用建议:
- 适合处理中等规模数据集
- 建议定期更新依赖包
- 可配合visualization技能使用
```

### 个性化推荐
```
=== 个性化技能推荐 ===

🎯 基于您的使用历史推荐:

1. 🚀 web-scraper (评分: 4.7/5.0)
   推荐理由: 您经常使用数据处理技能，网页抓取可能很有用
   匹配度: 85%

2. 📊 visualization (评分: 4.5/5.0)
   推荐理由: 与您的数据分析技能完美配合
   匹配度: 92%

3. 🤖 ml-models (评分: 4.6/5.0)
   推荐理由: 扩展您的AI能力，支持机器学习模型
   匹配度: 78%

4. 📈 reporting (评分: 4.4/5.0)
   推荐理由: 帮助您更好地展示数据分析结果
   匹配度: 73%

5. 🔄 automation (评分: 4.3/5.0)
   推荐理由: 自动化您的数据分析流程
   匹配度: 68%

💡 技能组合建议:
   data-analysis + visualization + reporting = 完整的数据分析工作流
```

## 技术特性

### 搜索算法
- **全文搜索**: 支持全文搜索和模糊匹配
- **语义搜索**: 基于语义的相关性计算
- **机器学习**: 使用机器学习模型优化搜索结果
- **实时索引**: 支持实时索引和搜索

### 推荐系统
- **协同过滤**: 基于用户行为的协同过滤
- **内容过滤**: 基于技能内容的推荐
- **混合推荐**: 结合多种推荐算法
- **实时更新**: 实时更新推荐结果

### 性能优化
- **缓存机制**: 智能缓存搜索结果
- **索引优化**: 优化搜索索引结构
- **并行处理**: 支持并行搜索和处理
- **增量更新**: 支持增量更新和索引

## 依赖要求

- Python 3.7+
- 搜索引擎库
- 机器学习库 (可选)
- 数据处理库
- 配置文件解析库

## 注意事项

1. **隐私保护**: 用户搜索历史和偏好数据都经过加密处理
2. **性能影响**: 搜索功能对系统性能影响很小
3. **数据安全**: 所有数据都存储在本地，不会上传到外部服务器
4. **用户控制**: 用户可以随时清除搜索历史和偏好数据