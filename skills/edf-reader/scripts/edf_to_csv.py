#!/usr/bin/env python3
"""
EDF文件转CSV工具
将EDF文件转换为CSV格式，便于数据分析
"""

import struct
import sys
import os
import csv
from datetime import datetime

def edf_to_csv(filename, output_dir=None):
    """将EDF文件转换为CSV格式"""
    try:
        if output_dir is None:
            output_dir = os.path.dirname(filename) or '.'
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        base_name = os.path.splitext(os.path.basename(filename))[0]
        
        with open(filename, 'rb') as f:
            # 读取头部
            header = f.read(256)
            
            # 解析基本信息
            version = header[0:8].decode('ascii').strip()
            num_signals = int.from_bytes(header[252:256], 'little')
            num_records = int.from_bytes(header[236:244], 'little')
            record_duration = float.from_bytes(header[244:252], 'little')
            
            # 读取信号信息
            signal_info = []
            f.seek(256)  # 跳到信号信息部分
            
            sample_points_per_record = []
            for i in range(num_signals):
                signal_header = f.read(256)
                label = signal_header[0:16].decode('ascii').strip()
                physical_min = float(signal_header[176:184].decode('ascii').strip())
                physical_max = float(signal_header[184:192].decode('ascii').strip())
                digital_min = int(signal_header[192:200].decode('ascii').strip())
                digital_max = int(signal_header[200:208].decode('ascii').strip())
                num_samples = int.from_bytes(signal_header[0:4], 'little')
                
                sample_points_per_record.append(num_samples)
                
                signal_info.append({
                    'label': label,
                    'physical_min': physical_min,
                    'physical_max': physical_max,
                    'digital_min': digital_min,
                    'digital_max': digital_max,
                    'num_samples': num_samples
                })
            
            # 创建输出文件
            csv_files = []
            writers = []
            
            for i, signal in enumerate(signal_info):
                csv_file = os.path.join(output_dir, f"{base_name}_{signal['label']}.csv")
                csv_files.append(csv_file)
                
                with open(csv_file, 'w', newline='') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Time', 'Value', 'Physical_Value'])
                    writers.append(writer)
            
            # 读取数据并写入CSV
            f.seek(256 + num_signals * 256)  # 跳到数据部分
            
            total_samples = sum(sample_points_per_record)
            time_step = record_duration / max(sample_points_per_record) if max(sample_points_per_record) > 0 else 0
            
            for record in range(num_records):
                record_start_time = record * record_duration
                
                for i, signal in enumerate(signal_info):
                    # 读取该信号的所有数据点
                    num_samples = sample_points_per_record[i]
                    data_bytes = f.read(num_samples * 2)
                    
                    # 解析数据点
                    for j in range(num_samples):
                        offset = j * 2
                        value = struct.unpack('<h', data_bytes[offset:offset+2])[0]
                        
                        # 转换为物理值
                        physical_value = signal['physical_min'] + \
                                       (value - signal['digital_min']) * \
                                       (signal['physical_max'] - signal['physical_min']) / \
                                       (signal['digital_max'] - signal['digital_min'])
                        
                        time = record_start_time + j * time_step
                        
                        writers[i].writerow([time, value, physical_value])
            
            print(f"成功转换EDF文件为CSV格式:")
            for csv_file in csv_files:
                print(f"  {csv_file}")
            
            return csv_files
            
    except FileNotFoundError:
        print(f"错误: 文件 {filename} 不存在")
        return False
    except Exception as e:
        print(f"错误: 转换EDF文件时出错 - {e}")
        return False

def main():
    if len(sys.argv) < 2:
        print("使用方法: python3 edf_to_csv.py <edf文件> [输出目录]")
        print("功能: 将EDF文件转换为CSV格式")
        sys.exit(1)
    
    filename = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    
    if not os.path.exists(filename):
        print(f"错误: 文件 {filename} 不存在")
        sys.exit(1)
    
    edf_to_csv(filename, output_dir)

if __name__ == "__main__":
    main()