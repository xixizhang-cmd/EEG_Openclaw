#!/usr/bin/env python3
"""
启用自我改进功能
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

def enable_self_improvement():
    """启用自我改进功能"""
    skill_dir = Path(__file__).resolve().parents[1]
    config_dir = skill_dir / "config"
    data_dir = skill_dir / "data"
    
    # 创建必要的目录
    config_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # 初始化配置文件
    config = {
        "enabled": True,
        "learning_strategy": "adaptive",
        "improvement_cycle": "daily",
        "monitoring_enabled": True,
        "learning_goals": [],
        "last_improvement": datetime.now().isoformat()
    }
    
    # 保存配置
    config_file = config_dir / "learning_strategy.yaml"
    with open(config_file, 'w', encoding='utf-8') as f:
        # 简单的YAML格式
        f.write(f"enabled: {config['enabled']}\n")
        f.write(f"learning_strategy: {config['learning_strategy']}\n")
        f.write(f"improvement_cycle: {config['improvement_cycle']}\n")
        f.write(f"monitoring_enabled: {config['monitoring_enabled']}\n")
        f.write(f"last_improvement: {config['last_improvement']}\n")
    
    # 初始化经验记录
    experiences = {
        "experiences": [],
        "patterns": {},
        "success_rate": 0.0,
        "total_interactions": 0,
        "successful_interactions": 0
    }
    
    experiences_file = data_dir / "experiences.json"
    with open(experiences_file, 'w', encoding='utf-8') as f:
        json.dump(experiences, f, indent=2, ensure_ascii=False)
    
    # 初始化性能数据
    performance_data = {
        "response_times": [],
        "accuracy_scores": [],
        "resource_usage": [],
        "error_rates": [],
        "start_time": datetime.now().isoformat()
    }
    
    performance_file = data_dir / "performance_data.json"
    with open(performance_file, 'w', encoding='utf-8') as f:
        json.dump(performance_data, f, indent=2, ensure_ascii=False)
    
    print("✅ 自我改进功能已启用")
    print("📊 配置文件已创建:")
    print(f"   - 配置: {config_file}")
    print(f"   - 经验记录: {experiences_file}")
    print(f"   - 性能数据: {performance_file}")
    print()
    print("🎯 下一步:")
    print("   1. 运行 'python3 scripts/improvement_suggestions.py' 查看改进建议")
    print("   2. 运行 'python3 scripts/self_assessment.py' 执行自我评估")
    print("   3. 运行 'python3 scripts/set_learning_goals.py' 设置学习目标")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("使用方法: python3 enable_self_improvement.py")
        print("功能: 启用自我改进功能")
        sys.exit(0)
    
    enable_self_improvement()