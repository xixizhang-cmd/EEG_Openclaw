"""
EEG滤波技能使用示例

演示如何使用eeg_filter技能对脑电数据进行滤波处理
"""

import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from eeg_filter import run

def main():
    """主函数演示EEG滤波技能的使用"""
    
    # 示例1：基本滤波
    print("=== 示例1：基本滤波 ===")
    result1 = run({
        "input_edf_path": "example_data.edf"  # 替换为实际文件路径
    })
    
    if result1["success"]:
        print(f"✅ 滤波成功！")
        print(f"输入文件: {result1['input_edf']}")
        print(f"输出文件: {result1['output_edf']}")
        print(f"通道数量: {len(result1['channels'])}")
        print(f"采样率: {result1['sfreq']} Hz")
        print(f"数据点数: {result1['n_samples']}")
    else:
        print(f"❌ 滤波失败: {result1['error']}")
    
    # 示例2：自定义参数滤波
    print("\n=== 示例2：自定义参数滤波 ===")
    custom_config = {
        "l_freq": 1.0,      # 更严格的高通滤波
        "h_freq": 40.0,     # 稍微降低低通截止频率
        "filter_length": "5s"  # 缩短滤波器长度
    }
    
    result2 = run({
        "input_edf_path": "example_data.edf",  # 替换为实际文件路径
        "config": custom_config
    })
    
    if result2["success"]:
        print(f"✅ 自定义滤波成功！")
        print(f"输出文件: {result2['output_edf']}")
        print(f"使用的参数: {result2['filter_params']}")
    else:
        print(f"❌ 自定义滤波失败: {result2['error']}")

if __name__ == "__main__":
    main()