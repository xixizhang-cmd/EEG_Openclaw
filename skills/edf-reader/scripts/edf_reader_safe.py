#!/usr/bin/env python3
"""
安全的EDF文件读取器，处理各种编码格式
"""

import struct
import sys
import os

def read_edf_header_safe(filename):
    """安全读取EDF文件头信息"""
    try:
        with open(filename, 'rb') as f:
            # 读取固定长度的头部
            header = f.read(256)
            
            # 尝试不同的编码方式
            def safe_decode(data, encoding='ascii'):
                try:
                    return data.decode(encoding).strip()
                except:
                    try:
                        return data.decode('latin1').strip()
                    except:
                        return data.decode('utf-8', errors='ignore').strip()
            
            # 解析基本信息
            version = safe_decode(header[0:8])
            patient_info = safe_decode(header[8:88])
            recording_info = safe_decode(header[88:168])
            start_date = safe_decode(header[168:176])
            start_time = safe_decode(header[176:184])
            header_bytes = int.from_bytes(header[184:192], 'little')
            reserved = safe_decode(header[192:236])
            num_records = int.from_bytes(header[236:244], 'little')
            record_duration_bytes = header[244:252]
            record_duration = float(record_duration_bytes.decode('ascii').strip())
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
            print(f"总时长: {num_records * record_duration:.1f} 秒")
            
            # 读取信号标签
            signal_labels = []
            for i in range(num_signals):
                offset = 256 + i * 256
                label = safe_decode(header[offset:offset+16])
                signal_labels.append(label)
            
            print(f"\n信号标签:")
            for i, label in enumerate(signal_labels):
                print(f"  通道 {i+1}: {label}")
                
            return {
                'version': version,
                'patient_info': patient_info,
                'recording_info': recording_info,
                'start_date': start_date,
                'start_time': start_time,
                'header_bytes': header_bytes,
                'num_records': num_records,
                'record_duration': record_duration,
                'num_signals': num_signals,
                'signal_labels': signal_labels
            }
            
    except FileNotFoundError:
        print(f"错误: 文件 {filename} 不存在")
        return False
    except Exception as e:
        print(f"错误: 读取EDF文件时出错 - {e}")
        return False

def main():
    if len(sys.argv) != 2:
        print("使用方法: python3 edf_reader_safe.py <edf文件>")
        sys.exit(1)
    
    filename = sys.argv[1]
    read_edf_header_safe(filename)

if __name__ == "__main__":
    main()