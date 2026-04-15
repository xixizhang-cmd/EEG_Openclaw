# EEG滤波技能

## 技能简介
使用MNE库对EDF格式的脑电信号进行标准滤波处理，包括带通滤波和工频陷波。

## 功能特点
- **标准滤波流程**：0.5-45Hz带通滤波 + 50Hz工频陷波
- **智能通道选择**：自动识别并仅处理EEG通道
- **零相位滤波**：避免信号偏移，保持波形完整性
- **配置灵活**：可自定义滤波参数
- **输出完整**：返回滤波后的数据对象和详细信息

## 依赖要求
- Python 3.7+
- MNE库：`pip install mne`
- NumPy库：`pip install numpy`

## 使用方法

### 基本调用
```python
result = run({
    "input_edf_path": "/path/to/your/eeg_data.edf"
})
```

### 自定义参数
```python
custom_config = {
    "l_freq": 1.0,      # 高通频率
    "h_freq": 40.0,     # 低通频率
    "notch_freq": 50.0, # 陷波频率
    "filter_length": "5s"  # 滤波器长度
}

result = run({
    "input_edf_path": "/path/to/your/eeg_data.edf",
    "config": custom_config
})
```

## 输入参数

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| `input_edf_path` | str | 是 | 输入EDF文件路径 |
| `config` | dict | 否 | 自定义滤波参数配置 |

## 输出结果

### 成功时返回
```json
{
    "success": true,
    "input_edf": "/path/to/input.edf",
    "output_edf": "/path/to/input_filtered.edf",
    "channels": ["Fp1", "Fp2", "F3", "F4", "C3", "C4", "P3", "P4", "O1", "O2"],
    "sfreq": 250.0,
    "filter_params": {
        "l_freq": 0.5,
        "h_freq": 45.0,
        "notch_freq": 50.0,
        "fir_design": "firwin",
        "phase": "zero-double",
        "filter_length": "10s",
        "verbose": false
    }
}
```

### 失败时返回
```json
{
    "success": false,
    "error": "错误信息描述"
}
```

## 滤波参数说明

### 默认配置
- **高通滤波**：0.5Hz - 滤除基线漂移和极低频噪声
- **低通滤波**：45Hz - 滤除高频噪声和肌电干扰
- **陷波滤波**：50Hz - 滤除中国电网工频干扰
- **滤波器类型**：FIR，零相位
- **滤波器长度**：10秒 - 保证频率响应特性

### 可调整参数
- `l_freq`: 高通截止频率 (0.1-10Hz)
- `h_freq`: 低通截止频率 (30-100Hz)
- `notch_freq`: 陷波频率 (50Hz或60Hz)
- `filter_length`: 滤波器长度 ("1s"-"30s")
- `fir_design`: FIR设计方法 ("firwin", "firwin2")
- `phase`: 相位特性 ("zero", "zero-double", "minimum")

## 使用示例

### 示例1：基本滤波
```python
from skills.eeg_filter import run

# 执行滤波
result = run({
    "input_edf_path": "data/subject01.edf"
})

if result["success"]:
    print(f"滤波完成，输出文件: {result['output_edf']}")
    print(f"通道数: {len(result['channels'])}")
    print(f"采样率: {result['sfreq']} Hz")
else:
    print(f"滤波失败: {result['error']}")
```

### 示例2：自定义参数
```python
# 自定义滤波参数
config = {
    "l_freq": 1.0,      # 更严格的高通滤波
    "h_freq": 40.0,     # 稍微降低低通截止频率
    "filter_length": "5s"  # 缩短滤波器长度
}

result = run({
    "input_edf_path": "data/subject02.edf",
    "config": config
})
```

## 注意事项

1. **文件格式**：仅支持EDF格式文件
2. **内存要求**：大文件需要足够内存进行预加载
3. **通道命名**：自动识别EEG通道，排除EOG、EMG等
4. **输出路径**：自动在输入文件同目录生成_filtered后缀的文件
5. **覆盖保护**：输出文件会覆盖已存在的同名文件

## 技术原理

### 滤波流程
1. **读取EDF**：使用MNE库读取原始数据
2. **通道选择**：仅保留EEG通道，排除其他干扰信号
3. **带通滤波**：去除0.5Hz以下基线漂移和45Hz以上高频噪声
4. **陷波滤波**：去除50Hz工频干扰
5. **数据保存**：保存滤波后的EDF文件

### 滤波特点
- **零相位滤波**：避免信号时间偏移
- **FIR滤波器**：保证线性相位特性
- **自适应长度**：根据采样率自动调整滤波器长度

## 错误处理

常见错误及解决方案：

1. **文件不存在**：检查输入路径是否正确
2. **无EEG通道**：检查文件是否包含EEG数据
3. **内存不足**：尝试分段处理或增加系统内存
4. **格式错误**：确保文件为标准EDF格式

## 版本信息

- **版本**：1.0.0
- **作者**：OpenClaw EEG Team
- **更新日期**：2026-03-19