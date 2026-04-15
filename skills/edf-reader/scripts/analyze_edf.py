#!/usr/bin/env python3
"""
EDF文件分析器，处理编码问题
"""

import struct
import sys
import os

def safe_decode(data):
    """安全解码数据"""
    try:
        return data.decode('ascii').strip()
    except:
        try:
            return data.decode('latin1').strip()
        except:
            return data.decode('utf-8', errors='ignore').strip()

def analyze_edf_file(filename):
    """分析EDF文件"""
    try:
        file_size = os.path.getsize(filename)
        print(f"文件大小: {file_size} 字节 ({file_size/1024/1024:.1f} MB)")
        
        with open(filename, 'rb') as f:
            # 读取头部
            header = f.read(256)
            
            # 解析基本信息
            version = safe_decode(header[0:8])
            patient_info = safe_decode(header[8:88])
            recording_info = safe_decode(header[88:168])
            start_date = safe_decode(header[168:176])
            start_time = safe_decode(header[176:184])
            header_bytes = int.from_bytes(header[184:192], 'little')
            num_records = int.from_bytes(header[236:244], 'little')
            record_duration = float(safe_decode(header[244:252]))
            num_signals = int.from_bytes(header[252:256], 'little')
            
            print("\nEDF文件基本信息:")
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
            
            # 检查格式
            format_type = safe_decode(header[192:236])
            if format_type == "EDF+C":
                print("格式: EDF+ (扩展格式)")
            else:
                print("格式: 标准EDF")
            
            # 计算期望的头部大小
            expected_header_size = 256 + num_signals * 256
            print(f"期望头部大小: {expected_header_size} 字节")
            
            if header_bytes == expected_header_size:
                print("✅ 头部大小正确")
            else:
                print(f"❌ 头部大小不匹配! 实际: {header_bytes}, 期望: {expected_header_size}")
            
            # 检查数据大小
            data_size = file_size - header_bytes
            expected_data_size = num_records * record_duration * num_signals * 2  # 假设每个样本2字节
            print(f"数据大小: {data_size} 字节")
            print(f"期望数据大小: {expected_data_size} 字节")
            
            # 读取信号标签
            print(f"\n前20个信号标签:")
            f.seek(header_bytes)  # 跳到信号信息部分
            
            signal_labels = []
            for i in range(min(20, num_signals)):
                signal_header = f.read(256)
                label = safe_decode(signal_header[0:16])
                transducer = safe_decode(signal_header[16:96])
                physical_dimension = safe_decode(signal_header[96:176])
                physical_min = float(safe_decode(signal_header[176:184]))
                physical_max = float(safe_decode(signal_header[184:192]))
                digital_min = int(safe_decode(signal_header[192:200]))
                digital_max = int(safe_decode(signal_header[200:208]))
                prefiltering = safe_decode(signal_header[208:256])
                num_samples = int.from_bytes(signal_header[0:4], 'little')
                
                signal_labels.append({
                    'label': label,
                    'transducer': transducer,
                    'dimension': physical_dimension,
                    'physical_min': physical_min,
                    'physical_max': physical_max,
                    'digital_min': digital_min,
                    'digital_max': digital_max,
                    'prefiltering': prefiltering,
                    'num_samples': num_samples
                })
                
                print(f"  通道 {i+1}: {label}")
                print(f"    传感器: {transducer}")
                print(f"    单位: {physical_dimension}")
                print(f"    量程: {physical_min} - {physical_max}")
                print(f"    采样点数: {num_samples}")
                print(f"    预滤波: {prefiltering}")
                print()
            
            if num_signals > 20:
                print(f"... 还有 {num_signals - 20} 个信号通道")
            
            return True
            
    except FileNotFoundError:
        print(f"错误: 文件 {filename} 不存在")
        return False
    except Exception as e:
        print(f"错误: {e}")
        return False

def main():
    if len(sys.argv) != 2:
        print("使用方法: python3 analyze_edf.py <edf文件>")
        sys.exit(1)
    
    filename = sys.argv[1]
    analyze_edf_file(filename)

if __name__ == "__main__":
    main()