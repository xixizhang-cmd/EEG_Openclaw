#!/usr/bin/env python3
"""
基础EDF文件读取器
支持读取EDF (European Data Format) 文件的基本信息
"""

import struct
import sys
from datetime import datetime

def read_edf_header(filename):
    """读取EDF文件头信息"""
    try:
        with open(filename, 'rb') as f:
            # 读取固定长度的头部
            header = f.read(256)
            
            # 解析基本信息
            version = header[0:8].decode('ascii').strip()
            patient_info = header[8:88].decode('ascii').strip()
            recording_info = header[88:168].decode('ascii').strip()
            start_date = header[168:176].decode('ascii').strip()
            start_time = header[176:184].decode('ascii').strip()
            header_bytes = int.from_bytes(header[184:192], 'little')
            reserved = header[192:236].decode('ascii').strip()
            num_records = int.from_bytes(header[236:244], 'little')
            record_duration = float.from_bytes(header[244:252], 'little')
            num_signals = int.from_bytes(header[252:256], 'little')
            
            print(f"EDF文件信息:")
            print(f"版本: {version}")
            print(f"患者信息: {patient_info}")
            print(f"记录信息: {recording_info}")
            print(f"开始日期: {start_date}")
            print(f"开始时间: {start_time}")
            print(f"头部大小: {header_bytes} 字节")
            print(f"记录数量: {num_records}")
            print(f"记录时长: {record_duration} 秒")
            print(f"信号数量: {num_signals}")
            
            # 读取信号标签
            signal_labels = []
            for i in range(num_signals):
                offset = 256 + i * 256
                label = header[offset:offset+16].decode('ascii').strip()
                signal_labels.append(label)
            
            print(f"\n信号标签:")
            for i, label in enumerate(signal_labels):
                print(f"  通道 {i+1}: {label}")
                
            return True
            
    except FileNotFoundError:
        print(f"错误: 文件 {filename} 不存在")
        return False
    except Exception as e:
        print(f"错误: 读取EDF文件时出错 - {e}")
        return False

def main():
    if len(sys.argv) != 2:
        print("使用方法: python3 edf_reader.py <edf文件>")
        sys.exit(1)
    
    filename = sys.argv[1]
    read_edf_header(filename)

if __name__ == "__main__":
    main()