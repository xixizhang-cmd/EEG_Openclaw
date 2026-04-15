#!/usr/bin/env python3
"""
EDF文件分析器
支持读取和分析EDF (European Data Format) 文件
"""

import struct
import sys
import os
from datetime import datetime

def read_edf_file(filename):
    """完整读取EDF文件"""
    try:
        with open(filename, 'rb') as f:
            # 读取头部
            header = f.read(256)
            
            # 解析头部信息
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
            
            print("=" * 60)
            print("EDF文件分析报告")
            print("=" * 60)
            print(f"版本: {version}")
            print(f"患者信息: {patient_info}")
            print(f"记录信息: {recording_info}")
            print(f"开始日期: {start_date}")
            print(f"开始时间: {start_time}")
            print(f"头部大小: {header_bytes} 字节")
            print(f"记录数量: {num_records}")
            print(f"记录时长: {record_duration} 秒")
            print(f"信号数量: {num_signals}")
            print(f"总时长: {num_records * record_duration:.1f} 秒")
            
            # 读取信号详细信息
            signal_info = []
            f.seek(header_bytes)  # 跳到信号信息部分
            
            for i in range(num_signals):
                # 读取信号头信息
                signal_header = f.read(256)
                label = signal_header[0:16].decode('ascii').strip()
                transducer_type = signal_header[16:96].decode('ascii').strip()
                physical_dimension = signal_header[96:176].decode('ascii').strip()
                physical_min = float(signal_header[176:184].decode('ascii').strip())
                physical_max = float(signal_header[184:192].decode('ascii').strip())
                digital_min = int(signal_header[192:200].decode('ascii').strip())
                digital_max = int(signal_header[200:208].decode('ascii').strip())
                prefiltering = signal_header[208:256].decode('ascii').strip()
                
                signal_info.append({
                    'label': label,
                    'transducer': transducer_type,
                    'dimension': physical_dimension,
                    'physical_min': physical_min,
                    'physical_max': physical_max,
                    'digital_min': digital_min,
                    'digital_max': digital_max,
                    'prefiltering': prefiltering
                })
                
                print(f"\n通道 {i+1}: {label}")
                print(f"  传感器类型: {transducer_type}")
                print(f"  物理单位: {physical_dimension}")
                print(f"  量程: {physical_min} - {physical_max}")
                print(f"  数字范围: {digital_min} - {digital_max}")
                print(f"  预滤波: {prefiltering}")
            
            # 读取数据记录
            print(f"\n数据记录信息:")
            print(f"文件大小: {os.path.getsize(filename)} 字节")
            print(f"数据部分大小: {os.path.getsize(filename) - header_bytes} 字节")
            
            # 计算每个信号的数据点数
            sample_points_per_record = []
            for i in range(num_signals):
                signal_header = f.read(256)
                num_samples = int.from_bytes(signal_header[0:4], 'little')
                sample_points_per_record.append(num_samples)
                print(f"  通道 {i+1} ({signal_info[i]['label']}): 每记录 {num_samples} 个采样点")
            
            # 读取第一个数据记录作为示例
            print(f"\n示例数据 (第一个记录):")
            f.seek(header_bytes + num_signals * 256)  # 跳到数据部分
            
            for record in range(min(3, num_records)):  # 只读取前3个记录作为示例
                print(f"\n记录 {record + 1}:")
                for i in range(num_signals):
                    # 读取该信号的所有数据点
                    num_samples = sample_points_per_record[i]
                    data_bytes = f.read(num_samples * 2)  # 每个样本2字节
                    
                    # 解析数据点 (16位整数)
                    values = []
                    for j in range(0, len(data_bytes), 2):
                        value = struct.unpack('<h', data_bytes[j:j+2])[0]
                        # 转换为物理值
                        physical_value = signal_info[i]['physical_min'] + \
                                       (value - signal_info[i]['digital_min']) * \
                                       (signal_info[i]['physical_max'] - signal_info[i]['physical_min']) / \
                                       (signal_info[i]['digital_max'] - signal_info[i]['digital_min'])
                        values.append(physical_value)
                    
                    print(f"  {signal_info[i]['label']}: {len(values)} 个采样点, 范围 [{min(values):.3f}, {max(values):.3f}]")
            
            return True
            
    except FileNotFoundError:
        print(f"错误: 文件 {filename} 不存在")
        return False
    except Exception as e:
        print(f"错误: 读取EDF文件时出错 - {e}")
        return False

def main():
    if len(sys.argv) != 2:
        print("使用方法: python3 edf_analyzer.py <edf文件>")
        print("功能: 分析EDF文件的结构和内容")
        sys.exit(1)
    
    filename = sys.argv[1]
    if not os.path.exists(filename):
        print(f"错误: 文件 {filename} 不存在")
        sys.exit(1)
    
    read_edf_file(filename)

if __name__ == "__main__":
    main()