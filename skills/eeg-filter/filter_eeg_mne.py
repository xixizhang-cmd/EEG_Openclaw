#!/usr/bin/env python3
"""
EEG数据滤波处理脚本 - 使用MNE库
"""

import os
import sys
import mne
import numpy as np
from typing import Dict, Any
from datetime import datetime
from pathlib import Path

# --------------------------
# 配置参数（可根据需求调整）
# --------------------------
FILTER_CONFIG = {
    "l_freq": 0.5,        # 高通：滤除0.5Hz以下基线漂移
    "h_freq": 45.0,       # 低通：滤除45Hz以上高频噪声
    "notch_freq": 50.0,    # 陷波：滤除50Hz工频干扰（中国）
    "fir_design": "firwin",
    "phase": "zero-double",  # 零相位，无信号偏移
    "filter_length": "10s",  # 滤波器长度，保证频率响应
    "verbose": True
}

def filter_eeg_with_mne(input_file, output_file=None, config=None):
    """
    使用MNE库对EDF脑电文件执行标准滤波流程
    """
    # 合并配置
    cfg = {**FILTER_CONFIG, **(config or {})}

    try:
        print("开始读取EDF文件...")
        # 1. 读取EDF（预加载到内存）
        raw = mne.io.read_raw_edf(input_file, preload=True, verbose=cfg["verbose"])
        
        print(f"成功读取EDF文件")
        print(f"通道数量: {len(raw.ch_names)}")
        print(f"通道名称: {raw.ch_names}")
        print(f"采样率: {raw.info['sfreq']} Hz")
        print(f"数据点数: {len(raw.times)}")
        
        # 2. 仅选择EEG通道（排除EOG/EMG/STI等）
        print("选择EEG通道...")
        eeg_picks = mne.pick_types(raw.info, meg=False, eeg=True, eog=False, stim=False, ecg=False, emg=False)
        
        if len(eeg_picks) == 0:
            print("未找到有效EEG通道，尝试选择所有可用通道...")
            # 如果没有专门的EEG通道，选择所有模拟通道
            eeg_picks = mne.pick_types(raw.info, meg=False, eeg=False, eog=False, stim=False, ecg=False, emg=False, 
                                      ref_meg=False, misc=False, resp=False, chpi=False, exci=False, ias=False, 
                                      syst=False, seeg=False, dipole=False, gof=False, bio=False, ecog=False, hbo=False,
                                      hbr=False, fnirs_cw_amplitude=False, fnirs_fd_ac_amplitude=False, 
                                      fnirs_od=False, csd=False, dbs=False, temperature=False, gsr=False,
                                      pupil=False, eyetrack=False, heart_rate=False, oxygen_saturation=False)
            
            # 如果还是没有，选择所有数据通道
            if len(eeg_picks) == 0:
                eeg_picks = list(range(len(raw.ch_names)))
        
        print(f"选择的通道数量: {len(eeg_picks)}")
        print(f"选择的通道: {[raw.ch_names[i] for i in eeg_picks]}")
        
        # 3. 带通滤波（0.5–45Hz）
        print("应用带通滤波器 (0.5-45Hz)...")
        raw.filter(
            l_freq=cfg["l_freq"],
            h_freq=cfg["h_freq"],
            picks=eeg_picks,
            method="fir",
            fir_design=cfg["fir_design"],
            phase=cfg["phase"],
            filter_length=cfg["filter_length"],
            verbose=cfg["verbose"]
        )
        
        # 4. 工频陷波（50Hz）
        print("应用陷波滤波器 (50Hz)...")
        raw.notch_filter(
            freqs=cfg["notch_freq"],
            picks=eeg_picks,
            method="fir",
            phase=cfg["phase"],
            verbose=cfg["verbose"]
        )
        
        # 5. 保存滤波后EDF
        if output_file:
            print(f"保存滤波后的数据到: {output_file}")
            # 确保输出目录存在
            output_dir = os.path.dirname(output_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir, exist_ok=True)
            
            # 使用export保存为EDF格式
            raw.export(output_file, overwrite=True, verbose=cfg["verbose"])
            print(f"✅ 滤波完成，已保存至: {output_file}")
        
        # 返回滤波结果
        return {
            'success': True,
            'input_file': input_file,
            'output_file': output_file,
            'channels': [raw.ch_names[i] for i in eeg_picks],
            'sfreq': float(raw.info['sfreq']),
            'n_samples': len(raw.times),
            'filter_params': cfg,
            'original_channels': raw.ch_names,
            'original_n_channels': len(raw.ch_names)
        }
        
    except Exception as e:
        print(f"处理过程中出错: {e}")
        return {
            'success': False,
            'error': str(e),
            'input_file': input_file
        }

def main():
    if len(sys.argv) < 2:
        print("用法: python filter_eeg_mne.py <input_file> [output_file]")
        return False

    input_path = Path(sys.argv[1]).expanduser().resolve()
    if len(sys.argv) > 2:
        output_path = Path(sys.argv[2]).expanduser().resolve()
    else:
        output_path = input_path.with_name(f"{input_path.stem}_filtered{input_path.suffix}")

    input_file = str(input_path)
    output_file = str(output_path)
    
    print("=" * 60)
    print("EEG数据滤波处理 - 使用MNE库")
    print("=" * 60)
    print(f"输入文件: {input_file}")
    print(f"输出文件: {output_file}")
    print(f"滤波参数: {FILTER_CONFIG}")
    print("=" * 60)
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 错误：输入文件不存在: {input_file}")
        return False
    
    # 执行滤波
    result = filter_eeg_with_mne(input_file, output_file)
    
    if result['success']:
        print("\n✅ 滤波处理成功完成！")
        print(f"输入文件: {result['input_file']}")
        print(f"输出文件: {result['output_file']}")
        print(f"EEG通道数: {len(result['channels'])}")
        print(f"采样率: {result['sfreq']} Hz")
        print(f"样本数: {result['n_samples']}")
        print(f"原始通道数: {result['original_n_channels']}")
        print(f"滤波参数: {result['filter_params']}")
        
        # 检查输出文件
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"输出文件大小: {file_size} 字节 ({file_size/1024/1024:.1f} MB)")
            return True
        else:
            print("❌ 输出文件未生成")
            return False
    else:
        print(f"\n❌ 滤波处理失败！")
        print(f"错误信息: {result['error']}")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)