import os
import mne
import numpy as np
from typing import Dict, Any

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
    "verbose": False
}

def filter_edf(
    input_edf: str,
    output_edf: str = None,
    config: Dict[str, Any] = None
) -> mne.io.Raw:
    """
    对EDF脑电文件执行标准滤波流程
    :param input_edf: 输入EDF文件路径
    :param output_edf: 输出滤波后EDF路径（可选）
    :param config: 滤波参数配置（可选）
    :return: 滤波后的Raw对象
    """
    # 合并配置
    cfg = {**FILTER_CONFIG, **(config or {})}

    # 1. 读取EDF（预加载到内存）
    raw = mne.io.read_raw_edf(input_edf, preload=True, verbose=cfg["verbose"])

    # 2. 仅选择EEG通道（排除EOG/EMG/STI等）
    eeg_picks = mne.pick_types(raw.info, meg=False, eeg=True, eog=False, stim=False)
    if len(eeg_picks) == 0:
        raise ValueError("未找到有效EEG通道")

    # 3. 带通滤波（0.5–45Hz）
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
    raw.notch_filter(
        freqs=cfg["notch_freq"],
        picks=eeg_picks,
        method="fir",
        phase=cfg["phase"],
        verbose=cfg["verbose"]
    )

    # 5. 保存滤波后EDF（可选）
    if output_edf:
        # 确保输出目录存在
        output_dir = os.path.dirname(output_edf)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        raw.export(output_edf, overwrite=True, verbose=cfg["verbose"])
        print(f"✅ 滤波完成，已保存至: {output_edf}")

    return raw

# --------------------------
# OpenClaw Skill 入口（必须）
# --------------------------
def run(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    OpenClaw Skill 标准入口函数
    :param inputs: 输入参数，包含 input_edf_path
    :return: 输出结果
    """
    try:
        input_path = inputs.get("input_edf_path")
        if not input_path or not os.path.exists(input_path):
            return {"success": False, "error": "输入EDF文件路径无效或不存在"}

        # 生成输出路径
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_filtered{ext}"

        # 执行滤波
        filtered_raw = filter_edf(input_path, output_path, inputs.get("config"))

        # 返回结果
        return {
            "success": True,
            "input_edf": input_path,
            "output_edf": output_path,
            "channels": filtered_raw.ch_names,
            "sfreq": float(filtered_raw.info["sfreq"]),
            "n_samples": len(filtered_raw.times),
            "filter_params": FILTER_CONFIG
        }

    except Exception as e:
        return {"success": False, "error": str(e)}

# 本地测试（直接运行）
if __name__ == "__main__":
    test_input = "test.eeg.edf"  # 替换为你的测试文件
    result = run({"input_edf_path": test_input})
    print(result)