#!/usr/bin/env python3
"""
生成改进建议
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

def load_data():
    """加载所有数据文件"""
    data_dir = Path(__file__).resolve().parents[1] / "data"
    
    try:
        with open(data_dir / "experiences.json", 'r', encoding='utf-8') as f:
            experiences = json.load(f)
    except FileNotFoundError:
        experiences = {"experiences": [], "patterns": {}, "success_rate": 0.0, "total_interactions": 0, "successful_interactions": 0}
    
    try:
        with open(data_dir / "performance_data.json", 'r', encoding='utf-8') as f:
            performance_data = json.load(f)
    except FileNotFoundError:
        performance_data = {"response_times": [], "accuracy_scores": [], "resource_usage": [], "error_rates": [], "start_time": datetime.now().isoformat()}
    
    try:
        with open(data_dir / "improvement_log.json", 'r', encoding='utf-8') as f:
            improvement_log = json.load(f)
    except FileNotFoundError:
        improvement_log = {"improvements": [], "last_review": datetime.now().isoformat()}
    
    return experiences, performance_data, improvement_log

def analyze_performance(performance_data):
    """分析性能数据"""
    analysis = {}
    
    # 响应时间分析
    if performance_data["response_times"]:
        avg_response_time = sum(performance_data["response_times"]) / len(performance_data["response_times"])
        max_response_time = max(performance_data["response_times"])
        analysis["response_time"] = {
            "average": avg_response_time,
            "max": max_response_time,
            "status": "good" if avg_response_time < 2.0 else "needs_improvement"
        }
    else:
        analysis["response_time"] = {"average": 0, "max": 0, "status": "no_data"}
    
    # 准确率分析
    if performance_data["accuracy_scores"]:
        avg_accuracy = sum(performance_data["accuracy_scores"]) / len(performance_data["accuracy_scores"])
        analysis["accuracy"] = {
            "average": avg_accuracy,
            "status": "good" if avg_accuracy > 0.8 else "needs_improvement"
        }
    else:
        analysis["accuracy"] = {"average": 0, "status": "no_data"}
    
    # 错误率分析
    if performance_data["error_rates"]:
        avg_error_rate = sum(performance_data["error_rates"]) / len(performance_data["error_rates"])
        analysis["error_rate"] = {
            "average": avg_error_rate,
            "status": "good" if avg_error_rate < 0.05 else "needs_improvement"
        }
    else:
        analysis["error_rate"] = {"average": 0, "status": "no_data"}
    
    return analysis

def generate_suggestions(experiences, performance_analysis, improvement_log):
    """生成改进建议"""
    suggestions = []
    
    # 性能改进建议
    if performance_analysis["response_time"]["status"] == "needs_improvement":
        suggestions.append({
            "category": "performance",
            "priority": "high",
            "title": "响应时间优化",
            "description": f"当前平均响应时间 {performance_analysis['response_time']['average']:.2f}s，建议优化到 <2.0s",
            "actions": [
                "优化算法效率",
                "减少不必要的计算",
                "使用缓存机制",
                "并行处理任务"
            ]
        })
    
    if performance_analysis["accuracy"]["status"] == "needs_improvement":
        suggestions.append({
            "category": "quality",
            "priority": "high",
            "title": "准确率提升",
            "description": f"当前准确率 {performance_analysis['accuracy']['average']:.2%}，建议提升到 >80%",
            "actions": [
                "改进错误处理机制",
                "增加验证步骤",
                "优化决策算法",
                "增加用户反馈"
            ]
        })
    
    if performance_analysis["error_rate"]["status"] == "needs_improvement":
        suggestions.append({
            "category": "reliability",
            "priority": "medium",
            "title": "错误率降低",
            "description": f"当前错误率 {performance_analysis['error_rate']['average']:.2%}，建议降低到 <5%",
            "actions": [
                "加强输入验证",
                "增加异常处理",
                "改进日志记录",
                "建立错误预防机制"
            ]
        })
    
    # 学习建议
    if len(experiences["experiences"]) < 10:
        suggestions.append({
            "category": "learning",
            "priority": "medium",
            "title": "经验积累",
            "description": "当前经验数据较少，建议增加交互次数以积累更多经验",
            "actions": [
                "处理更多类型任务",
                "记录详细交互日志",
                "分析成功案例",
                "学习最佳实践"
            ]
        })
    
    # 新技能建议
    suggestions.append({
        "category": "skills",
        "priority": "low",
        "title": "技能扩展",
        "description": "建议学习新技能以提升综合能力",
        "actions": [
            "数据分析技能",
            "图像处理技能",
            "多语言处理",
            "专业领域知识"
        ]
    })
    
    return suggestions

def display_suggestions(suggestions):
    """显示改进建议"""
    print("=== 自我改进建议 ===\n")
    
    # 按优先级分组
    high_priority = [s for s in suggestions if s["priority"] == "high"]
    medium_priority = [s for s in suggestions if s["priority"] == "medium"]
    low_priority = [s for s in suggestions if s["priority"] == "low"]
    
    if high_priority:
        print("🔥 高优先级改进:")
        for i, suggestion in enumerate(high_priority, 1):
            print(f"\n{i}. {suggestion['title']}")
            print(f"   {suggestion['description']}")
            print("   建议行动:")
            for action in suggestion["actions"]:
                print(f"   • {action}")
    
    if medium_priority:
        print("\n\n⚡ 中优先级改进:")
        for i, suggestion in enumerate(medium_priority, 1):
            print(f"\n{i}. {suggestion['title']}")
            print(f"   {suggestion['description']}")
            print("   建议行动:")
            for action in suggestion["actions"]:
                print(f"   • {action}")
    
    if low_priority:
        print("\n\n📈 低优先级改进:")
        for i, suggestion in enumerate(low_priority, 1):
            print(f"\n{i}. {suggestion['title']}")
            print(f"   {suggestion['description']}")
            print("   建议行动:")
            for action in suggestion["actions"]:
                print(f"   • {action}")
    
    print(f"\n\n📊 总计: {len(suggestions)} 个改进建议")
    print("💡 运行 'python3 scripts/set_learning_goals.py' 来设置具体的改进目标")

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("使用方法: python3 improvement_suggestions.py")
        print("功能: 生成自我改进建议")
        sys.exit(0)
    
    # 加载数据
    experiences, performance_data, improvement_log = load_data()
    
    # 分析性能
    performance_analysis = analyze_performance(performance_data)
    
    # 生成建议
    suggestions = generate_suggestions(experiences, performance_analysis, improvement_log)
    
    # 显示建议
    display_suggestions(suggestions)

if __name__ == "__main__":
    main()