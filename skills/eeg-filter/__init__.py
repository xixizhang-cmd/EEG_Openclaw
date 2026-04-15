"""
EEG信号滤波技能

使用MNE库对EDF格式的脑电信号进行标准滤波处理。
"""

from .eeg_filter import run

__version__ = "1.0.0"
__all__ = ["run"]